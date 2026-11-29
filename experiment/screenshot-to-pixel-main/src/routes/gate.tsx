import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useRef, useState } from "react";
import { ArrowLeft, BookOpen, ShieldCheck } from "lucide-react";
import { CurrentVersionCard } from "@/components/second-opinion/CurrentVersionCard";
import { InspectorDrawer } from "@/components/second-opinion/InspectorDrawer";
import { LayerTimeline } from "@/components/second-opinion/LayerTimeline";
import { TopologyCanvas } from "@/components/second-opinion/TopologyCanvas";
import {
  LAYERS,
  SCENARIOS,
  SPEED_MS,
  initialRunState,
  resolveLayer,
  startLayer,
} from "@/lib/second-opinion/scenarioService";
import type { BranchRunState, BranchScenario, Speed } from "@/lib/second-opinion/types";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/gate")({
  head: () => ({
    meta: [
      { title: "Second Opinion — Flagsmith Deploy Gate & Decision Tree" },
      {
        name: "description",
        content:
          "Run 7 statistical verification layers across every Flagsmith feature-flag branch before you ship.",
      },
    ],
  }),
  component: GatePage,
});

type Filter = "all" | "ship" | "veto";
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

function GatePage() {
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
  useEffect(() => {
    speedRef.current = speed;
  }, [speed]);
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
    if (gen === genRef.current) {
      setRunning(false);
      setActiveLayer(null);
    }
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
    <div className="min-h-screen bg-slate-950 text-slate-100 font-sans pb-12 selection:bg-sky-500/30">
      {/* Top Navigation Bar connecting to Blog */}
      <header className="sticky top-0 z-30 border-b border-slate-800 bg-slate-900/90 backdrop-blur-md px-4 py-3">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Link
              to="/"
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-semibold text-slate-200 hover:bg-slate-700 transition"
            >
              <ArrowLeft className="h-3.5 w-3.5" /> Back to The Dispatch Blog
            </Link>
            <div className="flex items-center gap-2">
              <div className="flex h-7 w-7 items-center justify-center rounded-md bg-sky-500/20 text-sky-400 border border-sky-500/40">
                <ShieldCheck className="h-4 w-4" />
              </div>
              <span className="font-bold text-sm text-white">Second Opinion</span>
              <span className="hidden md:inline text-xs text-slate-400">
                · Automated Deploy Gate for Flagsmith Experimentation
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <span className="rounded-full border border-emerald-500/40 bg-emerald-500/10 px-2.5 py-0.5 font-mono text-[11px] text-emerald-400 flex items-center gap-1.5">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" /> Pre-Baked Engine Results
            </span>
            <span className="rounded-full border border-sky-500/40 bg-sky-500/10 px-2.5 py-0.5 font-mono text-[11px] text-sky-400">
              Track 03
            </span>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-6">
        <div className="mb-6 flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <LayerTimeline
            active={activeLayer}
            completed={nextLayer}
            selected={layerFilter}
            onSelect={setLayerFilter}
          />
          <div className="inline-flex shrink-0 self-start rounded-lg border border-slate-800 bg-slate-900 p-1">
            {(
              [
                ["all", `All (${SCENARIOS.length})`],
                ["ship", `Ship · ${shipped}`],
                ["veto", `Blocked · ${vetoed}`],
              ] as const
            ).map(([k, label]) => (
              <button
                key={k}
                onClick={() => setFilter(k)}
                className={cn(
                  "rounded-md px-3 py-1 text-xs font-medium transition-colors",
                  filter === k
                    ? "bg-sky-600 text-white"
                    : "text-slate-400 hover:text-slate-200"
                )}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        <TopologyCanvas
          rootRef={rootRef}
          root={
            <CurrentVersionCard
              ref={rootRef}
              running={running || busy}
              canStep={canStep}
              hasRun={nextLayer > 0 || running}
              speed={speed}
              onSpeed={setSpeed}
              onRun={runAll}
              onStep={step}
              onReset={reset}
            />
          }
          runs={runs}
          running={running || busy}
          isDimmed={isDimmed}
          onInspect={(s, layer) => setInspect({ s, layer: layer ?? null })}
        />

        <p className="mt-6 text-center font-mono text-xs text-slate-500">
          {done.length}/{SCENARIOS.length} branches evaluated · Click any branch or layer dot to inspect root cause
        </p>
      </main>

      <InspectorDrawer
        scenario={inspect?.s ?? null}
        run={inspect ? runs[inspect.s.id]! : null}
        focusLayer={inspect?.layer ?? null}
        onClose={() => setInspect(null)}
      />
    </div>
  );
}
