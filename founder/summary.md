<p align="center">
  <img src="../docs/wemakedevs_flagsmith_logo.png" alt="WeMakeDevs x Flagsmith Experimentation" width="380"/>
</p>

# Executive Summary: Second Opinion

## What the Business Is and Who It Is For
**Second Opinion is an automated, read-only experimentation guardrail and CI deploy gate designed for engineering and product teams running self-hosted Flagsmith.** It prevents engineering teams from shipping releases that appear positive on top-line dashboard metrics but secretly introduce severe subgroup regressions (Simpson's Paradox), sample ratio mismatches (SRM), or peeking bias.

## Key Operational Metrics
- **Verification Speed:** Under 2 seconds per experiment in CI/CD pipelines.
- **Mathematical Parity:** Live Flagsmith API replication error $|diff| < 10^{-6}$.
- **False Positive Reduction:** mSPRT peeking bounds reduce Type I error rates from ~20% down to 1–2% under continuous monitoring.

## Biggest Risk & Mitigation
- **Risk:** Flagsmith adding native SRM and subgroup analysis directly into their core UI.
- **Mitigation:** Second Opinion's moat is **continuous deployment automation (CI/CD)**. Core feature-flag vendors build visual monitoring UI; Second Opinion builds the command-line policy gatekeeper (`Exit 20 VETO`, `Exit 0 SHIP`) that plugs into GitHub Actions, ArgoCD, and GitLab CI.

## The One Thing To Do This Week
Record the 2-minute demo video following `docs/SHOTLIST.md`, tag `v0.1.0`, and submit to the **WeMakeDevs Flagsmith Hackathon (Toggle Wars Track 03)** before the deadline today.
