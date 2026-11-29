import { useState } from "react";
import { ArrowRight, Check, X, Mail, Sparkles, Flame, Clock, ShieldCheck, Zap } from "lucide-react";
import { Button } from "./ui/button";
import { createExperimentTracker } from "@/lib/experimentTracker";
import { membershipPrices, type Variant, type ExperimentCallback } from "@/lib/types";

export function NewsletterCTA({
  variant,
  floating = false,
  onClose,
  onExperimentEvent,
}: {
  variant: Variant;
  floating?: boolean;
  onClose?: () => void;
  onExperimentEvent?: ExperimentCallback;
}) {
  const [email, setEmail] = useState("");
  const [subscribed, setSubscribed] = useState(false);
  const [annual, setAnnual] = useState(false);
  const [refunded, setRefunded] = useState(false);
  const tracker = createExperimentTracker(variant, onExperimentEvent);

  const getIcon = () => {
    switch (variant) {
      case "treatment_b":
        return <Sparkles size={20} />;
      case "treatment_c":
        return <Zap size={20} className="text-purple-500" />;
      case "treatment_d":
        return <Flame size={20} className="text-amber-500" />;
      case "treatment_e":
        return <Clock size={20} className="text-blue-500" />;
      case "treatment_f":
        return <ShieldCheck size={20} className="text-emerald-500" />;
      default:
        return <Mail size={20} />;
    }
  };

  const getKicker = () => {
    switch (variant) {
      case "treatment_a":
        return "SIMPSON'S PARADOX TRAP (TREATMENT A)";
      case "treatment_b":
        return "GUARDRAIL METRIC DEMO (TREATMENT B)";
      case "treatment_c":
        return "SAMPLE RATIO MISMATCH TRAP (TREATMENT C)";
      case "treatment_d":
        return "NOVELTY WEAR-OFF TRAP (TREATMENT D)";
      case "treatment_e":
        return "CONTINUOUS MONITORING TRAP (TREATMENT E)";
      case "treatment_f":
        return "HONEST WIN VERIFIED (TREATMENT F)";
      default:
        return "A LITTLE SIGNAL. LESS NOISE.";
    }
  };

  const getTitle = () => {
    if (subscribed) return "You’re on the list.";
    switch (variant) {
      case "treatment_a":
        return "Exclusive Engineering Deep-Dives";
      case "treatment_b":
        return "Go a little deeper.";
      case "treatment_c":
        return "Instant 1-Click Enrollment";
      case "treatment_d":
        return "Flash Sale: 50% Off Architecture";
      case "treatment_e":
        return "A/A Test Continuous Stream";
      case "treatment_f":
        return "Verified High-Intent Membership";
      default:
        return "Good ideas, delivered.";
    }
  };

  const getDescription = () => {
    if (subscribed) return "Thanks for joining The Dispatch. See you in your inbox.";
    switch (variant) {
      case "treatment_a":
        return "Join 50,000+ engineers receiving our weekly distributed systems teardown.";
      case "treatment_b":
        return "Thoughtful essays on building better products with automated refund guarantees.";
      case "treatment_c":
        return "Bypass traditional multi-field forms with our instant 1-click registration.";
      case "treatment_d":
        return "Special promotional tier ending in 48 hours. Early conversion surges decay by Day 14.";
      case "treatment_e":
        return "Identical A/A traffic stream monitored daily. Peak p-value = 0.048 on Day 4.";
      case "treatment_f":
        return "Clean reading experience with verified +29.9% lift across all user cohorts.";
      default:
        return "Thoughtful essays on building better products and the systems behind them.";
    }
  };

  return (
    <aside
      className={`newsletter-cta ${floating ? "newsletter-floating" : "newsletter-inline"} ${
        variant === "treatment_b" ? "membership-cta" : ""
      }`}
      aria-label="Newsletter subscription"
    >
      {onClose && (
        <Button
          variant="ghost"
          size="icon"
          className="cta-close"
          aria-label="Close newsletter"
          onClick={onClose}
        >
          <X />
        </Button>
      )}
      <div className="newsletter-icon">{getIcon()}</div>
      <span className="newsletter-kicker font-mono text-[10px] tracking-wider font-bold">
        {getKicker()}
      </span>
      <h2 className="text-xl font-bold font-serif">{getTitle()}</h2>
      <p className="text-sm text-slate-600">{getDescription()}</p>

      {variant === "treatment_b" ? (
        <>
          <div className="billing-switch">
            <Button
              variant={annual ? "ghost" : "secondary"}
              size="sm"
              onClick={() => setAnnual(false)}
            >
              Monthly
            </Button>
            <Button
              variant={annual ? "secondary" : "ghost"}
              size="sm"
              onClick={() => setAnnual(true)}
            >
              Yearly <span className="save-label">Save 17%</span>
            </Button>
          </div>
          <div className="membership-price">
            ${annual ? membershipPrices.annual : membershipPrices.monthly}
            <span>/{annual ? "year" : "month"}</span>
          </div>
          <ul className="member-perks">
            <li>
              <Check size={14} />
              Every essay, including the deep dives
            </li>
            <li>
              <Check size={14} />
              An independent, engineer-led community
            </li>
          </ul>
          <Button
            className="newsletter-submit"
            disabled={subscribed && !refunded}
            onClick={() => {
              setSubscribed(true);
              setRefunded(false);
              tracker.trackConversion("membership_subscribed", {
                billing: annual ? "annual" : "monthly",
              });
            }}
          >
            {subscribed && !refunded ? "Membership activated" : "Subscribe now"}
            <ArrowRight />
          </Button>
          {subscribed && !refunded && (
            <Button
              variant="link"
              className="refund-button text-amber-700 font-bold"
              onClick={() => {
                setRefunded(true);
                setSubscribed(false);
                tracker.trackGuardrail("refund_requested");
              }}
            >
              ⚡ Request 1-Click Instant Refund (+81.8% Spike)
            </Button>
          )}
          {refunded && (
            <p className="success-message text-xs text-amber-800" role="status">
              Simulated refund processed. Guardrail regression event logged!
            </p>
          )}
          <span className="demo-caption text-xs text-slate-400">
            Demo membership · Tested via Flagsmith guardrail
          </span>
        </>
      ) : !subscribed ? (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            setSubscribed(true);
            tracker.trackConversion("newsletter_signup");
          }}
        >
          <label className="sr-only" htmlFor={floating ? "floating-email" : "inline-email"}>
            Email address
          </label>
          <input
            id={floating ? "floating-email" : "inline-email"}
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="Your email address"
          />
          <Button type="submit" className="newsletter-submit">
            {variant === "treatment_c" ? "1-Click Register" : "Subscribe for free"}
            <ArrowRight />
          </Button>
        </form>
      ) : (
        <p className="success-message text-xs text-emerald-700 font-semibold" role="status">
          ✓ Verified! Event recorded and streamed to Second Opinion.
        </p>
      )}
    </aside>
  );
}
