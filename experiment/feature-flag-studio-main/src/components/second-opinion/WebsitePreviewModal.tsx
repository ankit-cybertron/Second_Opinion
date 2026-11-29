import React, { useState } from "react";
import {
  BookOpen,
  Check,
  Clock,
  ExternalLink,
  Flame,
  Globe,
  Heart,
  Laptop,
  Mail,
  ShieldAlert,
  Smartphone,
  Sparkles,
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
  const [refundCount, setRefundCount] = useState(0);
  const [subscribed, setSubscribed] = useState(false);
  const [email, setEmail] = useState("");
  const [liked, setLiked] = useState(false);

  const isMain = preview.id === "main";
  const url = isMain
    ? "https://dispatch.dev?version=v0.1.0&flag=checkout_button&variant=control"
    : `https://dispatch.dev?branch=${preview.branch}&flag=checkout_button&variant=treatment`;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 animate-in fade-in-0 duration-200">
      <div className="flex flex-col w-full max-w-4xl max-h-[90vh] bg-slate-900 border border-slate-700 rounded-2xl shadow-2xl overflow-hidden">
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
            className={`w-full bg-white text-slate-900 transition-all duration-300 shadow-xl overflow-hidden ${
              device === "mobile"
                ? "max-w-sm rounded-3xl border-8 border-slate-800 min-h-[560px]"
                : "max-w-3xl rounded-xl border border-slate-200 min-h-[500px]"
            }`}
          >
            {/* Website Internal Header */}
            <div className="border-b border-slate-200 px-5 py-3 flex items-center justify-between bg-white">
              <div className="flex items-center gap-2 font-serif font-bold text-slate-900 text-lg">
                <span>The Dispatch<span className="text-sky-600">.</span></span>
              </div>
              <div className="flex items-center gap-3 text-xs font-medium text-slate-600">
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

            {/* Simulated Version Specific Banners */}
            {preview.id === "checkout-v2" && (
              <div className="bg-emerald-600 text-white px-4 py-2 text-xs font-semibold flex items-center justify-between">
                <span className="flex items-center gap-1.5"><Check className="h-3.5 w-3.5" /> Honest Win: 1-Click Fast Checkout Active</span>
                <span className="font-mono text-[11px] bg-emerald-700/80 px-2 py-0.5 rounded">+29.9% Lift</span>
              </div>
            )}

            {preview.id === "flash-sale" && (
              <div className="bg-amber-500 text-white px-4 py-2 text-xs font-bold flex items-center justify-between animate-pulse">
                <span className="flex items-center gap-1.5"><Flame className="h-3.5 w-3.5" /> FLASH PROMO: 50% Off Annual Membership</span>
                <span className="font-mono text-[11px] bg-black/20 px-2 py-0.5 rounded">Novelty Decay</span>
              </div>
            )}

            {preview.id === "daily-peeking" && (
              <div className="bg-sky-100 border-b border-sky-200 text-sky-900 px-4 py-2 text-xs font-medium flex items-center justify-between">
                <span className="flex items-center gap-1.5"><Clock className="h-3.5 w-3.5" /> A/A Test Continuous Monitoring (Day 4: Peak p=0.048)</span>
                <span className="font-mono text-[11px] text-sky-700">mSPRT Protected</span>
              </div>
            )}

            {preview.id === "dirty-telemetry" && (
              <div className="bg-rose-600 text-white px-4 py-2 text-xs font-semibold flex items-center justify-between">
                <span className="flex items-center gap-1.5"><ShieldAlert className="h-3.5 w-3.5" /> Telemetry Duplicate Bug: Double-Firing Purchase Events</span>
                <span className="font-mono text-[11px] bg-rose-700/80 px-2 py-0.5 rounded">L7 Integrity Fail</span>
              </div>
            )}

            {/* Article Content */}
            <div className="p-5 sm:p-8">
              <div className="flex items-center gap-2 text-xs font-mono text-slate-500 mb-2">
                <span className="font-bold text-sky-700 uppercase">SYSTEMS ARCHITECTURE</span>
                <span>·</span>
                <span>Nov 29, 2026</span>
                <span>·</span>
                <span>6 min read</span>
              </div>

              <h1 className="text-xl sm:text-2xl font-bold font-serif text-slate-900 mb-3">
                Why High-Velocity Engineering Teams Need Automated Release Gates
              </h1>

              <p className="text-xs sm:text-sm text-slate-600 leading-relaxed mb-4">
                Feature flags decouple code delivery from release risks. With Flagsmith, developers can toggle features instantly. But without automated verification gates, hidden regressions slip directly into production.
              </p>

              {/* Version Specific In-Page Interactive Elements */}
              {preview.id === "instant-refund" && (
                <div className="my-4 rounded-xl border border-amber-300 bg-amber-50 p-4">
                  <div className="flex items-start gap-2.5">
                    <ShieldAlert className="h-5 w-5 text-amber-600 shrink-0 mt-0.5" />
                    <div>
                      <div className="font-bold text-amber-900 text-xs sm:text-sm">30-Day Instant Automated Refund Guarantee</div>
                      <p className="text-xs text-amber-800 mt-1">
                        Subscribers can request an instant 1-click refund. While purchases rose +25.9%, refund requests skyrocketed by +81.8%!
                      </p>
                      <div className="mt-2.5 flex items-center gap-3">
                        <button
                          onClick={() => setRefundCount((c) => c + 1)}
                          className="rounded-md bg-amber-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-amber-700 transition"
                        >
                          ⚡ Request 1-Click Refund
                        </button>
                        <span className="text-xs font-mono text-amber-700">Refunds: {refundCount}</span>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {preview.id === "fast-signup" && (
                <div className="my-4 rounded-xl border border-purple-300 bg-purple-50 p-4">
                  <div className="font-bold text-purple-900 text-xs sm:text-sm mb-1">1-Click Quick Registration (SRM Bug)</div>
                  <p className="text-xs text-purple-800 mb-2">
                    This unverified 1-click form bypassed assignment hashing, delivering 70.2% / 29.8% traffic split instead of 50/50.
                  </p>
                  <button className="rounded-md bg-purple-600 px-3 py-1.5 text-xs font-semibold text-white">
                    Register with 1-Click
                  </button>
                </div>
              )}

              {/* Standard or Winning Newsletter Box */}
              {(isMain || preview.id === "checkout-v2" || preview.id === "dirty-telemetry" || preview.id === "daily-peeking") && (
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

              <div className="flex items-center justify-between border-t border-slate-200 pt-3 text-xs text-slate-500">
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

            {/* Intrusive Overlay for Simpson's Paradox (Variant A) */}
            {preview.id === "new-checkout" && (
              <div className="border-t-2 border-dashed border-rose-400 bg-rose-50/95 p-4 sm:p-5">
                <div className="flex items-start gap-2 text-rose-900 font-bold text-xs sm:text-sm mb-1">
                  <ShieldAlert className="h-4 w-4 text-rose-600 shrink-0 mt-0.5" />
                  <span>Variant A: Intrusive Sticky Modal Overlay Active</span>
                </div>
                <p className="text-xs text-rose-800 leading-relaxed">
                  {device === "mobile"
                    ? "🔴 On Mobile View: This sticky prompt completely covers the article and action buttons, causing a severe -16.2% mobile drop (Simpson's Paradox)!"
                    : "On Desktop View: Converts at +43.8% lift, creating the false illusion of an overall positive experiment."}
                </p>
                <button className="mt-3 w-full rounded-md bg-rose-600 text-white font-semibold py-1.5 text-xs">
                  Subscribe to Read Full Article
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
