# AegisAI Inference Benchmark Report

- **Records per concurrency level**: 30

| Variant | Concurrency | Req/s | Tokens/s | p50 (ms) | p95 (ms) | Schema Validity | Record EM | Mock? |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `rule_parser_cpu` | 1 | 1474.54 | 7815.07 | 0.331 | 1.0 | 1.0 | 0.5 | False |
| `rule_parser_cpu` | 4 | 1556.71 | 8250.57 | 0.307 | 0.679 | 1.0 | 0.5 | False |
| `rule_parser_cpu` | 8 | 1176.5 | 6235.47 | 0.357 | 0.732 | 1.0 | 0.5 | False |
| `rule_parser_cpu` | 16 | 1058.95 | 5612.42 | 0.454 | 0.769 | 1.0 | 0.5 | False |
| `mock_small_cpu` | 1 | 2248.84 | 6221.8 | 0.238 | 0.433 | 1.0 | 0.2333 | True |
| `mock_small_cpu` | 4 | 1645.07 | 4551.36 | 0.26 | 0.652 | 1.0 | 0.2333 | True |
| `mock_small_cpu` | 8 | 1509.52 | 4176.33 | 0.28 | 0.494 | 1.0 | 0.2333 | True |
| `mock_small_cpu` | 16 | 1526.27 | 4222.69 | 0.262 | 0.557 | 1.0 | 0.2333 | True |