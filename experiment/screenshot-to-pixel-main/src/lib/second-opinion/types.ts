export type CheckStatus = "PASS" | "FAIL" | "WARN" | "SKIP";
export type RunStatus = "IDLE" | "RUNNING" | CheckStatus;
export type Verdict = "SHIP" | "HOLD" | "DONT_SHIP";
export type Speed = "1x" | "2x" | "instant";

export interface VerificationLayer {
  id: number;
  key: string;
  name: string;
  short: string;
}

export interface VerificationCheck {
  id: number;
  name: string;
  status: CheckStatus;
  details: string;
  rootCause?: string;
}

export interface MetricComparison {
  metricName: string;
  baselineValue: string;
  variantValue: string;
  lift: string;
  ci95?: string;
  pValue: string;
  harmful?: boolean;
}

export interface SubgroupBreakdown {
  segment: string;
  control: number; // conversion %
  variant: number;
}

export interface BranchScenario {
  id: string;
  branch: string;
  scenario: string;
  team: string;
  haltLabel: string;
  checks: VerificationCheck[];
  verdict: Verdict;
  exitCode: 0 | 10 | 20;
  rootCause: string;
  sampleControl: number;
  sampleVariant: number;
  metrics: MetricComparison[];
  subgroups: SubgroupBreakdown[];
  flagsmithLift: string;
  flagsmithWinProb: string;
  secondOpinionSaid: string;
}

export interface BranchRunState {
  branchId: string;
  layerStatuses: RunStatus[];
  activeLayer: number | null;
  done: boolean;
}
