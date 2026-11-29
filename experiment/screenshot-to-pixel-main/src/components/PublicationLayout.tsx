import { useEffect, useState, type ReactNode } from "react";
import { Link } from "@tanstack/react-router";
import { Bug, ArrowUpRight } from "lucide-react";
import { Header } from "./Header";
import { DevExperimentBanner } from "./DevExperimentBanner";
import { NewsletterCTA } from "./NewsletterCTA";
import { Button } from "./ui/button";
import { createExperimentTracker } from "@/lib/experimentTracker";
import type { Variant, Device, ExperimentCallback, ExperimentEvent } from "@/lib/types";
export function PublicationLayout({
  children,
  onExperimentEvent,
}: {
  children: ReactNode;
  onExperimentEvent?: ExperimentCallback;
}) {
  const [variant, setVariant] = useState<Variant>("treatment_a");
  const [device, setDevice] = useState<Device>("desktop");
  const [open, setOpen] = useState(false);
  const [event, setEvent] = useState<ExperimentEvent | null>(null);
  const [reported, setReported] = useState(false);
  const receive = (next: ExperimentEvent) => {
    setEvent(next);
    onExperimentEvent?.(next);
  };
  useEffect(() => {
    createExperimentTracker(variant, onExperimentEvent).trackExposure("newsletter_cta", variant);
  }, [variant, onExperimentEvent]);
  return (
    <div className={device === "mobile" ? "device-simulator" : ""}>
      <DevExperimentBanner
        variant={variant}
        device={device}
        onVariant={(v) => {
          setVariant(v);
          setOpen(v !== "control");
        }}
        onDevice={setDevice}
      />
      <div className="publication-shell">
        <Header onSubscribe={() => setOpen(true)} />
        <main>{children}</main>
        <div className="bottom-newsletter">
          <NewsletterCTA key={`inline-${variant}`} variant="control" onExperimentEvent={receive} />
        </div>
        <footer className="publication-footer">
          <div>
            <Link to="/" className="footer-brand">
              The Dispatch.
            </Link>
            <p>Independent thinking. Better engineering.</p>
          </div>
          <span>© 2026 The Dispatch</span>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              createExperimentTracker(variant, receive).trackGuardrail("bug_reported");
              setReported(true);
            }}
          >
            <Bug />
            {reported ? "Bug report received" : "Report a bug"}
          </Button>
          <Link to="/about">
            Made for the curious
            <ArrowUpRight size={13} />
          </Link>
        </footer>
      </div>
      {open && (
        <NewsletterCTA
          key={variant}
          variant={variant}
          floating
          onClose={() => setOpen(false)}
          onExperimentEvent={receive}
        />
      )}
      {event && (
        <div className="event-feedback" role="status">
          <span className="status-dot" />
          {event.name.replaceAll("_", " ")}
          <span className="event-feedback-detail">· {event.variant}</span>
          <Button
            variant="ghost"
            size="sm"
            aria-label="Dismiss event notification"
            onClick={() => setEvent(null)}
          >
            ×
          </Button>
        </div>
      )}
    </div>
  );
}
