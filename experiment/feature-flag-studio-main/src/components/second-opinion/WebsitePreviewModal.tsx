import React, { useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  BookOpen,
  Check,
  CheckCircle2,
  Clock,
  ExternalLink,
  Flame,
  Globe,
  Heart,
  HelpCircle,
  Laptop,
  Mail,
  RefreshCw,
  RotateCcw,
  ShieldAlert,
  ShieldCheck,
  Smartphone,
  Sparkles,
  Terminal,
  X,
} from "lucide-react";

export interface PreviewData {
  id: string;
  name: string;
  branch: string;
  verdict: "SHIP" | "DON'T SHIP" | "HOLD";
  exitCode: number;
}

interface Props {
  preview: PreviewData | null;
  onClose: () => void;
}

export function WebsitePreviewModal({ preview, onClose }: Props) {
  if (!preview) return null;

  const [device, setDevice] = useState<"desktop" | "mobile">("desktop");
  const [refundCount, setRefundCount] = useState(14);
  const [subscribed, setSubscribed] = useState(false);
  const [email, setEmail] = useState("");
  const [liked, setLiked] = useState(false);
  const [honestBought, setHonestBought] = useState(false);
  const [noveltyDay, setNoveltyDay] = useState<"day1" | "day3">("day1");
  const [peekingDay, setPeekingDay] = useState<number>(3);

  const isMain = preview.id === "main";
  const url = isMain
    ? "https://dispatch.dev?version=v0.1.0&flag=checkout_button&variant=control"
    : `https://dispatch.dev?branch=${preview.branch}&flag=checkout_button&variant=treatment`;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/85 backdrop-blur-md p-2 sm:p-4 animate-in fade-in-0 duration-200">
      <div className="flex flex-col w-full max-w-4xl max-h-[94vh] bg-slate-900 border border-slate-700 rounded-2xl shadow-2xl overflow-hidden">
        {/* Browser Top Window Bar */}
        <div className="flex items-center justify-between px-4 py-3 bg-slate-950 border-b border-slate-800 shrink-0">
          <div className="flex items-center gap-2">
            <div className="flex gap-1.5">
              <span className="w-3 h-3 rounded-full bg-rose-500/80" />
              <span className="w-3 h-3 rounded-full bg-amber-500/80" />
              <span className="w-3 h-3 rounded-full bg-emerald-500/80" />
            </div>
            <div className="ml-3 hidden sm:flex items-center gap-2 px-3 py-1 bg-slate-900 border border-slate-800 rounded-md font-mono text-xs text-slate-400 max-w-md truncate">
              <Globe className="h-3 w-3 text-sky-400 shrink-0" />
              <span className="truncate">{url}</span>
            </div>
          </div>

          {/* Device & Controls */}
          <div className="flex items-center gap-2">
            <div className="flex items-center rounded-lg border border-slate-800 bg-slate-900 p-0.5 text-xs">
              <button
                onClick={() => setDevice("desktop")}
                className={`flex items-center gap-1.5 px-2.5 py-1 rounded-md transition font-medium ${
                  device === "desktop" ? "bg-slate-800 text-white font-semibold" : "text-slate-400 hover:text-slate-200"
                }`}
              >
                <Laptop className="h-3.5 w-3.5" /> Desktop
              </button>
              <button
                onClick={() => setDevice("mobile")}
                className={`flex items-center gap-1.5 px-2.5 py-1 rounded-md transition font-medium ${
                  device === "mobile" ? "bg-slate-800 text-white font-semibold" : "text-slate-400 hover:text-slate-200"
                }`}
              >
                <Smartphone className="h-3.5 w-3.5" /> Mobile
              </button>
            </div>

            <button
              onClick={onClose}
              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
              aria-label="Close Preview"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
        </div>

        {/* Website Viewport Area */}
        <div className="flex-1 overflow-y-auto bg-slate-950 p-4 sm:p-6 flex justify-center items-start">
          <div
            className={`w-full bg-white text-slate-900 transition-all duration-300 shadow-2xl overflow-hidden relative flex flex-col ${
              device === "mobile"
                ? "max-w-sm rounded-3xl border-8 border-slate-800 min-h-[620px] max-h-[620px]"
                : "max-w-3xl rounded-xl border border-slate-200 min-h-[540px]"
            }`}
          >
            {/* Website Internal Header */}
            <div className="border-b border-slate-200 px-5 py-3 flex items-center justify-between bg-white shrink-0">
              <div className="flex items-center gap-2 font-serif font-bold text-slate-900 text-lg">
                <span>The Dispatch<span className="text-sky-600">.</span></span>
              </div>
              <div className="flex items-center gap-2 text-xs font-medium text-slate-600">
                <span className="hidden sm:inline">Essays</span>
                <span className="hidden sm:inline">Systems</span>
                <span className={`px-2 py-0.5 rounded text-[11px] font-mono font-bold ${
                  preview.exitCode === 0 ? "bg-emerald-100 text-emerald-800" :
                  preview.exitCode === 10 ? "bg-amber-100 text-amber-800" : "bg-rose-100 text-rose-800"
                }`}>
                  {isMain ? "Baseline · 9.7% CVR" : `${preview.branch} (${preview.verdict})`}
                </span>
              </div>
            </div>

            {/* Top Scenario Status Banners */}
            {preview.id === "checkout-v2" && (
              <div className="bg-emerald-600 text-white px-4 py-2 text-xs font-semibold flex items-center justify-between shrink-0 shadow-sm">
                <span className="flex items-center gap-1.5"><Check className="h-3.5 w-3.5" /> Honest Win: 1-Click Fast Checkout Active</span>
                <span className="font-mono text-[11px] bg-emerald-700/80 px-2 py-0.5 rounded">+29.9% Lift</span>
              </div>
            )}

            {preview.id === "new-checkout" && (
              <div className="bg-rose-600 text-white px-4 py-2 text-xs font-semibold flex items-center justify-between shrink-0 shadow-sm">
                <span className="flex items-center gap-1.5"><ShieldAlert className="h-3.5 w-3.5" /> Simpson's Paradox: Mobile Regressed by -16.2%</span>
                <span className="font-mono text-[11px] bg-rose-700/80 px-2 py-0.5 rounded">VETO · EXIT 20</span>
              </div>
            )}

            {preview.id === "instant-refund" && (
              <div className="bg-rose-600 text-white px-4 py-2 text-xs font-semibold flex items-center justify-between shrink-0 shadow-sm">
                <span className="flex items-center gap-1.5"><ShieldAlert className="h-3.5 w-3.5" /> Guardrail Breach: Customer Refunds Spike +81.8%</span>
                <span className="font-mono text-[11px] bg-rose-700/80 px-2 py-0.5 rounded">VETO · EXIT 20</span>
              </div>
            )}

            {preview.id === "fast-signup" && (
              <div className="bg-rose-600 text-white px-4 py-2 text-xs font-semibold flex items-center justify-between shrink-0 shadow-sm">
                <span className="flex items-center gap-1.5"><AlertTriangle className="h-3.5 w-3.5" /> Sample Ratio Mismatch: 70/30 Split Failure (p &lt; 10⁻¹⁵)</span>
                <span className="font-mono text-[11px] bg-rose-700/80 px-2 py-0.5 rounded">VETO · EXIT 20</span>
              </div>
            )}

            {preview.id === "flash-sale" && (
              <div className="bg-amber-500 text-slate-950 px-4 py-2 text-xs font-bold flex items-center justify-between shrink-0 shadow-sm animate-pulse">
                <span className="flex items-center gap-1.5"><Flame className="h-3.5 w-3.5" /> FLASH PROMO: 50% Off Annual Pass (Expires Soon)</span>
                <span className="font-mono text-[11px] bg-black/10 px-2 py-0.5 rounded">Novelty Decay</span>
              </div>
            )}

            {preview.id === "daily-peeking" && (
              <div className="bg-sky-100 border-b border-sky-200 text-sky-900 px-4 py-2 text-xs font-medium flex items-center justify-between shrink-0">
                <span className="flex items-center gap-1.5"><Clock className="h-3.5 w-3.5" /> A/A Test Peeking Simulation · mSPRT Guard</span>
                <span className="font-mono text-[11px] text-sky-700">HOLD · EXIT 10</span>
              </div>
            )}

            {preview.id === "dirty-telemetry" && (
              <div className="bg-amber-500 text-slate-950 px-4 py-2 text-xs font-bold flex items-center justify-between shrink-0 shadow-sm">
                <span className="flex items-center gap-1.5"><Terminal className="h-3.5 w-3.5" /> Telemetry Defect: 15% Case Mismatch Dropped in Ingestion</span>
                <span className="font-mono text-[11px] bg-black/10 px-2 py-0.5 rounded">HOLD · EXIT 10</span>
              </div>
            )}

            {/* Scrollable Article Content */}
            <div className="flex-1 overflow-y-auto p-5 sm:p-8 relative">
              <div className="flex items-center gap-2 text-xs font-mono text-slate-500 mb-2">
                <span className="font-bold text-sky-700 uppercase">SYSTEMS ARCHITECTURE</span>
                <span>·</span>
                <span>Nov 29, 2026</span>
                <span>·</span>
                <span>6 min read</span>
              </div>

              <h1 className="text-xl sm:text-2xl font-bold font-serif text-slate-900 mb-3 leading-snug">
                Why High-Velocity Engineering Teams Need Automated Release Gates
              </h1>

              <p className="text-xs sm:text-sm text-slate-600 leading-relaxed mb-4">
                Feature flags decouple code delivery from release risks. With Flagsmith, developers can toggle features instantly. But without automated verification gates, hidden regressions slip directly into production.
              </p>

              <p className="text-xs sm:text-sm text-slate-600 leading-relaxed mb-4">
                In multi-variant rollouts, top-line metrics often mask segment failures. A dashboard might report a 99.7% win probability, while underlying cohorts suffer catastrophic conversion degradation.
              </p>

              {/* 1. CHECKOUT-V2 (Honest Win) */}
              {preview.id === "checkout-v2" && (
                <div className="my-5 rounded-xl border border-emerald-300 bg-emerald-50/70 p-4 sm:p-5 shadow-sm">
                  <div className="flex items-center justify-between mb-2">
                    <span className="font-bold text-emerald-950 text-sm">⚡ Pro Membership: Instant 1-Click Buy</span>
                    <span className="bg-emerald-600 text-white text-[11px] font-bold px-2 py-0.5 rounded">+29.9% Win</span>
                  </div>
                  <p className="text-xs text-emerald-800 mb-3">
                    Fast checkout modal with saved payment method. Clean conversion lift, zero guardrail regressions, balanced 50/50 allocation.
                  </p>
                  {honestBought ? (
                    <div className="flex items-center gap-2 p-2.5 rounded-lg bg-emerald-100 text-emerald-900 text-xs font-semibold">
                      <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                      <span>Membership Activated! Second Opinion verified genuine lift.</span>
                    </div>
                  ) : (
                    <button
                      onClick={() => setHonestBought(true)}
                      className="w-full rounded-md bg-emerald-600 hover:bg-emerald-700 text-white font-bold py-2 text-xs transition shadow-sm"
                    >
                      Buy 1-Year Pass for $49
                    </button>
                  )}
                </div>
              )}

              {/* 2. INSTANT-REFUND (Guardrail Spike) */}
              {preview.id === "instant-refund" && (
                <div className="my-5 rounded-xl border-2 border-rose-400 bg-rose-50/90 p-4 sm:p-5 shadow-md">
                  <div className="flex items-start gap-2.5">
                    <ShieldAlert className="h-5 w-5 text-rose-600 shrink-0 mt-0.5" />
                    <div className="flex-1">
                      <div className="font-bold text-rose-950 text-sm">Start 7-Day Free Trial (Auto-Billed)</div>
                      <p className="text-xs text-rose-800 mt-1 leading-relaxed">
                        Purchases rose +25.9%, but fine print automatically recurring billing led to an explosive <strong>+81.8% spike in refund requests</strong>!
                      </p>
                      <div className="mt-3 flex items-center justify-between bg-white/80 p-2.5 rounded-lg border border-rose-200">
                        <button
                          onClick={() => setRefundCount((c) => c + 1)}
                          className="rounded-md bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-700 transition shadow-xs"
                        >
                          ⚡ Request 1-Click Refund
                        </button>
                        <span className="text-xs font-mono font-bold text-rose-700">
                          Refunds Fired: {refundCount} (+81.8%)
                        </span>
                      </div>
                      <p className="mt-2 text-[10px] text-rose-600 font-mono">
                        Vetoed by Second Opinion C3: Guardrail breach exceeds tolerance.
                      </p>
                    </div>
                  </div>
                </div>
              )}

              {/* 3. FAST-SIGNUP (Sample Ratio Mismatch) */}
              {preview.id === "fast-signup" && (
                <div className="my-5 rounded-xl border-2 border-rose-400 bg-rose-50/90 p-4 sm:p-5 shadow-md">
                  <div className="flex items-start gap-2.5">
                    <AlertTriangle className="h-5 w-5 text-rose-600 shrink-0 mt-0.5" />
                    <div className="flex-1">
                      <div className="font-bold text-rose-950 text-sm">Traffic Allocation Failure (SRM)</div>
                      <p className="text-xs text-rose-800 mt-1 leading-relaxed">
                        Client SDK hashing defect improperly allocated <strong>70.2%</strong> of users into Treatment while Control received only <strong>29.8%</strong>.
                      </p>
                      <div className="mt-3">
                        <div className="flex justify-between text-xs font-mono font-bold text-slate-700 mb-1">
                          <span>Control (29.8%)</span>
                          <span>Treatment (70.2%)</span>
                        </div>
                        <div className="h-3 w-full rounded-full bg-slate-200 overflow-hidden flex">
                          <div className="bg-slate-500 w-[29.8%]" />
                          <div className="bg-rose-500 w-[70.2%]" />
                        </div>
                      </div>
                      <p className="mt-2 text-[10px] text-rose-700 font-mono">
                        Chi-square p = 1.4 × 10⁻⁴². Data is mathematically invalid for statistical inference!
                      </p>
                    </div>
                  </div>
                </div>
              )}

              {/* 4. FLASH-SALE (Novelty Decay) */}
              {preview.id === "flash-sale" && (
                <div className="my-5 rounded-xl border border-amber-300 bg-amber-50/80 p-4 sm:p-5 shadow-sm">
                  <div className="flex items-center justify-between mb-2">
                    <span className="font-bold text-amber-950 text-sm">Novelty Wear-Off Simulator</span>
                    <div className="flex gap-1">
                      <button
                        onClick={() => setNoveltyDay("day1")}
                        className={`px-2 py-0.5 text-xs rounded font-medium ${
                          noveltyDay === "day1" ? "bg-amber-600 text-white font-bold" : "bg-amber-200 text-amber-900"
                        }`}
                      >
                        Day 1 Surge
                      </button>
                      <button
                        onClick={() => setNoveltyDay("day3")}
                        className={`px-2 py-0.5 text-xs rounded font-medium ${
                          noveltyDay === "day3" ? "bg-rose-600 text-white font-bold" : "bg-amber-200 text-amber-900"
                        }`}
                      >
                        Day 3 Decay
                      </button>
                    </div>
                  </div>
                  {noveltyDay === "day1" ? (
                    <div className="p-3 bg-emerald-100/80 rounded-lg text-emerald-950 text-xs">
                      <p className="font-bold">⚡ Day 1 Impulse Spikes: +82.7% Lift</p>
                      <p className="text-emerald-800 mt-1">Users click out of curiosity. Dashboard claims 99.8% win probability.</p>
                    </div>
                  ) : (
                    <div className="p-3 bg-rose-100/90 rounded-lg text-rose-950 text-xs">
                      <p className="font-bold">📉 Day 3 Reality: -4.1% Drop</p>
                      <p className="text-rose-800 mt-1">Novelty fades; returning users ignore the intrusive banner completely.</p>
                    </div>
                  )}
                  <p className="mt-2 text-[10px] text-amber-800 font-mono">
                    Second Opinion C5 catches temporal decay and prevents rolling out a fleeting illusion.
                  </p>
                </div>
              )}

              {/* 5. DIRTY-TELEMETRY (Event Quality) */}
              {preview.id === "dirty-telemetry" && (
                <div className="my-5 rounded-xl border border-amber-300 bg-slate-900 text-slate-100 p-4 font-mono text-xs shadow-md">
                  <div className="flex items-center justify-between mb-2 text-amber-400 font-bold">
                    <span>SDK Telemetry Stream Inspector</span>
                    <span className="text-[10px] bg-amber-500/20 px-1.5 py-0.5 rounded">ERR_UNMAPPED_EVENT</span>
                  </div>
                  <div className="space-y-1 text-[11px] text-slate-300">
                    <p className="text-emerald-400">✓ 20,400 events: event_type = "signup_completed"</p>
                    <p className="text-rose-400">✗ 3,600 events: event_type = "Signup_Completed" (iOS v4.2 bug)</p>
                    <p className="text-slate-400 mt-2">// Flagsmith ingestion pipeline drops the 15% mismatched case events!</p>
                  </div>
                  <div className="mt-3 p-2 rounded bg-amber-500/10 border border-amber-500/30 text-amber-300 text-[11px]">
                    Second Opinion C7 regex linting caught the case defect and held deployment before silent metric loss.
                  </div>
                </div>
              )}

              {/* 6. DAILY-PEEKING (Peeking Bias on A/A Test) */}
              {preview.id === "daily-peeking" && (
                <div className="my-5 rounded-xl border border-sky-300 bg-sky-50/80 p-4 sm:p-5 shadow-sm">
                  <div className="flex items-center justify-between mb-2">
                    <span className="font-bold text-sky-950 text-sm">A/A Test Peeking Timeline</span>
                    <span className="text-xs font-mono font-bold text-sky-700">Day {peekingDay} of 10</span>
                  </div>
                  <div className="flex gap-1.5 my-2">
                    {[1, 2, 3, 5, 7, 10].map((d) => (
                      <button
                        key={d}
                        onClick={() => setPeekingDay(d)}
                        className={`flex-1 py-1 text-xs rounded font-mono font-semibold transition ${
                          peekingDay === d ? "bg-sky-600 text-white" : "bg-sky-100 text-sky-800 hover:bg-sky-200"
                        }`}
                      >
                        D{d}
                      </button>
                    ))}
                  </div>
                  {peekingDay === 3 ? (
                    <div className="p-2.5 rounded bg-rose-100 text-rose-900 text-xs border border-rose-300">
                      <strong>🔴 False Alarm at Day 3:</strong> Random variance creates nominal p = 0.041 (&lt; 0.05). Traditional fixed-sample tests declare a false win!
                    </div>
                  ) : (
                    <div className="p-2.5 rounded bg-sky-100 text-sky-900 text-xs">
                      <strong>ℹ️ Inconclusive:</strong> p-value fluctuates around null (p = {peekingDay === 1 ? "0.38" : peekingDay === 2 ? "0.19" : peekingDay === 5 ? "0.22" : peekingDay === 7 ? "0.39" : "0.48"}). True lift is 0.0%.
                    </div>
                  )}
                  <p className="mt-2 text-[10px] text-sky-800 font-mono">
                    Second Opinion C6 mSPRT maintains an always-valid sequential boundary to prevent early peeking mistakes.
                  </p>
                </div>
              )}

              {/* Standard Baseline Newsletter Form */}
              {(isMain || preview.id === "new-checkout") && (
                <div className="my-5 rounded-xl border border-slate-200 bg-slate-50 p-4 sm:p-5">
                  <div className="font-bold text-slate-900 text-sm mb-1">Subscribe to The Dispatch</div>
                  <p className="text-xs text-slate-600 mb-3">Weekly engineering deep-dives delivered to your inbox.</p>
                  {subscribed ? (
                    <div className="flex items-center gap-1.5 text-xs font-semibold text-emerald-700">
                      <Check className="h-4 w-4" /> You're on the list!
                    </div>
                  ) : (
                    <div className="flex gap-2">
                      <input
                        type="email"
                        placeholder="Enter your email"
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        className="flex-1 rounded-md border border-slate-300 px-3 py-1.5 text-xs text-slate-900 focus:outline-none"
                      />
                      <button
                        onClick={() => setSubscribed(true)}
                        className="rounded-md bg-slate-900 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
                      >
                        Subscribe
                      </button>
                    </div>
                  )}
                </div>
              )}

              {/* Desktop inline version for Simpson's Paradox */}
              {preview.id === "new-checkout" && device === "desktop" && (
                <div className="my-4 rounded-xl border border-emerald-300 bg-emerald-50/90 p-4 shadow-sm">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="flex items-center gap-2 text-emerald-900 font-bold text-xs sm:text-sm mb-1">
                        <Check className="h-4 w-4 text-emerald-600 shrink-0" />
                        <span>Desktop Variant A: Clean Non-Intrusive Banner</span>
                      </div>
                      <p className="text-xs text-emerald-800 leading-relaxed">
                        On desktop screens, ample real estate allows this banner to convert strongly at <strong>+43.8% lift</strong>. This masked the mobile failure in overall aggregate data!
                      </p>
                    </div>
                    <span className="shrink-0 bg-emerald-600 text-white text-[11px] font-bold px-2 py-0.5 rounded">
                      +43.8% Desktop
                    </span>
                  </div>
                </div>
              )}

              {/* Bottom article footer */}
              <div className="flex items-center justify-between border-t border-slate-200 pt-3 text-xs text-slate-500 mt-6">
                <button
                  onClick={() => setLiked(!liked)}
                  className={`flex items-center gap-1 px-2.5 py-1 rounded-full transition ${
                    liked ? "bg-rose-50 text-rose-600" : "hover:bg-slate-100 text-slate-600"
                  }`}
                >
                  <Heart className={`h-3 w-3 ${liked ? "fill-current" : ""}`} />
                  <span>{liked ? "Liked" : "Like"}</span>
                </button>
                <span className="font-mono text-[11px]">Second Opinion Verified</span>
              </div>
            </div>

            {/* SIMPSON'S PARADOX MOBILE INTRUSIVE OVERLAY: COVERS THE PRINT */}
            {preview.id === "new-checkout" && device === "mobile" && (
              <div className="absolute inset-x-0 bottom-0 top-[35%] bg-gradient-to-t from-white via-white/98 to-white/80 backdrop-blur-[2px] p-5 flex flex-col justify-end border-t-2 border-rose-500 shadow-2xl z-30 animate-in fade-in slide-in-from-bottom-6 duration-300">
                <div className="rounded-xl border-2 border-rose-400 bg-rose-50 p-4 shadow-xl">
                  <div className="flex items-start gap-2 text-rose-950 font-bold text-xs sm:text-sm mb-1.5">
                    <ShieldAlert className="h-4 w-4 text-rose-600 shrink-0 mt-0.5" />
                    <span>Variant A: Intrusive Sticky Paywall Overlay</span>
                  </div>
                  <p className="text-xs text-rose-900 leading-snug mb-3 font-medium">
                    <strong>🛑 Obstructing Mobile Print:</strong> This unclosable sticky modal completely covers the article print and reading area, causing an immediate <strong>-16.2% mobile conversion crash</strong> (Simpson's Paradox)!
                  </p>
                  <button className="w-full rounded-md bg-rose-600 hover:bg-rose-700 text-white font-bold py-2 text-xs shadow-md transition">
                    Subscribe $9.99/mo to Unlock Full Article
                  </button>
                  <p className="mt-2 text-[10px] text-center text-rose-700 font-mono font-semibold">
                    Mobile users bounce without reading
                  </p>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
