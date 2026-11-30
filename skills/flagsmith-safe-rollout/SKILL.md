---
name: flagsmith-safe-rollout
description: Autonomous agent skill for Flagsmith Experimentation. Audits active feature-flag experiments across 7 statistical layers with Second Opinion, blocks dangerous winners (Simpson's paradox, guardrail spikes), and safely promotes winning flags to 100% rollout via Flagsmith CLI/API.
version: 1.0.0
triggers:
  - rollout flagsmith flag
  - promote flagsmith feature
  - check flagsmith experiment
  - safe rollout
  - flagsmith deploy gate
  - verify experiment before ship
---

# Flagsmith Safe Rollout Agent Skill

This skill empowers AI coding agents (Claude Code, Antigravity, Cursor, Windsurf, Codex) to act as an automated, statistically rigorous **Release Engineer** for Flagsmith.

Before promoting any multivariate feature flag to 100% rollout, the agent must subject the experiment to Second Opinion's 7-layer verification gate to prevent shipping silent regressions (such as Simpson's paradox mobile collapses or refund surges).

---

## 1. Prerequisites & Environment Check

Verify the required tools are installed:

```bash
# Ensure Second Opinion CLI is installed
command -v so >/dev/null 2>&1 || pip install "flagsmith-second-opinion[full]"

# Verify configuration exists
test -f second-opinion.yml || so init
```

Required environment variables:
- `FLAGSMITH_API_URL`: Base URL of self-hosted Flagsmith instance (e.g. `http://localhost:8000`).
- `FLAGSMITH_API_KEY`: Server or Admin API token with permission to update flags.
- `SO_DATABASE_URL`: Connection string to PostgreSQL containing `experimentation_sdkexperimentationevent`.

---

## 2. Standard Workflow Protocol

When asked to evaluate, check, or promote a Flagsmith feature flag:

### Step 1: Retrieve Flag & Experiment Metadata
Inspect the feature flag status using the Flagsmith API or CLI:
```bash
curl -s -H "X-Environment-Key: $FLAGSMITH_API_KEY" \
  "$FLAGSMITH_API_URL/api/v1/flags/?feature_name=$FEATURE_NAME"
```
Identify:
- Control variant key and Treatment variant keys.
- Target environment (e.g., `Development`, `Production`).
- Configured traffic split (expected 50/50, etc.).

---

### Step 2: Execute Statistical Verification Gate
Run the Second Opinion verification engine:

```bash
# Run against the specified feature flag
so analyze "$FEATURE_NAME" --format json -o verdict.json
```

Capture the Unix exit code:
- **`0` (`SHIP`)**: All 7 statistical verification layers passed with mathematical integrity.
- **`10` (`HOLD`)**: Inconclusive data, active peeking penalty, or instrumentation defects. Keep experiment running.
- **`20` (`DON'T SHIP`)**: Critical statistical regression detected (SRM, Guardrail breach, Simpson's Paradox, or Novelty decay). Rollout blocked.

---

### Step 3: Branch on the Gate Verdict

#### Case A: Exit Code 0 (SHIP) — Safe Automated Promotion
1. Extract the winning variant name from `verdict.json`:
   ```bash
   WINNER=$(python3 -c "import json; d=json.load(open('verdict.json')); print(d['flagsmith_comparison']['winning_variant'])")
   ```
2. Promote the feature flag to 100% rollout in Flagsmith:
   ```bash
   curl -s -X PATCH "$FLAGSMITH_API_URL/api/v1/features/$FEATURE_ID/" \
     -H "Authorization: Token $FLAGSMITH_API_KEY" \
     -H "Content-Type: application/json" \
     -d "{\"default_enabled\": true, \"initial_value\": \"$WINNER\"}"
   ```
3. Announce success:
   - Report the verified conversion lift (delta method) and Bayesian win probability.
   - Confirm that all guardrails and segments were tested and cleared.

#### Case B: Exit Code 10 (HOLD) — Premature / Inconclusive
1. **DO NOT PROMOTE THE FLAG.** Keep current traffic allocation running.
2. Read the reasons from `verdict.json`.
3. Inform the team:
   - Identify whether sequential mSPRT bounds require more sample size.
   - Check if event quality linting detected unmapped casing anomalies (e.g. `Signup_Completed`).
   - Calculate remaining required sample size and schedule the next check.

#### Case C: Exit Code 20 (DON'T SHIP / VETO) — Automated Circuit Breaker
1. **HALT DEPLOYMENT IMMEDIATELY.**
2. Under no circumstances should the flag be promoted to 100%.
3. Generate diagnostic report for the engineering team:
   ```bash
   so analyze "$FEATURE_NAME" --format md
   ```
4. Post findings with exact failure root cause:
   - **L1 (SRM):** Assignment imbalance ($p < 10^{-15}$). Bucketing defect suspected.
   - **L3 (Guardrails):** Primary metric won, but guardrails (e.g. customer refunds or error rates) breached tolerance.
   - **L4 (Simpson's Paradox):** Overall positive lift hides credible subgroup harm (e.g., mobile conversion down -16.2%).
   - **L5 (Novelty Decay):** Day 1 surge collapsed into negative lift by Days 2–3.

---

## 3. Quick Offline Verification Demo

If running in a sandbox without a live Flagsmith database, execute the verified demo fixture:

```bash
# Run against the planted Simpson's Paradox scenario
so analyze --demo hidden-harm
```

Observe the automated veto:
```text
checkout_button   environment: Development   24,000 identities
Flagsmith:        Winning, 99.7% chance to win, +13.3% lift
Second Opinion:   DON'T SHIP (Exit 20)

  VETO  VETO: Credible harm detected in subgroup: Segment 'platform=mobile': lift -16.2%, 95% interval (-26.4%, -4.5%), 6000 identities/arm
  info  Variant 'treatment' not safe to stop (mSPRT p=0.0716 > 0.05).
  ok    Sample ratio matches expected split (chi2=0.00, df=1, p=1.0000).
```

---

## 4. GitHub Actions CI/CD Integration

To run this skill autonomously on every Pull Request:

```yaml
name: Flagsmith Experiment Gate
on:
  pull_request:
    branches: [main]

jobs:
  verify-experiment:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Install Second Opinion
        run: pip install flagsmith-second-opinion
      - name: Audit Flagsmith Experiment Gate
        run: so analyze checkout_button
        env:
          SO_DATABASE_URL: ${{ secrets.SO_DATABASE_URL }}
```
