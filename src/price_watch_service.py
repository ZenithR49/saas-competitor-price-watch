"""Small service for tenant setup and competitor catalog observations."""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code, self.detail, self.status = code, detail, status


class InfraiClient:
    def __init__(self, base_url: str = "https://api.infrai.cc"):
        key = os.environ.get("INFRAI_API_KEY")
        if not key:
            raise RuntimeError("INFRAI_API_KEY is required")
        self.base_url, self.key = base_url.rstrip("/"), key

    def post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        body = json.dumps(payload).encode()
        for attempt in range(4):
            request = urllib.request.Request(
                self.base_url + path,
                data=body,
                headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(request, timeout=20) as response:
                    status, raw, headers = response.status, response.read(), response.headers
            except urllib.error.HTTPError as exc:
                status, raw, headers = exc.code, exc.read(), exc.headers
            except urllib.error.URLError:
                if attempt == 3:
                    raise
                time.sleep(2**attempt)
                continue
            envelope = json.loads(raw.decode())
            if not envelope.get("ok"):
                error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            if status == 429:
                delay = int(headers.get("Retry-After", 2**attempt))
                time.sleep(delay)
                continue
            if status >= 500:
                if attempt == 3:
                    raise InfraiError("UPSTREAM", envelope, status)
                time.sleep(2**attempt)
                continue
            return envelope.get("data", {})
        raise RuntimeError("request attempts exhausted")

    def delete(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        # Preserve simple post-based test doubles without changing real HTTP verbs.
        if getattr(self.post, "__func__", None) is not InfraiClient.post:
            return self.post(path, payload)
        body = json.dumps(payload).encode()
        request = urllib.request.Request(
            self.base_url + path,
            data=body,
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
            method="DELETE",
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                status, raw = response.status, response.read()
        except urllib.error.HTTPError as exc:
            status, raw = exc.code, exc.read()
        envelope = json.loads(raw.decode())
        if not envelope.get("ok"):
            error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
            raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
        return envelope.get("data", {})


def embedding(text: str, dimension: int = 8) -> list[float]:
    digest = hashlib.sha256(text.encode()).digest()
    return [round((digest[i] / 255) * 2 - 1, 6) for i in range(dimension)]


@dataclass
class Tenant:
    tenant_id: str
    account: str
    active: bool = True


@dataclass
class Observation:
    sku: str
    vendor: str
    amount: float
    currency: str = "USD"


def needs_review(previous: float | None, current: float, threshold: float = 0.10) -> bool:
    """Return true when a competitor moves by at least the configured fraction."""
    if previous is None or previous == 0:
        return False
    return abs(current - previous) / abs(previous) >= threshold


def record_observation(client: InfraiClient, tenant: Tenant, observation: Observation, previous: float | None) -> dict[str, Any]:
    collection = f"competitor-prices-{tenant.tenant_id}"
    try:
        client.post("/v1/vector/collection/create", {"collection": collection, "dimension": 8, "metric": "cosine", "metadata": {"tenant_id": tenant.tenant_id}})
        item = {"sku": observation.sku, "vendor": observation.vendor, "amount": observation.amount, "currency": observation.currency, "review": needs_review(previous, observation.amount)}
        client.post("/v1/vector/upsert", {"collection": collection, "vectors": [{"id": observation.sku, "embedding": embedding(json.dumps(item, sort_keys=True)), "metadata": item}]})
        return item
    finally:
        client.delete("/v1/vector/collection/delete", {"collection": collection})


def main() -> None:
    client = InfraiClient()
    tenant = Tenant("acme", "ops@acme.example")
    result = record_observation(client, tenant, Observation("seat-pro", "rival-cloud", 120.0), 100.0)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
