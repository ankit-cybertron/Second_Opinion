import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useRef, useState } from "react";
import { ShieldCheck, FileText, HelpCircle, Info } from "lucide-react";
import { CurrentVersionCard } from "@/components/second-opinion/CurrentVersionCard";
import { InspectorDrawer } from "@/components/second-opinion/InspectorDrawer";
import { LayerTimeline } from "@/components/second-opinion/LayerTimeline";
import { TopologyCanvas } from "@/components/second-opinion/TopologyCanvas";
import { WebsitePreviewModal, type PreviewData } from "@/components/second-opinion/WebsitePreviewModal";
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
  const [filter, setFilter] = useState<Filter>("all");
  const [layerFilter, setLayerFilter] = useState<number | null>(null);
  const [inspect, setInspect] = useState<{ s: BranchScenario; layer: number | null } | null>(null);
  const [preview, setPreview] = useState<PreviewData | null>(null);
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
          <div className="flex min-w-0 items-center gap-2.5">
            <img src="/logo.svg" alt="Second Opinion" className="h-7 w-7 shrink-0 object-contain" />
            <div className="flex flex-col sm:flex-row sm:items-center sm:gap-2">
              <span className="font-bold text-base tracking-tight text-foreground">Second Opinion</span>
              <span className="hidden truncate text-xs text-muted-foreground lg:inline">
                · Your dashboard says <span className="text-gradient font-semibold">ship it</span>. Get a second opinion.
              </span>
            </div>
          </div>
          <div className="flex items-center gap-1.5 sm:gap-2">
            <a
              href="/report.html"
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 rounded-md border border-transparent px-2.5 py-1 text-xs font-medium text-muted-foreground transition-colors hover:border-border hover:bg-card hover:text-foreground"
              title="View full diagnostics report"
            >
              <FileText className="h-3.5 w-3.5 text-accent" />
              <span>Report</span>
            </a>
            <a
              href="/help.html"
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 rounded-md border border-transparent px-2.5 py-1 text-xs font-medium text-muted-foreground transition-colors hover:border-border hover:bg-card hover:text-foreground"
              title="How to Use & CLI guide"
            >
              <HelpCircle className="h-3.5 w-3.5 text-accent" />
              <span className="hidden xs:inline">How to Use</span>
              <span className="xs:hidden">Help</span>
            </a>
            <a
              href="/about.html"
              target="_blank"
              rel="noopener noreferrer"
              className="hidden md:inline-flex items-center gap-1.5 rounded-md border border-transparent px-2.5 py-1 text-xs font-medium text-muted-foreground transition-colors hover:border-border hover:bg-card hover:text-foreground"
              title="About & 7-layer verification architecture"
            >
              <Info className="h-3.5 w-3.5 text-accent" />
              <span>About &amp; Math</span>
            </a>
            <a
              href="https://flagsmith.com"
              target="_blank"
              rel="noopener noreferrer"
              className="shrink-0 flex items-center gap-1.5 rounded-full border border-purple-500/40 bg-purple-500/10 hover:bg-purple-500/20 px-2.5 py-1 text-[11px] font-mono text-purple-200 transition-colors"
              title="Engineered for self-hosted Flagsmith experimentation"
            >
              <img src="/flagsmith_logo.svg" alt="Flagsmith" className="h-3.5 w-auto object-contain" />
              <span className="hidden sm:inline">for Flagsmith</span>
            </a>
          </div>
        </div>
      </header>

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
              onOpenPreview={setPreview}
            />
          }
          runs={runs}
          running={running || busy}
          isDimmed={isDimmed}
          onInspect={(s, layer) => setInspect({ s, layer: layer ?? null })}
          onOpenPreview={setPreview}
        />

        <p className="mt-5 text-center font-mono text-[11px] text-muted-foreground">
          {done.length}/{SCENARIOS.length} verdicts · click a branch or any layer dot to inspect{layerFilter !== null && ` · filtering L${layerFilter + 1}`}
        </p>
      </main>

      <InspectorDrawer
        scenario={inspect?.s ?? null}
        run={inspect ? runs[inspect.s.id]! : null}
        focusLayer={inspect?.layer ?? null}
        onClose={() => setInspect(null)}
      />

      <WebsitePreviewModal
        preview={preview}
        onClose={() => setPreview(null)}
      />
    </div>
  );
}
