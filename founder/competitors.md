# Competitive Landscape & Positioning Map: Second Opinion

## 1. Competitors Table

| Name | Type | Channel | Comparable Price | What It Sells | Positioning Line |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Eppo** | Direct | Cloud SaaS (Datadog) | $15,000+/yr ($450/exp/mo) | Warehouse-native A/B testing & feature flagging | "The Next Generation Experimentation Platform" |
| **Statsig** | Direct | Cloud SaaS / Enterprise | Free to 5M events, $500+/mo | All-in-one flags + analytics + experiments | "Build faster. Ship with confidence." |
| **GrowthBook** | Direct | Open Source / Cloud | Free OSS; $20/user/mo Pro | Full feature flag & experimentation platform | "Open Source Feature Flagging and A/B Testing" |
| **LaunchDarkly** | Direct | Cloud SaaS | Enterprise custom ($$$ add-on) | Feature management & experimentation suite | "Where Software Powers Business" |
| **In-House Notebooks** | Indirect | Internal Data Team | Engineering payroll ($150k+/yr) | Ad-hoc Python/SciPy scripts on warehouse data | "Ad-hoc internal scripts run by data teams" |
| **Flagsmith Dashboard** | Substitute | Self-hosted / Cloud | Free OSS / $45/mo to Enterprise | Feature flagging with aggregate Bayesian metrics | "Feature Flags and Remote Config" |
| **Naive Eyeballing** | Substitute | Engineering Habit | $0 upfront (infinite cost on outage) | Shipping when the card turns green | "Shipping when the dashboard card turns green" |

---

## 2. Price Range for Comparable Capability
- **Lowest:** $0 (Ad-hoc naive dashboard checking / Open source baseline)
- **Median:** $500 - $1,500/month (GrowthBook Pro / Statsig mid-tier)
- **Highest:** $15,000 - $50,000+/year (Eppo / LaunchDarkly enterprise contracts)

---

## 3. Positioning Map

```text
                     Heavy / Full Platform Replacement
                                    ▲
                                    │
                          GrowthBook│     Eppo
                                    │     Statsig
                                    │
                     LaunchDarkly   │
                                    │
Manual / Ad-hoc ────────────────────┼──────────────────── Automated CI / Guardrails
                                    │
                      In-House      │  ★ SECOND OPINION
                     Notebooks      │    (Drop-in, read-only CI gate
                                    │     for self-hosted Flagsmith)
                                    │
                                    │
                       Flagsmith    │
                       Dashboard    │
                                    ▼
                     Lightweight / Companion / Non-Invasive
```

---

## 4. What Customers & Engineers Complain About (The Evidence)

1. **Vendor Lock-in & Migration Pain (GrowthBook / Statsig / LaunchDarkly):**
   - *"We already run our own self-hosted feature flag system. We cannot rip out our flagging infrastructure just to get trustworthy A/B test statistics."*
2. **Exorbitant Enterprise Pricing (Eppo / LaunchDarkly):**
   - Eppo charges ~$450 per launched experiment per month and starts at $15k/yr. LaunchDarkly puts experimentation behind expensive enterprise walls. Small to mid-sized teams cannot afford this.
3. **The Data Science Bottleneck (In-House Notebooks):**
   - *"Engineers ship without waiting for the data science team because running a Jupyter notebook takes 3 days. By the time the data scientist finds the SRM bug, the feature has been live for a week."*
4. **False Confidence from Naive Dashboards (Flagsmith / Split / PostHog):**
   - Dashboards show a single aggregate number (e.g. *99.7% chance to win*). They don't check for Simpson's Paradox (e.g. mobile down -16% while desktop is up +25%), peeking inflation (checking daily), or Sample Ratio Mismatch (SRM) before declaring a winner.

---

## 5. The Gap Second Opinion Owns

> **The Zero-Friction Read-Only Continuous Deployment Gate for Flagsmith.**

- **Non-Invasive:** Second Opinion **never writes to the database** and requires **zero changes** to existing Flagsmith deployments.
- **Automated in CI:** Instead of a human opening a dashboard or running a notebook, `so analyze` runs as a GitHub Actions deploy gate (`Exit 20` for VETO, `Exit 0` for SHIP).
- **Statistically Rigorous:** Checks Sample Ratio Mismatch (chi-square), mSPRT peeking boundaries, subgroup harm (Simpson's paradox), guardrail degradation, and novelty decay out of the box.
- **Instant Local Verification:** Provides frozen demo fixtures so engineers and hackathon judges can test traps in 5 seconds without setting up a backend.

---

## 6. The Threat: Who Could Copy This Fast?

- **Flagsmith Themselves:** Flagsmith could incorporate SRM and sequential testing into their native UI/core engine.
- **Why Second Opinion Wins Anyway:** Core platform vendors focus on visualization and UI dashboards; they rarely build rigid, opinionated, fail-the-build CI gates with command-line exit codes and custom guardrail veto rules tailored for deployment pipelines. Second Opinion operates in the CI/CD pipeline, not just the browser.
