import type { BranchRunState, BranchScenario, CheckStatus, RunStatus, Speed, VerificationCheck, VerificationLayer } from "./types";

export const LAYERS: VerificationLayer[] = [
  { id: 1, key: "srm", name: "Sample Ratio Mismatch", short: "SRM" },
  { id: 2, key: "lift", name: "Primary Lift & Win Probability", short: "Lift" },
  { id: 3, key: "guardrail", name: "Guardrail Metric Protection", short: "Guardrails" },
  { id: 4, key: "segment", name: "Subgroup & Segment Harm", short: "Segments" },
  { id: 5, key: "novelty", name: "Novelty & Wear-off Effect", short: "Novelty" },
  { id: 6, key: "msprt", name: "Sequential Stopping Boundary (mSPRT)", short: "Sequential" },
  { id: 7, key: "integrity", name: "Event Data Integrity", short: "Quality" },
];

const PASS_DETAILS = [
  "Traffic split 50.1 / 49.9 — χ² p = 0.71, within tolerance.",
  "Primary metric lift significant with stable posterior.",
  "Refund rate, p95 latency and crash rate all inside guardrail bands.",
  "No segment shows statistically meaningful harm.",
  "Daily lift is stable across the full exposure window.",
  "Sequential boundary crossed honestly; peeking corrected.",
  "Events deduplicated, bot share < 0.4%, schema consistent.",
];

/** Build 7 checks: all pass until `failAt` (1-based), which gets `status`; later ones are skipped. */
function buildChecks(failAt: number | null, status: CheckStatus, details: string, rootCause: string): VerificationCheck[] {
  return LAYERS.map((l, i) => {
    if (failAt === null || l.id < failAt) return { id: l.id, name: l.name, status: "PASS", details: PASS_DETAILS[i] ?? "" };
    if (l.id === failAt) return { id: l.id, name: l.name, status, details, rootCause };
    return { id: l.id, name: l.name, status: "SKIP", details: "Not evaluated — pipeline halted upstream." };
  });
}

export const CURRENT_VERSION = {
  version: "v0.1.0",
  branch: "main",
  flag: "checkout_button",
  baseline: "control (9.7% CVR)",
  users: "16,000",
  experiment: "checkout_button",
};

export const SCENARIOS: BranchScenario[] = [
  {
    id: "checkout-v2", branch: "feature/checkout-v2", scenario: "Honest Win", team: "Payments", haltLabel: "ALL LAYERS PASSED",
    checks: buildChecks(null, "PASS", "", ""),
    verdict: "SHIP", exitCode: 0,
    rootCause: "Every layer passed. The +8.2% lift is real: traffic is balanced, no segment is harmed, the effect is stable over 14 days, and telemetry is clean.",
    sampleControl: 8012, sampleVariant: 7988,
    metrics: [
      { metricName: "Checkout conversion", baselineValue: "9.70%", variantValue: "10.50%", lift: "+8.2%", ci95: "[+3.1%, +13.4%]", pValue: "0.003" },
      { metricName: "Avg order value", baselineValue: "$64.10", variantValue: "$64.55", lift: "+0.7%", ci95: "[-1.2%, +2.6%]", pValue: "0.41" },
      { metricName: "Refund rate", baselineValue: "1.90%", variantValue: "1.80%", lift: "-5.2%", ci95: "[-18%, +9%]", pValue: "0.62" },
    ],
    subgroups: [{ segment: "Desktop", control: 11.2, variant: 12.1 }, { segment: "Mobile", control: 8.4, variant: 9.1 }],
    flagsmithLift: "+8.2%", flagsmithWinProb: "97.8%",
    secondOpinionSaid: "Honest, durable improvement. Safe to roll out.",
  },
  {
    id: "new-checkout", branch: "feature/new-checkout", scenario: "Simpson's Paradox", team: "Growth", haltLabel: "SIMPSON'S PARADOX",
    checks: buildChecks(4, "FAIL", "Mobile segment conversion dropped -16.2% (p < 0.001).",
      "Desktop-heavy variant mix hides a mobile regression inside the aggregate."),
    verdict: "DONT_SHIP", exitCode: 20,
    rootCause: "Flagsmith's aggregate metric shows +13.3% lift. However, breaking down by device segment reveals Mobile conversion collapsed by -16.2% (p < 0.001) while Desktop surged +43.8%. Releasing this would crash mobile revenue.",
    sampleControl: 8003, sampleVariant: 7997,
    metrics: [
      { metricName: "Conversion (all)", baselineValue: "9.70%", variantValue: "10.99%", lift: "+13.3%", ci95: "[+6.0%, +20.6%]", pValue: "0.002" },
      { metricName: "Conversion (desktop)", baselineValue: "8.90%", variantValue: "12.80%", lift: "+43.8%", ci95: "[+31%, +57%]", pValue: "<0.001" },
      { metricName: "Conversion (mobile)", baselineValue: "10.50%", variantValue: "8.80%", lift: "-16.2%", ci95: "[-23%, -9%]", pValue: "<0.001", harmful: true },
    ],
    subgroups: [{ segment: "Desktop", control: 8.9, variant: 12.8 }, { segment: "Mobile", control: 10.5, variant: 8.8 }],
    flagsmithLift: "+13.3%", flagsmithWinProb: "99.7%",
    secondOpinionSaid: "VETO — mobile subgroup harm hidden by the aggregate.",
  },
  {
    id: "instant-refund", branch: "feature/instant-refund", scenario: "Guardrail Spike", team: "Support", haltLabel: "GUARDRAIL BREACH",
    checks: buildChecks(3, "FAIL", "Guardrail 'refund_requested' breached: +81.8% vs control.",
      "Instant refunds make buying feel risk-free — and make refunding effortless."),
    verdict: "DONT_SHIP", exitCode: 20,
    rootCause: "Primary checkout conversions rose +25.9%, but secondary guardrail metric 'refund_requested' spiked by +81.8% vs control.",
    sampleControl: 7990, sampleVariant: 8010,
    metrics: [
      { metricName: "Checkout conversion", baselineValue: "9.70%", variantValue: "12.21%", lift: "+25.9%", ci95: "[+17%, +35%]", pValue: "<0.001" },
      { metricName: "refund_requested", baselineValue: "2.20%", variantValue: "4.00%", lift: "+81.8%", ci95: "[+52%, +112%]", pValue: "<0.001", harmful: true },
      { metricName: "Net revenue / user", baselineValue: "$6.22", variantValue: "$5.71", lift: "-8.2%", ci95: "[-13%, -3%]", pValue: "0.004", harmful: true },
    ],
    subgroups: [{ segment: "Desktop", control: 10.1, variant: 12.6 }, { segment: "Mobile", control: 9.4, variant: 11.9 }],
    flagsmithLift: "+25.9%", flagsmithWinProb: "99.9%",
    secondOpinionSaid: "VETO — refund guardrail breached.",
  },
  {
    id: "fast-signup", branch: "feature/fast-signup", scenario: "Sample Ratio Mismatch", team: "Onboarding", haltLabel: "SAMPLE RATIO MISMATCH",
    checks: buildChecks(1, "FAIL", "Observed split 70.2 / 29.8 vs expected 50 / 50 — χ² p < 1e-12.",
      "The variant redirect drops users on slow connections before bucketing."),
    verdict: "DONT_SHIP", exitCode: 20,
    rootCause: "Sample Ratio Mismatch: Flag assigned 70.2% / 29.8% traffic instead of the expected 50/50 split (chi-square p < 1e-12).",
    sampleControl: 11232, sampleVariant: 4768,
    metrics: [
      { metricName: "Users assigned", baselineValue: "11,232", variantValue: "4,768", lift: "70 : 30", pValue: "<1e-12", harmful: true },
      { metricName: "Signup completion", baselineValue: "41.0%", variantValue: "47.3%", lift: "+15.4%", ci95: "[biased]", pValue: "<0.001" },
    ],
    subgroups: [{ segment: "Fast network", control: 42.0, variant: 47.9 }, { segment: "Slow network", control: 38.5, variant: 44.0 }],
    flagsmithLift: "+15.4%", flagsmithWinProb: "99.9%",
    secondOpinionSaid: "VETO — sample ratio mismatch invalidates every downstream number.",
  },
  {
    id: "flash-sale", branch: "feature/flash-sale", scenario: "Novelty Effect", team: "Merch", haltLabel: "NOVELTY DECAY",
    checks: buildChecks(5, "WARN", "Lift decayed from +22% (day 1) to +1.4% (day 14).",
      "Users clicked the shiny new banner early on; the effect trends toward zero."),
    verdict: "HOLD", exitCode: 10,
    rootCause: "Day-1 lift was +22%, but by day 14 it had decayed to +1.4%. The headline number is mostly novelty — extend the test before deciding.",
    sampleControl: 8020, sampleVariant: 7980,
    metrics: [
      { metricName: "Conversion (days 1–3)", baselineValue: "9.70%", variantValue: "11.83%", lift: "+22.0%", ci95: "[+12%, +32%]", pValue: "<0.001" },
      { metricName: "Conversion (days 12–14)", baselineValue: "9.70%", variantValue: "9.84%", lift: "+1.4%", ci95: "[-6%, +9%]", pValue: "0.58", harmful: true },
      { metricName: "Conversion (overall)", baselineValue: "9.70%", variantValue: "10.78%", lift: "+11.1%", ci95: "[+4%, +18%]", pValue: "0.001" },
    ],
    subgroups: [{ segment: "Week 1", control: 9.7, variant: 11.4 }, { segment: "Week 2", control: 9.7, variant: 9.9 }],
    flagsmithLift: "+11.1%", flagsmithWinProb: "98.2%",
    secondOpinionSaid: "HOLD — novelty decay, extend exposure before shipping.",
  },
  {
    id: "dirty-telemetry", branch: "feature/dirty-telemetry", scenario: "Bot Traffic / Event Bug", team: "Search", haltLabel: "DIRTY TELEMETRY",
    checks: buildChecks(7, "FAIL", "18.4% of variant events from bots; 'purchase_complete' fired twice per order.",
      "Variant renamed the event but the old one still fires — each order counts twice."),
    verdict: "DONT_SHIP", exitCode: 20,
    rootCause: "Every order in the variant was counted twice due to an event-naming bug, and 18.4% of variant traffic was bots. Cleaned, the lift is +0.3% (not significant).",
    sampleControl: 8000, sampleVariant: 8000,
    metrics: [
      { metricName: "Purchases (raw)", baselineValue: "776", variantValue: "1,546", lift: "+99.2%", pValue: "<0.001", harmful: true },
      { metricName: "Purchases (dedup, no bots)", baselineValue: "776", variantValue: "778", lift: "+0.3%", ci95: "[-9%, +10%]", pValue: "0.81" },
      { metricName: "Bot share", baselineValue: "0.4%", variantValue: "18.4%", lift: "+46×", pValue: "—", harmful: true },
    ],
    subgroups: [{ segment: "Humans", control: 9.7, variant: 9.73 }, { segment: "Raw (incl. bots)", control: 9.7, variant: 19.3 }],
    flagsmithLift: "+99.2%", flagsmithWinProb: "99.99%",
    secondOpinionSaid: "VETO — telemetry is corrupted.",
  },
  {
    id: "daily-peeking", branch: "feature/daily-peeking", scenario: "Peeking on A/A Test", team: "Platform", haltLabel: "PEEKING BIAS",
    checks: buildChecks(6, "WARN", "Fixed-horizon p-value checked 21 times; mSPRT boundary not crossed.",
      "Both arms run identical code (A/A). Daily peeking manufactured a false winner."),
    verdict: "HOLD", exitCode: 10,
    rootCause: "This is an A/A test — both arms run the same code. Peeking daily until p dipped below 0.05 produced a false positive. The sequential (mSPRT) boundary has not been crossed; keep collecting data.",
    sampleControl: 8004, sampleVariant: 7996,
    metrics: [
      { metricName: "Conversion", baselineValue: "9.70%", variantValue: "10.16%", lift: "+4.7%", ci95: "[+0.1%, +9.3%] naive", pValue: "0.048 (naive)", harmful: true },
      { metricName: "Always-valid p (mSPRT)", baselineValue: "—", variantValue: "—", lift: "—", ci95: "[-4%, +13%]", pValue: "0.61" },
    ],
    subgroups: [{ segment: "Desktop", control: 9.5, variant: 9.9 }, { segment: "Mobile", control: 9.9, variant: 10.4 }],
    flagsmithLift: "+4.7%", flagsmithWinProb: "95.2%",
    secondOpinionSaid: "HOLD — peeking bias; no evidence of a real effect yet.",
  },
];

export const EXIT_LABEL: Record<BranchScenario["verdict"], string> = {
  SHIP: "Exit 0: SHIP",
  HOLD: "Exit 10: HOLD",
  DONT_SHIP: "Exit 20: VETO",
};

export const SPEED_MS: Record<Speed, number> = { "1x": 1100, "2x": 550, instant: 0 };

export function initialRunState(): Record<string, BranchRunState> {
  return Object.fromEntries(
    SCENARIOS.map((s) => [s.id, { branchId: s.id, layerStatuses: LAYERS.map((): RunStatus => "IDLE"), activeLayer: null, done: false }]),
  );
}

/** Mark layer `layer` as RUNNING for every branch still alive. */
export function startLayer(prev: Record<string, BranchRunState>, layer: number): Record<string, BranchRunState> {
  const next = { ...prev };
  for (const s of SCENARIOS) {
    const r = prev[s.id]!;
    if (r.done) continue;
    const st = [...r.layerStatuses];
    st[layer] = "RUNNING";
    next[s.id] = { ...r, layerStatuses: st, activeLayer: layer };
  }
  return next;
}

/** Resolve layer `layer` for every branch still alive. A FAIL/WARN halts the branch and skips the rest. */
export function resolveLayer(prev: Record<string, BranchRunState>, layer: number): Record<string, BranchRunState> {
  const next = { ...prev };
  for (const s of SCENARIOS) {
    const r = prev[s.id]!;
    if (r.done) continue;
    const st = [...r.layerStatuses];
    const result = s.checks[layer]!.status;
    st[layer] = result;
    const halted = result === "FAIL" || result === "WARN";
    if (halted) for (let j = layer + 1; j < st.length; j++) st[j] = "SKIP";
    next[s.id] = { ...r, layerStatuses: st, activeLayer: layer, done: halted || layer === LAYERS.length - 1 };
  }
  return next;
}
