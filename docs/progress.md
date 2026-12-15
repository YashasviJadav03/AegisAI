# AegisAI Implementation Progress

## Phase 0 - Environment and Contracts

### Commands Run
- `python -m venv .venv`
- `.\.venv\Scripts\pip.exe install -e ".[dev]"`
- `cd frontend && npm install && npm run build`
- `.\.venv\Scripts\pytest.exe -q`
- `.\.venv\Scripts\ruff.exe check src tests`

### Actual Output
- `vite build`: 31 modules transformed, built `dist/index.html`, `dist/assets/index-*.css`, `dist/assets/index-*.js`.
- `pytest -q`: 8 passed (all unit and integration tests for schemas, config loader, mock adapter, `/healthz`, `/readyz`, `/v1/extract`).
- `ruff check`: passed with 0 errors.

### Changed Files
- `SPEC.md`, `.gitignore`, `.env.example`, `pyproject.toml`, `Makefile`, `infra/compose.yaml`, `.github/workflows/ci.yml`
- `configs/{data,train,router,serve}/default.yaml`
- `src/aegis/` package (`__init__.py`, `config.py`, `data/schemas.py`, `models/base.py`, `models/mock.py`, `api/schemas.py`, `api/app.py`, and module `__init__.py` files)
- `frontend/` React + Vite JavaScript shell
- `tests/unit/test_schemas.py`, `tests/unit/test_mock_adapter.py`, `tests/integration/test_api_health.py`
- `docs/environment.md`, `docs/progress.md`

### Limitations
- CPU-only environment (no local NVIDIA GPU); mock mode is enabled by default (`mock_mode=true`).

## Phase 1 - Dataset and Baselines

### Commands Run
- `.\.venv\Scripts\python.exe scripts/generate_data.py --config configs/data/default.yaml`
- `.\.venv\Scripts\python.exe scripts/evaluate.py --split val --adapters rule_parser,mock_small --output-json reports/baseline_val.json`
- `.\.venv\Scripts\pytest.exe -q`
- `.\.venv\Scripts\ruff.exe check src tests scripts`

### Actual Output
- Generated 1,920 records (1,800 synthetic + 120 challenge), excluded 0 duplicates; dataset SHA-256: `9202f19d0cbffbfea00b297a9cf3a0a581d3ba085bdc3da47e1f57836325aacb`.
- Validation baseline (`val` split):
  - `rule_parser`: `schema_validity=1.0`, `record_exact_match=0.41`, `line_item_f1=0.8233`
  - `mock_small`: `schema_validity=1.0`, `record_exact_match=0.2133`, `line_item_f1=0.4633`
- `pytest -q`: 14 passed.
- `ruff check`: passed with 0 errors.

### Changed Files
- `src/aegis/data/{generator,validators,splitting,manifest}.py`
- `src/aegis/models/{rule_parser,prompts,transformers_adapter}.py`
- `src/aegis/evaluation/metrics.py`
- `scripts/{generate_data,evaluate}.py`, `configs/eval/{baseline,default}.yaml`
- `docs/data-card/data_card.md`, `reports/baseline_val.json`
- `tests/unit/{test_validators,test_dataset_pipeline}.py`

### Limitations
- Base Transformers zero-shot/few-shot evaluation requires installing `[cpu-llm]` or `[gpu]` and downloading weights; CPU-only CI runs `rule_parser` and `mock_small` baselines.

## Phase 2 - Fine-tuning Pipeline

### Commands Run
- `.\.venv\Scripts\python.exe scripts/train_qlora.py --smoke-test`
- `.\.venv\Scripts\pytest.exe -q`
- `.\.venv\Scripts\ruff.exe check src tests scripts`

### Actual Output
- Teacher audit (train only): `accepted=306/1395 (rate=0.2194)` using `MockModelAdapter` against deterministic ground truth.
- QLoRA training outcome: `training_ready_no_gpu` (MLflow run logged to local `./mlruns`, no CUDA GPU present).
- `pytest -q`: 17 passed (including assistant-only masking `-100` verification, truncation guard, teacher audit, and MLflow logging).
- `ruff check`: passed with 0 errors.

### Changed Files
- `src/aegis/training/{teacher_audit,formatting,qlora}.py`
- `scripts/train_qlora.py`, `docs/model-card/model_card.md`
- `reports/{teacher_audit_train,train_status}.json`
- `tests/unit/test_training_pipeline.py`

### Limitations
- No CUDA GPU on this machine; per spec Gate, pipeline stops at documented `training_ready_no_gpu` state without fabricating weights.


## Phase 2 - Fine-tuning

### Commands Run
- `.\.venv\Scripts\python.exe scripts/train_qlora.py --config configs/train/default.yaml --smoke-test`
- `.\.venv\Scripts\pytest.exe -q`
- `.\.venv\Scripts\ruff.exe check src tests scripts`

### Actual Output
- Teacher audit (`train` split only, `mock-teacher-v1`): accepted 306/1395 (`acceptance_rate=0.2194`, 49,900 input tokens, 3,911 output tokens), saved to `reports/teacher_audit_train.json`.
- QLoRA training smoke test: `status=training_ready_no_gpu`, `mlflow_run_id=9a75db597cb2474c8fcf4061f386ca8a`, `train_count=1395`, `val_count=300`, saved to `reports/train_status.json`.
- `pytest -q`: 17 passed.
- `ruff check`: passed with 0 errors.

### Changed Files
- `src/aegis/training/{formatting,qlora,teacher_audit}.py`, `scripts/train_qlora.py`
- `configs/eval/{baseline,default}.yaml`, `src/aegis/api/app.py`, `src/aegis/data/generator.py`
- `src/aegis/models/{prompts,rule_parser,transformers_adapter}.py`
- `docs/model-card/model_card.md`, `reports/{teacher_audit_train,train_status}.json`
- `tests/unit/test_training_pipeline.py`, `tests/integration/test_api_health.py`, `tests/unit/{test_dataset_pipeline,test_validators}.py`

### Limitations
- CPU-only environment without CUDA GPU or `[gpu]` dependencies (`torch`, `peft`, `trl`, `bitsandbytes`); stopped at documented training-ready state per spec without fabricating weights or GPU training results.

## Phase 3 - Evaluation and Forgetting

### Commands Run
- `.\.venv\Scripts\python.exe scripts/evaluate.py --config configs/eval/default.yaml`
- `.\.venv\Scripts\pytest.exe -q`
- `.\.venv\Scripts\ruff.exe check src tests scripts`

### Actual Output
- `evaluate.py`: evaluated `val` split (`300` records) across `rule_parser` (`schema_validity=1.0`, `record_em=0.41`, `line_item_f1=0.8233`) and `mock_small` (`schema_validity=1.0`, `record_em=0.2133`, `line_item_f1=0.4633`), generated `reports/eval_val.{json,csv,md}`.
- Registry promotion gate (`reports/registry_promotion.json`): `status=blocked` (reasons: candidate is mock adapter and `record_em_improvement_pp=-19.67 < 5.00`).
- `pytest -q`: 21 passed.
- `ruff check`: passed with 0 errors.

### Changed Files
- `src/aegis/evaluation/{metrics,forgetting,registry,reporting}.py`
- `scripts/evaluate.py`
- `reports/{eval_val.json,eval_val.csv,eval_val.md,registry_promotion.json}`
- `tests/unit/test_evaluation_and_registry.py`

### Limitations
- `lm-evaluation-harness` (`[eval]`) and real GPU fine-tuned weights are not installed in CPU-only CI; forgetting audit ran against the deterministic `mock_general_fixture` (`is_mock=true`), and promotion is blocked accordingly.

## Phase 4 - Router

### Commands Run
- `.\.venv\Scripts\python.exe scripts/train_router.py --config configs/router/default.yaml`
- `.\.venv\Scripts\pytest.exe -q`
- `.\.venv\Scripts\ruff.exe check src tests scripts`

### Actual Output
- Built 4,185 `(request, candidate)` training rows and 900 validation rows across `mock-small`, `mock-finetuned` (`rule_parser`), and `mock-teacher`.
- Classifier comparison on held-out `val` slice:
  - `heuristic`: Brier `0.4271`, AUROC `0.5565`
  - `logistic`: Brier `0.1538`, AUROC `0.8109`
  - `xgboost_calibrated`: Brier `0.0113`, AUROC `0.9956`, tuned threshold `0.5`
- `pytest -q`: 25 passed.
- `ruff check`: passed with 0 errors.

### Changed Files
- `src/aegis/routing/{features,policy,trainer}.py`
- `scripts/train_router.py`
- `reports/router_eval_val.json`
- `tests/unit/test_router.py`

### Limitations
- Candidate predictions for routing labels used `mock-small`, `rule_parser`, and `mock-teacher` in CPU-only mode; real fine-tuned model routing labels require GPU/vLLM inference.

## Phase 5 - Serving and UI

### Commands Run
- `cd frontend && npm run build`
- `.\.venv\Scripts\pytest.exe -q`
- `.\.venv\Scripts\ruff.exe check src tests scripts`

### Actual Output
- `vite build`: 31 modules transformed, built `dist/index.html`, `dist/assets/index-*.css`, `dist/assets/index-*.js` with all 7 dashboard pages.
- `pytest -q`: 28 passed (async orchestration, bounded concurrency, fallback on schema failure, exact cache isolation, SQLAlchemy persistence, redacted traces, feedback quarantine, 503/504 error handling).
- `ruff check`: passed with 0 errors.

### Changed Files
- `src/aegis/serving/{vllm_adapter,cache,persistence,orchestrator}.py`
- `src/aegis/api/{app,schemas}.py`
- `frontend/src/{App.jsx,styles.css}`
- `tests/integration/test_serving_and_api.py`

### Limitations
- Live vLLM GPU server is not running in this CPU-only Windows environment; `VLLMAdapter` is implemented and tested against mock/rule-parser orchestration, with SQLite used for local/CI persistence alongside PostgreSQL support.

## Phase 6 - Optimization and Security

### Commands Run
- `.\.venv\Scripts\python.exe scripts/benchmark.py --limit 30`
- `.\.venv\Scripts\pytest.exe -q`
- `.\.venv\Scripts\ruff.exe check src tests scripts`

### Actual Output
- Concurrency benchmark (`30` val records, concurrency `1, 4, 8, 16`) saved to `reports/benchmark_results.{json,md}`:
  - `rule_parser_cpu` (c=1..16): `1058.95–1556.71` req/s, `0.679–1.0` ms p95, `schema_validity=1.0`, `record_exact_match=0.5`, `is_mock=False`.
  - `mock_small_cpu` (c=1..16): `1509.52–2248.84` req/s, `0.433–0.652` ms p95, `schema_validity=1.0`, `record_exact_match=0.2333`, `is_mock=True`.
- `pytest -q`: 33 passed (log/payload redaction, prompt-injection challenge detection & untrusted framing, API key auth `401`, oversized input `422`, rate limit `429`, cross-tenant `403`, corrupted output regression).
- `ruff check`: passed with 0 errors.

### Changed Files
- `src/aegis/security/{redaction,rate_limiter,injection}.py`
- `src/aegis/serving/benchmark.py`, `scripts/benchmark.py`
- `src/aegis/api/app.py`, `.gitignore`
- `reports/benchmark_results.{json,md}`
- `tests/unit/test_security_and_benchmark.py`

### Limitations
- GPU quantization/precision benchmarks (BF16/FP16 vs AWQ on vLLM) require Linux CUDA hardware; CPU-only CI benchmarks `rule_parser_cpu` and `mock_small_cpu` across concurrency levels 1, 4, 8, and 16.

## Phase 7 - Final Experiment and Deployment

### Commands Run
- `.\.venv\Scripts\python.exe scripts/final_experiment.py`
- `.\.venv\Scripts\pytest.exe -q`
- `.\.venv\Scripts\ruff.exe check src tests scripts`

### Actual Output
- Frozen `test` split (`225` records) comparison saved to `reports/final_test_report.{json,md}` and `reports/final_pareto.svg`:
  - `learned_router`: `record_exact_match=0.6311` (95% CI `[0.5467, 0.7200]`), `mean_cost_usd=0.000006`, `p95=1.525` ms
  - `rule_parser`: `record_exact_match=0.4311` (`[0.3867, 0.4800]`), `mean_cost_usd=0.000009`, `p95=0.813` ms
  - `heuristic_router`: `record_exact_match=0.2044` (`[0.1733, 0.2400]`), `mean_cost_usd=0.000004`
  - `mock_small_base`: `record_exact_match=0.2000` (`[0.1600, 0.2400]`), `mean_cost_usd=0.000004`
  - `mock_teacher`: `record_exact_match=0.2000` (`[0.1600, 0.2400]`), `mean_cost_usd=0.000115`
  - Ablations: without router (`0.2000`), without validator (`0.6311`), without specialized model (`0.2000`).
- `pytest -q`: 34 passed (unit, integration, security, E2E).
- `ruff check`: passed with 0 errors.

### Changed Files
- `scripts/final_experiment.py`, `reports/{final_test_report.json,final_test_report.md,final_pareto.svg}`
- `infra/{Dockerfile.api,Dockerfile.ui,nginx.conf,compose.yaml}`
- `tests/e2e/test_e2e_pipeline.py`
- `README.md`, `docs/progress.md`

### Limitations
- CPU-only environment: base and teacher LLM slots used deterministic mock adapters and specialized slot used `RuleParserAdapter`; real GPU QLoRA weights, vLLM serving, and demo video recording require a CUDA GPU host.

