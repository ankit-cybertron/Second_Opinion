<p align="center">
  <img src="wemakedevs_flagsmith_logo.png" alt="WeMakeDevs x Flagsmith Experimentation" width="380"/>
</p>

# SPEC — contracts to build against

## Data model (events table; Postgres first, ClickHouse/CSV/DuckDB behind one interface)
Columns: environment_key, event, feature_name, timestamp, collected_at, identifier, value, traits, metadata,
sdk_language, sdk_version. Exposure event = `$flag_exposure` (feature_name, identifier, value = variation key).
Views derived in SQL, nothing stored by us:
- first: one row per identity, first variant + first exposure time (counted once, in first-seen variant)
- quarantined: identities exposed to >1 variant; excluded everywhere
- conversions: metric events with timestamp >= identity's first exposure
- segments: trait values from exposure `traits` (fallback: extra `so_profile` event; see FINDINGS G6)
Canonical per-arm output: variant, n_identities, converted (occurrence); for mean/sum: per-identity totals.

## Config (second-opinion.yml)
```yaml
source: postgres://...        # or csv://fixtures/hidden-harm
experiments:
  checkout_button:
    primary: {event: purchase, aggregation: occurrence, direction: up}
    guardrails: [{event: refund_requested, aggregation: occurrence, direction: down, tolerance: 0.10}]
    segments: [platform, plan]
    expected_split: {control: 0.5, buy_now: 0.5}
```

## Checks (all in checks/, thresholds in config.py)
| ID | Check | Method | Fails when |
|---|---|---|---|
| C1 | Sample ratio | chi-square vs expected_split | p<0.001 blocker, p<0.01 warn, skip <100 ids |
| C2 | Primary effect | Beta-Binomial (prior from Flagsmith stats.py, else Beta(1,1) ASSUMED), expected loss; z-test + Newcombe CI; Welch/bootstrap for mean metrics | win needs chance_to_win>=0.95 AND freq p<0.05; disagreement = warn |
| C3 | Guardrails | same estimators; P(worse than tolerance) | >=0.90 veto |
| C4 | Segments | per-trait-value lift+CI; BH q=0.10; chi-square on trait mix | credible harm in segment with >=200 ids/arm = veto; mix p<0.001 = blocker |
| C5 | Novelty | lift in first 24h vs 24-72h (ids observed 72h+) | early credible & later not = warn; later window alone not a win = veto |
| C6 | Sequential | mixture SPRT always-valid p (validate by A/A sim; formula from memory of Johari et al. 2017) + expected-loss cap 0.001 abs | not safe = HOLD |
| C7 | Event quality | lint rules below + reconcile with Flagsmith exposure counts | >=5% conversion-like events unmatched or counts differ >1% = blocker |
Lint rules: case/whitespace variants of metric names (edit distance <=2); conversions with no prior exposure;
multi-variant identities share; duplicate (identifier,event,timestamp,value); sum/mean events w/o numeric value;
hours with zero exposures in window; segment counts != arm totals; our exposure count vs Flagsmith's within 1%.

## Verdict rules (first match wins; report lists ALL failed/warned checks by severity)
1 INSUFFICIENT DATA (exit 30): any arm <50 identities or <5 conversions
2 DON'T SHIP (20): any veto (C1 blocker, C4 mix blocker, C3 veto, C4 harm, C5 veto, or chance_to_win<=0.05)
3 HOLD (10): no veto, but C6 not safe, or C2 estimators disagree, or C7 blocker
4 SHIP (0): C2 win, C6 safe, no veto/blocker. Error = exit 2.

## JSON output
verdict, exit_code, flagsmith {chance_to_win, lift} (if reachable), checks[{id,status,severity,message,evidence}],
reasons[] (ordered), params{}, input_hash, simulated(bool).

## CLI
`so init | inspect | analyze <feature>|--all [--format json|md|html] [--demo <scenario>] | report | sim run <s>|all | calibrate(stretch) | serve(stretch)`
Entry points: `second-opinion` and `so`. PyPI name `second-opinion` is TAKEN (v2.2.0, other project); use `flagsmith-second-opinion`.

## Scenarios (frozen CSV fixture + expected verdict in scenarios.yaml; all names so_demo_*; labelled simulated)
| name | trap | params | expect | check |
|---|---|---|---|---|
| honest-win | none | 5,000/arm, 8%->10% (3,000 gives only ~77% power; do not use) | SHIP | all pass |
| srm | assignment bug | 10,000 ids, 50/50 configured, 70/30 observed, no effect | DON'T SHIP | C1 |
| hidden-harm | segment harm | 8,000/arm, even platform split; desktop 8->12, mobile 8->6 | DON'T SHIP | C4 |
| novelty | fades | 3,000/arm; first 24h 5 vs 9, later 3 vs 3 | DON'T SHIP | C5 |
| guardrail | refunds up | 3,000/arm; purchase 8->10, refund 2->3, tol 10% | DON'T SHIP | C3 |
| dirty-events | instrumentation | 15% misnamed Signup_Completed, 2% dupes, 5% pre-exposure | HOLD | C7 |
| peeking-aa (cut first) | no effect, daily looks | 20 looks, 500/arm/look | HOLD | C6 |
Timestamps <=10 days old: scenarios span <=6 days. Seeded RNG. honest-win uses the real SDK; others post directly (G9).
Tune params until each scenario behaves as predicted on Flagsmith's real dashboard (WP8).

## Statistical validation targets (report measured values, never relax silently)
2,000 seeded A/A -> false SHIP <=5%; 20-look A/A -> sequential false alarm <=5%; 200 seeds/planted effect -> detection >=90%.
Peeking baseline already measured: naive "ship at chance_to_win>=0.95" fires falsely in 18.6% of A/A tests over 14 daily looks.
