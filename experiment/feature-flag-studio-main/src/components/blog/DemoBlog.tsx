import React, { useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  Check,
  Clock,
  ExternalLink,
  Flame,
  Flag,
  Heart,
  HelpCircle,
  Laptop,
  Mail,
  RefreshCw,
  Send,
  ShieldAlert,
  ShieldCheck,
  Smartphone,
  Sparkles,
  Zap,
} from "lucide-react";

interface DemoBlogProps {
  onBackToSimulator: () => void;
}

export type Variant =
  | "control"
  | "treatment_a"
  | "treatment_b"
  | "treatment_c"
  | "treatment_d"
  | "treatment_e"
  | "treatment_f";

type DeviceView = "desktop" | "mobile";

interface VariantMetadata {
  id: Variant;
  label: string;
  scenarioBranch: string;
  verdict: "SHIP" | "DON'T SHIP" | "HOLD";
  exitCode: number;
  badgeColor: string;
  trapDescription: string;
}

const VARIANTS: VariantMetadata[] = [
  {
    id: "control",
    label: "Control: Clean Baseline",
    scenarioBranch: "main",
    verdict: "SHIP",
    exitCode: 0,
    badgeColor: "bg-slate-100 text-slate-800 border-slate-300",
    trapDescription: "Clean, distraction-free reading experience. Standard conversion baseline.",
  },
  {
    id: "treatment_a",
    label: "Variant A: Simpson's Paradox",
    scenarioBranch: "feature/new-checkout",
    verdict: "DON'T SHIP",
    exitCode: 20,
    badgeColor: "bg-rose-100 text-rose-800 border-rose-300",
    trapDescription: "Intrusive sticky modal covers article text on mobile viewports. Overall +13.3%, but mobile collapses by -16.2%!",
  },
  {
    id: "treatment_b",
    label: "Variant B: Guardrail Spike",
    scenarioBranch: "feature/instant-refund",
    verdict: "DON'T SHIP",
    exitCode: 20,
    badgeColor: "bg-rose-100 text-rose-800 border-rose-300",
    trapDescription: "1-Click Refund guarantee boosts checkout (+25.9%), but secondary refund requests spike by +81.8%!",
  },
  {
    id: "treatment_c",
    label: "Variant C: Sample Ratio Mismatch",
    scenarioBranch: "feature/fast-signup",
    verdict: "DON'T SHIP",
    exitCode: 20,
    badgeColor: "bg-rose-100 text-rose-800 border-rose-300",
    trapDescription: "1-Click Fast Signup form suffers assignment caching bug, delivering 70/30 split instead of 50/50.",
  },
  {
    id: "treatment_d",
    label: "Variant D: Novelty Decay",
    scenarioBranch: "feature/flash-sale",
    verdict: "DON'T SHIP",
    exitCode: 20,
    badgeColor: "bg-amber-100 text-amber-800 border-amber-300",
    trapDescription: "Urgent flash sale banner drives initial Day 1 surge (+22%), but decays to +1.4% by Day 14 as novelty wears off.",
  },
  {
    id: "treatment_e",
    label: "Variant E: Continuous Peeking",
    scenarioBranch: "feature/daily-peeking",
    verdict: "HOLD",
    exitCode: 10,
    badgeColor: "bg-yellow-100 text-yellow-800 border-yellow-300",
    trapDescription: "True A/A test checked daily. Naive peeking triggered a false alarm on Day 4 (p=0.048); mSPRT holds the release.",
  },
  {
    id: "treatment_f",
    label: "Variant F: Honest Win",
    scenarioBranch: "feature/checkout-v2",
    verdict: "SHIP",
    exitCode: 0,
    badgeColor: "bg-emerald-100 text-emerald-800 border-emerald-300",
    trapDescription: "Non-blocking reading progress bar & clean membership card. Verified +29.9% lift across both desktop and mobile!",
  },
];

export function DemoBlog({ onBackToSimulator }: DemoBlogProps) {
  const [variant, setVariant] = useState<Variant>("control");
  const [device, setDevice] = useState<DeviceView>("desktop");
  const [sideBySide, setSideBySide] = useState<boolean>(false);
  const [compareVariant, setCompareVariant] = useState<Variant>("treatment_a");
  const [email, setEmail] = useState<string>("");
  const [subscribed, setSubscribed] = useState<boolean>(false);
  const [refundCount, setRefundCount] = useState<number>(0);
  const [liked, setLiked] = useState<boolean>(false);
  const [showModal, setShowModal] = useState<boolean>(false);
  const [eventLog, setEventLog] = useState<string[]>([
    "[10:48:12] Ingested exposure: $flag_exposure (checkout_button, control)",
    "[10:48:15] Pageview recorded: article_viewed (slug=why-high-velocity-teams...)",
  ]);

  const activeMeta = VARIANTS.find((v) => v.id === variant) ?? VARIANTS[0];

  const logEvent = async (eventName: string, metaVariant: string = variant) => {
    const timestamp = new Date().toLocaleTimeString();
    const logEntry = `[${timestamp}] ${eventName} (${metaVariant}, ${device})`;
    setEventLog((prev) => [logEntry, ...prev.slice(0, 9)]);

    try {
      await fetch("http://127.0.0.1:8787/api/blog/event", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          event: eventName,
          variant: metaVariant,
          platform: device,
          identity: "visitor-" + Math.floor(Math.random() * 10000),
          timestamp: Date.now(),
        }),
      });
    } catch {
      // Offline fallback
    }
  };

  const handleSubscribe = (e: React.FormEvent, fromVariant: string = variant) => {
    e.preventDefault();
    if (!email) return;
    setSubscribed(true);
    setShowModal(false);
    logEvent("newsletter_signup", fromVariant);
  };

  const handleRefund = () => {
    setRefundCount((c) => c + 1);
    logEvent("refund_requested", variant);
  };

  const renderArticleContent = (activeV: Variant, isComparison: boolean = false) => {
    const meta = VARIANTS.find((v) => v.id === activeV) ?? VARIANTS[0];

    return (
      <article className="prose prose-slate max-w-none text-slate-800">
        {/* Variant F Honest Win Reading Progress Bar */}
        {activeV === "treatment_f" && (
          <div className="mb-4 rounded-lg bg-emerald-50 border border-emerald-200 p-2.5 flex items-center justify-between text-xs font-medium text-emerald-800">
            <span className="flex items-center gap-1.5 font-semibold">
              <Check className="h-4 w-4 text-emerald-600" /> Honest Win Feature: Reading Progress Sync Active
            </span>
            <span className="font-mono text-emerald-700">+29.9% CVR Verified</span>
          </div>
        )}

        {/* Variant D Novelty Flash Banner */}
        {activeV === "treatment_d" && (
          <div className="mb-4 rounded-lg bg-amber-500 text-white p-3 flex items-center justify-between text-xs font-bold animate-pulse">
            <span className="flex items-center gap-1.5">
              <Flame className="h-4 w-4" /> FLASH SALE: 50% Off Architecture Essays (Ends in 02:44:12)
            </span>
            <span className="bg-white/20 px-2 py-0.5 rounded text-[11px]">Novelty Decay Warning</span>
          </div>
        )}

        {/* Variant E Continuous Peeking A/A Banner */}
        {activeV === "treatment_e" && (
          <div className="mb-4 rounded-lg bg-blue-50 border border-blue-200 p-2.5 flex items-center justify-between text-xs text-blue-800">
            <span className="flex items-center gap-1.5 font-medium">
              <Clock className="h-4 w-4 text-blue-600" /> A/A Test Continuous Monitoring (Day 4: Peak p=0.048)
            </span>
            <span className="font-mono text-blue-700">mSPRT Protected</span>
          </div>
        )}

        <div className="mb-3 flex flex-wrap items-center gap-2 text-xs font-mono text-slate-500">
          <span className="rounded bg-slate-100 px-2 py-0.5 font-semibold text-sky-700">SYSTEMS ARCHITECTURE</span>
          <span>·</span>
          <span>Nov 29, 2026</span>
          <span>·</span>
          <span>6 min read</span>
          <span>·</span>
          <span className="flex items-center gap-1"><BookOpen className="h-3 w-3" /> 14.2k views</span>
        </div>

        <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 mb-4 font-serif">
          Why High-Velocity Engineering Teams Need Automated Release Gates
        </h1>

        <div className="flex items-center gap-3 pb-5 border-b border-slate-200 mb-5">
          <div className="h-10 w-10 rounded-full bg-slate-900 text-white font-bold flex items-center justify-center text-sm">
            ER
          </div>
          <div>
            <div className="font-semibold text-slate-900 text-sm">Elena Rostova</div>
            <div className="text-xs text-slate-500">Principal Infrastructure Architect @ CloudScale</div>
          </div>
        </div>

        <p className="text-slate-700 leading-relaxed text-sm sm:text-base mb-4">
          Feature flagging has revolutionized modern continuous deployment. With open-source platforms like Flagsmith, teams can decouple deployment from release, turning features on or off in production without redeploying code.
        </p>

        <p className="text-slate-700 leading-relaxed text-sm sm:text-base mb-4">
          However, measuring success purely through aggregate metric cards creates a dangerous blind spot. In high-traffic applications, user mix shifts between platforms can trigger <strong>Simpson's Paradox</strong>: an overall conversion metric looks positive, while a core segment quietly collapses.
        </p>

        {/* Variant B Guardrail demonstration card */}
        {activeV === "treatment_b" && (
          <div className="my-5 rounded-xl border border-amber-300 bg-amber-50/90 p-4 shadow-sm">
            <div className="flex items-start gap-3">
              <ShieldAlert className="h-5 w-5 text-amber-600 mt-0.5 shrink-0" />
              <div>
                <div className="font-bold text-amber-900 text-sm">Instant 30-Day Money-Back Guarantee</div>
                <p className="text-xs text-amber-800 mt-1">
                  Subscribers can request a full automated refund with zero friction. While checkout conversions increased by +25.9%, refunds spiked by +81.8%!
                </p>
                <div className="mt-3 flex items-center gap-3">
                  <button
                    onClick={handleRefund}
                    className="rounded-md bg-amber-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-amber-700 transition"
                  >
                    ⚡ Request Instant Refund
                  </button>
                  <span className="text-xs font-mono text-amber-700">Refunds logged: {refundCount}</span>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Variant C Sample Ratio Mismatch 1-Click Signup Form */}
        {activeV === "treatment_c" && (
          <div className="my-5 rounded-xl border border-purple-300 bg-purple-50/80 p-4">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-bold uppercase tracking-wider text-purple-700">Fast 1-Click Form (SRM Trap)</span>
              <span className="rounded bg-purple-200 px-2 py-0.5 text-[10px] font-bold text-purple-900">70:30 Skew</span>
            </div>
            <p className="text-xs text-purple-900 mb-3">
              This simplified 1-click form skips verification, causing caching proxies to over-assign traffic to treatment (observed 70.2% vs 29.8%).
            </p>
            <button
              onClick={() => logEvent("fast_signup_clicked", "treatment_c")}
              className="rounded-md bg-purple-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-purple-700"
            >
              ⚡ Instant 1-Click Register
            </button>
          </div>
        )}

        <p className="text-slate-700 leading-relaxed text-sm sm:text-base mb-5">
          When Second Opinion connects to your self-hosted Flagsmith event store, it analyzes exposures across 7 rigorous verification layers before any pull request or flag reaches 100% rollout.
        </p>

        {/* Control or Clean Newsletter CTA */}
        {activeV === "control" && (
          <div className="my-6 rounded-xl border border-slate-200 bg-slate-50 p-5">
            <h3 className="text-base font-bold text-slate-900 mb-1">Stay updated with The Dispatch</h3>
            <p className="text-xs text-slate-600 mb-3">Weekly breakdowns of engineering architecture, flags, and real production postmortems.</p>
            {subscribed ? (
              <div className="flex items-center gap-2 text-emerald-700 font-semibold text-xs">
                <Check className="h-4 w-4" /> Thank you for subscribing! Control event logged.
              </div>
            ) : (
              <form onSubmit={(e) => handleSubscribe(e, "control")} className="flex gap-2">
                <input
                  type="email"
                  placeholder="Enter your email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="flex-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs text-slate-900 focus:outline-none focus:ring-2 focus:ring-sky-500"
                  required
                />
                <button
                  type="submit"
                  className="rounded-lg bg-slate-900 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-800 transition"
                >
                  Subscribe
                </button>
              </form>
            )}
          </div>
        )}

        {/* Variant A (Aggressive sticky / modal banner that breaks mobile) */}
        {activeV === "treatment_a" && (
          <div className="my-5 rounded-xl border-2 border-dashed border-sky-400 bg-sky-50/60 p-4">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-bold uppercase tracking-wider text-sky-800">Variant A: Sticky Modal Overlay</span>
              <span className="rounded bg-sky-200 px-2 py-0.5 text-[10px] font-bold text-sky-900">Treatment</span>
            </div>
            <p className="text-xs text-slate-700 mb-3">
              This treatment uses an aggressive popup modal and sticky footer. While desktop conversion surges (+43.8%), mobile users face severe occlusion, causing a -16.2% mobile drop.
            </p>
            <button
              onClick={() => {
                setShowModal(true);
                logEvent("modal_prompt_opened", "treatment_a");
              }}
              className="rounded-md bg-sky-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-sky-700"
            >
              Trigger Aggressive Overlay
            </button>
          </div>
        )}

        {/* Variant F Honest Win clean membership */}
        {activeV === "treatment_f" && (
          <div className="my-5 rounded-xl border border-emerald-300 bg-emerald-50/80 p-5">
            <h3 className="text-base font-bold text-emerald-950 mb-1">Join Dispatch Pro Membership</h3>
            <p className="text-xs text-emerald-800 mb-3">Full architecture case studies, downloadable source code, and community office hours.</p>
            <button
              onClick={() => logEvent("membership_checkout", "treatment_f")}
              className="rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700"
            >
              Start 14-Day Free Trial ($5/mo)
            </button>
          </div>
        )}

        <div className="flex items-center justify-between border-t border-slate-200 pt-4 mt-5">
          <button
            onClick={() => {
              setLiked(!liked);
              logEvent("article_liked", activeV);
            }}
            className={`flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-medium transition ${
              liked ? "bg-rose-50 text-rose-600 border border-rose-200" : "bg-slate-100 text-slate-600 hover:bg-slate-200"
            }`}
          >
            <Heart className={`h-3.5 w-3.5 ${liked ? "fill-current" : ""}`} />
            {liked ? "Liked (143)" : "Like (142)"}
          </button>
          <div className="flex items-center gap-2 text-xs text-slate-500 font-mono">
            <span>Branch: {meta.scenarioBranch}</span>
            <span>·</span>
            <span className={`px-1.5 py-0.5 rounded font-bold ${meta.exitCode === 0 ? "text-emerald-700" : meta.exitCode === 10 ? "text-yellow-700" : "text-rose-700"}`}>
              Exit {meta.exitCode} ({meta.verdict})
            </span>
          </div>
        </div>
      </article>
    );
  };

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900 font-sans pb-16">
      {/* Top Banner with Experiment & Scenario Switcher */}
      <div className="sticky top-0 z-30 border-b border-slate-300 bg-white/95 backdrop-blur shadow-xs">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-2.5">
          <div className="flex items-center gap-3">
            <button
              onClick={onBackToSimulator}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-slate-50 px-3 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-200 transition"
            >
              <ArrowLeft className="h-3.5 w-3.5" /> Back to Deploy Gate
            </button>
            <div className="flex items-center gap-1.5 font-mono text-xs">
              <span className="flex h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
              <strong className="text-slate-800">The Dispatch</strong>
              <span className="hidden sm:inline text-slate-500">· Customer Experience Demo</span>
            </div>
          </div>

          {/* Quick Scenario & Device Selector */}
          <div className="flex flex-wrap items-center gap-2">
            <div className="flex items-center gap-1 rounded-lg border border-slate-300 bg-slate-50 p-1 text-xs font-medium">
              <Flag className="h-3.5 w-3.5 text-sky-600 ml-1" />
              <span className="text-slate-500 text-[11px] ml-1">Flag Variant:</span>
              <select
                aria-label="Experiment variant"
                value={variant}
                onChange={(e) => {
                  const v = e.target.value as Variant;
                  setVariant(v);
                  logEvent("$flag_exposure", v);
                }}
                className="bg-white border border-slate-300 rounded px-2 py-0.5 text-xs font-semibold text-slate-900 focus:outline-none"
              >
                {VARIANTS.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.label} ({v.verdict})
                  </option>
                ))}
              </select>
              <button
                onClick={() => setSideBySide(!sideBySide)}
                className={`rounded px-2 py-0.5 transition ml-1 text-xs ${
                  sideBySide ? "bg-purple-600 font-bold text-white shadow-xs" : "text-slate-600 hover:bg-slate-200"
                }`}
              >
                Side-by-Side ⚡
              </button>
            </div>

            {/* Device Switcher */}
            <div className="flex items-center gap-1 rounded-lg border border-slate-300 bg-slate-50 p-1 text-xs">
              <button
                onClick={() => {
                  setDevice("desktop");
                  logEvent("switched_device_desktop");
                }}
                className={`flex items-center gap-1 rounded px-2 py-0.5 ${device === "desktop" ? "bg-white font-bold text-slate-900 shadow-xs" : "text-slate-500"}`}
              >
                <Laptop className="h-3 w-3" /> Desktop
              </button>
              <button
                onClick={() => {
                  setDevice("mobile");
                  logEvent("switched_device_mobile");
                }}
                className={`flex items-center gap-1 rounded px-2 py-0.5 ${device === "mobile" ? "bg-white font-bold text-slate-900 shadow-xs" : "text-slate-500"}`}
              >
                <Smartphone className="h-3 w-3" /> Mobile
              </button>
            </div>
          </div>
        </div>

        {/* Scenario Explanation Strip */}
        <div className="bg-slate-50 border-t border-slate-200 px-4 py-1.5 text-xs text-slate-600 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span className={`px-2 py-0.5 rounded text-[11px] font-bold border ${activeMeta.badgeColor}`}>
              Exit {activeMeta.exitCode}: {activeMeta.verdict}
            </span>
            <span className="font-semibold text-slate-800">{activeMeta.label}:</span>
            <span className="text-slate-600">{activeMeta.trapDescription}</span>
          </div>
          <button
            onClick={onBackToSimulator}
            className="text-sky-700 hover:text-sky-900 font-semibold text-xs flex items-center gap-1"
          >
            Inspect in Deploy Gate <ArrowRight className="h-3 w-3" />
          </button>
        </div>
      </div>

      {/* Main Content Area */}
      <main className="mx-auto max-w-7xl px-4 py-8">
        {sideBySide ? (
          /* Side by Side Mode */
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="rounded-2xl border border-slate-300 bg-white p-6 shadow-sm">
              <div className="mb-4 flex items-center justify-between border-b border-slate-200 pb-2">
                <span className="font-bold text-sm text-slate-800">Control Baseline (Clean Reading)</span>
                <span className="rounded bg-emerald-100 px-2 py-0.5 text-xs font-mono text-emerald-800 font-bold">SHIP (Exit 0)</span>
              </div>
              {renderArticleContent("control", true)}
            </div>

            <div className="rounded-2xl border-2 border-sky-400 bg-white p-6 shadow-md relative">
              <div className="mb-4 flex items-center justify-between border-b border-sky-100 pb-2">
                <span className="font-bold text-sm text-sky-900">{activeMeta.label}</span>
                <span className={`rounded px-2 py-0.5 text-xs font-mono font-bold border ${activeMeta.badgeColor}`}>
                  {activeMeta.verdict} (Exit {activeMeta.exitCode})
                </span>
              </div>
              {renderArticleContent(variant, true)}
            </div>
          </div>
        ) : (
          /* Single Article Mode with Device Constraint */
          <div className="flex flex-col items-center">
            <div
              className={`w-full rounded-2xl border border-slate-300 bg-white p-6 sm:p-10 shadow-sm transition-all duration-300 ${
                device === "mobile" ? "max-w-md ring-8 ring-slate-800/10 rounded-3xl" : "max-w-3xl"
              }`}
            >
              {device === "mobile" && (
                <div className="mb-4 rounded bg-slate-100 py-1 text-center font-mono text-[11px] text-slate-500">
                  📱 Mobile Simulator Viewport (375px)
                </div>
              )}
              {renderArticleContent(variant)}
            </div>
          </div>
        )}

        {/* Live Telemetry Log Footer */}
        <div className="mt-8 mx-auto max-w-3xl rounded-xl border border-slate-300 bg-white p-4 shadow-sm">
          <div className="flex items-center justify-between mb-2">
            <span className="text-xs font-bold text-slate-700 flex items-center gap-1.5">
              <Sparkles className="h-3.5 w-3.5 text-sky-600" /> Live Flagsmith Event Ingestion Stream
            </span>
            <span className="text-[11px] font-mono text-slate-400">Streamed to Python Engine</span>
          </div>
          <div className="space-y-1 font-mono text-xs text-slate-600 bg-slate-50 rounded-lg p-2.5 max-h-32 overflow-y-auto">
            {eventLog.length === 0 ? (
              <div className="text-slate-400 italic">Interact with the article (subscribe, like, toggle variant) to stream events...</div>
            ) : (
              eventLog.map((log, i) => <div key={i}>{log}</div>)
            )}
          </div>
        </div>
      </main>

      {/* Floating Modal for Variant A */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 backdrop-blur-xs p-4">
          <div className="max-w-md w-full rounded-2xl bg-white p-6 shadow-2xl border border-slate-200">
            <h3 className="text-xl font-bold text-slate-900 mb-2">Exclusive Architecture Insights</h3>
            <p className="text-sm text-slate-600 mb-4">
              Get our weekly deep-dives on high-throughput backend architecture. Over 50,000 engineers subscribed.
            </p>
            <form onSubmit={(e) => handleSubscribe(e, "treatment_a")} className="space-y-3">
              <input
                type="email"
                placeholder="Enter work email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-sky-500"
                required
              />
              <div className="flex gap-2 justify-end">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="rounded-lg px-3.5 py-2 text-xs font-semibold text-slate-500 hover:bg-slate-100"
                >
                  Dismiss
                </button>
                <button
                  type="submit"
                  className="rounded-lg bg-sky-600 px-4 py-2 text-xs font-semibold text-white hover:bg-sky-700"
                >
                  Subscribe (Variant A)
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
