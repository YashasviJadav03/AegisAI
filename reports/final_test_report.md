# AegisAI Phase 7 Final Frozen Test Report

- **Test records**: 225
- **Frozen router threshold**: 0.5

## System Comparison

| System | Schema Validity | Record EM (95% CI) | Line Item F1 | Mean Cost (USD) | p95 Latency (ms) | Mock Pool? |
|---|---:|---:|---:|---:|---:|---|
| `rule_parser` | 1.0000 | 0.4311 [0.3867, 0.4800] | 0.8326 | 0.000009 | 0.813 | False |
| `mock_small_base` | 1.0000 | 0.2000 [0.1600, 0.2400] | 0.4222 | 0.000004 | 0.599 | True |
| `mock_teacher` | 1.0000 | 0.2000 [0.1600, 0.2400] | 0.4222 | 0.000115 | 0.902 | True |
| `heuristic_router` | 1.0000 | 0.2044 [0.1733, 0.2400] | 0.4222 | 0.000004 | 1.508 | True |
| `learned_router` | 1.0000 | 0.6311 [0.5467, 0.7200] | 0.6578 | 0.000006 | 1.525 | True |

## Ablations

- `ablation_without_router`: schema_validity=1.0000, record_em=0.2000, mean_cost_usd=0.000004
- `ablation_without_validator`: schema_validity=1.0000, record_em=0.6311, mean_cost_usd=0.000006
- `ablation_without_specialized_model`: schema_validity=1.0000, record_em=0.2000, mean_cost_usd=0.000004

## Pareto Plot

See `reports/final_pareto.svg`.

## Limitations

- CPU-only environment: base and teacher LLM slots use deterministic mock adapters; specialized slot uses RuleParserAdapter; GPU QLoRA weights not trained locally.