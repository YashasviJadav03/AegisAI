# Contributing to AegisAI

1. Fork the repository and create a feature branch from `main`.
2. Install dev dependencies: `pip install -e ".[dev]"`.
3. Run `ruff check src tests scripts` and `pytest -q` before opening a pull request.
4. Never commit `.env` files, API keys, Hugging Face tokens, or modify `data/processed/test.jsonl`.
5. Keep real, simulated (`is_mock=true`), and historical results clearly separated in all reports.
