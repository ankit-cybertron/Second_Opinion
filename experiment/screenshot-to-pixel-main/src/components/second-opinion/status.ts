import type { RunStatus, Verdict } from "@/lib/second-opinion/types";

export const nodeClass: Record<RunStatus, string> = {
  IDLE: "border-border bg-muted text-muted-foreground",
  RUNNING: "border-primary bg-primary/25 text-primary-glow animate-pulse shadow-glow",
  PASS: "border-success bg-success/15 text-success",
  FAIL: "border-destructive bg-destructive/20 text-destructive",
  WARN: "border-warning bg-warning/20 text-warning",
  SKIP: "border-border/60 bg-transparent text-muted-foreground/50 border-dashed",
};

export const verdictClass: Record<Verdict, string> = {
  SHIP: "bg-success/15 text-success border-success/40",
  HOLD: "bg-warning/15 text-warning border-warning/40",
  DONT_SHIP: "bg-destructive/15 text-destructive border-destructive/40",
};
