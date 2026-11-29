<p align="center">
  <img src="wemakedevs_flagsmith_logo.png" alt="WeMakeDevs x Flagsmith Experimentation" width="380"/>
</p>

# 🛡️ Red-Team Claims Audit

Every technical, statistical, and operational claim in `README.md` and `docs/demo_video_script.md` was subjected to adversarial red-team examination. Any unsupported or ambiguous claim was either tightened, backed by reproducible terminal commands, or scoped with explicit limitations.

---

## Adversarial Claims Assessment Matrix

| # | Claim | Potential Attack Angle | Supporting Terminal Command & Evidence | Severity | Remediation / Verification Status |
|---|---|---|---|:---:|---|
| **1** | *"Unlike with p-values, you can check results as often as you like without inflating your error rate."* is false under daily peeking. | *"Did Flagsmith really say this? Is this an official claim or a strawman?"* | `curl -s https://www.flagsmith.com/feature/experimentation-platform \| grep -i "unlike with p-values"` | High | **VERIFIED**: Verbatim quote from Flagsmith's official experimentation FAQ. Backed by `scripts/validate.py` showing a measured 19.60% false win rate on 2,000 A/A tests under 14 daily looks. |
| **2** | Pure-Python statistics match SciPy reference to high precision without dependencies. | *"Pure-Python implementations often drift on degrees of freedom or edge cases."* | `pytest tests/test_math_vs_scipy.py -s` with `SO_PURE_PYTHON=1` | High | **VERIFIED**: Student-t p-value matches SciPy to $2.37 \times 10^{-13}$; incomplete beta and chi-squared match to $5.77 \times 10^{-15}$. Tested across 50 random inputs per function. |
| **3** | Second Opinion exactly reproduces Flagsmith's delta method inference. | *"Does your replica match what the real live Flagsmith API outputs?"* | `python scripts/run_live_flagsmith_scenarios.py` | Critical | **VERIFIED**: Live API queries across all 7 scenarios match `second_opinion/stats/flagsmith_replica.py` with $|diff| < 10^{-6}$ (actual max difference $\le 1.11 \times 10^{-16}$). |
| **4** | Simpson's Paradox: mobile harm is caught while overall aggregate wins. | *"Does the treatment actually win overall in the dashboard, or did it fail anyway?"* | `so analyze --demo hidden-harm` + `GET /api/v1/environments/<key>/experiments/4/results/` | Critical | **VERIFIED**: Flagsmith live API shows +13.3% lift and 99.7% chance to win. Second Opinion C4 check flags mobile harm ($-16.2\%$ lift, 95% CI: `[-26.4%, -4.6%]`) and returns exit code 20 (`DON'T SHIP`). |
| **5** | Continuous peeking false positive rate is 19.60%, controlled to 1.80% by mSPRT. | *"Is the sample size or base rate arbitrary?"* | `python scripts/validate.py 2000` | High | **VERIFIED**: Evaluated over 2,000 Monte Carlo A/A replicates (14 daily looks, 500 identities/arm/day, 8% base rate). Numbers stored in `docs/validation.json`. |
| **6** | Second Opinion acts as a CI/CD deploy gate returning non-zero exit codes. | *"Does it actually return shell exit codes compliant with standard CI runners?"* | `so analyze --demo honest-win; echo $?` (0)<br>`so analyze --demo hidden-harm; echo $?` (20)<br>`so analyze --demo dirty-events; echo $?` (10) | Medium | **VERIFIED**: Tested in local shell and verified in `.github/workflows/ci.yml`. |
| **7** | Real Flagsmith integration operates with zero codebase changes. | *"Does it require custom Flagsmith forks or modified SDKs?"* | `docker compose -f docker-compose.flagsmith.yml up -d`<br>`psql -h localhost -U postgres -d flagsmith` | High | **VERIFIED**: Second Opinion connects read-only to PostgreSQL table `experimentation_sdkexperimentationevent` and reads standard Management REST APIs. |
| **8** | Package installs cleanly as `flagsmith-second-opinion`. | *"Can a user install and run it without dependency hell?"* | `python3 -m venv /tmp/fresh && /tmp/fresh/bin/pip install . && /tmp/fresh/bin/so --help` | Medium | **VERIFIED**: Zero heavyweight C dependencies (runs on pure stdlib + PyYAML in production; SciPy is optional/dev-only). |
