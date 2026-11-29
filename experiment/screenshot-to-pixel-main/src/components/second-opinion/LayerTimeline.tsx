import { ChevronRight } from "lucide-react";
import { LAYERS } from "@/lib/second-opinion/scenarioService";
import { cn } from "@/lib/utils";

export function LayerTimeline({ active, completed, selected, onSelect }: { active: number | null; completed: number; selected: number | null; onSelect: (l: number | null) => void }) {
  return (
    <div className="glass flex items-center gap-1 overflow-x-auto rounded-xl border border-border p-1.5">
      {LAYERS.map((l, i) => {
        const isActive = active === i;
        const isDone = i < completed;
        return (
          <div key={l.id} className="flex shrink-0 items-center">
            <button
              onClick={() => onSelect(selected === i ? null : i)}
              aria-pressed={selected === i}
              className={cn(
                "relative overflow-hidden rounded-lg border px-2.5 py-1.5 font-mono text-[11px] transition-colors",
                isActive ? "border-primary bg-primary/20 text-foreground" : isDone ? "border-success/40 bg-success/10 text-success" : "border-border text-muted-foreground hover:text-foreground",
                selected === i && "ring-2 ring-accent",
              )}
            >
              {isActive && <span className="pointer-events-none absolute inset-y-0 left-0 w-1/2 animate-scan bg-linear-to-r from-transparent via-primary-glow/50 to-transparent" />}
              <span className="relative">L{l.id}: {l.short}</span>
            </button>
            {i < LAYERS.length - 1 && <ChevronRight className={cn("mx-0.5 h-3.5 w-3.5", isDone ? "text-success" : "text-border")} />}
          </div>
        );
      })}
    </div>
  );
}
