# Hour-0 gates (run before more project code; write answers to docs/FINDINGS.md)

HARD DEADLINE: finish G1-G9 by Nov 26 3 PM IST. If G5 and G9 are still red then, take the fallback:
simulator writes to our own Postgres table with the documented schema; `source: postgres` points at it.

Documented events columns: environment_key, event, feature_name, timestamp, collected_at, identifier,
value, traits, metadata, sdk_language, sdk_version (value/traits/metadata are TEXT).
Event rules: timestamp > 2020-01-01, <= 24h ahead, <= 10 days old; batch <= 2 MiB; names case-sensitive.

| Gate | Do | Pass | Record in FINDINGS.md |
|---|---|---|---|
| G1 | official Flagsmith compose file, `docker compose up -d`, `curl localhost:8000/health/liveness/` | 200, migrate-db exit 0 | image tags, service names |
| G2 | local setup prompt; `flagsmith auth status` | CLI authenticated | env id, api key, admin creds |
| G3 | flag with 2 keyed variations + metric + experiment, start it | experiment running | exact API calls that worked |
| G4 | Python SDK >=6.3.0, EventProcessorConfig(max_buffer_items=1), send exposures to http://localhost:8000/api/ | exposures in dashboard | events URL, header |
| G5 | `docker compose exec <postgres> psql`, `\dt`, `\d <events table>` | table with documented columns | table name, schema, indexes (EXPLAIN) |
| G6 | select one exposure row | traits non-null JSON | whether traits ride exposures |
| G7 | call results API after refresh (5 min cadence) | JSON with lift, interval, chance to win | payload shape |
| G8 | read api/experimentation/stats.py in Flagsmith repo | prior + method known | prior a0,b0; formula |
| G9 | POST back-dated event (e.g. 3 days old) straight to events URL | accepted and visible in table | path, headers, payload |
| G10 | are misnamed / unmatched events stored in the table? | yes/no | decides whether C7 lint can see them |
| G11 | verbatim wording of docs' claim about peeking | exact quote | quote + URL, before any on-camera claim |
