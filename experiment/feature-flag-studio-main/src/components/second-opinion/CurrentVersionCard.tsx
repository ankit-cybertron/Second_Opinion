import { forwardRef } from "react";
import { Flag, Globe, Play, RotateCcw, SkipForward, Users } from "lucide-react";
import { Button } from "@/components/ui/button";
import { CURRENT_VERSION } from "@/lib/second-opinion/scenarioService";
import type { Speed } from "@/lib/second-opinion/types";
import type { PreviewData } from "./WebsitePreviewModal";
import { cn } from "@/lib/utils";

interface Props {
  running: boolean;
  canStep: boolean;
  hasRun: boolean;
  speed: Speed;
  onSpeed: (s: Speed) => void;
  onRun: () => void;
  onStep: () => void;
  onReset: () => void;
  onOpenPreview: (data: PreviewData) => void;
}

export const CurrentVersionCard = forwardRef<HTMLDivElement, Props>(function CurrentVersionCard(
  { running, canStep, hasRun, speed, onSpeed, onRun, onStep, onReset, onOpenPreview },
  ref,
) {
  const v = CURRENT_VERSION;
  return (
    <div ref={ref} className="glass relative z-10 mx-auto w-full max-w-3xl overflow-hidden rounded-2xl border border-primary/50 p-4 shadow-glow">
      <div className="absolute inset-x-0 top-0 h-px bg-(image:--gradient-primary)" />
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div className="min-w-0">
          <div className="flex items-center gap-2 font-mono text-[11px] uppercase tracking-widest text-primary-glow">
            <span className="h-2 w-2 animate-pulse rounded-full bg-success shadow-[0_0_8px_var(--success)]" /> root · production
          </div>
          <h2 className="mt-1 text-xl font-bold">
            Current Version <span className="font-mono text-sm text-muted-foreground">{v.version} · {v.branch}</span>
          </h2>
          <div className="mt-2 flex flex-wrap gap-1.5 font-mono text-[11px]">
            <span className="inline-flex items-center gap-1 rounded-md border border-border bg-muted/60 px-2 py-0.5"><Flag className="h-3 w-3 text-accent" />{v.flag}</span>
            <span className="rounded-md border border-border bg-muted/60 px-2 py-0.5">baseline: {v.baseline}</span>
            <span className="inline-flex items-center gap-1 rounded-md border border-border bg-muted/60 px-2 py-0.5"><Users className="h-3 w-3" />{v.users}</span>
            <button
              type="button"
              onClick={() => onOpenPreview({ id: "main", name: "Current Version (v0.1.0)", branch: "main", verdict: "SHIP", exitCode: 0 })}
              className="inline-flex items-center gap-1 rounded-md border border-border bg-muted/60 px-2 py-0.5 text-foreground hover:border-primary hover:text-primary transition-colors cursor-pointer"
              title="Preview baseline website version"
            >
              <Globe className="h-3 w-3 text-accent" />
              <span>Preview Site ↗</span>
            </button>
          </div>
        </div>
        <div className="flex shrink-0 flex-col items-stretch gap-2 md:items-end">
          <div className="flex flex-wrap gap-2">
            <Button onClick={onRun} disabled={running || !canStep} className="bg-accent font-semibold text-accent-foreground hover:bg-accent/90">
              <Play className="h-4 w-4" /> {running ? "Simulating…" : "Run Full Simulation"}
            </Button>
            <Button variant="secondary" onClick={onStep} disabled={running || !canStep}>
              <SkipForward className="h-4 w-4" /> Step Next Layer
            </Button>
            <Button variant="outline" size="icon" onClick={onReset} disabled={!hasRun} aria-label="Reset">
              <RotateCcw className="h-4 w-4" />
            </Button>
          </div>
          <div className="inline-flex items-center gap-1 self-start rounded-md border border-border bg-muted/50 p-0.5 md:self-end" role="group" aria-label="Speed">
            <span className="px-1.5 font-mono text-[10px] uppercase text-muted-foreground">speed</span>
            {(["1x", "2x", "instant"] as const).map((s) => (
              <button key={s} onClick={() => onSpeed(s)}
                className={cn("rounded px-2 py-0.5 font-mono text-[11px] capitalize", speed === s ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:text-foreground")}>
                {s}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
});
