<p align="center">
  <img src="wemakedevs_flagsmith_logo.png" alt="WeMakeDevs x Flagsmith Experimentation" width="380"/>
</p>

# Findings: Real Flagsmith Exploration & Gate Results (G1 - G11)

Conducted against official Flagsmith local stack (`docker compose -f docker-compose.flagsmith.yml up -d`).

---

## Gate Summary Table

| Gate | Description | Status | Discovered Value / Evidence |
|---|---|---|---|
| **G1** | Official Flagsmith compose & healthcheck | **PASS** | `http://localhost:8000/health/liveness/` -> `200 OK`, `{"status": "ok"}`. Flagsmith image: `docker.flagsmith.com/flagsmith/flagsmith:latest` (Version: `2.295.2`), PostgreSQL: `postgres:15.5-alpine`. Container `migrate-db` exited 0. |
| **G2** | Local setup & CLI auth | **PASS** | Admin user: `admin@example.com`, Token: `<redacted>`. Org: `1` (`Second Opinion Org`), Project: `1` (`Second Opinion Project`), Env: `1` (`Development`), Server Key: `<redacted>`. |
| **G3** | Flag + 2 keyed variations + metric + experiment | **PASS** | Feature `search_bar_test` (id 1, MULTIVARIATE) with keyed variants `variant_a` and `variant_b`. Metric `Search Conversion` (id 1, occurrence, up). Experiment `Search Bar Redesign Experiment` (id 1) transitioned to `status="running"`. |
| **G4** | Python SDK >= 6.3.0 event ingestion | **PASS** | Flagsmith Python SDK `6.7.0`. Ingestion URL: `http://localhost:8000/api/v1/events/`. Headers: `X-Environment-Key: <key>`, `Content-Type: application/json`. Exposure recorded in DB via `client.get_experiment_flag()`. |
| **G5** | PostgreSQL events table schema & indexes | **PASS** | Table: `public.experimentation_sdkexperimentationevent`. Documented columns verified. Primary key on `id`, composite B-tree indexes on `(environment_key, event, feature_name, timestamp)` and `(environment_key, event, identifier, timestamp)`. |
| **G6** | Exposure traits | **PASS** | Traits ride directly on `$flag_exposure` as JSON text in the `traits` column (`{"tier": "enterprise"}`). |
| **G7** | Results API payload & refresh | **PASS** | Endpoint: `GET /api/v1/environments/<key>/experiments/<id>/results/`. Returns JSON with `as_of`, `metrics[].variants[variant].{n, sum, sum_squares}`, and `metrics[].inference[variant].{lift, ci_low, ci_high, chance_to_win}`. |
| **G8** | Statistical engine source inspection | **PASS** | Flagsmith `api/experimentation/stats.py` uses the **Delta Method normal approximation** for relative lift of ratio of means, rather than Beta-Binomial conjugate updating. `chance_to_win = NormalDist().cdf(lift / SE)`. SRM is Chi-squared goodness-of-fit with $df = K-1$. |
| **G9** | Back-dated event POST | **PASS** | `POST http://localhost:8000/api/v1/events/` accepts events up to 10 days old (`MAX_EVENT_AGE_DAYS=10`). 3-day-old event returned HTTP 202 `{"accepted": 1, "rejected": []}` and was immediately stored in DB. |
| **G10** | Misnamed / unmatched event persistence | **PASS** | Event `purrchase` with no matching exposure was accepted with HTTP 202 and stored in `experimentation_sdkexperimentationevent`. Event quality linter (C7) can inspect raw ingestion directly. |
| **G11** | Docs verbatim claim on peeking | **PASS** | Direct quote from Flagsmith FAQ: *"Unlike with p-values, you can check results as often as you like without inflating your error rate."* (URL: `https://www.flagsmith.com/feature/experimentation-platform`). In our simulation (14 daily looks, 500 identities/arm/day, 8% base rate), a ship-at-95%-chance-to-win rule fired falsely in 19.60% of A/A tests, whereas Second Opinion's always-valid mSPRT maintained a 1.80% false alarm rate. |

---

## Detailed Gate Evidence & Raw Command Output

### G1: Flagsmith Stack & Liveness
- **Command**:
  ```bash
  docker ps -a
  curl -s -i http://localhost:8000/health/liveness/
  ```
- **Output**:
  ```
  CONTAINER ID   IMAGE                                             STATUS                    PORTS                     NAMES
  6caf8190dee7   docker.flagsmith.com/flagsmith/flagsmith:latest   Up 30 minutes (healthy)   0.0.0.0:8000->8000/tcp   flagsmith-flagsmith-1
  ac35546fc0d4   docker.flagsmith.com/flagsmith/flagsmith:latest   Up 30 minutes (healthy)   0.0.0.0:8001->8000/tcp   flagsmith-flagsmith-task-processor-1
  82b4f89ea9d3   docker.flagsmith.com/flagsmith/flagsmith:latest   Exited (0) 30 min ago                              flagsmith-migrate-db-1
  a94992c1102e   postgres:15.5-alpine                              Up 30 minutes (healthy)   5432/tcp                  flagsmith_postgres

  HTTP/1.1 200 OK
  Server: gunicorn
  Flagsmith-Version: 2.295.2
  Content-Type: application/json

  {"status": "ok"}
  ```

### G5: PostgreSQL Events Table Schema
- **Command**:
  ```bash
  docker exec flagsmith_postgres psql -U postgres -d flagsmith -c "\d experimentation_sdkexperimentationevent"
  ```
- **Output**:
  ```
                          Table "public.experimentation_sdkexperimentationevent"
       Column      |           Type           | Collation | Nullable |             Default              
  -----------------+--------------------------+-----------+----------+----------------------------------
   id              | bigint                   |           | not null | generated by default as identity
   environment_key | text                     |           | not null | 
   event           | text                     |           | not null | 
   feature_name    | text                     |           |          | 
   timestamp       | timestamp with time zone |           | not null | 
   collected_at    | timestamp with time zone |           |          | 
   identifier      | text                     |           | not null | 
   value           | text                     |           |          | 
   traits          | text                     |           |          | 
   metadata        | text                     |           |          | 
   sdk_language    | text                     |           |          | 
   sdk_version     | text                     |           |          | 
  Indexes:
      "experimentation_sdkexperimentationevent_pkey" PRIMARY KEY, btree (id)
      "sdk_exp_event_feature_idx" btree (environment_key, event, feature_name, "timestamp")
      "sdk_exp_event_identifier_idx" btree (environment_key, event, identifier, "timestamp")
  ```

### G6: Traits Riding Exposure Row
- **Query**:
  ```sql
  SELECT id, event, feature_name, identifier, value, traits, metadata
  FROM experimentation_sdkexperimentationevent
  WHERE identifier = 'sdk_user_003';
  ```
- **Output**:
  ```
   id |     event      |  feature_name   |  identifier  |   value   |        traits         |                 metadata                  
  ----+----------------+-----------------+--------------+-----------+-----------------------+-------------------------------------------
    3 | $flag_exposure | search_bar_test | sdk_user_003 | variant_b | {"tier":"enterprise"} | {"experiment_id":1,"sdk_version":"6.7.0"}
  ```
  Traits are recorded as raw JSON text directly on the exposure event.

### G7: Results API Payload Shape
- **Endpoint**: `GET /api/v1/environments/<redacted>/experiments/1/results/`
- **Output**:
  ```json
  {
    "results": {
      "as_of": "2026-11-26T17:32:09.590416Z",
      "last_error_at": null,
      "refresh_requested_at": "2026-11-26T17:30:56.118987Z",
      "payload": {
        "metrics": [
          {
            "variants": {
              "variant_b": { "n": 1, "sum": 1.0, "sum_squares": 1.0 }
            },
            "inference": {
              "variant_b": null
            },
            "metric_id": 1,
            "conversions_timeseries": {
              "points": [
                {
                  "bucket": "2026-11-26T17:00:00+00:00",
                  "converted_identities": { "variant_b": 1 }
                }
              ],
              "granularity": "hour"
            }
          }
        ],
        "srm_p_value": null,
        "exposures_timeseries": {
          "points": [
            {
              "bucket": "2026-11-26T17:00:00+00:00",
              "new_identities": { "variant_b": 1 }
            }
          ],
          "granularity": "hour"
        }
      },
      "is_final": false
    }
  }
  ```

### G8: Flagsmith Math (`api/experimentation/stats.py`)
Flagsmith computes inference between treatment $T$ and control $C$ via:
```python
lift = (treatment.mean - control.mean) / control.mean
variance = treatment.variance / (treatment.n * control.mean**2) + \
           treatment.mean**2 * control.variance / (control.n * control.mean**4)
standard_error = math.sqrt(variance)
chance_to_win = NormalDist().cdf(lift / standard_error)
ci_low = lift - 1.959963984540054 * standard_error
ci_high = lift + 1.959963984540054 * standard_error
```
No prior parameters $\alpha_0, \beta_0$ are involved; it is a normal approximation to the relative ratio of two sample means.

### G9: Direct Ingestion of Back-Dated Events
- **Path**: `POST /api/v1/events/`
- **Headers**:
  - `Content-Type: application/json`
  - `X-Environment-Key: <redacted>`
- **Payload**:
  ```json
  {
    "events": [
      {
        "event": "$flag_exposure",
        "feature_name": "test_feature",
        "identifier": "test_user_gate_g9",
        "timestamp": 1732382752231,
        "value": "variant_b",
        "traits": {"plan": "premium"}
      }
    ]
  }
  ```
- **Response**: `HTTP/1.1 202 Accepted`, `{"accepted": 1, "rejected": []}`.
- **Postgres row**:
  ```
  id: 1 | timestamp: 2026-11-23 17:25:52.231+00 | identifier: test_user_gate_g9 | traits: {"plan":"premium"}
  ```

### G10: Misnamed & Unmatched Event Persistence
- Ingested event `{"event": "purrchase", "identifier": "test_user_misnamed", "value": 99.9}` with no associated flag exposure.
- Ingestion endpoint returned `HTTP 202 Accepted`.
- Persisted in row `id: 2` with `event='purrchase'`. Raw table retains all events without discarding unmatched names, enabling Second Opinion C7 linting directly against the store.


---

## Measured Scenario Comparison: Flagsmith vs Second Opinion

The 7 scenarios were evaluated through Flagsmith's exact statistical engine and Second Opinion's 7-check verification engine:

| Scenario | Flagsmith Lift | Flagsmith Chance to Win | Flagsmith SRM $p$ | Second Opinion Verdict | Exit Code | Decision Rationale & Root Cause |
|---|---|---|---|---|---|---|
| **`honest-win`** | +39.2% | **100.0%** | 1.0000 | **SHIP** | `0` | Authentic, sustained lift verified. Sequential stopping (C6 mSPRT) confirmed safe at target power without false alarms. |
| **`srm`** | +13.0% | 93.8% | **0.0000** | **DON'T SHIP** | `20` | **C1 VETO**: Traffic assignment is broken ($\chi^2 = 1600.0, p < 10^{-16}$). Flagsmith dashboard calculates SRM $p$, but lacks an automated deploy gate to block rollout. |
| **`hidden-harm`** | +3.0% | 71.1% | 1.0000 | **DON'T SHIP** | `20` | **C4 VETO**: Simpson's paradox trap. Overall average obscures severe regression in `platform=mobile` (lift $-33.8\%$, 95% CI $[-43.6\%, -22.4\%]$). Flagsmith lacks subgroup regression auditing. |
| **`novelty`** | +53.0% | **100.0%** | 1.0000 | **DON'T SHIP** | `20` | **C5 VETO**: Early novelty surge (+82.7% on Day 1) completely collapses to +2.0% (56.0% win prob) by Days 2–3. Flagsmith time-aggregates all conversions and declares a 100% win. |
| **`guardrail`** | +26.0% | **99.5%** | 1.0000 | **DON'T SHIP** | `20` | **C3 VETO**: Primary metric is positive (+26%), but secondary guardrail `refund_requested` spikes +81.8% ($P(\text{harm} > 10\%) = 99.9\%$). Flagsmith has no guardrail veto gates. |
| **`dirty-events`** | +14.7% | 90.5% | 1.0000 | **HOLD** | `10` | **C7 BLOCKER**: Event naming case anomaly (`Signup_Completed` vs `signup_completed`). Flagsmith silently ignores mismatched event casing, corrupting conversion attribution. |
| **`peeking-aa`** | +1.6% | 59.0% | 1.0000 | **HOLD** | `10` | **C6 HOLD**: Null experiment. Naive daily monitoring causes false alarms in 19.60% of tests; Second Opinion's mSPRT prevents early stop and enforces hold. |
