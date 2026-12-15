"""SQLAlchemy persistence layer for requests, attempts, feedback, and evaluations."""

from __future__ import annotations

import datetime as dt
import hashlib
import uuid
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
    select,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


class ModelVersionRow(Base):
    __tablename__ = "model_version"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    base_revision: Mapped[str] = mapped_column(String(128))
    adapter_hash: Mapped[str] = mapped_column(String(128), default="")
    config_json: Mapped[str] = mapped_column(Text, default="{}")
    metrics_json: Mapped[str] = mapped_column(Text, default="{}")
    status: Mapped[str] = mapped_column(String(32), default="active")


class InferenceRequestRow(Base):
    __tablename__ = "inference_request"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(64), default="default")
    input_hash: Mapped[str] = mapped_column(String(64))
    policy_json: Mapped[str] = mapped_column(Text)
    route_reason: Mapped[str] = mapped_column(String(128))
    selected_model: Mapped[str] = mapped_column(String(128), default="")
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0)
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: dt.datetime.now(dt.timezone.utc)
    )


class InferenceAttemptRow(Base):
    __tablename__ = "inference_attempt"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    request_id: Mapped[str] = mapped_column(ForeignKey("inference_request.id"))
    model_version_id: Mapped[str] = mapped_column(String(128))
    latency_ms: Mapped[float] = mapped_column(Float)
    input_tokens: Mapped[int] = mapped_column(Integer)
    output_tokens: Mapped[int] = mapped_column(Integer)
    cost: Mapped[float] = mapped_column(Float)
    validation_status: Mapped[str] = mapped_column(String(32))
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)


class FeedbackRow(Base):
    __tablename__ = "feedback"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    request_id: Mapped[str] = mapped_column(ForeignKey("inference_request.id"))
    corrected_output_json: Mapped[str] = mapped_column(Text)
    rating: Mapped[int] = mapped_column(Integer)
    quarantined: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: dt.datetime.now(dt.timezone.utc)
    )


class EvaluationRunRow(Base):
    __tablename__ = "evaluation_run"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    dataset_hash: Mapped[str] = mapped_column(String(64))
    model_version_id: Mapped[str] = mapped_column(String(128))
    metrics_json: Mapped[str] = mapped_column(Text)
    artifact_uri: Mapped[str] = mapped_column(String(256))


class DatabaseStore:
    """Repository wrapping SQLAlchemy engine & session lifecycle."""

    def __init__(self, database_url: str = "sqlite:///./aegisai_local.db") -> None:
        connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
        self.engine = create_engine(database_url, connect_args=connect_args, future=True)
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine, expire_on_commit=False)

    @staticmethod
    def hash_input(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def record_inference(
        self,
        request_id: str,
        tenant_id: str,
        raw_text: str,
        policy_json: str,
        route_reason: str,
        selected_model: str,
        latency_ms: float,
        cost_usd: float,
        status: str,
        attempts: list[dict[str, Any]],
    ) -> None:
        """Persist inference request (input_hash only, never raw text) and attempts."""
        with Session(self.engine) as session:
            req_row = InferenceRequestRow(
                id=request_id,
                tenant_id=tenant_id,
                input_hash=self.hash_input(raw_text),
                policy_json=policy_json,
                route_reason=route_reason,
                selected_model=selected_model,
                latency_ms=latency_ms,
                cost_usd=cost_usd,
                status=status,
            )
            session.add(req_row)
            for att in attempts:
                session.add(
                    InferenceAttemptRow(
                        id=f"att_{uuid.uuid4().hex[:12]}",
                        request_id=request_id,
                        model_version_id=str(att["model_id"]),
                        latency_ms=float(att["latency_ms"]),
                        input_tokens=int(att["input_tokens"]),
                        output_tokens=int(att["output_tokens"]),
                        cost=float(att["cost_usd"]),
                        validation_status=str(att["validation_status"]),
                        error_code=att.get("error_code"),
                    )
                )
            session.commit()

    def get_request_trace(self, request_id: str) -> dict[str, Any] | None:
        """Return redacted request trace (no raw invoice text)."""
        with Session(self.engine) as session:
            req = session.get(InferenceRequestRow, request_id)
            if req is None:
                return None
            atts = session.scalars(
                select(InferenceAttemptRow).where(InferenceAttemptRow.request_id == request_id)
            ).all()
            return {
                "request_id": req.id,
                "tenant_id": req.tenant_id,
                "input_hash": req.input_hash,
                "route_reason": req.route_reason,
                "selected_model": req.selected_model,
                "latency_ms": req.latency_ms,
                "cost_usd": req.cost_usd,
                "status": req.status,
                "created_at": req.created_at.isoformat(),
                "attempts": [
                    {
                        "model_id": a.model_version_id,
                        "latency_ms": a.latency_ms,
                        "input_tokens": a.input_tokens,
                        "output_tokens": a.output_tokens,
                        "cost_usd": a.cost,
                        "validation_status": a.validation_status,
                        "error_code": a.error_code,
                    }
                    for a in atts
                ],
            }

    def record_feedback(self, request_id: str, corrected_output_json: str, rating: int) -> str:
        """Store opt-in feedback quarantined before any retraining."""
        fb_id = f"fb_{uuid.uuid4().hex[:12]}"
        with Session(self.engine) as session:
            if session.get(InferenceRequestRow, request_id) is None:
                raise KeyError(f"Unknown request_id: {request_id}")
            session.add(
                FeedbackRow(
                    id=fb_id,
                    request_id=request_id,
                    corrected_output_json=corrected_output_json,
                    rating=rating,
                    quarantined=True,
                )
            )
            session.commit()
        return fb_id

    def get_metrics_summary(self) -> dict[str, Any]:
        """Compute aggregate request, schema failure, latency, and cost metrics."""
        with Session(self.engine) as session:
            reqs = session.scalars(select(InferenceRequestRow)).all()
            atts = session.scalars(select(InferenceAttemptRow)).all()

        total = len(reqs)
        if total == 0:
            return {
                "total_requests": 0,
                "ok_count": 0,
                "abstained_count": 0,
                "schema_failure_rate": 0.0,
                "p95_latency_ms": 0.0,
                "total_cost_usd": 0.0,
                "model_mix": {},
            }

        latencies = sorted(r.latency_ms for r in reqs)
        p95_idx = min(len(latencies) - 1, int(0.95 * len(latencies)))
        ok_count = sum(1 for r in reqs if r.status in {"ok", "insufficient_information", "invalid"})
        abstained_count = sum(1 for r in reqs if r.status == "abstained")
        failed_atts = sum(1 for a in atts if a.validation_status != "valid")
        model_mix: dict[str, int] = {}
        for r in reqs:
            key = r.selected_model or "abstained"
            model_mix[key] = model_mix.get(key, 0) + 1

        return {
            "total_requests": total,
            "ok_count": ok_count,
            "abstained_count": abstained_count,
            "schema_failure_rate": round(failed_atts / max(1, len(atts)), 4),
            "p95_latency_ms": round(latencies[p95_idx], 3),
            "total_cost_usd": round(sum(r.cost_usd for r in reqs), 6),
            "model_mix": model_mix,
        }

    def list_recent_requests(
        self,
        limit: int = 50,
        model: str | None = None,
        status: str | None = None,
    ) -> list[dict[str, Any]]:
        """List recent redacted inference requests with optional model/status filters."""
        with Session(self.engine) as session:
            stmt = select(InferenceRequestRow).order_by(InferenceRequestRow.created_at.desc())
            if model:
                stmt = stmt.where(InferenceRequestRow.selected_model == model)
            if status:
                stmt = stmt.where(InferenceRequestRow.status == status)
            rows = session.scalars(stmt.limit(max(1, min(limit, 200)))).all()
            return [
                {
                    "request_id": r.id,
                    "tenant_id": r.tenant_id,
                    "input_hash": r.input_hash,
                    "route_reason": r.route_reason,
                    "selected_model": r.selected_model,
                    "latency_ms": r.latency_ms,
                    "cost_usd": r.cost_usd,
                    "status": r.status,
                    "created_at": r.created_at.isoformat(),
                }
                for r in rows
            ]
