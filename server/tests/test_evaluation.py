from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evaluation.score_holdout import evaluate


def test_partial_retrieval_and_abstention_reported_separately():
    labels = {
        "a": {"review_status": "approved", "split": "held_out",
              "expected_status": "answered", "required_source_ids": ["one", "two"]},
        "b": {"review_status": "approved", "split": "held_out",
              "expected_status": "insufficient_evidence", "required_source_ids": []}}
    answers = {"a": {"status": "answered", "ranked_source_ids": ["extra", "one"], "latency_ms": 4},
               "b": {"status": "insufficient_evidence", "ranked_source_ids": [], "latency_ms": 2}}
    result = evaluate(labels, answers)
    assert result["mrr_at_10"] == result["recall_at_10"] == 0.5
    assert result["appropriate_abstention"] == 1 and result["p95_latency_ms"] == 4
    labels["a"]["review_status"] = "pending"
    with pytest.raises(ValueError):
        evaluate(labels, answers)
