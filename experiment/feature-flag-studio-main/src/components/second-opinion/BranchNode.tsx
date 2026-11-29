import { forwardRef } from "react";
import { AlertTriangle, Check, GitBranch, Globe, Minus, X } from "lucide-react";
import { EXIT_LABEL, LAYERS } from "@/lib/second-opinion/scenarioService";
import type { BranchRunState, BranchScenario, RunStatus } from "@/lib/second-opinion/types";
import type { PreviewData } from "./WebsitePreviewModal";
import { cn } from "@/lib/utils";
import { nodeClass, verdictClass } from "./status";

const DOT: Record<string, string> = { SHIP: "bg-success", HOLD: "bg-warning", DONT_SHIP: "bg-destructive" };

function Glyph({ s }: { s: RunStatus }) {
  if (s === "PASS") return <Check className="h-2.5 w-2.5" />;
  if (s === "FAIL") return <X className="h-2.5 w-2.5" />;
  if (s === "WARN") return <AlertTriangle className="h-2.5 w-2.5" />;
  if (s === "SKIP") return <Minus className="h-2.5 w-2.5" />;
  return null;
}

interface Props {
  scenario: BranchScenario;
  run: BranchRunState;
  dimmed: boolean;
  hovered: boolean;
  onHover: (h: boolean) => void;
  onInspect: (layer?: number) => void;
  onOpenPreview: (data: PreviewData) => void;
}

export const BranchNode = forwardRef<HTMLDivElement, Props>(function BranchNode({ scenario, run, dimmed, hovered, onHover, onInspect, onOpenPreview }, ref) {
  const haltIdx = run.layerStatuses.findIndex((s) => s === "FAIL" || s === "WARN");
  const halted = haltIdx >= 0;
  const scanning = run.activeLayer !== null && run.layerStatuses[run.activeLayer] === "RUNNING";
  return (
    <div
      ref={ref}
      role="button"
      tabIndex={0}
      onClick={() => onInspect()}
      onKeyDown={(e) => e.key === "Enter" && onInspect()}
      onMouseEnter={() => onHover(true)}
      onMouseLeave={() => onHover(false)}
      className={cn(
        "glass relative cursor-pointer rounded-xl border p-3 transition-all duration-300",
        hovered ? "border-primary shadow-glow -translate-y-0.5" : "border-border",
        run.done && !halted && "border-success/50",
        halted && (scenario.verdict === "HOLD" ? "border-warning/60" : "border-destructive/60"),
        halted && scenario.verdict !== "HOLD" && "animate-shake",
        scanning && "border-primary/70",
        dimmed && "opacity-25",
      )}
    >
      <div className="flex items-center gap-1.5">
        <span className={cn("h-1.5 w-1.5 shrink-0 rounded-full", run.done ? DOT[scenario.verdict] : scanning ? "animate-pulse bg-primary-glow" : "bg-muted-foreground/40")} />
        <GitBranch className="h-3 w-3 shrink-0 text-primary-glow" />
        <span className="truncate font-mono text-[11px] font-semibold" title={scenario.branch}>{scenario.branch.replace("feature/", "")}</span>
      </div>
      <div className="mt-1 flex items-center justify-between pl-3">
        <p className="truncate text-[10px] text-muted-foreground">{scenario.team}</p>
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            onOpenPreview({
              id: scenario.id,
              name: scenario.name,
              branch: scenario.branch,
              verdict: scenario.verdict,
              exitCode: scenario.exitCode,
            });
          }}
          className="inline-flex items-center gap-1 rounded border border-border bg-muted/60 px-1.5 py-0.5 font-mono text-[9px] text-muted-foreground hover:border-primary hover:text-foreground transition-colors cursor-pointer"
          title={`Preview website version for ${scenario.branch}`}
        >
          <Globe className="h-2.5 w-2.5 text-primary-glow" />
          <span>Preview ↗</span>
        </button>
      </div>

      <div className="mt-3 flex justify-between">
        {LAYERS.map((l, i) => {
          const s = run.layerStatuses[i] ?? "IDLE";
          return (
            <button
              key={l.id}
              type="button"
              title={`L${l.id} · ${l.name}`}
              aria-label={`${scenario.branch} L${l.id}`}
              onClick={(e) => { e.stopPropagation(); onInspect(i); }}
              className={cn("flex h-4 w-4 items-center justify-center rounded-full border font-mono text-[7px] transition-all", nodeClass[s], s === "SKIP" && "opacity-40")}
            >
              {s === "IDLE" ? l.id : <Glyph s={s} />}
            </button>
          );
        })}
      </div>

      <div className="mt-3 min-h-[38px]">
        {run.done ? (
          <>
            <span className={cn("inline-block whitespace-nowrap rounded border px-1.5 py-0.5 font-mono text-[10px] font-semibold", verdictClass[scenario.verdict])}>
              {EXIT_LABEL[scenario.verdict]}
            </span>
            {halted && (
              <p className={cn("mt-1 font-mono text-[9px] leading-tight font-semibold", scenario.verdict === "HOLD" ? "text-warning" : "text-destructive")}>
                HALTED AT L{haltIdx + 1}: {scenario.haltLabel}
              </p>
            )}
          </>
        ) : scanning ? (
          <span className="font-mono text-[10px] text-primary-glow">scanning L{(run.activeLayer ?? 0) + 1}…</span>
        ) : (
          <span className="font-mono text-[10px] text-muted-foreground">{run.activeLayer === null ? "idle" : `passed L${run.activeLayer + 1}`}</span>
        )}
      </div>
    </div>
  );
});
