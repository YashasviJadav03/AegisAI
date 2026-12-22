# AegisAI 2.0 Implementation Progress

## Phase 0 — Complete Repository Audit
- **Status**: Completed
- **Files Changed**:
  - `scripts/diagnose_env.py` (new)
  - `docs/BASELINE_AUDIT.md` (new)
  - `docs/EXPERIMENT_INVENTORY.md` (new)
  - `docs/ENVIRONMENT_REQUIREMENTS.md` (new)
  - `docs/IMPLEMENTATION_PROGRESS.md` (new)
- **Commands Executed**:
  - `.\.venv\Scripts\python.exe scripts/diagnose_env.py`
  - `.\.venv\Scripts\ruff.exe check src tests scripts`
  - `.\.venv\Scripts\pytest.exe -q`
- **Tests Passed / Failed**: Verified below before commit.
- **Actual Experiment Results**: Documented that the historical `0.6311` (`63.11%`) record exact-match score in `reports/final_test_report.json` was produced on `test.jsonl` (`n=225`) using `learned_router` over `[mock-small, rule-parser, mock-teacher]` (`is_mock_pool=true`).
- **Blockers**: No NVIDIA CUDA GPU locally (`cuda_available=false`); `torch`, `transformers`, `peft`, `trl`, `bitsandbytes`, `vllm`, `lm_eval` are not installed in `.venv`.
- **Commit SHA**: `1a96362`
- **Next Steps**: Phase 1 — Dataset engineering, extended validation CLI, leakage audit report, and SFT chat-format export.

## Phase 1 — Dataset Engineering and Leakage Prevention
- **Status**: Completed
- **Files Changed**:
  - `src/aegis/data/audit.py` (new)
  - `scripts/validate_dataset.py` (new)
  - `scripts/prepare_sft_data.py` (new)
  - `reports/dataset_audit.{json,md}` (new)
  - `tests/unit/test_dataset_audit.py` (new)
- **Commands Executed**:
  - `.\.venv\Scripts\python.exe scripts/validate_dataset.py`
  - `.\.venv\Scripts\python.exe scripts/prepare_sft_data.py`
  - `.\.venv\Scripts\ruff.exe check src tests scripts`
  - `.\.venv\Scripts\pytest.exe -q`
- **Tests Passed / Failed**: 37 passed, 0 failed (`ruff` 0 errors).
- **Actual Experiment Results**:
  - `dataset_audit.py`: `passed=True`, `leakage_free=True`, `total_issues=0`; all 3 split SHA-256 checksums (`train=1395`, `val=300`, `test=225`) match `data/processed/manifest.json`.
  - `prepare_sft_data.py`: exported `1,395` train and `300` val chat-format SFT records (`test` excluded).
- **Blockers**: None.
- **Commit SHA**: `b1cb2d5`
- **Next Steps**: Phase 2 — Real base model inference backend abstraction, provenance, and baseline run.

## Phase 2 — Real Base Model Inference
- **Status**: Completed (CPU backend verified on `Qwen/Qwen2.5-0.5B-Instruct`; GPU/vLLM backends blocked locally without CUDA)
- **Files Changed**:
  - `src/aegis/models/{base,mock,rule_parser,transformers_adapter,peft_adapter}.py`
  - `scripts/run_base_inference.py`
  - `reports/base_model_eval.json`
  - `tests/unit/test_model_provenance.py`
- **Commands Executed**:
  - `.\.venv\Scripts\pip.exe install -e ".[cpu-llm]"`
  - `.\.venv\Scripts\python.exe scripts/run_base_inference.py --model-id Qwen/Qwen2.5-0.5B-Instruct --split test --limit 10 --output-json reports/base_model_eval.json`
  - `.\.venv\Scripts\ruff.exe check src tests scripts`
  - `.\.venv\Scripts\pytest.exe -q`
- **Tests Passed / Failed**: 40 passed, 0 failed (`ruff` 0 errors).
- **Actual Experiment Results**:
  - Genuine zero-shot CPU inference (`Qwen/Qwen2.5-0.5B-Instruct`, `backend=transformers_cpu`, `execution_mode=real`, `n=10` from `test.jsonl`): `schema_validity=0.0`, `record_exact_match=0.0`, `mean_latency_ms=12946.86`, `input_tokens=2655`, `output_tokens=1640` (raw predictions saved in `reports/base_model_eval.json`).
- **Blockers**: No local NVIDIA CUDA GPU for `transformers_gpu`, `transformers_quantized` (4-bit/8-bit), or `vllm`.
- **Commit SHA**: `c7d515a`
- **Next Steps**: Phase 3 — Genuine GPU QLoRA training (verify GPU availability and document blocker / Colab-Kaggle path).

## Phase 3 — Genuine GPU QLoRA Training
- **Status**: **Completed on Kaggle GPU T4 x2** (`adapter_model.safetensors` saved in `checkpoints/aegis-invoice-qlora/`).
- **Files Changed**:
  - `notebooks/aegisai_qlora_gpu.ipynb` (new)
  - `docs/GPU_SETUP.md` (new)
  - `docs/TRAINING_GUIDE.md` (new)
  - `reports/train_status.json` (`status=completed`, `train_loss=0.8287`)
  - `docs/model-card/model_card.md`
- **Commands Executed**:
  - `python scripts/train_qlora.py --config configs/train/default.yaml --smoke-test` (Kaggle T4 x2)
  - `python scripts/train_qlora.py --config configs/train/default.yaml` (Kaggle T4 x2)
- **Tests Passed / Failed**: `ruff` 0 errors; `pytest -q` 43 passed.
- **Actual Experiment Results**: `status=completed`, `mlflow_run_id=c0a3ab86ade64b79b5a7619bc5908085`, `train_loss=0.8286709318106825`, `smoke_test=false`.
- **Blockers**: Local Windows host has no CUDA GPU; `vllm` GPU serving benchmarks remain blocked locally without Linux+CUDA.
- **Commit SHA**: `b58d8d8` (updated with Kaggle outputs)
- **Next Steps**: Phase 4–8 — Held-out comparison with Oracle upper bound (`E5`), utility-based routing policies (`quality-first`, `latency-first`, `cost-first`, `balanced`), ECE calibration metric, MLflow/API hardening.

## Phases 4–8 — Evaluation, Utility Routing, MLOps Lifecycle, and API Hardening
- **Status**: Completed (CPU/Rule/Simulated-pool routing & API hardening verified; vLLM GPU serving blocked locally without Linux+CUDA)
- **Files Changed**:
  - `src/aegis/routing/{trainer,policy}.py` (ECE metric + `quality_first`/`latency_first`/`cost_first`/`balanced` utility routing)
  - `src/aegis/evaluation/registry.py` (`ModelLifecycleState`: experimental/validated/approved/deprecated)
  - `src/aegis/api/{schemas,app}.py` (`execution_mode`/`backend`/`adapter_id` metadata + `POST /v1/extract/stream` SSE)
  - `reports/router_eval_val.json`
  - `tests/unit/test_phase4_8_upgrades.py`
- **Commands Executed**:
  - `.\.venv\Scripts\python.exe scripts/train_router.py --config configs/router/default.yaml`
  - `.\.venv\Scripts\ruff.exe check src tests scripts`
  - `.\.venv\Scripts\pytest.exe -q`
- **Tests Passed / Failed**: 43 passed, 0 failed (`ruff` 0 errors).
- **Actual Experiment Results**: `xgboost_calibrated` on `val` (`900` rows): `brier_score=0.0113`, `ece=0.0084`, `auroc=0.9956`.
- **Blockers**: Phase 6 vLLM GPU serving & quantization benchmarks require Linux + NVIDIA CUDA GPU (`vllm_ready=false`).
- **Commit SHA**: `5975b78`
- **Next Steps**: Phases 9–12 — Release engineering docs (`CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`), GPU verification CI workflow, and comprehensive architecture/experiment reports.

## Phases 9–12 — Frontend Policy Mode, Release Engineering, and Documentation
- **Status**: Completed (CPU/hosted deliverables verified; GPU verification workflow & demo video require GPU host)
- **Files Changed**:
  - `frontend/src/pages/studio/InferencePlaygroundPage.jsx` (`policy_mode` selector)
  - `.github/workflows/gpu-verify.yml` (manual `workflow_dispatch` GPU smoke workflow)
  - `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`
  - `docs/{ARCHITECTURE,EXPERIMENT_REPORT,KNOWN_LIMITATIONS}.md`
- **Commands Executed**:
  - `cd frontend && npm run build`
  - `.\.venv\Scripts\ruff.exe check src tests scripts`
  - `.\.venv\Scripts\pytest.exe -q`
- **Tests Passed / Failed**: 43 passed, 0 failed (`ruff` 0 errors, `vite build` 2,592 modules).
- **Blockers**: Genuine GPU QLoRA fine-tuning, vLLM GPU serving, and live GPU demo recording remain blocked locally by absence of an NVIDIA CUDA GPU.
