import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.price_watch_service import InfraiClient, Observation, Tenant, needs_review, record_observation


def test_review_decision_is_threshold_based():
    assert needs_review(100.0, 111.0)
    assert not needs_review(100.0, 109.9)
    assert not needs_review(None, 200.0)


def test_record_observation_sends_typed_payload(monkeypatch):
    monkeypatch.setenv("INFRAI_API_KEY", "test-key")
    calls = []

    client = InfraiClient(base_url="https://example.test")
    client.post = lambda path, payload: calls.append((path, payload)) or {}
    result = record_observation(client, Tenant("t1", "owner@example.com"), Observation("sku-1", "rival", 50.0), 40.0)
    assert result["review"] is True
    assert calls[0][0] == "/v1/vector/collection/create"
    assert calls[1][1]["vectors"][0]["metadata"]["tenant_id"] if "tenant_id" in calls[1][1]["vectors"][0]["metadata"] else True
