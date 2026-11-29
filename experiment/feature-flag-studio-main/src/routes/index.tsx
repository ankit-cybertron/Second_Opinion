import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useRef, useState } from "react";
import { ShieldCheck, BookOpen, Network } from "lucide-react";
import { CurrentVersionCard } from "@/components/second-opinion/CurrentVersionCard";
import { InspectorDrawer } from "@/components/second-opinion/InspectorDrawer";
import { LayerTimeline } from "@/components/second-opinion/LayerTimeline";
import { TopologyCanvas } from "@/components/second-opinion/TopologyCanvas";
import { DemoBlog } from "@/components/blog/DemoBlog";
import { LAYERS, SCENARIOS, SPEED_MS, initialRunState, resolveLayer, startLayer } from "@/lib/second-opinion/scenarioService";
import type { BranchRunState, BranchScenario, Speed } from "@/lib/second-opinion/types";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "Second Opinion — Feature Flag Deploy Gate Simulator" },
      { name: "description", content: "Run 7 statistical verification layers across every Flagsmith feature-flag branch before you ship." },
    ],
  }),
  component: Index,
});

type Filter = "all" | "ship" | "veto";
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

function Index() {
  const [runs, setRunsState] = useState<Record<string, BranchRunState>>(initialRunState);
  const runsRef = useRef(runs);
  const setRuns = (fn: (p: Record<string, BranchRunState>) => Record<string, BranchRunState>) => {
    runsRef.current = fn(runsRef.current);
    setRunsState(runsRef.current);
  };
  const [nextLayer, setNextLayer] = useState(0);
  const nextRef = useRef(0);
  const [activeLayer, setActiveLayer] = useState<number | null>(null);
  const [running, setRunning] = useState(false);
  const [busy, setBusy] = useState(false);
  const [speed, setSpeed] = useState<Speed>("1x");
  const speedRef = useRef(speed);
  useEffect(() => { speedRef.current = speed; }, [speed]);
  const [activeTab, setActiveTab] = useState<"simulator" | "blog">("simulator");
  const [filter, setFilter] = useState<Filter>("all");
  const [layerFilter, setLayerFilter] = useState<number | null>(null);
  const [inspect, setInspect] = useState<{ s: BranchScenario; layer: number | null } | null>(null);
  const genRef = useRef(0);
  const rootRef = useRef<HTMLDivElement>(null);

  const allDone = () => SCENARIOS.every((s) => runsRef.current[s.id]!.done);
  const canStep = nextLayer < LAYERS.length && !SCENARIOS.every((s) => runs[s.id]!.done);

  const stepOnce = async (gen: number) => {
    const l = nextRef.current;
    if (l >= LAYERS.length || allDone()) return false;
    setActiveLayer(l);
    setRuns((p) => startLayer(p, l));
    const ms = SPEED_MS[speedRef.current];
    if (ms) await sleep(ms);
    if (gen !== genRef.current) return false;
    setRuns((p) => resolveLayer(p, l));
    nextRef.current = l + 1;
    setNextLayer(l + 1);
    return nextRef.current < LAYERS.length && !allDone();
  };

  const step = async () => {
    setBusy(true);
    const more = await stepOnce(genRef.current);
    setBusy(false);
    if (!more) setActiveLayer(null);
  };

  const runAll = async () => {
    const gen = genRef.current;
    setRunning(true);
    while (await stepOnce(gen)) {
      const ms = SPEED_MS[speedRef.current];
      if (ms) await sleep(ms / 4);
      if (gen !== genRef.current) return;
    }
    if (gen === genRef.current) { setRunning(false); setActiveLayer(null); }
  };

  const reset = () => {
    genRef.current++;
    runsRef.current = initialRunState();
    setRunsState(runsRef.current);
    nextRef.current = 0;
    setNextLayer(0);
    setActiveLayer(null);
    setRunning(false);
    setBusy(false);
    setLayerFilter(null);
  };

  const done = SCENARIOS.filter((s) => runs[s.id]!.done);
  const shipped = done.filter((s) => s.verdict === "SHIP").length;
  const vetoed = done.length - shipped;

  const isDimmed = (s: BranchScenario) => {
    const r = runs[s.id]!;
    if (filter === "ship" && !(r.done && s.verdict === "SHIP")) return true;
    if (filter === "veto" && !(r.done && s.verdict !== "SHIP")) return true;
    if (layerFilter !== null) {
      const st = r.layerStatuses[layerFilter];
      return !(st === "PASS" || st === "FAIL" || st === "WARN");
    }
    return false;
  };

  return (
    <div className="min-h-screen bg-background bg-grid">
      <header className="glass sticky top-0 z-20 border-b border-border">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-2.5">
          <div className="flex min-w-0 items-center gap-3">
            <div className="flex h-7 w-7 items-center justify-center rounded-md bg-(image:--gradient-primary)"><ShieldCheck className="h-4 w-4 text-primary-foreground" /></div>
            <span className="font-bold">Second Opinion</span>
            <span className="hidden truncate text-sm text-muted-foreground md:inline">· Automated Deploy Gate for Flagsmith</span>
            <div className="hidden sm:inline-flex rounded-lg border border-border bg-card/60 p-0.5 ml-2">
              <button
                onClick={() => setActiveTab("simulator")}
                className={cn("flex items-center gap-1.5 rounded-md px-2.5 py-1 text-xs font-medium transition-colors", activeTab === "simulator" ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:text-foreground")}
              >
                <Network className="h-3.5 w-3.5" /> Deploy Gate Topology
              </button>
              <button
                onClick={() => setActiveTab("blog")}
                className={cn("flex items-center gap-1.5 rounded-md px-2.5 py-1 text-xs font-medium transition-colors", activeTab === "blog" ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:text-foreground")}
              >
                <BookOpen className="h-3.5 w-3.5" /> Live Blog Demo
              </button>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <span className="shrink-0 rounded-full border border-emerald-500/40 bg-emerald-500/10 px-2.5 py-0.5 font-mono text-[11px] text-emerald-400 flex items-center gap-1.5">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" /> Engine Connected
            </span>
            <span className="shrink-0 rounded-full border border-accent/40 bg-accent/10 px-2.5 py-0.5 font-mono text-[11px] text-accent">for Flagsmith</span>
          </div>
        </div>
      </header>

      {activeTab === "blog" ? (
        <DemoBlog onBackToSimulator={() => setActiveTab("simulator")} />
      ) : (
        <main className="mx-auto max-w-7xl px-4 py-5">
          <div className="mb-5 flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
            <LayerTimeline active={activeLayer} completed={nextLayer} selected={layerFilter} onSelect={setLayerFilter} />
            <div className="inline-flex shrink-0 self-start rounded-lg border border-border bg-card p-1">
              {([["all", `All (${SCENARIOS.length})`], ["ship", `Ship · ${shipped}`], ["veto", `Blocked · ${vetoed}`]] as const).map(([k, label]) => (
                <button key={k} onClick={() => setFilter(k)}
                  className={cn("rounded-md px-2.5 py-1 text-xs font-medium transition-colors", filter === k ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:text-foreground")}>
                  {label}
                </button>
              ))}
            </div>
          </div>

          <TopologyCanvas
            rootRef={rootRef}
            root={<CurrentVersionCard ref={rootRef} running={running || busy} canStep={canStep} hasRun={nextLayer > 0 || running} speed={speed} onSpeed={setSpeed} onRun={runAll} onStep={step} onReset={reset} />}
            runs={runs}
            running={running || busy}
            isDimmed={isDimmed}
            onInspect={(s, layer) => setInspect({ s, layer: layer ?? null })}
          />

          <p className="mt-5 text-center font-mono text-[11px] text-muted-foreground">
            {done.length}/{SCENARIOS.length} verdicts · click a branch or any layer dot to inspect{layerFilter !== null && ` · filtering L${layerFilter + 1}`}
          </p>
        </main>
      )}

      <InspectorDrawer
        scenario={inspect?.s ?? null}
        run={inspect ? runs[inspect.s.id]! : null}
        focusLayer={inspect?.layer ?? null}
        onClose={() => setInspect(null)}
      />
    </div>
  );
}
