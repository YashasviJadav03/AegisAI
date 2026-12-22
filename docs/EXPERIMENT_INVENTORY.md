# AegisAI Experiment Inventory

All stored experiment artifacts in `reports/` and `mlruns/`, labeled by actual execution conditions.

| Artifact | Script | Dataset & Split | Execution Mode | Key Recorded Result |
|---|---|---|---|---|
| `reports/baseline_val.json` | `scripts/evaluate.py` | `data/processed/val.jsonl` (`n=300`) | **Deterministic + Simulated** (`rule_parser`, `mock_small`) | `rule_parser` EM=`0.4100`; `mock_small` EM=`0.2133` |
| `reports/teacher_audit_train.json` | `scripts/train_qlora.py` | `data/processed/train.jsonl` (`n=1395`) | **Simulated Teacher** (`mock-teacher-v1`) | Accepted `306/1395` (`0.2194`) |
| `reports/train_status.json` | `scripts/train_qlora.py` | `train` (`1395`), `val` (`300`) | **Blocked (No GPU)** | `status=training_ready_no_gpu`, MLflow run `9a75db597cb2474c8fcf4061f386ca8a` |
| `reports/eval_val.{json,csv,md}` | `scripts/evaluate.py` | `val.jsonl` (`n=300`) + `mock_general_fixture` | **Deterministic + Simulated** | `eval_val` + forgetting `max_drop_pp=5.0` (`is_mock=true`) |
| `reports/registry_promotion.json` | `scripts/evaluate.py` | `val.jsonl` | **Release Gate** | `status=blocked` (mock candidate + EM delta `-19.67pp < 5.00pp`) |
| `reports/router_eval_val.json` | `scripts/train_router.py` | `train` (`4185` rows), `val` (`900` rows) | **Simulated/Rule Candidate Outcomes** | `xgboost_calibrated` Brier=`0.0113`, AUROC=`0.9956` |
| `reports/benchmark_results.{json,md}` | `scripts/benchmark.py` | `val.jsonl` subset (`n=30`) | **CPU Concurrency (1, 4, 8, 16)** | `rule_parser_cpu` `1059–1557` req/s; `mock_small_cpu` `1510–2249` req/s |
| `reports/final_test_report.{json,md}` | `scripts/final_experiment.py` | `test.jsonl` (`n=225`) | **Historical Simulated-Pool Baseline** | `learned_router` EM=`0.6311` (`[0.5467, 0.7200]`), `is_mock_pool=true` |
