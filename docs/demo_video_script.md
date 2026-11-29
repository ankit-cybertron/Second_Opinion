<p align="center">
  <img src="wemakedevs_flagsmith_logo.png" alt="WeMakeDevs x Flagsmith Experimentation" width="380"/>
</p>

# 🎬 Second Opinion — 3-Minute Demo Video Script

*Toggle Wars Track 03: Build on Open Source Flagsmith*  
*Target Duration: 2 minutes 50 seconds (under 3:00)*

---

## Storyboard & Timing Overview

| Scene | Time | Focus | Key Audio / Voiceover |
| :---: | :---: | :--- | :--- |
| **1** | **0:00 – 0:20** | **The Hook & Problem** | Flagsmith shows 99% win prob. Should we ship? |
| **2** | **0:20 – 0:45** | **Architecture & Concept** | A read-only trust layer on Flagsmith's open event stream |
| **3** | **0:45 – 1:30** | **The Catches: Subgroups & Guardrails** | Catching Simpson's paradox in mobile & refund spike |
| **4** | **1:30 – 2:00** | **Silent Bugs: Event Quality Linter** | Catching dropped events and naming case mismatches |
| **5** | **2:00 – 2:30** | **The Gate in CI & Empirical Proof** | Exit code 20 blocks deploy; calibration lab results |
| **6** | **2:30 – 2:55** | **Reuse & Conclusion** | Install in 30 seconds; works with self-hosted Flagsmith |

---

## Detailed Cue-by-Cue Script

### Scene 1: The Hook (0:00 – 0:20)
**Visual**: Play `docs/second_opinion_deadeye_intro.mp4` (11.5s cinematic Dead Eye animation targeting production traps with Red 'X' stamps, Flagsmith & WeMakeDevs branding, and typewriter audit card), transitioning directly into Flagsmith Dashboard screen for experiment `checkout_button`. The banner displays `Variant Treatment: 99.7% Chance to Win, +13.3% Lift`.
> **Voiceover**:  
> *"You're running an A/B test in Flagsmith. The dashboard shows your new checkout button has a 99.7% chance to win with a +13.3% lift. Your team wants to celebrate and roll it out immediately.*  
> *Should you ship it?*  
> *In many cases, shipping now would be a catastrophic mistake."*

---

### Scene 2: What is Second Opinion? (0:20 – 0:45)
**Visual**: Architecture slide / terminal diagram showing self-hosted Flagsmith on top, the PostgreSQL canonical event stream, and Second Opinion reading it non-invasively below.
> **Voiceover**:  
> *"Meet Second Opinion. It's a read-only trust layer and automated deploy gate built on open source Flagsmith.*  
> *Flagsmith defers expected loss and frequentist cross-validation. Second Opinion connects directly to Flagsmith's open event stream, independently recomputes results, and evaluates seven deep integrity checks. It outputs a definitive SHIP, HOLD, or DON'T SHIP verdict with auditable reasons before anyone rolls out a faulty winner."*

---

### Scene 3: Two Critical Catches (0:45 – 1:30)
**Visual**: Open terminal. Run `so analyze --demo hidden-harm`.
The terminal displays:
```text
checkout_button   environment: Development   24,000 identities
Flagsmith:        Winning, 99.7% chance to win, +13.3% lift
Second Opinion:   DON'T SHIP (Exit 20)

  VETO  Segment 'platform=mobile': lift -16.2%, 95% interval (-26.4%, -4.5%), 6000 ids/arm
  ok    Sample ratio matches expected split (chi2=0.00, df=1, p=1.0000)
```
> **Voiceover**:  
> *"Here's catch number one: Simpson's Paradox. In this experiment, overall conversion looked positive. But Second Opinion sliced the trait mix and discovered that while desktop converted higher, mobile users suffered a severe -16.2% conversion drop. Second Opinion vetoed the rollout with a DON'T SHIP verdict.*  
> *(Cut to running `so analyze --demo guardrail`)*  
> *Catch number two: Guardrail regressions. Here, purchases rose +26.0%, but refund requests spiked +81.8%, breaching the team's 10% tolerance margin. Flagsmith doesn't enforce vetoes on guardrail metrics; Second Opinion does."*

---

### Scene 4: Silent Instrumentation Bugs (1:30 – 2:00)
**Visual**: Switch to browser showing interactive HTML report for `dirty-events.html`. Zoom into Check C7 (Event Data Quality) and the yellow HOLD verdict badge.
> **Voiceover**:  
> *"What about data hygiene? In Flagsmith, if telemetry emits an event named `Signup_Completed` with capital letters while your metric is configured as lowercase `signup_completed`, Flagsmith silently drops those events.*  
> *Second Opinion's C7 event quality linter uses Levenshtein distance matching, orphan conversion detection, and quarantine tracking to expose instrumentation bugs. When data is corrupted or dropped, Second Opinion halts the rollout with a HOLD verdict until telemetry is fixed."*

---

### Scene 5: Deploy Gate & Calibration Proof (2:00 – 2:30)
**Visual**: GitHub Actions pull request page showing `Experiment Deploy Gate` blocking the merge. Show terminal running `so calibrate --replicates 2000`.
> **Voiceover**:  
> *"Second Opinion is engineered as a CI/CD deploy gate. It returns exit code 0 for SHIP, 10 for HOLD, and 20 for DON'T SHIP.*  
> *"Flagsmith's documentation states: 'Unlike with p-values, you can check results as often as you like without inflating your error rate.' (from flagsmith.com/feature/experimentation-platform). However, in our simulation of 2,000 A/A experiments with 14 daily looks and an 8% base rate, a ship-at-95%-chance-to-win rule fired falsely in about 19-20% (varies slightly with Python version) of tests. Second Opinion's always-valid mSPRT sequential test kept false alarms strictly controlled to about 1-2%."*

---

### Scene 6: Reuse & Wrap-up (2:30 – 2:55)
**Visual**: Show `pip install flagsmith-second-opinion` and `so analyze --demo honest-win`. Show GitHub repository with BSD-3-Clause license.
> **Voiceover**:  
> *"Second Opinion is fully open source under the BSD-3-Clause license. You can install it via pip (`pip install flagsmith-second-opinion`) or run it as a Docker Compose overlay alongside self-hosted Flagsmith.*  
> *Try it in thirty seconds with our seven built-in demo fixtures. Don't ship on dashboard assumptions alone—get a Second Opinion. Thank you!"*
