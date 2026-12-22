# Changelog

## [0.2.0] - 2026-12-22 (AegisAI 2.0)
- Added `scripts/diagnose_env.py`, `docs/BASELINE_AUDIT.md`, `docs/EXPERIMENT_INVENTORY.md`, and `docs/ENVIRONMENT_REQUIREMENTS.md`.
- Added dataset validation & leakage audit (`src/aegis/data/audit.py`, `scripts/validate_dataset.py`) and chat-format SFT export (`scripts/prepare_sft_data.py`).
- Upgraded `ModelAdapter` with `InferenceProvenance`, batch generation, `PeftAdapter`, and genuine `Qwen/Qwen2.5-0.5B-Instruct` CPU baseline (`scripts/run_base_inference.py`).
- Added `notebooks/aegisai_qlora_gpu.ipynb`, `docs/GPU_SETUP.md`, and `docs/TRAINING_GUIDE.md`.
- Added Expected Calibration Error (ECE), utility-based routing policies (`quality_first`, `latency_first`, `cost_first`, `balanced`), `ModelLifecycleState`, and `POST /v1/extract/stream` SSE endpoint.
- Upgraded frontend into a 12-route React + Tailwind + ECharts + React Flow + Monaco Studio (`frontend/`).

## [0.1.0] - 2026-12-15
- Initial Phases 0–7 MVP: synthetic invoice dataset, QLoRA pipeline, evaluation/forgetting gate, calibrated XGBoost router, FastAPI serving, security defenses, and Dockerfiles.
