.PHONY: test lint demo data baseline train eval benchmark frontend-install frontend-build

PYTHON ?= python
PYTEST ?= pytest

test:
	$(PYTEST) -q

lint:
	ruff check src tests scripts

demo:
	$(PYTHON) -m uvicorn aegis.api.app:app --host 127.0.0.1 --port 8000 --reload

data:
	$(PYTHON) scripts/generate_data.py --config configs/data/default.yaml

baseline:
	$(PYTHON) scripts/evaluate.py --config configs/eval/baseline.yaml

train:
	$(PYTHON) scripts/train_qlora.py --config configs/train/default.yaml

eval:
	$(PYTHON) scripts/evaluate.py --config configs/eval/default.yaml

benchmark:
	$(PYTHON) scripts/benchmark.py --config configs/serve/default.yaml

frontend-install:
	cd frontend && npm install

frontend-build:
	cd frontend && npm run build
