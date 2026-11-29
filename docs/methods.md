<p align="center">
  <img src="wemakedevs_flagsmith_logo.png" alt="WeMakeDevs x Flagsmith Experimentation" width="380"/>
</p>

# Statistical Methods and Mathematical Specifications

*Second Opinion: A Read-Only Trust Layer for Flagsmith Experimentation*  
*Toggle Wars Track 03: Build on Open Source Flagsmith*

---

## 1. Overview & Decision Framework

Second Opinion re-evaluates experiment data stored in Flagsmith's PostgreSQL `events` table before rollout decisions are finalized. It applies seven distinct verification checks across sample allocation, primary lift, secondary guardrails, subgroup fairness, temporal stability, sequential stopping, and stream integrity.

---

## 2. Mathematical Formulations of the Seven Checks

### C1: Sample Ratio Mismatch (SRM)

Validates that user allocation across variants conforms to configured weights $(\pi_1, \pi_2, \dots, \pi_K)$.

The goodness-of-fit test statistic is:
$$\chi^2 = \sum_{k=1}^K \frac{(O_k - N\pi_k)^2}{N\pi_k}, \qquad \text{df} = K - 1$$

Where:
- $O_k$ is the observed count of unique identities in variant $k$.
- $N = \sum_{k=1}^K O_k$ is total observed sample size.
- Survival function $p = 1 - F_{\chi^2}(\chi^2, \text{df})$ is calculated via regularized lower incomplete gamma:
  $$F_{\chi^2}(x, k) = P\left(\frac{k}{2}, \frac{x}{2}\right) = \frac{\gamma(k/2, x/2)}{\Gamma(k/2)}$$

**Decision Rules**:
- $p < 0.001$: **BLOCKER** (severe assignment bug).
- $p < 0.01$: **WARNING**.
- $N < 100$: **SKIPPED** (insufficient power).

---

### C2: Primary Effect & Expected Loss

Flagsmith evaluates experiment results using the Delta Method normal approximation for relative lift. Second Opinion provides an independent, robust estimator via conjugate Bayesian Beta-Binomial updating, complemented by frequentist score tests and expected loss metrics.

#### Prior and Posterior
Under an uninformative conjugate prior $\text{Beta}(\alpha_0, \beta_0)$ with $\alpha_0 = 1, \beta_0 = 1$:
$$p_A \sim \text{Beta}(\alpha_0 + x_A, \beta_0 + n_A - x_A)$$
$$p_B \sim \text{Beta}(\alpha_0 + x_B, \beta_0 + n_B - x_B)$$

#### Chance to Win
$$P(p_B > p_A) = \int_0^1 f_B(p_B) F_A(p_B) \, dp_B$$

#### Expected Loss (Decision Risk)
Expected loss represents the expected drop in conversion rate if variant $B$ is shipped when control $A$ was in fact better:
$$\mathbb{E}[\text{loss}_B] = \mathbb{E}\left[\max(p_A - p_B, \, 0)\right] = \int_0^1 \int_0^1 \max(p_A - p_B, 0) f_A(p_A) f_B(p_B) \, dp_A \, dp_B$$

#### Frequentist Two-Proportion Score Test & Newcombe Interval
To prevent reliance on Bayesian priors alone, Second Opinion computes the pooled $z$-test:
$$z = \frac{\hat{p}_B - \hat{p}_A}{\sqrt{\bar{p}(1 - \bar{p})\left(\frac{1}{n_A} + \frac{1}{n_B}\right)}}, \qquad \bar{p} = \frac{x_A + x_B}{n_A + n_B}$$

Confidence intervals for proportion difference $(p_B - p_A)$ use the Newcombe hybrid score method derived from individual Wilson score intervals:
$$L = (\hat{p}_B - \hat{p}_A) - \sqrt{(\hat{p}_B - l_B)^2 + (u_A - \hat{p}_A)^2}$$
$$U = (\hat{p}_B - \hat{p}_A) + \sqrt{(u_B - \hat{p}_B)^2 + (\hat{p}_A - l_A)^2}$$

**Decision Rules**:
- Win requires: $P(p_B > p_A) \ge 0.95$ **AND** frequentist $p < 0.05$ with positive lift.
- Credibly worse: $P(p_B > p_A) \le 0.05$ or $p < 0.05$ with negative lift triggers a **VETO**.
- Disagreement between Bayesian and frequentist engines triggers a **WARNING**.

---

### C3: Guardrail Tolerance Protection

For secondary metrics that must not regress (e.g. refunds, unhandled exceptions, churn signals):
$$\text{Regression probability} = P\left(p_{\text{guardrail}, B} > p_{\text{guardrail}, A} \times (1 + \tau)\right)$$

Where $\tau$ is the tolerance threshold (default $\tau = 0.10$, or $10\%$).

**Decision Rules**:
- $P(\text{harm} > \tau) \ge 0.90$: **VETO**.
- $P(\text{harm} > \tau) \ge 0.70$: **WARNING**.

---

### C4: Subgroup & Segment Harm (Simpson's Paradox)

1. **Trait Mix Balance**:
   Constructs an $R \times C$ contingency table of trait values vs. arms. Tests independence via $\chi^2$:
   $$\chi^2 = \sum_{i=1}^R \sum_{j=1}^C \frac{(O_{ij} - E_{ij})^2}{E_{ij}}, \qquad E_{ij} = \frac{\sum_c O_{ic} \sum_r O_{rj}}{\sum_{r,c} O_{rc}}$$
   Imbalance at $p < 0.001$ triggers a **BLOCKER**.

2. **Subgroup Treatment Effects & False Discovery Rate (FDR)**:
   For every subgroup with $n_{\text{arm}} \ge 200$:
   Calculates Bayesian lift and frequentist $p$-values. Multiplicity is controlled using the Benjamini-Hochberg procedure at $q = 0.10$:
   $$P_{(k)} \le \frac{k}{m} q$$
   If any subgroup with $n \ge 200$ exhibits negative lift with upper 95% credible bound $< 0$ (or win prob $\le 0.05$), a **VETO** is triggered.

---

### C5: Novelty & Primacy Effect Decay

Measures conversion rates across two distinct observation horizons among users observed for $\ge 72$ hours:
- **Early Window ($W_1$)**: $[t_0, t_0 + 24\text{ hours})$
- **Later Window ($W_2$)**: $[t_0 + 24\text{ hours}, t_0 + 72\text{ hours})$

**Decision Rules**:
- If $P(\text{win} \mid W_1) \ge 0.90$, but $P(\text{win} \mid W_2) < 0.70$ or $\text{lift}(W_2) \le 5\%$: **VETO** (novelty decay).
- If $P(\text{win} \mid W_2) < 0.85$: **WARNING**.

---

### C6: Sequential Analysis & Always-Valid Stopping (mSPRT)

To protect teams against false positive inflation caused by continuous monitoring (peeking), Second Opinion implements the Mixture Sequential Probability Ratio Test (Johari, Pekelis, Walsh, 2017).

The mixture likelihood ratio is:
$$\Lambda_n = \sqrt{\frac{2\sigma^2}{2\sigma^2 + n\tau^2}} \exp\left(\frac{n^2 \tau^2 \hat{\Delta}_n^2}{4\sigma^2 (2\sigma^2 + n\tau^2)}\right)$$

Where:
- $n = \frac{2}{1/n_A + 1/n_B}$ is the effective sample size per arm.
- $\hat{\Delta}_n = \hat{p}_B - \hat{p}_A$.
- $\sigma^2 = \bar{p}(1 - \bar{p})$ is pooled variance.
- $\tau^2 = (0.2 \times \bar{p})^2$ is the mixing distribution variance.

The running always-valid $p$-value is:
$$p_n = \min\left(1, \, \min_{k \le n} \frac{1}{\Lambda_k}\right)$$

**Decision Rules**:
- Safe stopping requires: $p_n \le \alpha$ ($0.05$) **AND** $\mathbb{E}[\text{loss}] \le 0.001$.
- If not safe to stop: **HOLD** (exit 10).

---

### C7: Event Data Quality & Schema Lint

Validates raw stream integrity before statistics are computed:
1. **Case & Whitespace Distance**: Flags event names within Levenshtein distance $\le 2$ of target metrics (e.g. `Signup_Completed` vs `signup_completed`).
2. **Unmatched Conversions**: Ratio of conversion events occurring without a preceding exposure ($>5\%$ is a **BLOCKER**).
3. **Quarantine Contamination**: Identities exposed to $>1$ distinct variant ($>5\%$ is a **BLOCKER**).
4. **Reconciliation Discrepancies**: Variance between Flagsmith API reported exposures and event table counts ($>1\%$ is a **BLOCKER**).

---

## 3. Architecture & Data Flow

```text
               +-----------------------------------------+
               |        Flagsmith Experimentation        |
               | (Flags, Multivariate Options, SDK APIs) |
               +--------------------+--------------------+
                                    |
                       Stores Raw Events in SQL
                                    v
               +--------------------+--------------------+
               |    PostgreSQL Canonical 'events' Table   |
               |  (event, feature_name, identifier, ts)  |
               +--------------------+--------------------+
                                    |
                           Read-Only Queries
                                    v
+-----------------------------------------------------------------------+
|                            SECOND OPINION                             |
|                                                                       |
|  [Source Adapters]      [Event Quality Linter]   [Sequential Engine]  |
|  Postgres / ClickHouse  Case/Dup/Orphan Checks   mSPRT Always-Valid p |
|                                                                       |
|  [Statistical Kernel]   [Subgroup Analysis]      [Novelty Tracker]    |
|  Bayesian & Frequentist FDR Multiplicity Control First 24h vs Days 2-3|
|                                                                       |
|                          +-----------------+                          |
|                          | Verdict Engine  |                          |
|                          | Rules & Vetoes  |                          |
|                          +--------+--------+                          |
+-----------------------------------|-----------------------------------+
                                    |
                  Evaluates Final Status & Exit Code
                                    v
     +------------------------------+-------------------------------+
     |                              |                               |
     v                              v                               v
[CLI Verdict Card]         [Interactive HTML]           [GitHub Action Gate]
Exit Code 0, 10, 20        Forest Plots & SVG           Deploy Block / Merge
```
