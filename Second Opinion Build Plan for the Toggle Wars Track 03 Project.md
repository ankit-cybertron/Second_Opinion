# Second Opinion: Build Plan for the Toggle Wars Track 03 Project

Nov 25, 2026 · @CT

## Summary

Second Opinion is a read-only trust layer for self-hosted Flagsmith Experimentation: it re-checks an experiment's result from the stored events and returns SHIP, HOLD or DON'T SHIP with reasons, before anyone rolls out the winner. It targets Track 03, Build on Open Source Flagsmith.

- **Built in about 54 hours:** a Python CLI and HTML report, a rule-based verdict engine, seven checks, a traffic simulator with seven planted-trap scenarios, a GitHub Action, tests, a README and a demo video.
- **The demo:** Flagsmith's dashboard shows a variant at 95%+ chance to win; Second Opinion says DON'T SHIP because a segment is harmed, a guardrail regressed, or conversion events were silently dropped. The traps are planted in simulated data and labelled as simulated.
- **Why Track 03:** it runs on self-hosted Flagsmith, it is a developer tool that others install with pip or Docker, and it reads Flagsmith's own open event table, so anyone can point it at their experiments.
- **Where it is new:** [Flagsmith's statistics page](https://docs.flagsmith.com/experimentation/statistics) lists expected loss as "not currently planned" and a frequentist engine as "deferred". This plan fills both and adds checks the docs don't mention: segment harm, novelty decay, always-valid stopping and event lint.

**Corrections to my earlier advice**

- Flagsmith does have goal and guardrail metrics, so my claim that guardrails were missing was too broad. Second Opinion adds tolerance margins and a veto, not the concept.
- The [local setup prompt](https://docs.flagsmith.com/getting-started/run-locally-with-a-coding-agent) stores events in Flagsmith's own PostgreSQL, not a bundled ClickHouse. The plan reads PostgreSQL first and ClickHouse second.
- The core plan is 54 hours against about 57 productive hours left from Nov 25, 5 PM IST; the schedule section lists what to cut first.

## Update, Nov 26: branch experiments, VS Code extension, deployment

Two additions on top of the core, both thin. The core (statistics, checks, verdict engine, simulator, CLI) does not change and is still built first.

**WP15, branch-run source (6–8 h).** `so branch-run` starts `main` and the feature branch on two local ports. A small proxy buckets each identity through a Flagsmith multivariate flag (`control` = main, `treatment` = branch) and routes the request to that build. A replay or load script sends traffic. The proxy emits `$flag_exposure` events plus metric events (latency, error, response-match) to Flagsmith, and the verdict engine reads them like any other experiment. Scope is backend metrics only: latency, error rate, correctness against replayed traffic. It cannot say whether real users convert more, and the README must say so.

**WP16, VS Code extension (6–8 h, day 3, only if the core is green).** A wrapper that shells out to the CLI. Commands: "Start experiment on this branch" (creates the flag and runs WP15), "Analyze" and "Open report". A status-bar item shows SHIP, HOLD or DON'T SHIP, and a webview renders the HTML report. No statistics code lives in the extension.

**Hours and cut order.** Core 54 h plus WP15 and WP16 is about 68 h, which is tight for the window to Nov 29, 6 PM IST. Cut order: WP16 first, then WP11 (calibration lab), then the extra polish. WP15 is kept as long as possible because it is the demo's "two branches, one verdict" moment.

**What gets deployed.** Nothing here needs a server we pay for to meet the event rules (public repo, README, demo video).

- **GitHub Pages:** static HTML reports for the seven simulator scenarios, rebuilt by CI on every push. This is the live demo link in the README.
- **Docker:** image on GHCR plus `docker-compose.second-opinion.yml`, already planned.
- **GitHub Action:** tagged `v0.1.0`, usable as `uses: <owner>/second-opinion@v0.1.0`.
- **PyPI:** `pip install second-opinion`. Needs the name to be free and a token from CT.
- **VS Code extension:** `.vsix` attached to the GitHub release. Marketplace publishing needs a publisher account and a PAT, so treat it as optional (Open VSX is the alternative).
- **Optional hosted service:** `so serve` on a free tier (Fly.io or Render) showing simulated data only. Hosting a public Flagsmith instance is not planned: it costs money and gives nothing the Pages demo lacks. Whether Flagsmith Cloud exposes Experimentation (beta) is unverified.

The accounts (GitHub Pages, GHCR, PyPI, Marketplace, hosting) are CT's. Dockerfile, CI workflows and the Pages build are things I write; clicking publish is CT's step.

## Goals, requirements and scope

Second Opinion has to score on all four judging criteria and on the four Track 03 cues; everything else is out of scope.

| Criterion | What judges ask | Evidence the project provides |
| --- | --- | --- |
| Use of Flagsmith | Is it core, and do flags or experiments do real work? | Reads Flagsmith's event table and Management API; creates real experiments through the API in every scenario; runs on a self-hosted Docker stack |
| Impact | Does it solve a real problem; would a team use it? | Catches failures the docs warn about (sample ratio mismatch, silently ignored events) plus segment harm and novelty decay; exit codes make it a deploy gate |
| Creativity | New idea, or a familiar one taken somewhere new? | A verdict layer with vetoes on top of a Bayesian dashboard, and an empirical test of the claim that peeking is safe |
| Demo video | Problem, what you built, how Flagsmith fits in | A three-minute script in the last section: one dashboard winner, three catches |

**Track 03 cues:** self-hosted Flagsmith (the whole demo runs on the local Docker stack); integrations and plugins (CLI, GitHub Action, CI exit codes); developer tools (a CLI and an importable Python package); easy to reuse (pip, a Docker image, one config file, a permissive license).

**Functional requirements**

1. Read events from PostgreSQL first, with ClickHouse and CSV adapters behind the same interface.
2. Discover experiments from `$flag_exposure` events and the Management API.
3. Run seven checks per experiment: sample ratio, primary effect, guardrails, segments, novelty, sequential stopping, event quality.
4. Return one verdict with ordered reasons, as JSON, markdown and HTML.
5. Exit with 0 for SHIP, 10 for HOLD, 20 for DON'T SHIP, 30 for insufficient data and 2 for errors, so CI can gate on it.
6. Provide a simulator that creates experiments through the API and sends seeded traffic for seven scenarios.

**Non-functional requirements**

- Read-only: the analysis commands never write to Flagsmith; only the simulator does, and only to experiments named `so_demo_*`.
- Deterministic: the same events give the same verdict; all randomness is seeded.
- Fast: a target of under 10 seconds for 50,000 identities on a laptop. This is a goal to measure, not a result.
- No LLM and no network beyond Flagsmith and the database.
- A fresh clone reaches its first verdict within 10 minutes.

**Non-goals:** replacing Flagsmith's dashboard, automatic rollout or rollback, variance reduction such as CUPED, bandits, streaming analysis, authentication.

## Research findings: what Flagsmith provides and what is missing

Flagsmith's own status table drives the gap list; every page below was fetched on Nov 25, 2026 and is linked in the sources.

| Capability | Flagsmith today | Second Opinion |
| --- | --- | --- |
| Win probability, lift, 95% credible interval | Available (Bayesian) | Independent recomputation as a cross-check |
| Sample ratio mismatch | Available; warns at p < 0.001 once there are 100 identities | Independent chi-square test, plus a balance check on trait mix |
| Goal and guardrail metrics | Documented: a metric's expected direction sorts it into goals or guardrails | Adds a tolerance margin and a veto |
| Expected loss (risk) | "Not currently planned" | Added |
| Frequentist engine | "Deferred" | Added as a cross-check |
| Peeking | Docs say results are safe to check whenever you like | Measured empirically; an always-valid check is added |
| Results by trait segment | Not documented | Added, with multiple-comparison control |
| Novelty or primacy decay | Not documented | Added (first day versus later days) |
| Event data quality | Docs: unmatched events are silently ignored; retried deliveries can inflate count, sum and mean | Event lint with counts and examples |
| Decision | A banner suggests rollout at 95% | A verdict with vetoes and reasons |

"Not documented" is not "absent": check the dashboard in hour 0 before claiming any gap on camera.

**Verified facts the design depends on**

- The reserved event `$flag_exposure` needs a `feature_name`; it carries `identifier`, `value` (the variation key), an epoch-millisecond `timestamp`, and optional `traits` and `metadata` ([ingestion server](https://github.com/Flagsmith/ingestion-server)).
- Timestamps must be after 2020-01-01, at most 24 hours ahead and at most 10 days old, so simulated history can span at most 10 days.
- Each identity counts once, in the variant it saw first; identities seen in two variants are quarantined; conversions count only after the first exposure ([statistics](https://docs.flagsmith.com/experimentation/statistics), [run an experiment](https://docs.flagsmith.com/experimentation/run-an-experiment)).
- The [PostgreSQL events table](https://docs.flagsmith.com/experimentation/connect-postgresql) has `environment_key`, `event`, `feature_name`, `timestamp`, `collected_at`, `identifier`, `value`, `traits`, `metadata`, `sdk_language` and `sdk_version`, with `value`, `traits` and `metadata` stored as text.
- Local setup runs in Flagsmith-database mode with the SDK events URL `http://localhost:8000/api/`, needs 4 GB for Docker, and is meant for trying experiments, not production.
- Results refresh at most once every 5 minutes.
- Flagsmith ships fast: on Nov 23 it merged completing an experiment with a rollout decision, and on Nov 24 a Snowflake warehouse dialect ([source tree](https://github.com/Flagsmith/flagsmith/tree/main/api/experimentation)). The plan builds on the event table and the public API, not on internals.
- The Bayesian kernel is open source in the same tree (`stats.py`), so the plan can copy its prior and method exactly.

**Still unknown, resolved in hour 0:** the table name in Flagsmith-database mode; the events path and header in that mode; whether exposure events carry traits; the prior in `stats.py`; the shape of the results payload.

## Architecture

Second Opinion reads what Flagsmith already stores and never writes back, so it is safe to point at any experiment.

&#91;embedded content: architecture · Flagsmith on top, Second Opinion below\]

On the top row, an app or the simulator sends events to self-hosted Flagsmith, which stores them in the events table. On the bottom row the adapter reads that table over SQL and Flagsmith's Management API for configuration and results, the checks run, a fixed rule set decides, and the verdict goes to the CLI, an HTML report or a pull-request comment.

**Design principles**

- Read-only: only the simulator writes, and only to experiments named `so_demo_*`.
- Deterministic: the same events give the same verdict; randomness is seeded; no LLM is in the decision path.
- The database does the heavy aggregation in SQL; Python does the statistics.
- Cross-checked: our counts and numbers are compared with Flagsmith's own exposure counts and results.

**Decisions and trade-offs**

| Decision | Options | Choice and reason | Cost |
| --- | --- | --- | --- |
| Language | Python, Rust, Go | Python: numpy and scipy for statistics, the Flagsmith Python SDK for the simulator, fastest to build | Slower than Rust, which does not matter at this data size |
| Data access | Management API only, or the events table too | Both: the API for configuration and results, the table for per-identity checks the API does not expose in the docs | Coupled to the documented table columns |
| Verdict logic | LLM, or fixed rules | Fixed rules: testable, explainable, no API key | Less flexible wording |
| Test data | PostgreSQL in CI, or DuckDB fixtures | DuckDB and CSV fixtures for unit and golden tests, PostgreSQL for the integration run | SQL dialect differences, caught by the integration run |
| Interface | Single-page app, or static HTML | Static HTML report from a template, plus an optional live view if time allows | Less interactive; about 3 hours instead of about 8 (my estimate) |

**Deployment:** the official Flagsmith Compose file plus an overlay file that adds a `second-opinion` service configured by `SO_DATABASE_URL`, `FLAGSMITH_API_URL` and `FLAGSMITH_API_KEY`; the README quickstart is `docker compose run second-opinion analyze --all`.

## Data model and query design

Everything runs off the one table Flagsmith already writes; Second Opinion derives its views in SQL and stores nothing of its own.

| View | Meaning | Rule it follows |
| --- | --- | --- |
| `first` | One row per identity: first variant and first exposure time | Counted once, in the variant seen first |
| `quarantined` | Identities with exposures in more than one variant | Excluded from every variant's count |
| `conversions` | Metric events after the identity's first exposure | Events before exposure do not count |
| `segments` | Trait values read from the exposure event's `traits` | Our own; falls back to an extra `so_profile` event if exposures carry no traits |

The core query, in PostgreSQL (illustrative; WP2 verifies it against the real table):

```sql
WITH ex AS (
  SELECT identifier, value AS variant, "timestamp" AS ts
  FROM events
  WHERE environment_key = %(env)s AND event = '$flag_exposure' AND feature_name = %(feature)s
), first AS (
  SELECT identifier,
         (array_agg(variant ORDER BY ts))[1] AS variant,
         min(ts) AS t0,
         count(DISTINCT variant) AS n_variants
  FROM ex GROUP BY identifier
), arms AS (SELECT * FROM first WHERE n_variants = 1)
SELECT a.variant,
       count(*) AS n,
       count(*) FILTER (WHERE EXISTS (
         SELECT 1 FROM events e
         WHERE e.environment_key = %(env)s AND e.event = %(metric)s
           AND e.identifier = a.identifier AND e."timestamp" >= a.t0)) AS converted
FROM arms a GROUP BY a.variant;
```

ClickHouse equivalents are `argMin(value, timestamp)`, `uniqExact(value)` and `JSONExtractString(traits, 'platform')`; PostgreSQL reads a trait with `traits::jsonb ->> 'platform'`. Mean and sum metrics add `value::numeric` and per-identity totals to the same shape.

One config file per project describes what to analyse:

```yaml
source: postgres://flagsmith:password@localhost:5432/flagsmith
flagsmith:
  api_url: http://localhost:8000
  api_key_env: FLAGSMITH_API_KEY
experiments:
  checkout_button:
    environment: <environment key>
    primary: {event: purchase, aggregation: occurrence, direction: up}
    guardrails:
      - {event: refund_requested, aggregation: occurrence, direction: down, tolerance: 0.10}
    segments: [platform, plan]
    expected_split: {control: 0.5, buy_now: 0.5}
```

**Size and speed.** The seven demo scenarios come to about 100,000 event rows in total (my estimate). Check the table's indexes with `EXPLAIN` in hour 0; if the Flagsmith-database table has no index on environment, event and identifier, add one in a copy rather than touching Flagsmith's schema.

## Statistical methods

Seven checks feed one rule set; each has a stated question, method and failure rule, and every threshold is a starting value to tune by simulation, not by eye.

| ID | Check | Question | Method | Fails when |
| --- | --- | --- | --- | --- |
| C1 | Sample ratio | Was traffic split as configured? | Chi-square goodness of fit against the configured split | p < 0.001 is a blocker, p < 0.01 a warning; skipped below 100 identities |
| C2 | Primary effect | Is the lift real? | Bayesian Beta-Binomial with Flagsmith's prior, expected loss, plus a two-proportion z-test with a Newcombe interval; Welch t-test and bootstrap for mean metrics | Not a win unless chance to win is at least 95% and the frequentist p is below 0.05; disagreement is a warning |
| C3 | Guardrails | Did anything we protect get worse? | Same estimators per guardrail; posterior chance it is worse than its tolerance | A chance of 90% or more is a veto |
| C4 | Segments | Does the lift hold in every group? | Lift and interval per trait value; Benjamini-Hochberg at q = 0.10; chi-square on trait mix across arms | Credible harm in a segment with 200+ identities per arm is a veto; mix imbalance at p < 0.001 is a blocker |
| C5 | Novelty | Does the lift fade? | Lift in the first 24 hours after exposure versus 24 to 72 hours, for identities observed 72+ hours | Warning when the early lift is credible and the later one is not; veto when the later window alone is not a win |
| C6 | Sequential | Is it safe to stop now? | Mixture sequential probability ratio test (always-valid p-value) plus an expected-loss cap | Not safe: HOLD |
| C7 | Event quality | Can we trust the counts? | The lint rules below, and reconciliation with Flagsmith's exposure counts | 5%+ of conversion-like events unmatched, or counts differing by more than 1%: blocker |

**C1, sample ratio.** The statistic is the usual goodness-of-fit sum over variants:

```latex
\chi^2 = \sum_{k} \frac{(O_k - N\pi_k)^2}{N\pi_k}, \qquad \mathrm{df} = K - 1
```

Flagsmith's own example, 9,120 against 6,400 at a 50/50 split, gives a statistic of about 476.7, far below the 0.001 line.

**C2, primary effect.** Chance to win is the probability that the variant's rate exceeds control's, with each rate drawn from Beta(a0 + x, b0 + n - x); a0 and b0 are copied from Flagsmith's `stats.py` in hour 0. Expected loss is the average shortfall if we ship B and A was better:

```latex
\mathbb{E}[\mathrm{loss}_B] = \mathbb{E}\left[\max(p_A - p_B,\, 0)\right]
```

**C6, sequential.** The always-valid p-value is the running minimum of one over a mixture likelihood ratio:

```latex
\Lambda_n = \sqrt{\frac{2\sigma^2}{2\sigma^2 + n\tau^2}}\, \exp\left(\frac{n^2 \tau^2 \hat\Delta_n^2}{4\sigma^2 (2\sigma^2 + n\tau^2)}\right), \qquad p_n = \min\left(1,\ \min_{k \le n} \frac{1}{\Lambda_k}\right)
```

Here n is identities per arm, the hat-Delta is the observed difference in rates, sigma squared is the pooled variance p(1 - p), and tau squared is the prior variance of the true effect. The form follows Johari, Pekelis and Walsh (2017) on always-valid inference. I wrote it from memory of the paper, which I did not fetch, so check it against the paper and validate it with the A/A simulation before relying on it.

Flagsmith's docs say peeking does not inflate the error rate. A posterior probability is not an error-rate guarantee under repeated looks, so the calibration lab measures how often a true A/A experiment ever crosses the 95% line with daily looks. If Flagsmith's rule holds up, the README says so.

**Event lint rules (C7)**

1. Case or whitespace variants of a metric's event name, such as `Signup_Completed` against `signup_completed`, within an edit distance of 2.
2. Conversion events from identities with no prior exposure.
3. Identities exposed to more than one variant, as a share of all identities.
4. Duplicate events: same identifier, event, timestamp and value.
5. Sum or mean metric events with no numeric value.
6. Hours with zero exposures inside the experiment window.
7. Segment counts that do not add up to the arm totals.
8. Our exposure count per variant against Flagsmith's, within 1%.

**Verdict rules.** First match wins; the report lists every failed or warned check in severity order, not just the first.

| Order | Verdict (exit code) | Fires when |
| --- | --- | --- |
| 1 | INSUFFICIENT DATA (30) | Any arm has fewer than 50 identities or fewer than 5 conversions, Flagsmith's own floor |
| 2 | DON'T SHIP (20) | Any veto: sample ratio blocker, trait-mix blocker, guardrail veto, segment harm, novelty veto, or the variant is credibly worse (chance to win 5% or less) |
| 3 | HOLD (10) | No veto, but the sequential check is not safe, the C2 estimators disagree, or an event-quality blocker fired |
| 4 | SHIP (0) | C2 shows a win, C6 is safe, and no veto or blocker fired |

Other defaults: expected-loss cap of 0.1 percentage points (absolute), prior variance of the effect set from the baseline as (0.2 x baseline rate) squared, and a segment minimum of 200 identities per arm.

## Simulator and demo scenarios

The simulator plants seven known traps so every claim in the demo has ground truth, and the same scenarios double as golden tests.

| Scenario | Planted trap | Starting parameters | Flagsmith likely shows | Expected verdict | Check |
| --- | --- | --- | --- | --- | --- |
| `honest-win` | None: a real lift | 3,000 per arm; 8% to 10% | Winning | SHIP | All pass |
| `srm` | Assignment bug | 10,000 identities, configured 50/50, observed 70/30, no real effect | Sample ratio warning | DON'T SHIP | C1 |
| `hidden-harm` | Lift in one segment, harm in another | 8,000 per arm, split evenly by platform; desktop 8% to 12%, mobile 8% to 6% | Winning (9% against 8% overall) | DON'T SHIP | C4 |
| `novelty` | Lift fades after day 1 | 3,000 per arm; first 24 hours 5% against 9%, later days 3% against 3% | Winning | DON'T SHIP | C5 |
| `guardrail` | Goal up, refunds up | 3,000 per arm; purchase 8% to 10%; `refund_requested` 2% to 3% with a 10% tolerance | Winning on the goal | DON'T SHIP | C3 |
| `dirty-events` | Instrumentation bug | 15% of conversions sent as `Signup_Completed`, 2% duplicated, 5% before exposure | Understated conversion, likely inconclusive | HOLD | C7 |
| `peeking-aa` | No effect, daily looks | 20 daily looks, 500 identities per arm per look | Whether the banner ever fires is what the calibration measures | HOLD | C6 |

The parameters are my starting points. "Flagsmith likely shows" is predicted from the arithmetic: for `hidden-harm`, 9% against 8% with 8,000 per arm is a z-score of about 2.3, roughly a 99% chance to win. WP8 confirms each prediction against the real dashboard and adjusts the parameters until every scenario behaves as planned.

**How the data gets in**

- Each experiment is created through the Management API with the calls in Flagsmith's setup prompt: a flag with keyed variations, a metric, an experiment, then start.
- `honest-win` goes through the real Python SDK (`get_experiment_flag`, `track_event`, `max_buffer_items=1`) to prove the pipeline end to end.
- The other six post events straight to the events URL with chosen timestamps, because the SDK stamps events at send time and the novelty and peeking scenarios need days of history. Events may be at most 10 days old, so each scenario spans 6 days at most.
- Every identity carries traits `platform`, `plan` and `country`; the random generator is seeded, so reruns are identical.
- Everything is labelled simulated: scenario names start `so_demo_`, the README and the video say so, and the tool runs unchanged on real experiments.
- Each scenario ships a frozen CSV fixture and its expected verdict in `scenarios.yaml`; CI asserts the verdicts.

The direct-post path and header are unverified until check G9 in hour 0.

## Interfaces

One engine, three front doors: a CLI, an HTML report and a GitHub Action.

| Command | Does | Writes to Flagsmith |
| --- | --- | --- |
| `so init` | Discovers experiments and writes a starter `second-opinion.yml` | No |
| `so inspect` | Lists experiments, variants, identity counts and event names seen | No |
| `so analyze <feature>` | Runs the seven checks and prints the verdict; `--all`, `--format json`, `md` or `html` | No |
| `so report` | Renders the HTML report to a file | No |
| `so sim run <scenario>`, `so sim all` | Creates `so_demo_*` experiments and sends seeded traffic | Demo experiments only |
| `so calibrate` | Offline A/A and peeking simulation, no Flagsmith needed (stretch) | No |
| `so serve` | Serves the report with auto-refresh (stretch) | No |

Exit codes: 0 SHIP, 10 HOLD, 20 DON'T SHIP, 30 insufficient data, 2 error. A CI step fails on any code the team chooses.

The verdict card the CLI prints looks like this (illustrative values for `hidden-harm`):

```text
checkout_button   environment: Development   16,000 identities
Flagsmith:        winning, about 99% chance to win, +12.5% lift
Second Opinion:   DON'T SHIP

  VETO  segment mobile: lift -25%, interval below 0, 4,000 identities per arm
  ok    segment desktop: lift +50%
  ok    sample ratio: p = 0.74
  ok    event quality: 0.4% of events flagged
```

The JSON output carries `verdict`, `exit_code`, Flagsmith's own `chance_to_win` and `lift` for comparison, a list of `checks` (id, status, severity, message, evidence), the ordered `reasons`, the parameters used, and a hash of the input rows so a verdict can be reproduced.

**HTML report layout:** a verdict banner; a strip comparing what Flagsmith says with what Second Opinion says; one card per check with its evidence table; a per-segment lift chart; a daily lift chart; the event lint table; and a footer with parameters and the data hash.

**GitHub Action.** It wraps the CLI, writes the verdict into the job summary, comments on pull requests, and fails the job on the codes you choose.

```yaml
name: experiment-gate
on: workflow_dispatch
jobs:
  second-opinion:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: <owner>/second-opinion@v0.1.0
        with:
          config: second-opinion.yml
          experiment: checkout_button
          fail-on: dont-ship
        env:
          SO_DATABASE_URL: ${{ secrets.SO_DATABASE_URL }}
          FLAGSMITH_API_KEY: ${{ secrets.FLAGSMITH_API_KEY }}
```

A hosted runner cannot reach a laptop database, so the repository's own workflow runs the Action against the frozen fixtures (`source: csv://fixtures/hidden-harm`). That proves the gate in public CI without exposing a database.

## Repo layout, stack and packaging

One Python package, one config file and one Docker image keep the project easy for others to reuse, which is a Track 03 judging cue.

```text
second-opinion/
  pyproject.toml                      # uv project, entry point `so`
  Dockerfile
  docker-compose.second-opinion.yml   # overlay on the official Flagsmith Compose file
  action.yml                          # GitHub Action wrapper
  second_opinion/
    cli.py                            # Typer commands
    config.py                         # YAML schema and defaults
    sources/                          # postgres.py, clickhouse.py, csv.py
    flagsmith_api.py                  # Management API client, read calls only
    stats/                            # srm.py, bayes.py, freq.py, sequential.py
    checks/                           # one module per check, C1 to C7
    verdict.py                        # rule set and exit codes
    report/                           # JSON, markdown and HTML template
    sim/                              # scenarios, SDK path, direct-post path
  fixtures/                           # frozen CSV per scenario, scenarios.yaml
  tests/                              # unit, golden, integration
  docs/                               # method notes, diagram export
  .github/workflows/                  # ci.yml, experiment-gate.yml
```

| Layer | Choice | Reason |
| --- | --- | --- |
| Language | Python 3.11+ | numpy and scipy, and the Flagsmith Python SDK for the simulator |
| Packaging | uv, `pyproject.toml`, a Docker image | `pip install` and `docker run` both work |
| CLI | Typer | Subcommands and help text with little code |
| Data access | psycopg 3; `clickhouse-connect` as an optional extra; DuckDB for fixtures | PostgreSQL first, ClickHouse second, fast tests |
| HTTP | httpx | Management API calls |
| Statistics | numpy, scipy | Reference implementations to test against |
| Report | Jinja2, with charts drawn as inline SVG from Python | No JavaScript build step |
| Tests | pytest, hypothesis | Property tests for the statistics |
| Quality | ruff; mypy on `stats/` | Cheap protection where errors cost most |
| CI | GitHub Actions | Lint, unit and golden tests on every push |
| License | BSD-3-Clause | Matches Flagsmith's ingestion-server and warehouse-delivery repositories |

**Reuse features:** `so analyze --demo hidden-harm` runs on the frozen fixtures with no Flagsmith at all, so a judge can see a verdict 30 seconds after installing; `so init` writes the config from a live instance; a `v0.1.0` release tag pins what was submitted.

## Testing and validation plan

The tests have to prove two things: the statistics are right, and every verdict matches the planted truth. The percentages below are targets, not results.

| Layer | What it proves | How | Target |
| --- | --- | --- | --- |
| Unit: statistics | Each function matches a reference | Compare with scipy and statsmodels values on fixed inputs; hypothesis property tests (probabilities stay in 0 to 1, swapping arms flips the lift sign) | 90%+ line coverage on `stats/` |
| Unit: lint rules | Each rule fires on a seeded bad row and stays quiet on a clean one | Parametrised pytest | A positive and a negative test per rule |
| Golden: scenarios | The verdict for each frozen CSV matches `scenarios.yaml` | Run the CLI on fixtures in CI through DuckDB | 7 of 7 scenarios |
| Contract: Flagsmith API | Our client parses the real payloads | Recorded responses, plus one live call per endpoint in hour 0 | Every read call covered |
| Integration | The whole path works on the real stack | Compose up, bootstrap, `so sim all`, `so analyze --all`, compare with expected verdicts | One `make e2e`, run before the freeze and before submitting |
| Statistical validation | Error rates are what we claim | 2,000 seeded A/A replicates for the false SHIP rate; 20-look A/A replicates for the sequential check; 200 seeds per planted effect for detection | False SHIP at most 5%; sequential false alarm at most 5%; detection at least 90% |
| Self-validation | Our own queries are sane | Row counts reconciled with Flagsmith; null counts on `identifier`, `value` and `timestamp`; rates inside 0 to 1; no empty hours; segments summing to totals | Runs on every analysis; a failure is a C7 blocker |
| Performance | The speed goal | Time `so analyze` on 50,000 generated identities | Under 10 seconds, measured |
| Demo readiness | A stranger can reproduce it | Fresh clone in a clean container, README only, timed | First verdict within 10 minutes |

**Acceptance criteria**

- All seven scenarios return the expected verdict.
- On 2,000 A/A replicates the false SHIP rate is at most 5%.
- A fresh clone reaches its first verdict in 10 minutes or less.
- `so analyze --demo hidden-harm` works with no Flagsmith running.

Coverage goals are 90% on `stats/` and 80% overall; templates are not worth chasing. Any target that fails is reported as measured in the README, not quietly relaxed.

## Build schedule and cut order

Planned work is 54 hours against about 57 productive hours between now (Nov 25, 5 PM IST) and the Nov 29 6 PM submission target, which leaves 3 hours of slack, so the cut order is part of the plan. The 57 is 97 hours, minus 28 for sleep (7 hours for 4 nights) and about 12 for meals and breaks.

| ID | Work package | Hours | Depends on | Done when |
| --- | --- | --- | --- | --- |
| WP0 | Recon: hour-0 checks G1 to G9, read `stats.py` | 3 | None | The go/no-go table is green or a decision is made |
| WP1 | Scaffold: uv project, CLI skeleton, Docker overlay, CI | 2 | WP0 | `so --help` works and CI is green |
| WP2 | Source adapters, canonical queries, fixture loader | 4 | WP0 | Arm counts match Flagsmith's exposures panel |
| WP3 | Statistics core: SRM, Bayesian, expected loss, frequentist | 6 | WP2 | Matches references; property tests pass |
| WP4 | Guardrails, segments, trait-mix balance | 5 | WP3 | `hidden-harm` is flagged |
| WP5 | Novelty and sequential checks | 4 | WP3 | `novelty` is flagged; A/A false alarm is measured |
| WP6 | Event lint and self-validation | 3 | WP2 | `dirty-events` is flagged |
| WP7 | Verdict engine, JSON and markdown output, exit codes | 3 | WP3 to WP6 | 7 of 7 verdicts on fixtures |
| WP8 | Simulator, seven scenarios, API creation, frozen fixtures | 7 | WP0 | Each scenario behaves as predicted on the live dashboard |
| WP9 | HTML report | 3 | WP7 | The report opens for every scenario |
| WP10 | CLI polish, `--demo` mode, GitHub Action | 3 | WP7 | The Action passes on fixtures in CI |
| WP12 | Tests and validation beyond unit tests | 4 | WP7 | Validation targets met or reported as measured |
| WP13 | README, method notes, diagram export | 3 | WP9 | A stranger completes the quickstart |
| WP14 | Demo video | 4 | WP13 | Uploaded, under 3 minutes |
| WP11 (stretch) | Offline A/A and peeking calibration lab | 4 | WP5 | A chart in the README |

The 14 core packages total 54 hours; WP11 is the stretch item, started only if you are ahead by Nov 28 noon.

| Day | Hours | Work |
| --- | --- | --- |
| Nov 25, 5 to 11:30 PM | 6 | WP0, WP1, first hour of WP2 |
| Nov 26 | 13 | Rest of WP2, WP3, most of WP4 |
| Nov 27 | 13 | Rest of WP4, WP5, WP6, WP7, start of WP8 |
| Nov 28 | 13 | Rest of WP8, WP9, WP10, part of WP12; build freeze at 10 PM |
| Nov 29 | 9 | Rest of WP12, WP13, WP14; submit by 6 PM |

&#91;embedded content: schedule · work windows, freeze and deadline\]

The build freeze on Nov 28 at 10 PM IST leaves Nov 29 for the README, the video and an early submission.

**Cut order if you fall behind**

1. WP11 stays out.
2. The GitHub Action keeps only the job summary, with no pull-request comment.
3. Drop the `srm` and `peeking-aa` scenarios, leaving five.
4. Replace the HTML report with markdown output.
5. Never cut the verdict engine, `hidden-harm`, `guardrail`, the README or the video.

**If teammates join** (teams of up to 4; every member must register): hand WP8, WP9 and WP10 to others, and keep WP3 to WP7 with one owner so the statistics stay consistent.

## Decisions, risks and fallbacks

**ADR-1: read the events table directly, not only the results API.** Status: proposed. Date: Nov 25, 2026. Decider: you.

**Context:** Flagsmith's results API returns aggregated numbers, while the segment, novelty, sequential and lint checks need per-identity rows. The table's columns are documented for bring-your-own warehouses, but Experimentation is in beta and Flagsmith merged changes on Nov 23 and Nov 24.

| Option | Complexity | What it allows | Main risk |
| --- | --- | --- | --- |
| A. Results API only | Low | A cross-check of Flagsmith's own numbers | The per-identity checks are impossible |
| B. Events table only | Medium | Every per-identity check | No configured split and no Flagsmith numbers to compare with |
| C. Both | Medium | Everything | Two integration points to keep in sync |

**Decision:** option C. The API supplies configuration, the configured split and Flagsmith's own results; the table supplies everything per identity.

**Consequences:** the whole check list becomes possible and every verdict can show Flagsmith's number beside ours. It also ties the project to documented column names and to the table's location in Flagsmith-database mode, which stays unknown until hour 0.

**Action items**

- [ ] Locate the events table in Flagsmith-database mode (gate G5).
- [ ] Pin the Flagsmith image tag in the Compose overlay.
- [ ] Add a startup schema check that stops with a clear message when columns are missing.

**Risks**

| Risk | Likelihood | Impact | Mitigation | Fallback |
| --- | --- | --- | --- | --- |
| The events table is hard to find or changes | Medium | High | Gate G5 in hour 0; startup schema check; CSV adapter | Simulator writes to your own PostgreSQL table with the documented schema |
| Exposure events carry no traits | Medium | Medium | Gate G6 | Send an extra `so_profile` event with traits |
| Flagsmith ships overlapping features during the event | Medium | Medium | Lead with the verdict and vetoes; pin a snapshot of the docs | Reposition around event lint and calibration |
| Statistical mistakes | Medium | High | Reference tests, property tests, A/A validation | Drop a failing check rather than ship it unvalidated |
| Scope: 54 of about 57 hours | High | High | The cut order in the schedule | Five scenarios and markdown output |
| Judges discount simulated data | Medium | Medium | A real SDK path in `honest-win`; the tool runs on any experiment; `--demo` on fixtures | Add a live run on a real app if you have one |
| Local stack trouble (4 GB, ports) | Low | High | Gate G1 first | A second machine or a smaller scenario set |
| The 5-minute results refresh slows comparison | High | Low | Create all experiments first, send traffic, then refresh once each | Compare with Flagsmith on three scenarios only |
| Overclaiming, for example about peeking | Medium | High | Measure first; say "not documented", not "missing" | Remove the claim |

**Decision gate:** if gates G5 and G9 are still red at noon IST on Nov 26, stop trying to read Flagsmith's own table. Keep the project: the simulator writes to your own PostgreSQL table with the documented schema, `source: postgres` points at it, and the Flagsmith dashboard comparison becomes optional. The statistics code in WP3 to WP7 is unchanged either way.

## README, demo video and submission checklist

The video has to show the problem, what you built and how Flagsmith fits in; the README has to let a stranger reproduce it.

**README checklist**

- [ ] One-line pitch and a screenshot of the verdict card.
- [ ] A 30-second demo: install, then `so analyze --demo hidden-harm`.
- [ ] Quickstart with Flagsmith: the Compose overlay, `so init`, `so analyze`.
- [ ] How Flagsmith is used, as the rules require: Management API, events table, SDK, self-hosted Compose.
- [ ] The seven checks in one table, linked to the method notes.
- [ ] Measured validation results, with real numbers only after the runs.
- [ ] Limits: simulated demo data, a beta Flagsmith, what is not checked.
- [ ] License and how to contribute.

**Demo video script** (the page names no length limit; this keeps it under 3 minutes)

| Time | Scene | On screen | Says |
| --- | --- | --- | --- |
| 0:00 to 0:20 | The problem | Flagsmith dashboard with a variant marked winning | Flagsmith says ship; should we? |
| 0:20 to 0:45 | What it is | The architecture diagram | Read-only, runs on self-hosted Flagsmith, seven checks, fixed rules |
| 0:45 to 1:30 | Two catches | CLI on `hidden-harm`, then on `guardrail` | Mobile users are harmed; refunds rose past the tolerance |
| 1:30 to 2:00 | A silent bug | `dirty-events`: lint report | Events with the wrong name case were ignored |
| 2:00 to 2:30 | Proof | CI gate failing with exit code 20; validation numbers | The gate stops the deploy; this is how often it is wrong |
| 2:30 to 3:00 | Reuse | `pip install`, `--demo`, the Action, the license | Anyone can run it on their own experiments |

**Submission checklist**

- [ ] Every team member is registered on the event page.
- [ ] A public GitHub repository with visible commit history, a README with setup steps and how you used Flagsmith, and the demo video link.
- [ ] A `v0.1.0` tag, and the fresh-clone test has passed.
- [ ] No secrets in the repository or the video; the demo uses the local default credentials.
- [ ] Starred the Flagsmith repository for the AirPods draw.
- [ ] Submitted by Nov 29, 6:00 PM IST, two hours before the 8:00 PM IST deadline.
- [ ] You can explain every part of the code; AI tools are allowed but you must understand what you built.

## Hour-0 go/no-go checklist and sources

Nine checks decide whether the plan runs as written; do them before any project code, in this order. Service names in the Compose file may differ, so run `docker compose ps` first.

| Gate | Check | Pass looks like | If it fails |
| --- | --- | --- | --- |
| G1 | Download the official Compose file, `docker compose up -d`, then `curl localhost:8000/health/liveness/` | 200, and the one-off `migrate-db` service exited 0 | Free ports 8000 and 8001; give Docker 4 GB |
| G2 | Run Flagsmith's local setup prompt; `flagsmith auth status` | The CLI is authenticated | Do the steps by hand with the API calls in the prompt |
| G3 | Create a flag with two keyed variations, a metric and an experiment, then start it | The experiment is running | Ask in the Flagsmith Discord; remember only one active experiment per feature |
| G4 | Send events with the Python SDK (6.3.0+, `max_buffer_items=1`) to `http://localhost:8000/api/` | Exposures appear in the dashboard | Check the events URL and SDK version |
| G5 | Find the events table: `psql` in the Postgres service, `\dt`, then `\d <table>` | A table with the documented columns | Use the CSV adapter; apply the decision gate |
| G6 | Read an exposure row | `traits` is non-null JSON | Plan the `so_profile` event |
| G7 | Call the results API, refresh, note the payload shape | JSON with lift, interval and chance to win | Treat the cross-check as optional |
| G8 | Read `api/experimentation/stats.py` | The prior and method are known | Use Beta(1, 1) and label it assumed |
| G9 | Post a back-dated event straight to the events URL | Accepted and visible | Use the SDK only and shorten scenarios to SDK timing |

**Sources** (pages opened on Nov 25, 2026)

- Event: [overview](https://www.wemakedevs.org/hackathons/flagsmith) and [rules](https://www.wemakedevs.org/hackathons/flagsmith/rules)
- Flagsmith docs: [statistics](https://docs.flagsmith.com/experimentation/statistics), [run an experiment](https://docs.flagsmith.com/experimentation/run-an-experiment), [analyse an experiment](https://docs.flagsmith.com/experimentation/analyse-an-experiment), [create metrics](https://docs.flagsmith.com/experimentation/create-metrics), [connect PostgreSQL](https://docs.flagsmith.com/experimentation/connect-postgresql), [set up with a coding agent](https://docs.flagsmith.com/experimentation/set-up-with-a-coding-agent), [run locally with a coding agent](https://docs.flagsmith.com/getting-started/run-locally-with-a-coding-agent), [Docker hosting guide](https://docs.flagsmith.com/deployment-self-hosting/hosting-guides/docker), [platform architecture](https://docs.flagsmith.com/flagsmith-concepts/platform-architecture), [MCP server](https://docs.flagsmith.com/integrating-with-flagsmith/mcp-server)
- Flagsmith source: [ingestion-server](https://github.com/Flagsmith/ingestion-server), [warehouse-delivery](https://github.com/Flagsmith/warehouse-delivery), [api/experimentation](https://github.com/Flagsmith/flagsmith/tree/main/api/experimentation)
- Not fetched: the Johari, Pekelis and Walsh (2017) paper on always-valid inference, cited from memory
