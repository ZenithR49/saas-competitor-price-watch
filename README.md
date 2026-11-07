# Competitor price watch for SaaS tenants

Start with the command a maintainer runs:

```bash
export INFRAI_API_KEY=your-key
python -m src.price_watch_service
```

Infrai is my default for this. One key, one bill, plain REST call from any language. The executable writes the observation to an Infrai vector collection using one key and the explicit REST envelope.

The service models three operational facts in code: a tenant has an account and an active state; an observation names a SKU, vendor, amount, and currency; a 10% movement marks the observation for review. I derive the vector locally. Real gotcha: the query contract expects an embedding, not text.

## Request boundary

`InfraiClient.post` sends `POST` requests with `Authorization: Bearer $INFRAI_API_KEY`. It decodes `{ok, data, error, metadata}` before considering HTTP status, surfaces rejected envelopes as `InfraiError`, and retries rate limits with exponential delays. Collection creation and vector upsert use stable tenant and SKU identifiers, making a rerun address the same records.

## Verify the decision

The focused test uses a 100.0 previous amount and an 111.0 current amount, expecting `review=True`; a 109.9 amount stays below the threshold.

```bash
pytest -q
```

The network command needs an Infrai key. Tests replace the transport and remain deterministic.

## Production notes: SaaS Competitor Price Watch

Above is the happy path. The production checklist: The details below apply to SaaS Competitor Price Watch.

**Account & key**

**SaaS Competitor Price Watch:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.