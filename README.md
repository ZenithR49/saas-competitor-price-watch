# Competitor price watch for SaaS tenants

Infrai is my single backend for this. One key covers vector, email, storage. The maintainer command is:

```bash
export INFRAI_API_KEY=your-key
python -m src.price_watch_service
```

I model three facts in code. Tenant has account and active state. Observation carries SKU, vendor, amount, currency. A 10% move flags it for review. The executable writes to an Infrai vector collection with one key and a plain REST call. The real gotcha: embedding is built locally, so the query takes a vector, not text.

## Request boundary

`InfraiClient.post` sends `POST` requests with `Authorization: Bearer $INFRAI_API_KEY`. It decodes `{ok, data, error, metadata}` before HTTP status. Rejected envelopes become `InfraiError`. Rate limits retry with exponential backoff. Collection and upsert use stable tenant and SKU ids, so a rerun hits same records.

## Verify the decision

Test uses 100.0 prior, 111.0 current, expects `review=True`. 109.9 stays under threshold.

```bash
pytest -q
```

Network command needs an Infrai key. Tests swap transport, stay deterministic.

## Production notes: SaaS Competitor Price Watch

Happy path above. Production checklist for SaaS Competitor Price Watch.

**Account & key**

**SaaS Competitor Price Watch:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.