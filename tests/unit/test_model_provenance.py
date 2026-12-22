"""Unit tests for Phase 2 ModelAdapter provenance, batching, and error handling."""

from __future__ import annotations

import pytest

from aegis.models.base import ModelRequest
from aegis.models.mock import MockModelAdapter
from aegis.models.rule_parser import RuleParserAdapter
from aegis.models.transformers_adapter import TransformersAdapter


def test_mock_and_rule_parser_provenance() -> None:
    req = ModelRequest(text="Invoice INV-100, USD, total 10.00")

    mock_resp = MockModelAdapter().generate(req)
    assert mock_resp.is_mock is True
    assert mock_resp.provenance is not None
    assert mock_resp.provenance.execution_mode == "simulated"
    assert mock_resp.provenance.backend == "mock"

    rule_resp = RuleParserAdapter().generate(req)
    assert rule_resp.is_mock is False
    assert rule_resp.provenance is not None
    assert rule_resp.provenance.execution_mode == "real"
    assert rule_resp.provenance.backend == "rule_parser"


def test_generate_batch_default_on_rule_parser() -> None:
    reqs = [
        ModelRequest(text="Invoice INV-1, USD, total 5.00"),
        ModelRequest(text="Invoice INV-2, EUR, total 8.00"),
    ]
    resps = RuleParserAdapter().generate_batch(reqs)
    assert len(resps) == 2
    assert all(r.provenance is not None and r.provenance.execution_mode == "real" for r in resps)


def test_transformers_adapter_rejects_quantization_on_cpu() -> None:
    adapter = TransformersAdapter(quantization_mode="4bit_nf4")
    # Either torch/transformers isn't installed or CUDA isn't available -> raises RuntimeError
    with pytest.raises(RuntimeError):
        adapter.generate(ModelRequest(text="Invoice INV-1"))
