# AegisAI Evaluation Report (`val` split)

- **Records evaluated**: 300

## Overall Model Comparison

| Model | Mock? | Schema Validity | Record EM (95% CI) | Line Item F1 | Numeric Consistency | Hallucination Rate | p95 Latency (ms) |
|---|---|---:|---:|---:|---:|---:|---:|
| `rule_parser` | False | 1.0000 | 0.4100 [0.4000, 0.4200] | 0.8233 | 1.0000 | 0.0000 | 0.759 |
| `mock_small` | True | 1.0000 | 0.2133 [0.1600, 0.2870] | 0.4633 | 1.0000 | 0.1429 | 0.557 |

## Challenge & Source Slices

### `rule_parser`
- `synthetic_v1` (n=300): schema_validity=1.0000, record_em=0.4100, line_item_f1=0.8233

### `mock_small`
- `synthetic_v1` (n=300): schema_validity=1.0000, record_em=0.2133, line_item_f1=0.4633

## General Benchmark Forgetting Audit

- **Backend**: `mock_general_fixture` (is_mock=True)
- **Max drop (pp)**: 5.0

| Task | n | Base Acc | Adapted Acc | Drop (pp) |
|---|---:|---:|---:|---:|
| `gsm8k` | 20 | 0.6500 | 0.6500 | 0.00 |
| `mmlu` | 20 | 0.6000 | 0.5500 | 5.00 |

## Registry Promotion Gate

- **Decision**: `blocked`
- **Blocked reason**: Candidate evaluation used mock adapter (no real fine-tuned GPU checkpoint).
- **Blocked reason**: record_exact_match improvement -19.67pp < 5.00pp
