# AegisAI

Adaptive LLM training, learned routing, and inference optimization platform for structured business invoice extraction.

## Quickstart (CPU-only local setup)

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux/WSL: source .venv/bin/activate
pip install -e ".[dev]"
cd frontend && npm install && npm run build && cd ..
```

Run tests and linter:
```bash
pytest -q
ruff check src tests scripts
```

Run local API + UI:
```bash
make demo
# In another terminal: cd frontend && npm run dev
```

Or via Docker Compose (local loopback ports):
```bash
docker compose -f infra/compose.yaml up --build
```

## Pipeline Commands

- `make data` — Generate 1,920 seeded invoice records (1,800 synthetic + 120 challenge) with group-aware splits (`train`/`val`/`test`).
- `make baseline` / `make eval` — Evaluate adapters, run forgetting audit, check registry promotion gate, and export JSON/CSV/Markdown reports.
- `make train` — Run teacher audit (train split only) and QLoRA SFT training (or CPU training-ready check).
- `python scripts/train_router.py` — Train & calibrate heuristic/logistic/XGBoost routers on `train`/`val`.
- `make benchmark` — Benchmark inference concurrency (`1, 4, 8, 16`) and save `reports/benchmark_results.{json,md}`.
- `python scripts/final_experiment.py` — Run frozen `test` split evaluation, ablations, and Pareto plot (`reports/final_test_report.{json,md}`, `reports/final_pareto.svg`).

## Frozen Test Results (225 records, CPU-only mode)

| System | Schema Validity | Record EM (95% CI) | Mean Cost (USD) | p95 Latency (ms) | Mock Pool? |
|---|---:|---:|---:|---:|---|
| `rule_parser` | 1.0000 | 0.4311 [0.3867, 0.4800] | 0.000009 | 0.813 | False |
| `mock_small_base` | 1.0000 | 0.2000 [0.1600, 0.2400] | 0.000004 | 0.599 | True |
| `mock_teacher` | 1.0000 | 0.2000 [0.1600, 0.2400] | 0.000115 | 0.902 | True |
| `heuristic_router` | 1.0000 | 0.2044 [0.1733, 0.2400] | 0.000004 | 1.508 | True |
| `learned_router` | 1.0000 | 0.6311 [0.5467, 0.7200] | 0.000006 | 1.525 | True |

## Documentation & Limitations

- See [docs/progress.md](docs/progress.md), [docs/data-card/data_card.md](docs/data-card/data_card.md), and [docs/model-card/model_card.md](docs/model-card/model_card.md).
- This workspace is CPU-only (no CUDA GPU); QLoRA GPU fine-tuning, `lm-evaluation-harness` (`[eval]`), and vLLM GPU serving are implemented and tested via CPU/mock equivalents without fabricating GPU weights or results.
