import { useLayoutEffect, useRef, useState } from "react";
import { SCENARIOS } from "@/lib/second-opinion/scenarioService";
import type { BranchRunState, BranchScenario } from "@/lib/second-opinion/types";
import type { PreviewData } from "./WebsitePreviewModal";
import { BranchNode } from "./BranchNode";

interface Props {
  root: React.ReactNode;
  rootRef: React.RefObject<HTMLDivElement | null>;
  runs: Record<string, BranchRunState>;
  running: boolean;
  isDimmed: (s: BranchScenario) => boolean;
  onInspect: (s: BranchScenario, layer?: number) => void;
  onOpenPreview: (data: PreviewData) => void;
}

type Path = { id: string; d: string };

export function TopologyCanvas({ root, rootRef, runs, running, isDimmed, onInspect, onOpenPreview }: Props) {
  const wrapRef = useRef<HTMLDivElement>(null);
  const nodeRefs = useRef<Record<string, HTMLDivElement | null>>({});
  const [paths, setPaths] = useState<Path[]>([]);
  const [size, setSize] = useState({ w: 0, h: 0 });
  const [hovered, setHovered] = useState<string | null>(null);

  useLayoutEffect(() => {
    const wrap = wrapRef.current;
    if (!wrap) return;
    const measure = () => {
      const wb = wrap.getBoundingClientRect();
      const rb = rootRef.current?.getBoundingClientRect();
      if (!rb) return;
      const x0 = rb.left + rb.width / 2 - wb.left;
      const y0 = rb.bottom - wb.top;
      setSize({ w: wb.width, h: wb.height });
      setPaths(
        SCENARIOS.map((s) => {
          const nb = nodeRefs.current[s.id]?.getBoundingClientRect();
          if (!nb) return { id: s.id, d: "" };
          const x1 = nb.left + nb.width / 2 - wb.left;
          const y1 = nb.top - wb.top;
          const my = (y1 - y0) / 2;
          return { id: s.id, d: `M ${x0} ${y0} C ${x0} ${y0 + my}, ${x1} ${y1 - my}, ${x1} ${y1}` };
        }),
      );
    };
    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(wrap);
    return () => ro.disconnect();
  }, [rootRef]);

  return (
    <div ref={wrapRef} className="relative">
      <svg className="pointer-events-none absolute inset-0" width={size.w} height={size.h} aria-hidden>
        <defs>
          <filter id="so-glow"><feGaussianBlur stdDeviation="2.5" result="b" /><feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
        </defs>
        {paths.map((p) => {
          const s = SCENARIOS.find((x) => x.id === p.id)!;
          const run = runs[p.id]!;
          const hot = hovered === p.id;
          const color = run.done
            ? s.verdict === "SHIP" ? "var(--success)" : s.verdict === "HOLD" ? "var(--warning)" : "var(--destructive)"
            : "var(--primary)";
          const live = running && !run.done;
          return (
            <g key={p.id} opacity={isDimmed(s) ? 0.15 : 1}>
              <path d={p.d} fill="none" stroke={color} strokeOpacity={hot ? 0.95 : run.done ? 0.55 : 0.3} strokeWidth={hot ? 2.5 : 1.5} filter={hot || run.done ? "url(#so-glow)" : undefined} />
              {live && <path d={p.d} fill="none" stroke="var(--primary-glow)" strokeWidth={3} strokeLinecap="round" strokeDasharray="14 386" className="animate-dash" filter="url(#so-glow)" />}
            </g>
          );
        })}
      </svg>

      <div className="relative">{root}</div>

      <div className="relative mt-20 grid grid-cols-2 gap-3 sm:grid-cols-3 md:grid-cols-4 xl:grid-cols-7">
        {SCENARIOS.map((s) => (
          <BranchNode
            key={s.id}
            ref={(el) => { nodeRefs.current[s.id] = el; }}
            scenario={s}
            run={runs[s.id]!}
            dimmed={isDimmed(s)}
            hovered={hovered === s.id}
            onHover={(h) => setHovered(h ? s.id : null)}
            onInspect={(layer) => onInspect(s, layer)}
            onOpenPreview={onOpenPreview}
          />
        ))}
      </div>
    </div>
  );
}
