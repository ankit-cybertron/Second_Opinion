import { FlaskConical, Monitor, Smartphone, ShieldCheck, ArrowRight } from "lucide-react";
import { Link } from "@tanstack/react-router";
import { Button } from "./ui/button";
import { variantLabels, variantBranchMap, type Variant, type Device } from "@/lib/types";

export function DevExperimentBanner({
  variant,
  device,
  onVariant,
  onDevice,
}: {
  variant: Variant;
  device: Device;
  onVariant: (v: Variant) => void;
  onDevice: (d: Device) => void;
}) {
  const branchInfo = variantBranchMap[variant] ?? { branch: "main", verdict: "SHIP", exitCode: 0 };

  return (
    <div className="experiment-bar">
      <div className="experiment-inner flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <span className="experiment-flag flex items-center gap-1.5">
            <FlaskConical size={14} className="text-sky-500" />
            <span>Flagsmith Flag:</span>
            <code>checkout_button</code>
          </span>
          <span className="experiment-divider" />
          <label className="experiment-select flex items-center gap-1.5">
            <span>Viewing:</span>
            <select
              aria-label="Experiment variant"
              value={variant}
              onChange={(e) => onVariant(e.target.value as Variant)}
              className="bg-white border border-slate-300 rounded px-2 py-0.5 text-xs font-semibold text-slate-800"
            >
              {Object.entries(variantLabels).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </label>
          <span className="experiment-divider" />
          <div className="device-switch flex items-center gap-1">
            <span>Trait:</span>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => onDevice(device === "desktop" ? "mobile" : "desktop")}
              aria-label={`Switch to ${device === "desktop" ? "mobile" : "desktop"} view`}
              className="text-xs h-7"
            >
              {device === "desktop" ? <Monitor size={14} /> : <Smartphone size={14} />}
              {device === "desktop" ? "Desktop" : "Mobile"}
            </Button>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <span
            className={`font-mono text-[11px] font-bold px-2 py-0.5 rounded border ${
              branchInfo.exitCode === 0
                ? "bg-emerald-100 text-emerald-800 border-emerald-300"
                : branchInfo.exitCode === 10
                ? "bg-amber-100 text-amber-800 border-amber-300"
                : "bg-rose-100 text-rose-800 border-rose-300"
            }`}
          >
            {branchInfo.branch} · Exit {branchInfo.exitCode} ({branchInfo.verdict})
          </span>
          <Link
            to="/gate"
            className="inline-flex items-center gap-1 rounded bg-slate-900 text-white px-2.5 py-1 text-xs font-semibold hover:bg-slate-800 transition"
          >
            <ShieldCheck size={13} className="text-sky-400" /> Inspect in Gate <ArrowRight size={12} />
          </Link>
        </div>
      </div>
    </div>
  );
}
