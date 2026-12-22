# AegisAI Experiment Report

## 1. Real Pretrained Base Model (CPU, `E1_base_model_zero_shot`)
- **Model**: `Qwen/Qwen2.5-0.5B-Instruct` (`revision=main`, `backend=transformers_cpu`, `execution_mode=real`)
- **Dataset**: `data/processed/test.jsonl` (`n=10` subset)
- **Measured Results** (`reports/base_model_eval.json`):
  - `schema_validity`: `0.0000`
  - `record_exact_match`: `0.0000`
  - `mean_latency_ms`: `12946.86` ms
  - `total_input_tokens`: `2655`, `total_output_tokens`: `1640`

## 2. Historical Simulated-Pool + Rule-Parser Baseline (`reports/final_test_report.json`)
- **Dataset**: `data/processed/test.jsonl` (`n=225`)
- **Measured Results**:
  - `rule_parser` (`is_mock_pool=false`): `schema_validity=1.0000`, `record_em=0.4311` (`[0.3867, 0.4800]`)
  - `mock_small_base` (`is_mock_pool=true`): `record_em=0.2000`
  - `mock_teacher` (`is_mock_pool=true`): `record_em=0.2000`
  - `learned_router` (`is_mock_pool=true`): `record_em=0.6311` (`[0.5467, 0.7200]`), `mean_cost_usd=0.000006`

## 3. Router Calibration (`reports/router_eval_val.json`)
- `xgboost_calibrated` on `val` (`900` rows): `brier_score=0.0113`, `ece=0.0084`, `auroc=0.9956`.
