<p align="center">
  <img src="wemakedevs_flagsmith_logo.png" alt="WeMakeDevs x Flagsmith Experimentation" width="380"/>
</p>

# 📹 Second Opinion — Dashboard Capture Shotlist

This document details the exact live Flagsmith and Second Opinion screens to capture for the 3-minute video submission, in chronological order according to `docs/demo_video_script.md`.

All experiment screens correspond to live experiments running in the local self-hosted Flagsmith instance at `http://localhost:8000`.

---

## Shot 1: The Hook (0:00 – 0:20)

| Field | Detail |
|---|---|
| **Scenario** | `hidden-harm` (`so_demo_hidden_harm`) |
| **URL / Tool** | `http://localhost:8000/project/1/environment/<ENV_KEY>/experiments/4/` |
| **Page View** | Flagsmith Experiment Results Dashboard |
| **What Must Be Visible** | 1. Experiment Header: `so_demo_hidden_harm` (Feature: `feature_hidden_harm`)<br>2. Status badge: `Running` / `Active`<br>3. Primary Metric: `purchase`<br>4. Result banner: **Winning (+13.3% lift, 99.7% chance to win)**<br>5. Summary Table: `control` (12,000 users, 969 conversions), `treatment` (12,000 users, 1,098 conversions). |
| **Narrative Purpose** | Establishes the false security of dashboard-only decision making ("99.7% win, ship it!"). |

---

## Shot 2: Architecture & Concept (0:20 – 0:45)

| Field | Detail |
|---|---|
| **Scenario** | Architecture & Read-Only Trust Layer Overview |
| **URL / Tool** | Slide / Visual Diagram or Architecture section in `docs/index.html` |
| **Page View** | Architectural diagram showing PostgreSQL `experimentation_sdkexperimentationevent` stream feeding Second Opinion |
| **What Must Be Visible** | 1. Flagsmith Server & SDK Event Ingestion Layer<br>2. Shared PostgreSQL Event Database (`experimentation_sdkexperimentationevent`)<br>3. Second Opinion Read-Only Trust Layer non-invasively evaluating the 7 checks<br>4. CI/CD Gate outputting `SHIP` (0), `HOLD` (10), `DON'T SHIP` (20). |
| **Narrative Purpose** | Explains why the tool only reads and works out-of-the-box. |

---

## Shot 3: Catch #1 — Subgroup Harm / Simpson's Paradox (0:45 – 1:15)

| Field | Detail |
|---|---|
| **Scenario** | `hidden-harm` |
| **URL / Tool** | Terminal running CLI: `so analyze --demo hidden-harm` |
| **Page View** | Terminal output alongside browser view of `docs/reports/hidden-harm.html` |
| **What Must Be Visible** | 1. Second Opinion Verdict: **`DON'T SHIP (Exit 20)`**<br>2. Check C4 VETO: `VETO: Credible harm detected in subgroup: Segment 'platform=mobile': lift -16.2%, 95% interval (-26.4%, -4.6%), 6000 identities/arm`<br>3. Browser HTML report showing the SVG forest plot contrasting desktop win (+43.8%) vs mobile loss (-16.2%). |
| **Narrative Purpose** | Proves Second Opinion catches subgroup regressions that aggregate numbers conceal. |

---

## Shot 4: Catch #2 — Guardrail Regressions (1:15 – 1:35)

| Field | Detail |
|---|---|
| **Scenario** | `guardrail` (`so_demo_guardrail`) |
| **URL / Tool** | Flagsmith Dashboard `experiments/6/` + Terminal: `so analyze --demo guardrail` |
| **Page View** | Flagsmith shows green win (+26.0% purchase lift), CLI shows VETO |
| **What Must Be Visible** | 1. Flagsmith: Primary metric `purchase` winning (+26.0% lift, 99.5% chance to win)<br>2. Second Opinion Terminal: **`DON'T SHIP (Exit 20)`**<br>3. Check C3 VETO: `VETO: Guardrail 'refund_requested' regressed on 'treatment' (prob of harm > 10% tolerance is 99.9%, relative change +81.8%)`. |
| **Narrative Purpose** | Demonstrates protection against shipping revenue winners that explode support or refund costs. |

---

## Shot 5: Catch #3 — Event Quality & Instrumentation Linter (1:35 – 2:00)

| Field | Detail |
|---|---|
| **Scenario** | `dirty-events` (`so_demo_dirty_events`) |
| **URL / Tool** | Terminal: `so analyze --demo dirty-events` + Browser `docs/reports/dirty-events.html` |
| **Page View** | Check C7 Event Quality Report |
| **What Must Be Visible** | 1. Flagsmith: Silently undercounting conversions due to unhandled event casing<br>2. Second Opinion: **`HOLD (Exit 10)`**<br>3. Check C7 BLOCKER: `BLOCKER: Event naming case/whitespace mismatches detected ('Signup_Completed' -> 'signup_completed')`. |
| **Narrative Purpose** | Exposes silent data corruption before erroneous decisions are made on broken metrics. |

---

## Shot 6: Deploy Gate in CI & Empirical Calibration (2:00 – 2:30)

| Field | Detail |
|---|---|
| **Scenario** | CI Gate & Statistical Calibration (`scripts/validate.py`) |
| **URL / Tool** | GitHub Action Pull Request check + Terminal: `so calibrate --replicates 2000` |
| **Page View** | PR Check run failing with Exit Code 20 + Calibration statistics printout |
| **What Must Be Visible** | 1. Pull Request gate: `Second Opinion Gate - FAILED (exit 20)` blocking merge<br>2. Calibration summary: Naive peeking false win rate = 19.60% (14 daily looks)<br>3. Second Opinion mSPRT false alarm rate = 1.80% (20 looks)<br>4. Full engine false SHIP rate = 0.15%. |
| **Narrative Purpose** | Highlights automated pipeline governance and rigorous mathematical proof against peeking. |

---

## Shot 7: Live Clean Win & Wrap-Up (2:30 – 2:55)

| Field | Detail |
|---|---|
| **Scenario** | `honest-win` (`so_demo_honest_win`) |
| **URL / Tool** | Flagsmith Dashboard `experiments/2/` + Terminal: `so analyze --demo honest-win` |
| **Page View** | Full green pass across all 7 checks |
| **What Must Be Visible** | 1. Flagsmith: Winning (+29.9% lift, 100.0% win prob)<br>2. Second Opinion: **`SHIP (Exit 0)`**<br>3. All 7 checks PASS: SRM ok, Primary ok, Guardrails ok, Segments ok, Novelty ok, mSPRT safe stopping ok, Event quality ok<br>4. Final title card: `pip install flagsmith-second-opinion` (BSD-3-Clause). |
| **Narrative Purpose** | Closes on a successful, automated green deployment and open-source availability. |
