import { useState } from "react";
import { AlertTriangle, Check, Copy, Flag, Minus, ShieldCheck, Trophy, X } from "lucide-react";
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { CURRENT_VERSION, EXIT_LABEL } from "@/lib/second-opinion/scenarioService";
import type { BranchRunState, BranchScenario } from "@/lib/second-opinion/types";
import { cn } from "@/lib/utils";
import { nodeClass, verdictClass } from "./status";

const EMOJI = { SHIP: "🟢", HOLD: "🟡", DONT_SHIP: "🔴" } as const;
const VERDICT_TEXT = { SHIP: "SHIP", HOLD: "HOLD", DONT_SHIP: "DON'T SHIP" } as const;

export function InspectorDrawer({ scenario, run, focusLayer, onClose }: { scenario: BranchScenario | null; run: BranchRunState | null; focusLayer: number | null; onClose: () => void }) {
  const [copied, setCopied] = useState(false);
  const cmd = `so analyze --experiment ${CURRENT_VERSION.experiment} --fail-on dont-ship`;
  const evaluated = !!run?.done;

  return (
    <Sheet open={!!scenario} onOpenChange={(o) => !o && onClose()}>
      <SheetContent side="right" className="w-full overflow-y-auto border-l-primary/30 sm:max-w-xl">
        {scenario && (
          <>
            <SheetHeader>
              <SheetTitle className="font-mono text-base">{scenario.branch}</SheetTitle>
              <SheetDescription>{scenario.team} team · {scenario.scenario}</SheetDescription>
            </SheetHeader>

            {!evaluated && (
              <p className="mx-4 rounded-lg border border-border bg-muted/50 p-3 text-xs text-muted-foreground">
                This branch hasn't been fully evaluated yet — run or step the simulation. Showing the expected analysis.
              </p>
            )}

            <Tabs defaultValue="diagnosis" className="px-4 pb-6">
              <TabsList className="w-full">
                <TabsTrigger value="diagnosis">Root Cause</TabsTrigger>
                <TabsTrigger value="metrics">Metrics</TabsTrigger>
                <TabsTrigger value="compare">Flagsmith vs SO</TabsTrigger>
              </TabsList>

              <TabsContent value="diagnosis" className="space-y-4">
                <div className={cn("rounded-xl border p-4", verdictClass[scenario.verdict])}>
                  <p className="font-mono text-lg font-bold">{EMOJI[scenario.verdict]} Exit {scenario.exitCode} ({VERDICT_TEXT[scenario.verdict]})</p>
                  <p className="mt-1 font-mono text-[11px] opacity-80">{scenario.haltLabel}</p>
                </div>
                <div>
                  <h4 className="mb-1.5 text-[11px] font-semibold uppercase tracking-widest text-muted-foreground">The core problem in plain English</h4>
                  <p className="text-sm leading-relaxed">{scenario.rootCause}</p>
                </div>
                <div>
                  <h4 className="mb-2 text-[11px] font-semibold uppercase tracking-widest text-muted-foreground">Layer decision path</h4>
                  <ol className="space-y-1.5">
                    {scenario.checks.map((c, i) => (
                      <li key={c.id} className={cn("flex gap-2.5 rounded-lg p-2", focusLayer === i && "bg-primary/10 ring-1 ring-primary/50")}>
                        <div className={cn("flex h-6 w-6 shrink-0 items-center justify-center rounded-full border-2", nodeClass[c.status])}>
                          {c.status === "PASS" ? <Check className="h-3 w-3" /> : c.status === "FAIL" ? <X className="h-3 w-3" /> : c.status === "WARN" ? <AlertTriangle className="h-3 w-3" /> : <Minus className="h-3 w-3" />}
                        </div>
                        <div className={cn("min-w-0 text-xs", c.status === "SKIP" && "opacity-45")}>
                          <p className="font-medium">L{c.id} · {c.name} <span className="font-mono text-[10px] text-muted-foreground">{c.status}</span></p>
                          <p className="text-muted-foreground">{c.details}</p>
                          {c.rootCause && <p className="mt-0.5 text-foreground/90">{c.rootCause}</p>}
                        </div>
                      </li>
                    ))}
                  </ol>
                </div>
              </TabsContent>

              <TabsContent value="metrics" className="space-y-4">
                <div className="grid grid-cols-2 gap-2 font-mono text-xs">
                  <div className="rounded-lg border border-border bg-muted/40 p-3"><p className="text-muted-foreground">Control n</p><p className="text-lg font-bold">{scenario.sampleControl.toLocaleString()}</p></div>
                  <div className="rounded-lg border border-border bg-muted/40 p-3"><p className="text-muted-foreground">Variant n</p><p className="text-lg font-bold">{scenario.sampleVariant.toLocaleString()}</p></div>
                </div>
                <div className="overflow-x-auto rounded-lg border border-border">
                  <Table>
                    <TableHeader>
                      <TableRow><TableHead>Metric</TableHead><TableHead>Control</TableHead><TableHead>Variant</TableHead><TableHead>Lift</TableHead><TableHead>95% CI</TableHead><TableHead>p</TableHead></TableRow>
                    </TableHeader>
                    <TableBody className="font-mono text-[11px]">
                      {scenario.metrics.map((m) => (
                        <TableRow key={m.metricName} className={m.harmful ? "bg-destructive/10" : undefined}>
                          <TableCell className="font-sans">{m.metricName}</TableCell>
                          <TableCell>{m.baselineValue}</TableCell>
                          <TableCell>{m.variantValue}</TableCell>
                          <TableCell className={m.harmful ? "font-semibold text-destructive" : "text-success"}>{m.lift}</TableCell>
                          <TableCell className="text-muted-foreground">{m.ci95 ?? "—"}</TableCell>
                          <TableCell>{m.pValue}</TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
                <div>
                  <h4 className="mb-2 text-[11px] font-semibold uppercase tracking-widest text-muted-foreground">Subgroup breakdown</h4>
                  <div className="grid gap-2 sm:grid-cols-2">
                    {scenario.subgroups.map((g) => {
                      const max = Math.max(...scenario.subgroups.flatMap((x) => [x.control, x.variant]));
                      const lift = ((g.variant - g.control) / g.control) * 100;
                      const bad = lift < 0;
                      return (
                        <div key={g.segment} className="rounded-lg border border-border bg-muted/30 p-3">
                          <div className="flex items-baseline justify-between">
                            <span className="text-sm font-medium">{g.segment}</span>
                            <span className={cn("font-mono text-xs font-semibold", bad ? "text-destructive" : "text-success")}>{lift > 0 ? "+" : ""}{lift.toFixed(1)}%</span>
                          </div>
                          {(["control", "variant"] as const).map((k) => (
                            <div key={k} className="mt-2">
                              <div className="flex justify-between font-mono text-[10px] text-muted-foreground"><span>{k}</span><span>{g[k]}%</span></div>
                              <div className="mt-0.5 h-2 rounded-full bg-muted">
                                <div className={cn("h-2 rounded-full transition-all duration-700", k === "control" ? "bg-muted-foreground/60" : bad ? "bg-destructive" : "bg-primary")} style={{ width: `${(g[k] / max) * 100}%` }} />
                              </div>
                            </div>
                          ))}
                        </div>
                      );
                    })}
                  </div>
                </div>
              </TabsContent>

              <TabsContent value="compare" className="space-y-4">
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="rounded-xl border border-primary/40 bg-primary/10 p-4">
                    <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-widest text-primary-glow">
                      <img src="/flagsmith_logo.svg" alt="Flagsmith" className="h-3 w-auto object-contain" />
                      <span>Flagsmith dashboard</span>
                    </div>
                    <span className="mt-3 inline-flex items-center gap-1 rounded-full border border-success/40 bg-success/15 px-2 py-0.5 text-xs font-semibold text-success"><Trophy className="h-3 w-3" /> Winner</span>
                    <p className="mt-2 font-mono text-2xl font-bold">{scenario.flagsmithLift}</p>
                    <p className="text-xs text-muted-foreground">{scenario.flagsmithWinProb} win probability (delta method)</p>
                  </div>
                  <div className={cn("rounded-xl border p-4", verdictClass[scenario.verdict])}>
                    <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-widest">
                      <img src="/logo.svg" alt="Second Opinion" className="h-3.5 w-3.5 object-contain" />
                      <span>Second Opinion gate</span>
                    </div>
                    <p className="mt-3 font-mono text-2xl font-bold">{EXIT_LABEL[scenario.verdict]}</p>
                    <p className="mt-1 text-xs">{scenario.secondOpinionSaid}</p>
                  </div>
                </div>
                <div>
                  <h4 className="mb-1.5 text-[11px] font-semibold uppercase tracking-widest text-muted-foreground">Run it in CI</h4>
                  <div className="flex items-center gap-2 rounded-lg border border-border bg-background p-2 pl-3">
                    <code className="min-w-0 flex-1 truncate font-mono text-xs text-accent">$ {cmd}</code>
                    <button
                      onClick={() => { void navigator.clipboard.writeText(cmd); setCopied(true); setTimeout(() => setCopied(false), 1500); }}
                      className="inline-flex shrink-0 items-center gap-1 rounded-md border border-border px-2 py-1 text-xs hover:bg-muted"
                    >
                      {copied ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />} {copied ? "Copied" : "Copy"}
                    </button>
                  </div>
                  <p className="mt-1.5 font-mono text-[10px] text-muted-foreground">exits {scenario.exitCode} for this branch</p>
                </div>
              </TabsContent>
            </Tabs>
          </>
        )}
      </SheetContent>
    </Sheet>
  );
}
