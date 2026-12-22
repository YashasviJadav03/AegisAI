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
- **Next Steps**: Phase 2 — Real base model inference backend abstraction, provenance, and baseline run.
