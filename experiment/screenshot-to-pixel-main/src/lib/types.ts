export type Variant =
  | "control"
  | "treatment_a"
  | "treatment_b"
  | "treatment_c"
  | "treatment_d"
  | "treatment_e"
  | "treatment_f";

export type Device = "desktop" | "mobile";
export type ExperimentEvent = { name: string; variant: string; timestamp: number };
export type ExperimentCallback = (event: ExperimentEvent) => void;

export type Article = {
  slug: string;
  category: string;
  title: string;
  excerpt: string;
  date: string;
  readTime: number;
  views: string;
  author: string;
  initials: string;
  artwork: number;
};

export const variantLabels: Record<Variant, string> = {
  control: "Control (Inline Baseline)",
  treatment_a: "Variant A: Sticky Modal (Simpson's Paradox - Mobile Drop)",
  treatment_b: "Variant B: 1-Click Refund (Guardrail Spike)",
  treatment_c: "Variant C: 1-Click Fast Form (Sample Ratio Mismatch)",
  treatment_d: "Variant D: Flash Promo (Novelty Effect Decay)",
  treatment_e: "Variant E: Continuous Peeking (A/A Sequential Hold)",
  treatment_f: "Variant F: Reading Progress (Honest Win · Safe Release)",
};

export const variantBranchMap: Record<Variant, { branch: string; verdict: string; exitCode: number }> = {
  control: { branch: "main", verdict: "SHIP", exitCode: 0 },
  treatment_a: { branch: "feature/new-checkout", verdict: "DON'T SHIP", exitCode: 20 },
  treatment_b: { branch: "feature/instant-refund", verdict: "DON'T SHIP", exitCode: 20 },
  treatment_c: { branch: "feature/fast-signup", verdict: "DON'T SHIP", exitCode: 20 },
  treatment_d: { branch: "feature/flash-sale", verdict: "DON'T SHIP", exitCode: 20 },
  treatment_e: { branch: "feature/daily-peeking", verdict: "HOLD", exitCode: 10 },
  treatment_f: { branch: "feature/checkout-v2", verdict: "SHIP", exitCode: 0 },
};

export const membershipPrices = { monthly: 5, annual: 50 } as const;
