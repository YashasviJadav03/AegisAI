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
- **Next Steps**: Phase 1 — Dataset engineering, extended validation CLI, leakage audit report, and SFT chat-format export.
