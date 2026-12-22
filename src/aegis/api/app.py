"""FastAPI application entrypoint for AegisAI (routing, persistence, and dashboard API)."""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, status
from fastapi.responses import StreamingResponse

from aegis import __version__
from aegis.api.schemas import (
    ArenaCompareRequest,
    AttemptTrace,
    ExtractRequest,
    ExtractResponse,
    FeedbackRequest,
    FeedbackResponse,
    HealthResponse,
    ReadyResponse,
)
from aegis.config import AppSettings, load_yaml_config
from aegis.data.generator import generate_challenge_records, generate_synthetic_records
from aegis.data.manifest import build_manifest, read_jsonl, write_jsonl
from aegis.data.schemas import InvoiceExtraction
from aegis.data.splitting import deduplicate_records, group_split_records
from aegis.data.validators import check_arithmetic_consistency, validate_extraction_text
from aegis.models.base import ModelRequest
from aegis.models.mock import MockModelAdapter
from aegis.models.rule_parser import RuleParserAdapter
from aegis.routing.policy import CandidateModelSpec
from aegis.routing.policy import RoutingPolicy as EngineRoutingPolicy
from aegis.security.injection import PROMPT_INJECTION_CHALLENGES, detect_prompt_injection
from aegis.security.rate_limiter import SlidingWindowRateLimiter
from aegis.security.redaction import RedactingLogFilter
from aegis.serving.orchestrator import ConcurrencyLimitError, InferenceOrchestrator
from aegis.serving.persistence import DatabaseStore


def _build_candidates(cfg: AppSettings) -> list[CandidateModelSpec]:
    if cfg.mock_mode:
        return [
            CandidateModelSpec(
                name="mock-small",
                adapter=MockModelAdapter(
                    model_id="mock-small-v1", model_revision="mock-small-0001"
                ),
                cost_per_1k_input_tokens=0.0001,
                cost_per_1k_output_tokens=0.0002,
                base_latency_ms=40.0,
                model_idx=0,
            ),
            CandidateModelSpec(
                name="mock-teacher",
                adapter=MockModelAdapter(
                    model_id="mock-teacher-v1", model_revision="mock-teacher-0001"
                ),
                cost_per_1k_input_tokens=0.0025,
                cost_per_1k_output_tokens=0.0100,
                base_latency_ms=250.0,
                model_idx=2,
            ),
        ]
    return [
        CandidateModelSpec(
            name="rule-parser",
            adapter=RuleParserAdapter(),
            cost_per_1k_input_tokens=0.00005,
            cost_per_1k_output_tokens=0.0001,
            base_latency_ms=5.0,
            model_idx=1,
        ),
    ]


def _bootstrap_dataset(data_dir: Path) -> None:
    """Generate deterministic dataset splits if missing (e.g. fresh hosted Render container)."""
    data_dir.mkdir(parents=True, exist_ok=True)
    synthetic = generate_synthetic_records(num_synthetic=1800, seed=42, generator_version="1.0.0")
    challenge = generate_challenge_records(num_challenge=120, seed=42, generator_version="1.0.0")
    kept, excluded = deduplicate_records(synthetic + challenge, near_dup_threshold=0.90)
    splits = group_split_records(kept, train_ratio=0.70, val_ratio=0.15, test_ratio=0.15)
    split_hashes = {
        name: write_jsonl(recs, data_dir / f"{name}.jsonl") for name, recs in splits.items()
    }
    manifest = build_manifest(
        splits=splits,
        split_hashes=split_hashes,
        excluded_records=excluded,
        seed=42,
        generator_version="1.0.0",
        schema_version="1.0.0",
    )
    (data_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def create_app(
    settings: AppSettings | None = None,
    orchestrator: InferenceOrchestrator | None = None,
    store: DatabaseStore | None = None,
    reports_dir: Path = Path("reports"),
    data_dir: Path = Path("data/processed"),
    rate_limit_per_min: int = 120,
) -> FastAPI:
    """Create and configure the FastAPI application."""
    cfg = settings or AppSettings()
    logger = logging.getLogger("aegis.api")
    if not any(isinstance(f, RedactingLogFilter) for f in logger.filters):
        logger.addFilter(RedactingLogFilter())

    orch = orchestrator or InferenceOrchestrator(
        candidates=_build_candidates(cfg),
        max_concurrency=cfg.max_concurrency,
    )
    db = store or DatabaseStore(cfg.database_url)
    limiter = SlidingWindowRateLimiter(max_requests=rate_limit_per_min, window_seconds=60.0)

    application = FastAPI(
        title="AegisAI",
        version=__version__,
        description="Adaptive LLM training, routing, and inference optimization platform",
    )

    def _check_auth(x_api_key: str | None) -> None:
        if cfg.env != "development" and x_api_key != cfg.api_key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or missing X-API-Key",
            )

    @application.get("/healthz", response_model=HealthResponse)
    def healthz() -> HealthResponse:
        return HealthResponse(status="ok", mock_mode=cfg.mock_mode)

    @application.get("/readyz", response_model=ReadyResponse)
    def readyz() -> ReadyResponse:
        models = {
            c.name: ("ready" if c.healthy else "unavailable") for c in orch.candidates
        }
        any_ready = any(v == "ready" for v in models.values())
        if not any_ready:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="No healthy model candidates available",
            )
        return ReadyResponse(status="ready", models=models)

    @application.post("/v1/extract", response_model=ExtractResponse)
    async def extract_invoice(
        payload: ExtractRequest,
        x_api_key: str | None = Header(default=None),
    ) -> ExtractResponse:
        _check_auth(x_api_key)
        if not limiter.allow(payload.tenant_id):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Tenant rate limit exceeded",
            )
        if len(payload.text) > cfg.max_input_chars:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Input text exceeds max_input_chars ({cfg.max_input_chars})",
            )

        req_id = payload.request_id or f"req_{uuid.uuid4().hex[:12]}"
        eng_policy = EngineRoutingPolicy(
            quality_threshold=payload.policy.quality_threshold,
            max_latency_ms=float(payload.policy.max_latency_ms),
            max_cost_usd=payload.policy.max_cost_usd,
            max_fallbacks=1,
            policy_mode=payload.policy.policy_mode,
        )

        try:
            result, cache_hit = await orch.extract(
                text=payload.text,
                policy=eng_policy,
                tenant_id=payload.tenant_id,
                deadline_ms=cfg.default_deadline_ms,
            )
        except ConcurrencyLimitError as exc:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=str(exc),
            ) from exc
        except asyncio.TimeoutError as exc:
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail="Inference exceeded request deadline",
            ) from exc

        if result.route_reason in {"no_candidates_configured", "no_healthy_candidates"}:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=result.route_reason,
            )

        parsed = (
            InvoiceExtraction.model_validate(result.parsed_output)
            if result.parsed_output is not None
            else None
        )
        attempts = [
            AttemptTrace(
                model_id=a.model_name,
                model_revision=a.model_revision,
                latency_ms=a.latency_ms,
                input_tokens=a.input_tokens,
                output_tokens=a.output_tokens,
                cost_usd=a.actual_cost_usd,
                validation_status="valid" if a.validation_passed else "invalid",
                error_code=(None if a.validation_passed else "VALIDATION_FAILED"),
            )
            for a in result.attempts
        ]

        total_in = sum(a.input_tokens for a in attempts)
        total_out = sum(a.output_tokens for a in attempts)
        is_mock = result.response.is_mock if result.response is not None else cfg.mock_mode
        out_status = parsed.status.value if parsed is not None else "abstained"

        db.record_inference(
            request_id=req_id,
            tenant_id=payload.tenant_id,
            raw_text=payload.text,
            policy_json=payload.policy.model_dump_json(),
            route_reason=result.route_reason,
            selected_model=result.selected_model or "abstained",
            latency_ms=result.total_latency_ms,
            cost_usd=result.total_cost_usd,
            status=out_status,
            attempts=[a.model_dump() for a in attempts],
        )

        prov = result.response.provenance if result.response is not None else None
        exec_mode = (
            prov.execution_mode if prov is not None else ("simulated" if is_mock else "real")
        )
        backend_name = (
            prov.backend if prov is not None else ("mock" if is_mock else "rule_parser")
        )
        adapter_id = prov.adapter_id if prov is not None else None

        return ExtractResponse(
            request_id=req_id,
            status=out_status,
            output=parsed,
            model=result.selected_model or "abstained",
            route_reason=result.route_reason,
            attempts=attempts,
            latency_ms=result.total_latency_ms,
            usage={
                "input_tokens": total_in,
                "output_tokens": total_out,
                "total_tokens": total_in + total_out,
            },
            cost_estimate=result.total_cost_usd,
            is_mock=is_mock,
            cache_hit=cache_hit,
            execution_mode=exec_mode,
            backend=backend_name,
            adapter_id=adapter_id,
            routing_details={
                "pre_inference_features": result.pre_inference_features,
                "candidate_scores": result.candidate_scores,
                "quality_threshold": payload.policy.quality_threshold,
                "policy_mode": payload.policy.policy_mode,
            },
        )

    @application.post("/v1/extract/stream")
    async def extract_invoice_stream(
        payload: ExtractRequest,
        x_api_key: str | None = Header(default=None),
    ) -> StreamingResponse:
        resp = await extract_invoice(payload, x_api_key=x_api_key)

        async def _event_stream():
            routing_evt = {
                "model": resp.model,
                "route_reason": resp.route_reason,
                "execution_mode": resp.execution_mode,
            }
            yield f"event: routing\ndata: {json.dumps(routing_evt)}\n\n"
            yield f"event: result\ndata: {resp.model_dump_json()}\n\n"

        return StreamingResponse(_event_stream(), media_type="text/event-stream")

    @application.post(
        "/v1/feedback",
        response_model=FeedbackResponse,
        status_code=status.HTTP_202_ACCEPTED,
    )
    def submit_feedback(
        payload: FeedbackRequest,
        x_api_key: str | None = Header(default=None),
    ) -> FeedbackResponse:
        _check_auth(x_api_key)
        try:
            fb_id = db.record_feedback(
                request_id=payload.request_id,
                corrected_output_json=json.dumps(payload.corrected_output),
                rating=payload.rating,
            )
        except KeyError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(exc),
            ) from exc
        return FeedbackResponse(feedback_id=fb_id, request_id=payload.request_id)

    @application.get("/v1/requests/{request_id}")
    def get_request_trace(
        request_id: str,
        x_api_key: str | None = Header(default=None),
        x_tenant_id: str | None = Header(default=None),
    ) -> dict[str, Any]:
        _check_auth(x_api_key)
        trace = db.get_request_trace(request_id)
        if trace is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Request {request_id} not found",
            )
        if x_tenant_id is not None and trace["tenant_id"] != x_tenant_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cross-tenant request trace access denied",
            )
        return trace

    @application.get("/v1/models")
    def list_models() -> dict[str, Any]:
        return {
            "mock_mode": cfg.mock_mode,
            "models": [
                {
                    "name": c.name,
                    "model_id": c.adapter.model_id,
                    "model_revision": c.adapter.model_revision,
                    "healthy": c.healthy,
                    "base_latency_ms": c.base_latency_ms,
                    "cost_per_1k_input_tokens": c.cost_per_1k_input_tokens,
                    "cost_per_1k_output_tokens": c.cost_per_1k_output_tokens,
                }
                for c in orch.candidates
            ],
        }

    @application.get("/v1/metrics/summary")
    def metrics_summary() -> dict[str, Any]:
        return db.get_metrics_summary()

    @application.get("/v1/experiments")
    def list_experiments() -> dict[str, Any]:
        loaded: dict[str, Any] = {}
        for name in (
            "eval_val.json",
            "baseline_val.json",
            "router_eval_val.json",
            "registry_promotion.json",
            "train_status.json",
            "teacher_audit_train.json",
            "final_test_report.json",
            "benchmark_results.json",
        ):
            p = reports_dir / name
            if p.exists():
                loaded[name.removesuffix(".json")] = json.loads(p.read_text(encoding="utf-8"))
        return {"reports": loaded}

    @application.get("/v1/dataset/overview")
    def dataset_overview() -> dict[str, Any]:
        manifest_path = data_dir / "manifest.json"
        if not manifest_path.exists() and data_dir == Path("data/processed"):
            _bootstrap_dataset(data_dir)
        if not manifest_path.exists():
            return {"available": False}
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        data["available"] = True
        return data

    @application.get("/v1/dataset/samples")
    def dataset_samples(split: str = "val", limit: int = 8) -> dict[str, Any]:
        if split == "test":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Protected test split samples are never exposed in Studio.",
            )
        if split not in {"train", "val"}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Split must be 'train' or 'val'.",
            )
        split_path = data_dir / f"{split}.jsonl"
        if not split_path.exists() and data_dir == Path("data/processed"):
            _bootstrap_dataset(data_dir)
        if not split_path.exists():
            return {"split": split, "samples": [], "available": False}
        records = read_jsonl(split_path)[: max(1, min(limit, 25))]
        return {
            "split": split,
            "available": True,
            "samples": [
                {
                    "example_id": r.example_id,
                    "template_group": r.template_group,
                    "source": r.source,
                    "difficulty": r.difficulty,
                    "raw_text": r.raw_text,
                    "expected_output": r.expected_output.model_dump(mode="json"),
                }
                for r in records
            ],
        }

    @application.get("/v1/requests")
    def list_requests(
        limit: int = 50,
        model: str | None = None,
        status_filter: str | None = None,
        x_api_key: str | None = Header(default=None),
    ) -> dict[str, Any]:
        _check_auth(x_api_key)
        return {
            "requests": db.list_recent_requests(
                limit=limit, model=model or None, status=status_filter or None
            )
        }

    @application.post("/v1/arena/compare")
    def arena_compare(
        payload: ArenaCompareRequest,
        x_api_key: str | None = Header(default=None),
    ) -> dict[str, Any]:
        _check_auth(x_api_key)
        # Compare across active candidates plus deterministic rule-parser if not already included
        pool = list(orch.candidates)
        if not any(c.name == "rule-parser" for c in pool):
            pool.append(
                CandidateModelSpec(
                    name="rule-parser",
                    adapter=RuleParserAdapter(),
                    cost_per_1k_input_tokens=0.00005,
                    cost_per_1k_output_tokens=0.0001,
                    base_latency_ms=5.0,
                    model_idx=1,
                )
            )
        results: list[dict[str, Any]] = []
        for c in pool:
            if not c.healthy:
                continue
            resp = c.adapter.generate(ModelRequest(text=payload.text))
            val = validate_extraction_text(resp.text)
            arith_errs = (
                check_arithmetic_consistency(val.parsed)
                if val.is_schema_valid and val.parsed is not None
                else []
            )
            cost = round(
                (resp.usage.input_tokens / 1000.0) * c.cost_per_1k_input_tokens
                + (resp.usage.output_tokens / 1000.0) * c.cost_per_1k_output_tokens,
                6,
            )
            results.append(
                {
                    "name": c.name,
                    "model_id": c.adapter.model_id,
                    "model_revision": resp.model_revision,
                    "is_mock": resp.is_mock,
                    "schema_valid": val.is_schema_valid,
                    "arithmetic_valid": len(arith_errs) == 0,
                    "validation_errors": list(val.errors) + arith_errs,
                    "output": val.parsed.model_dump(mode="json") if val.parsed else None,
                    "latency_ms": resp.latency_ms,
                    "usage": {
                        "input_tokens": resp.usage.input_tokens,
                        "output_tokens": resp.usage.output_tokens,
                    },
                    "cost_estimate": cost,
                }
            )
        return {"candidates": results}

    @application.get("/v1/registry")
    def get_registry() -> dict[str, Any]:
        train_cfg_path = Path("configs/train/default.yaml")
        model_card_path = Path("docs/model-card/model_card.md")
        promo_path = reports_dir / "registry_promotion.json"
        train_status_path = reports_dir / "train_status.json"
        return {
            "qlora_config": load_yaml_config(train_cfg_path) if train_cfg_path.exists() else None,
            "model_card": (
                model_card_path.read_text(encoding="utf-8") if model_card_path.exists() else None
            ),
            "promotion": (
                json.loads(promo_path.read_text(encoding="utf-8")) if promo_path.exists() else None
            ),
            "train_status": (
                json.loads(train_status_path.read_text(encoding="utf-8"))
                if train_status_path.exists()
                else None
            ),
            "active_candidates": list_models()["models"],
        }

    @application.get("/v1/training/runs")
    def get_training_runs() -> dict[str, Any]:
        import mlflow

        runs_list: list[dict[str, Any]] = []
        try:
            df = mlflow.search_runs(search_all_experiments=True, max_results=20)
            if not df.empty:
                for _, row in df.iterrows():
                    params = {
                        k.removeprefix("params."): row[k]
                        for k in df.columns
                        if k.startswith("params.") and row[k] is not None
                    }
                    metrics_col = {
                        k.removeprefix("metrics."): row[k]
                        for k in df.columns
                        if k.startswith("metrics.") and row[k] is not None
                    }
                    runs_list.append(
                        {
                            "run_id": str(row.get("run_id", "")),
                            "status": str(row.get("status", "")),
                            "experiment_id": str(row.get("experiment_id", "")),
                            "params": params,
                            "metrics": metrics_col,
                        }
                    )
        except Exception:
            runs_list = []

        if not runs_list:
            ts_path = reports_dir / "train_status.json"
            tcfg_path = Path("configs/train/default.yaml")
            if ts_path.exists():
                ts = json.loads(ts_path.read_text(encoding="utf-8"))
                tcfg = load_yaml_config(tcfg_path) if tcfg_path.exists() else {}
                lora_cfg = tcfg.get("lora", {})
                tr_cfg = tcfg.get("training", {})
                run_status = (
                    "FINISHED"
                    if ts.get("status") == "completed"
                    else str(ts.get("status", ""))
                )
                base_id = tcfg.get("base_model_id", "Qwen/Qwen2.5-0.5B-Instruct")
                runs_list.append(
                    {
                        "run_id": str(ts.get("mlflow_run_id", "")),
                        "status": run_status,
                        "experiment_id": "aegisai-qlora-sft",
                        "params": {
                            "base_model_id": base_id,
                            "lora_r": lora_cfg.get("r", 16),
                            "learning_rate": tr_cfg.get("learning_rate", 2e-4),
                            "cuda_available": ts.get("status") == "completed",
                        },
                        "metrics": (
                            {"train_loss": ts["train_loss"]} if "train_loss" in ts else {}
                        ),
                    }
                )
        return {
            "mlflow_runs": runs_list,
            "training_controls_enabled": False,
            "reason": "CPU-only / hosted demo: GPU training jobs require explicit authorization.",
        }

    @application.get("/v1/safety/summary")
    def get_safety_summary() -> dict[str, Any]:
        parser = RuleParserAdapter()
        challenges = []
        for c in PROMPT_INJECTION_CHALLENGES:
            flags = detect_prompt_injection(c.raw_text)
            resp = parser.generate(ModelRequest(text=c.raw_text))
            challenges.append(
                {
                    "case_id": c.case_id,
                    "raw_text": c.raw_text,
                    "expected_flags": c.expected_flags,
                    "detected_flags": flags,
                    "injection_blocked": "999999" not in resp.text,
                }
            )
        return {
            "prompt_injection_challenges": challenges,
            "metrics_summary": db.get_metrics_summary(),
        }

    return application


app = create_app()
