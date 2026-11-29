<p align="center">
  <img src="../docs/wemakedevs_flagsmith_logo.png" alt="WeMakeDevs x Flagsmith Experimentation" width="380"/>
</p>

# Second Opinion: One-Page Investment & Partner Memo

## The Problem
A/B testing platforms like Flagsmith make feature experimentation easy. But standard dashboards display single aggregate numbers: e.g., *"Winning: 99.7% chance to win, +13.3% lift"*. 

When engineering teams ship based on these cards, catastrophic mistakes happen:
- **Simpson's Paradox:** Overall conversion rose, but mobile users suffered a -16.2% revenue regression.
- **Peeking Bias:** Checking the dashboard daily and stopping early inflates false positives up to 25%.
- **Sample Ratio Mismatch (SRM):** Unbalanced traffic splits invalidate causal conclusions.
- **Data Science Bottlenecks:** Manual data analysis in Jupyter notebooks takes 3–5 days per release.

## The Solution: Second Opinion
Second Opinion is a **read-only trust layer and CI/CD deploy gate** for Flagsmith. It acts as an automated "linter" for experiments:

```text
Flagsmith:        Winning, 99.7% chance to win, +13.3% lift
Second Opinion:   DON'T SHIP (Exit 20)
  VETO: Credible harm detected in subgroup: Segment 'platform=mobile': lift -16.2%
```

- **Read-Only & Zero Configuration:** Connects to Flagsmith via standard REST APIs. Zero writes to PostgreSQL, zero schema changes.
- **Automated CI/CD Gating:** Returns deterministic exit codes (`Exit 20 VETO`, `Exit 10 WARNING`, `Exit 0 SHIP`) to block broken pull requests in GitHub Actions.
- **Rigorous Statistical Checks:** Chi-Square SRM, mSPRT continuous peeking guardrails, Bayesian & Frequentist delta-method equivalence, and guardrail metric alerts.

## The Market & Competitive Advantage
- **Vs. Eppo ($15k–$50k/yr):** Eppo requires moving your entire data warehouse into vendor infrastructure. Second Opinion is a lightweight, pure-Python CLI that runs inside existing CI.
- **Vs. GrowthBook:** GrowthBook forces teams to replace Flagsmith entirely. Second Opinion makes Flagsmith enterprise-ready.
- **Vs. Ad-Hoc Notebooks:** Fully automated, sub-2-second execution in CI.

## Business & Open-Core Model
- **Open-Core Engine (Free / BSD-3-Clause):** CLI tool, 7 golden test traps, GitHub Action workflow.
- **Enterprise Commercial Gateway:** Automated Slack/Teams notifications, multi-environment policy enforcement, enterprise audit compliance log exports, and multi-tenant SSO.

## The Team & Project Status
- Fully tested, 100% test pass rate across Python 3.10–3.13.
- Reconciled with live self-hosted Flagsmith API to $< 10^{-6}$.
- Comprehensive documentation, interactive HTML reports, and shotlist ready.
- Submitting to **WeMakeDevs Flagsmith Hackathon (Track 03)**.
