"""Learned router training, probability calibration, and baseline comparison."""

from __future__ import annotations

import json
import pickle
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.calibration import calibration_curve
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from xgboost import XGBClassifier

from aegis.data.schemas import DatasetRecord
from aegis.evaluation.metrics import evaluate_single
from aegis.models.base import ModelRequest
from aegis.routing.features import extract_pre_inference_features, features_to_vector
from aegis.routing.policy import CandidateModelSpec, RoutingPolicy, route_and_execute


@dataclass
class RouterRow:
    """Single (request, candidate_model) training/validation row."""

    example_id: str
    template_group: str
    model_name: str
    model_idx: int
    features: list[float]
    acceptable: int
    latency_ms: float
    cost_usd: float


def build_routing_dataset(
    records: list[DatasetRecord],
    candidates: list[CandidateModelSpec],
) -> list[RouterRow]:
    """Run candidates on records to produce acceptability labels with pre-inference features."""
    rows: list[RouterRow] = []
    for rec in records:
        for idx, spec in enumerate(candidates):
            spec.model_idx = idx
            feats = extract_pre_inference_features(rec.raw_text, model_idx=idx)
            vec = features_to_vector(feats)
            resp = spec.adapter.generate(ModelRequest(text=rec.raw_text, seed=rec.seed))
            ev = evaluate_single(rec, resp)
            acceptable = int(ev.schema_valid and ev.record_exact_match)
            cost_usd = (
                (resp.usage.input_tokens / 1000.0) * spec.cost_per_1k_input_tokens
                + (resp.usage.output_tokens / 1000.0) * spec.cost_per_1k_output_tokens
            )
            rows.append(
                RouterRow(
                    example_id=rec.example_id,
                    template_group=rec.template_group,
                    model_name=spec.name,
                    model_idx=idx,
                    features=vec,
                    acceptable=acceptable,
                    latency_ms=resp.latency_ms,
                    cost_usd=round(cost_usd, 6),
                )
            )
    return rows


def _heuristic_probs(X: np.ndarray) -> np.ndarray:
    """Simple pre-inference length/complexity + model_idx heuristic probability."""
    # feature 0 = char_length, feature 4 = missing_field_cue, feature 9 = model_idx
    base = 0.72 - np.clip(X[:, 0] / 3000.0, 0.0, 0.4) - 0.15 * X[:, 4] + 0.12 * X[:, 9]
    return np.clip(base, 0.05, 0.95)


def _classification_metrics(y_true: np.ndarray, probs: np.ndarray) -> dict[str, Any]:
    preds = (probs >= 0.5).astype(int)
    brier = round(float(brier_score_loss(y_true, probs)), 4)
    auroc = (
        round(float(roc_auc_score(y_true, probs)), 4)
        if len(np.unique(y_true)) > 1
        else 0.5
    )
    prec = round(float(precision_score(y_true, preds, zero_division=0)), 4)
    rec = round(float(recall_score(y_true, preds, zero_division=0)), 4)
    prob_true, prob_pred = calibration_curve(y_true, probs, n_bins=5, strategy="uniform")
    # Expected Calibration Error (ECE) over 5 uniform bins
    ece = 0.0
    bin_edges = np.linspace(0.0, 1.0, 6)
    for i in range(5):
        upper = probs <= bin_edges[i + 1] if i == 4 else probs < bin_edges[i + 1]
        mask = (probs >= bin_edges[i]) & upper
        if np.any(mask):
            ece += (np.sum(mask) / len(probs)) * abs(
                float(np.mean(y_true[mask])) - float(np.mean(probs[mask]))
            )
    return {
        "brier_score": brier,
        "ece": round(float(ece), 4),
        "auroc": auroc,
        "precision": prec,
        "recall": rec,
        "reliability_bins": [
            {"pred": round(float(p), 4), "true": round(float(t), 4)}
            for p, t in zip(prob_pred, prob_true, strict=True)
        ],
    }


def train_and_evaluate_routers(
    train_rows: list[RouterRow],
    val_rows: list[RouterRow],
    val_records: list[DatasetRecord],
    candidates: list[CandidateModelSpec],
    seed: int = 42,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Fit heuristic, logistic, and XGBoost routers, calibrate on val, and compare policies."""
    X_train = np.array([r.features for r in train_rows], dtype=float)
    y_train = np.array([r.acceptable for r in train_rows], dtype=int)
    groups_train = np.array([r.template_group for r in train_rows])

    X_val = np.array([r.features for r in val_rows], dtype=float)
    y_val = np.array([r.acceptable for r in val_rows], dtype=int)

    # Group-aware CV on training split for out-of-fold diagnostics
    n_splits = min(5, len(np.unique(groups_train)))
    oof_xgb = np.zeros(len(y_train), dtype=float)
    if n_splits >= 2:
        gkf = GroupKFold(n_splits=n_splits)
        for tr_idx, va_idx in gkf.split(X_train, y_train, groups_train):
            clf_cv = XGBClassifier(
                n_estimators=60,
                max_depth=3,
                learning_rate=0.1,
                random_state=seed,
                eval_metric="logloss",
            )
            if len(np.unique(y_train[tr_idx])) > 1:
                clf_cv.fit(X_train[tr_idx], y_train[tr_idx])
                oof_xgb[va_idx] = clf_cv.predict_proba(X_train[va_idx])[:, 1]
            else:
                oof_xgb[va_idx] = float(np.mean(y_train[tr_idx]))

    # Fit full logistic & XGBoost on train
    log_clf = LogisticRegression(max_iter=1000, random_state=seed)
    log_clf.fit(X_train, y_train)

    xgb_clf = XGBClassifier(
        n_estimators=80,
        max_depth=3,
        learning_rate=0.1,
        random_state=seed,
        eval_metric="logloss",
    )
    xgb_clf.fit(X_train, y_train)

    # Split val rows in half by group for calibration vs held-out router evaluation
    val_groups = sorted({r.template_group for r in val_rows})
    cal_groups = set(val_groups[: max(1, len(val_groups) // 2)])
    cal_mask = np.array([r.template_group in cal_groups for r in val_rows])
    eval_mask = ~cal_mask if np.any(~cal_mask) else cal_mask

    raw_val_xgb = xgb_clf.predict_proba(X_val)[:, 1]
    iso = IsotonicRegression(out_of_bounds="clip")
    iso.fit(raw_val_xgb[cal_mask], y_val[cal_mask])
    cal_val_xgb = iso.predict(raw_val_xgb[eval_mask])

    heur_probs = _heuristic_probs(X_val[eval_mask])
    log_probs = log_clf.predict_proba(X_val[eval_mask])[:, 1]
    y_eval = y_val[eval_mask]

    model_metrics = {
        "heuristic": _classification_metrics(y_eval, heur_probs),
        "logistic": _classification_metrics(y_eval, log_probs),
        "xgboost_uncalibrated": _classification_metrics(y_eval, raw_val_xgb[eval_mask]),
        "xgboost_calibrated": _classification_metrics(y_eval, cal_val_xgb),
    }

    # Tune threshold on validation calibration slice
    best_thr = 0.5
    best_score = -1.0
    for thr in (0.4, 0.5, 0.6, 0.7, 0.8, 0.85):
        preds = (iso.predict(raw_val_xgb[cal_mask]) >= thr).astype(int)
        prec = float(precision_score(y_val[cal_mask], preds, zero_division=0))
        rec = float(recall_score(y_val[cal_mask], preds, zero_division=0))
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        if f1 > best_score:
            best_score = f1
            best_thr = thr

    # Policy comparison on val_records: always_small vs always_teacher vs learned_router
    def _xgb_scorer(feats: dict[str, float], spec: CandidateModelSpec) -> float:
        vec = np.array([features_to_vector(feats)], dtype=float)
        raw_p = float(xgb_clf.predict_proba(vec)[0, 1])
        return float(iso.predict([raw_p])[0])

    policy_results = {
        "always_small": _eval_policy_on_records(
            val_records, [candidates[0]], RoutingPolicy(quality_threshold=0.0), lambda f, s: 1.0
        ),
        "always_teacher": _eval_policy_on_records(
            val_records, [candidates[-1]], RoutingPolicy(quality_threshold=0.0), lambda f, s: 1.0
        ),
        "learned_router": _eval_policy_on_records(
            val_records,
            candidates,
            RoutingPolicy(quality_threshold=best_thr, max_fallbacks=1),
            _xgb_scorer,
        ),
    }

    report = {
        "train_rows": len(train_rows),
        "val_rows": len(val_rows),
        "oof_xgboost_brier": round(float(brier_score_loss(y_train, oof_xgb)), 4),
        "tuned_threshold": best_thr,
        "classifier_comparison": model_metrics,
        "policy_comparison_val": policy_results,
    }
    bundle = {
        "xgb_classifier": xgb_clf,
        "logistic_classifier": log_clf,
        "calibrator": iso,
        "tuned_threshold": best_thr,
    }
    return report, bundle


def _eval_policy_on_records(
    records: list[DatasetRecord],
    candidates: list[CandidateModelSpec],
    policy: RoutingPolicy,
    scorer: Any,
) -> dict[str, Any]:
    total_cost = 0.0
    total_latency = 0.0
    em_hits = 0
    schema_hits = 0
    abstentions = 0
    for rec in records:
        res = route_and_execute(rec.raw_text, candidates, policy, scorer, seed=rec.seed)
        total_cost += res.total_cost_usd
        total_latency += res.total_latency_ms
        if res.status == "abstained" or res.response is None:
            abstentions += 1
            continue
        ev = evaluate_single(rec, res.response)
        schema_hits += int(ev.schema_valid)
        em_hits += int(ev.record_exact_match)
    n = max(1, len(records))
    return {
        "count": len(records),
        "schema_validity": round(schema_hits / n, 4),
        "record_exact_match": round(em_hits / n, 4),
        "abstention_rate": round(abstentions / n, 4),
        "total_cost_usd": round(total_cost, 6),
        "mean_cost_usd": round(total_cost / n, 6),
        "mean_latency_ms": round(total_latency / n, 3),
    }


def save_router_artifacts(
    report: dict[str, Any],
    bundle: dict[str, Any],
    report_path: Path,
    bundle_path: Path,
) -> None:
    """Persist router evaluation report (JSON) and serialized model bundle."""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    bundle_path.parent.mkdir(parents=True, exist_ok=True)
    with bundle_path.open("wb") as f:
        pickle.dump(bundle, f)
