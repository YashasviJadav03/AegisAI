# Environment Record

- **OS**: Windows (x86_64)
- **RAM**: 16,025 MB (~16 GB)
- **GPU**: None detected (`nvidia-smi` not present; CPU-only mode)
- **Python**: 3.10.11 (`.venv`)
- **Node.js / npm**: v22.20.0 / 11.5.1
- **Docker**: 29.5.3

## Key Python Packages (CPU + Dev)
- `pydantic` 2.14.4
- `fastapi` 0.162.5
- `uvicorn` 0.54.0
- `xgboost` 2.1.4
- `scikit-learn` 1.7.2
- `mlflow` 2.22.5
- `sqlalchemy` 2.0.59
- `pytest` 8.4.2
- `ruff` 0.17.7

## Notes
- `pyproject.toml` separates CPU dependencies from optional `[gpu]` (`torch`, `transformers`, `peft`, `trl`, `bitsandbytes`) and `[eval]` (`lm-eval`) groups.
- Frontend uses React 18.3.1 + Vite 5.4.21 with JavaScript (`.jsx`/`.js`), no TypeScript.
