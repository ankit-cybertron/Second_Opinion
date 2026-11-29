# Second Opinion

> **A read-only trust layer and deploy gate for self-hosted Flagsmith Experimentation.**  
> *Toggle Wars Track 03: Build on Open Source Flagsmith*

[![CI](https://github.com/ankit-cybertron/Second_Opinion/actions/workflows/ci.yml/badge.svg)](https://github.com/ankit-cybertron/Second_Opinion/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-BSD--3--Clause-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue)](pyproject.toml)

---

## The One-Line Pitch

**For teams running Flagsmith Experimentation who ship when the dashboard says 95%, Second Opinion is a read-only verdict gate that, unlike the dashboard alone or ad-hoc notebooks, checks sample ratio, guardrails, segment harm, novelty and peeking, and returns a CI exit code.**

---

## Architecture Diagram

```mermaid
flowchart TD
    subgraph Flagsmith["Self-Hosted Flagsmith"]
        Flags["Multivariate Flags (Control vs Treatment)"]
        SDK["Flagsmith SDKs (Client & Server)"]
        Flags --> SDK
        SDK -->|"Emits exposures & events"| PG[("PostgreSQL\n(experimentation_sdkexperimentationevent)")]
    end

    subgraph SecondOpinion["Second Opinion Trust Layer (Read-Only)"]
        API_Client["Flagsmith API Client\n(Reads configs & baselines)"]
        PG_Reader["PostgreSQL Reader\n(Direct read-only event stream)"]
        
        Engine{"Statistical Engine\n(7 Verification Checks)"}
        
        API_Client --> Engine
        PG_Reader --> Engine
        
        C1["C1: Sample Ratio (Chi-Square)"]
        C2["C2: Primary Effect (Delta Method & Bayes)"]
        C3["C3: Guardrails (Tolerance Loss)"]
        C4["C4: Subgroups (Simpson's Paradox)"]
        C5["C5: Novelty Effect (Decay Tracking)"]
        C6["C6: Peeking (mSPRT Always-Valid)"]
        C7["C7: Data Hygiene (Event Linter)"]
        
        Engine --- C1
        Engine --- C2
        Engine --- C3
        Engine --- C4
        Engine --- C5
        Engine --- C6
        Engine --- C7
    end

    subgraph CICD["Deployment Pipeline (CI/CD)"]
        Engine -->|"Exit 0"| SHIP["🟢 SHIP: Merge PR / Rollout Winner"]
        Engine -->|"Exit 10"| HOLD["🟡 HOLD: Continue Experimentation"]
        Engine -->|"Exit 20"| VETO["🔴 DON'T SHIP: Block Deploy & Alert"]
    end
```

---

## The Verdict Card

When evaluated on an experiment where aggregate conversions rise but mobile users suffer severe regressions:

```text
checkout_button   environment: Development   24,000 identities
Flagsmith:        Winning, 99.7% chance to win, +13.3% lift
Second Opinion:   DON'T SHIP (Exit 20)

  VETO  VETO: Credible harm detected in subgroup: Segment 'platform=mobile': lift -16.2%, 95% interval (-26.4%, -4.5%), 6000 identities/arm
  info  Variant 'treatment' not safe to stop (mSPRT p=0.0716 > 0.05).
  ok    Sample ratio matches expected split (chi2=0.00, df=1, p=1.0000).
  ok    Second Opinion's Bayesian estimate: chance to win 99.8%, frequentist p=0.0030, lift +13.3%.
  ok    No guardrail metrics configured.
  ok    Event data quality verified: clean schemas, zero naming anomalies, high integrity.
```

---

## Setup Steps & Installation Guide

Second Opinion provides two setup options: **Zero-Dependency Quickstart** (evaluate immediately in 15 seconds) or **Self-Hosted Docker Compose** (attach directly to Flagsmith).

### Path A: 30-Second Quickstart (Zero Flagsmith Setup Needed)
Second Opinion includes 7 frozen golden fixtures with planted traps so you can test it immediately without needing a database:

```bash
# 1. Clone the repository
git clone https://github.com/ankit-cybertron/Second_Opinion.git
cd Second_Opinion

# 2. Install in editable mode
pip install -e .

# 3. Catch Simpson's Paradox / mobile harm (exits with code 20)
so analyze --demo hidden-harm

# 4. Output an interactive HTML report with inline SVG forest plot
so analyze --demo hidden-harm --format html -o report.html
open report.html
```

### Path B: Self-Hosted Docker Compose Integration
Attaches directly to your self-hosted Flagsmith stack as a non-invasive trust layer (the tool only reads):

```bash
# 1. Start Flagsmith with the Second Opinion overlay
docker compose -f docker-compose.flagsmith.yml -f docker-compose.second-opinion.yml up -d

# 2. Generate configuration
so init

# 3. Run automated analysis on all active experiments
docker compose -f docker-compose.flagsmith.yml -f docker-compose.second-opinion.yml run second-opinion analyze --all
```

---

## Three Traps Caught: Dashboard View vs. Second Opinion

Here is what happens when experiments with real-world flaws are evaluated by Flagsmith's delta method alone versus Second Opinion:

| Experiment Trap | Flagsmith Dashboard (Delta Method) | Second Opinion Trust Layer | Verdict & Action |
| :--- | :--- | :--- | :--- |
| **1. Subgroup Harm (`hidden-harm`)**<br>*Simpson's Paradox* | **Winning, 99.7% chance to win**, **+13.3% lift**.<br>The dashboard looks green and invites rollout. | **VETO (C4)**: Segment `platform=mobile` shows a credible **-16.2%** drop (95% CI: `[-26.4%, -4.5%]`) across 6,000 users/arm. | 🔴 **`DON'T SHIP` (Exit 20)**<br>Protects mobile revenue from aggregate illusion. |
| **2. Guardrail Regression (`guardrail`)**<br>*Unintended side effect* | **Winning, 99.5% chance to win**, **+26.0% lift** on purchases. | **VETO (C3)**: Refund requests spiked **+81.8%**; posterior probability of harm $> 10\%$ is **99.9%**. | 🔴 **`DON'T SHIP` (Exit 20)**<br>Halts rollouts that increase churn or cost. |
| **3. Continuous Peeking (`peeking-aa`)**<br>*Premature false wins* | **Claims 95%+ win** intermittently during daily checks.<br>*(FAQ claims checking often does not inflate error rate)* | **HOLD (C6)**: Johari et al. mSPRT always-valid $p$-value ($p=1.000$) prevents false stops. | 🟡 **`HOLD` (Exit 10)**<br>Suppresses the about 19-20% (varies slightly with Python version) naive false win rate. |

---

## How Flagsmith Was Incorporated

Second Opinion is purpose-built to sit natively on top of self-hosted Flagsmith, mapping directly to Flagsmith's four experimentation rounds:

```text
  Round 01: Create Flag       Round 02: Pick Metric        Round 03: Split Traffic      Round 04: Ship Winner
┌─────────────────────────┐  ┌─────────────────────────┐  ┌─────────────────────────┐  ┌─────────────────────────┐
│ Flagsmith API:          │  │ PostgreSQL Events:      │  │ Exposure Tracking:      │  │ CI/CD Deploy Gate:      │
│ GET /features/          │─►│ Direct read of          │─►│ $flag_exposure audits   │─►│ 7 Statistical Checks    │
│ Discovers variants &    │  │ primary conversion &    │  │ verifies traffic ratio  │  │ Exit 20: DON'T SHIP     │
│ baseline controls       │  │ guardrail metric tables │  │ split without bias      │  │ Exit 0:  SHIP WINNER    │
└─────────────────────────┘  └─────────────────────────┘  └─────────────────────────┘  └─────────────────────────┘
```

1. **Multivariate Flags (Round 1)**: Second Opinion connects to the Flagsmith Management API (`GET /api/v1/environments/<key>/features/`) to discover active flags, multivariate variations (control vs. treatment), and baseline keys.
2. **Success Metrics & Events (Round 2)**: Reads the PostgreSQL event table (`experimentation_sdkexperimentationevent`) populated by Flagsmith SDKs. It tracks both primary conversion events (e.g., `purchase`) and secondary guardrails (e.g., `refund_requested`).
3. **Traffic Splitting & Exposures (Round 3)**: Audits `$flag_exposure` events emitted by Flagsmith's SDKs, checking for Sample Ratio Mismatch (SRM) to ensure the 50/50 or custom split was executed without tracking bias.
4. **Experiment Results & CI Deploy Gate (Round 4)**: Flagsmith computes delta-method Bayesian win probabilities. Second Opinion replicates this calculation to $< 10^{-6}$, and then runs 7 automated integrity checks (subgroup harm, peeking, guardrails, novelty) to output a definitive CI exit code (`Exit 20 VETO` or `Exit 0 SHIP`).

---

## How the Demo Data Was Made

All seven demo scenarios were verified against a live, self-hosted Flagsmith instance:
- **Experiment Creation**: Experiments and multivariate options were created via Flagsmith's REST API (`/api/v1/projects/{id}/features/` and `/api/v1/environments/{key}/experiments/`).
- **Event Ingestion**: Real `$flag_exposure` and conversion events conforming to Flagsmith's schema were ingested into PostgreSQL table `experimentation_sdkexperimentationevent`.
- **Results Computation**: Results were computed by Flagsmith's own task processor functions (`compute_experiment_results`), with `started_at` set earlier in the local database to include all ingested event windows.
- **Verification**: Flagsmith's live results endpoint (`GET /api/v1/environments/{key}/experiments/{id}/results/`) was queried and confirmed to match Second Opinion's delta-method replica within $|\Delta| \le 1.11 \times 10^{-16} < 10^{-6}$ across all scenarios.

---

## The Seven Checks

Second Opinion executes seven statistical and integrity checks on every experiment:

| ID | Check | What it Tests | Method | Failure Rule |
| :---: | :--- | :--- | :--- | :--- |
| **C1** | **Sample Ratio Mismatch** | Was traffic divided as configured? | Goodness-of-fit $\chi^2$ test against configured split | $p < 0.001$: **BLOCKER**<br>$p < 0.01$: **WARNING** |
| **C2** | **Primary Effect** | Is the goal lift real? | Bayesian Beta-Binomial + Frequentist two-proportion $z$-test with Newcombe score interval | Chance to win $< 95\%$ or $p \ge 0.05$: **HOLD**<br>Chance to win $\le 5\%$: **VETO** |
| **C3** | **Guardrail Protection** | Did secondary metrics regress? | Posterior probability that harmful metric exceeds tolerance margin (e.g. 10%) | $P(\text{harm} > \tau) \ge 90\%$: **VETO** |
| **C4** | **Subgroup Harm** | Does lift hold across user segments? | Trait mix balance $\chi^2$, subgroup Bayesian lift, and Benjamini-Hochberg FDR control ($q=0.10$) | Subgroup harm in $N \ge 200$: **VETO**<br>Mix imbalance $p < 0.001$: **BLOCKER** |
| **C5** | **Novelty Decay** | Does the early surge fade? | First 24h lift vs Days 2–3 lift among identities observed $\ge 72$ hours | Later window not a win: **VETO**<br>Decay detected: **WARNING** |
| **C6** | **Sequential Stopping** | Is it safe to stop right now? | Mixture Sequential Probability Ratio Test (mSPRT / always-valid $p$-value) + expected loss cap | Always-valid $p > \alpha$ or loss $> \tau$: **HOLD** |
| **C7** | **Event Data Quality** | Can we trust the event stream? | Case/whitespace Levenshtein lint, pre-exposure conversions, quarantined identities | $>5\%$ unmatched or count diff $>1\%$: **HOLD** |

---

## Verdict Engine & CI/CD Exit Codes

Second Opinion was designed from day one to serve as a **CI/CD deploy gate**:

| Verdict | Exit Code | Meaning | Action in CI |
| :--- | :---: | :--- | :--- |
| `SHIP` | `0` | All checks passed, sequential safe stopping verified, no vetoes. | 🟢 Automatically merge or deploy winner |
| `HOLD` | `10` | Not safe to stop yet (peeking protection), or event quality issue. | 🟡 Keep experiment running |
| `DON'T SHIP` | `20` | Veto or Blocker triggered (SRM, segment harm, guardrail breach, novelty decay). | 🔴 Block rollout & notify team |
| `INSUFFICIENT DATA` | `30` | Arm has $< 50$ identities or $< 5$ conversions. | 🟡 Wait for traffic |
| `ERROR` | `2` | Configuration error or database connection failure. | 🔴 Check logs |

### GitHub Action Integration

Add Second Opinion as an automated gate in your deployment pipeline:

```yaml
name: experiment-gate
on: pull_request

jobs:
  gate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: ./
        with:
          experiment: checkout_button
          fail-on: dont-ship
        env:
          SO_DATABASE_URL: ${{ secrets.SO_DATABASE_URL }}
```

---

## The Seven Planted-Trap Scenarios

Every claim is backed by reproducible test runs on golden fixtures:

| Scenario | Planted Trap | Flagsmith Replica View | Second Opinion Verdict | Exit Code |
| :--- | :--- | :--- | :--- | :---: |
| `honest-win` | Authentic lift (8% $\to$ 10%, 16k users) | Winning (100.0% win prob, +29.9% lift) | 🟢 **SHIP** | `0` |
| `srm` | Assignment bug (70/30 split on 50/50 flag) | Unreliable split ($p < 10^{-15}$) | 🔴 **DON'T SHIP** (C1) | `20` |
| `hidden-harm` | Simpson's Paradox: mobile harmed (-16.2%) | Winning (99.7% win prob, +13.3% lift) | 🔴 **DON'T SHIP** (C4) | `20` |
| `novelty` | Day 1 surge (+82.7%) collapses by Days 2–3 | Winning overall from Day 1 spike | 🔴 **DON'T SHIP** (C5) | `20` |
| `guardrail` | Purchases up (+26.0%), but refunds spike +81.8% | Winning on purchase metric (99.5% win) | 🔴 **DON'T SHIP** (C3) | `20` |
| `dirty-events` | 15% conversions sent as `Signup_Completed` | Instrumentation case defect | 🟡 **HOLD** (C7) | `10` |
| `peeking-aa` | True A/A test under daily peeking | False win spikes at early looks | 🟡 **HOLD** (C6) | `10` |

Run all seven golden tests:
```bash
python -m pytest tests/test_scenarios_golden.py -v
```

---

## Empirical Statistical Validation

From `scripts/validate.py` (2,000 A/A Monte Carlo simulations):

```text
Results across 2,000 A/A replicates:
  Naive peeking false win rate (14 daily looks):  19.60% (Severe false positive inflation)
  Second Opinion mSPRT false alarm rate (20 looks): 1.80% (Strictly <= 5.0%)
  Full Engine false SHIP rate (completed tests):    0.15% (Strictly <= 5.0%)
  Statistical power detection (8% -> 10%, 8k/arm): 91.00% (High sensitivity)
```

Flagsmith's documentation states: *"Unlike with p-values, you can check results as often as you like without inflating your error rate."* (`https://www.flagsmith.com/feature/experimentation-platform`). In our empirical simulation (14 daily looks, 500 identities/arm/day, 8% base rate), a naive ship-at-95%-chance-to-win rule fired falsely in **about 19-20% (varies slightly with Python version)** of A/A tests. Second Opinion’s always-valid mSPRT prevents these false rollouts, controlling false alarms to **about 1-2%**.

---

## Local Branch A/B Testing (`so branch-run`)

Test your feature branch against `main` on your local machine before opening a pull request:

```bash
so branch-run --control-url http://localhost:8001 --treatment-url http://localhost:8002 --requests 500
```
Or run with simulated backend traffic:
```bash
so branch-run --simulate --requests 500
```

---

## Scope & Verification Limits

- **Simulated Test Fixtures**: Scenarios run against deterministic, seeded event streams conforming exactly to Flagsmith's `experimentation_sdkexperimentationevent` PostgreSQL schema.
- **Backend-Only Branch Metrics**: `so branch-run` evaluates backend engineering metrics (latency percentiles, 5xx error rates, response equality). It measures server performance deltas, not end-user conversion behavior.
- **Pure-Python Numerical Tolerances**: Math utilities run without scipy dependencies in production, matching SciPy reference implementations within $10^{-12}$ for Student-t p-values and $10^{-15}$ for Beta/Chi-squared CDFs.

---

## License

BSD-3-Clause License. Open source and free for enterprise or community use.
