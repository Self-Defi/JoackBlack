# Architecture

Browser form → loopback HTTP JSON handler → validated workflow → a single transactional SQLite state record.

The entry point and HTTP controls are in `app.py`. Domain behavior and the form contract are in `feature.py`, shared validation is in `common.py` and the dependency-free interface is under `static/`. A write acquires a SQLite transaction before reading or changing state. Failed mutations roll back together. Scheduled actions use the same transaction boundary from the CLI.

Accept a simulated inbound turn. Route questions against the business profile, record intake requests and queue callbacks for an operator. Try local browser dictation and speech when available.

The workshop source audit is recorded in [ATTRIBUTION.md](ATTRIBUTION.md). The assistant uses deterministic routing. Browser audio depends on local recognition and synthesis support. Live AI, telephony, call transfer, speech accuracy and latency need a separate implementation and validation.
