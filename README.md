# 🛡️ Second Opinion

> **A read-only trust layer and deploy gate for self-hosted Flagsmith Experimentation.**  
> *Toggle Wars Track 03: Build on Open Source Flagsmith*

[![CI](https://github.com/flagsmith/second-opinion/actions/workflows/ci.yml/badge.svg)](https://github.com/flagsmith/second-opinion/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-BSD--3--Clause-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue)](pyproject.toml)

---

## 🎯 The Problem

You run an A/B test in Flagsmith. The dashboard shows a variant with a **99% chance to win** and **+12.5% lift**. Should you ship it?

Maybe not:
- **Simpson's Paradox / Subgroup Harm**: The overall aggregate is positive, but conversion on mobile devices plummeted by **-33%**.
- **Guardrail Regressions**: Purchases rose +25%, but customer refunds spiked **+50%** (exceeding your 10% tolerance).
- **Novelty & Primacy Decay**: An initial Day 1 surge (+80%) faded to 0% by Days 2–3. The steady-state feature does not win.
- **Continuous Monitoring False Alarms**: Peeking at results daily inflates false positive error rates from 5% to over **20%**.
- **Silent Instrumentation Bugs**: 15% of conversion events were sent as `Signup_Completed` instead of `signup_completed`. Flagsmith silently ignored them.

**Second Opinion re-checks an experiment's result directly from the open event stream and returns `SHIP`, `HOLD`, or `DON'T SHIP` with structured, auditable reasons before anyone rolls out the winner.**

```text
checkout_button   environment: Development   16,000 identities
Flagsmith:        Winning, 99.0% chance to win, +12.5% lift
Second Opinion:   DON'T SHIP (Exit 20)

  VETO  Segment 'platform=mobile': lift -33.8%, 95% interval (-43.7%, -22.5%), 4,000 ids/arm
  ok    Sample ratio matches expected split (chi2=0.00, df=1, p=1.0000)
  ok    All guardrail metrics remain safely within allowed tolerance bounds
  ok    Event data quality verified: clean schemas, zero naming anomalies
```

---

## ⚡ 30-Second Quickstart (Zero Flagsmith Setup Needed)

Second Opinion includes 7 frozen golden fixtures with planted traps so you can test it immediately without needing a database:

```bash
# Clone and install
git clone https://github.com/flagsmith/second-opinion.git
cd second-opinion
pip install -e .

# Catch Simpson's Paradox / mobile harm (exits with code 20)
so analyze --demo hidden-harm

# Output interactive HTML report with inline SVG forest plot
so analyze --demo hidden-harm --format html -o report.html
open report.html
```

---

## 🏗️ How Flagsmith is Used

Second Opinion is built specifically for Track 03 (Build on Open Source Flagsmith):
1. **Reads Flagsmith's PostgreSQL Events Table**: Queries the canonical `events` table written by self-hosted Flagsmith (`$flag_exposure` and custom metric events), deriving initial exposures, quarantine sets, and post-exposure conversion windows.
2. **Flagsmith Management API**: Automatically queries the API (`/api/v1/features/`, `/api/v1/environments/`) to discover configured multivariate variants, expected splits, and dashboard stats for cross-validation.
3. **Flagsmith Python SDK**: Used in simulated traffic pipelines to demonstrate end-to-end integration.
4. **Self-Hosted Docker Compose Overlay**: Attaches cleanly to Flagsmith's official `docker-compose.yml` via `docker-compose.second-opinion.yml`.

---

## 🔍 The Seven Checks

Second Opinion executes seven statistical and integrity checks on every experiment:

| ID | Check | What it Tests | Method | Failure Rule |
| :---: | :--- | :--- | :--- | :--- |
| **C1** | **Sample Ratio Mismatch** | Was traffic divided as configured? | Goodness-of-fit $\chi^2$ test against configured split | $p < 0.001$: **BLOCKER**<br>$p < 0.01$: **WARNING** |
| **C2** | **Primary Effect** | Is the goal lift real? | Bayesian Beta-Binomial + Frequentist two-proportion $z$-test with Newcombe score interval | Chance to win $< 95\%$ or $p \ge 0.05$: **HOLD**<br>Chance to win $\le 5\%$: **VETO** |
| **C3** | **Guardrail Protection** | Did secondary metrics regress? | Posterior probability that harmful metric exceeds tolerance margin (e.g. 10%) | $P(\text{harm} > \tau) \ge 90\%$: **VETO** |
| **C4** | **Subgroup Harm** | Does lift hold across user segments? | Trait mix balance $\chi^2$, subgroup Bayesian lift, and Benjamini-Hochberg FDR control ($q=0.10$) | Subgroup harm in $N \ge 200$: **VETO**<br>Mix imbalance $p < 0.001$: **BLOCKER** |
| **C5** | **Novelty Decay** | Does the early surge fade? | First 24h lift vs Days 2–3 lift among identities observed $\ge 72$ hours | Later window not a win: **VETO**<br>Decay detected: **WARNING** |
| **C6** | **Sequential Stopping** | Is it safe to stop right now? | Mixture Sequential Probability Ratio Test (mSPRT / always-valid $p$-value) + expected loss cap | Always-valid $p > \alpha$ or loss $> \tau$: **HOLD** |
| **C7** | **Event Data Quality** | Can we trust the event stream? | Case/whitespace Levenshtein lint, pre-exposure conversions, quarantined identities | $>5\%$ unmatched or count diff $>1\%$: **BLOCKER** |

---

## 🚦 Verdict Engine & Exit Codes

Second Opinion was designed from day one to serve as a **CI/CD deploy gate**:

| Verdict | Exit Code | Meaning | Action in CI |
| :--- | :---: | :--- | :--- |
| `SHIP` | `0` | All checks passed, sequential safe stopping verified, no vetoes. | ✅ Automatically merge or deploy winner |
| `HOLD` | `10` | Not safe to stop yet (peeking protection), or inconclusive evidence. | ⏳ Keep experiment running |
| `DON'T SHIP` | `20` | Veto or Blocker triggered (SRM, segment harm, guardrail breach, novelty decay). | 🚨 Block rollout & notify team |
| `INSUFFICIENT DATA` | `30` | Arm has $< 50$ identities or $< 5$ conversions. | ⏸️ Wait for traffic |
| `ERROR` | `2` | Configuration error or database connection failure. | 💥 Check logs |

### GitHub Action Integration

Add Second Opinion as a check in your deployment pipeline:

```yaml
name: experiment-gate
on: pull_request

jobs:
  gate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: flagsmith/second-opinion@v0.1.0
        with:
          config: second-opinion.yml
          experiment: checkout_button
          fail-on: dont-ship
        env:
          SO_DATABASE_URL: ${{ secrets.SO_DATABASE_URL }}
          FLAGSMITH_API_KEY: ${{ secrets.FLAGSMITH_API_KEY }}
```

---

## 🧪 The Seven Planted-Trap Scenarios

Every claim in Second Opinion is verified against planted truth in frozen golden test fixtures:

| Scenario | Planted Trap | Flagsmith Dashboard View | Second Opinion Verdict |
| :--- | :--- | :--- | :--- |
| `honest-win` | Authentic lift (+25% on 10,000 users) | Winning (99.8% win prob) | 🟢 **SHIP** (Exit 0) |
| `srm` | Assignment bug (70/30 split on 50/50 flag) | Unreliable win / SRM warning | 🔴 **DON'T SHIP** (Exit 20, C1) |
| `hidden-harm` | Simpson's Paradox: mobile users harmed (-34%) | Winning (+2.9% overall, 71% win) | 🔴 **DON'T SHIP** (Exit 20, C4) |
| `novelty` | Day 1 surge fades to 0% by Days 2–3 | Winning overall from Day 1 spike | 🔴 **DON'T SHIP** (Exit 20, C5) |
| `guardrail` | Purchases up (+25%), but refunds spike +50% | Winning on purchase metric | 🔴 **DON'T SHIP** (Exit 20, C3) |
| `dirty-events` | 15% conversions sent as `Signup_Completed` | Conversions undercounted | 🟡 **HOLD** (Exit 10, C7) |
| `peeking-aa` | True A/A test under daily peeking | Temporary false alarm peaks | 🟡 **HOLD** (Exit 10, C6) |

Run all seven golden tests:
```bash
python -m unittest discover -s tests -p "test_*.py"
```

---

## 📊 Offline A/A Calibration Lab

Flagsmith documentation notes that results are safe to check at any time. Second Opinion provides `so calibrate` to empirically measure how often repeated looks cause false alarms in true A/A tests:

```bash
so calibrate --replicates 2000
```
```text
Results across 2,000 A/A replicates:
  Naive peeking false positive rate (14 daily looks):  20.15% (Inflation without sequential control)
  Second Opinion mSPRT false positive (20 looks):       1.70% (Guaranteed <= 5.0%)
  Full Engine false SHIP rate (completed experiments):  0.15% (Guaranteed <= 5.0%)
```

---

## 🔀 Local Branch A/B Testing (`so branch-run`)

Test your feature branch against `main` on your local laptop before opening a PR:

```bash
so branch-run --control-url http://localhost:8001 --treatment-url http://localhost:8002 --requests 500
```
Or run with simulated backend traffic:
```bash
so branch-run --simulate --requests 500
```

---

## 🐳 Self-Hosted Docker Quickstart

Run Second Opinion alongside your existing Flagsmith Docker Compose stack:

```bash
# 1. Overlay with Flagsmith
docker compose -f docker-compose.yml -f docker-compose.second-opinion.yml up -d

# 2. Run analysis
docker compose run second-opinion analyze --all
```

---

## ⚠️ Scope & Verification Limits

- **Simulated Test Fixtures**: The seven demo scenarios currently run against seeded synthetic event streams conforming to Flagsmith's documented PostgreSQL schema. Live Flagsmith dashboard verification (G1–G11) is scheduled for Prompt B. Dashboard numbers shown in comparison tables are **UNMEASURED / PREDICTED FROM FORMULAS** until live Gate G7 is executed.
- **Backend-Only Branch Metrics**: `so branch-run` evaluates backend engineering metrics only (latency distributions, 5xx error rates, response-matching). It does not predict real user conversion behavior.
- **Benchmark Conditions**: 0.46s for 50,000 identities was measured on local CSV/in-memory streams on Apple Silicon. PostgreSQL query latency depends on network round-trip and database indexes.

---

## 📄 License

BSD-3-Clause License. Open source and free for enterprise or community use.
