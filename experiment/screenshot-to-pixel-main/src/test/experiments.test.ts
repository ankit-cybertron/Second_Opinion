import { describe, expect, it, vi } from "vitest";
import { membershipPrices } from "@/lib/types";
import { createExperimentTracker } from "@/lib/experimentTracker";
describe("Membership demo tiers", () => {
  it("offers monthly membership at $5", () => {
    expect(membershipPrices.monthly).toBe(5);
  });
  it("offers annual membership at $50", () => {
    expect(membershipPrices.annual).toBe(50);
  });
});
describe("Experiment callbacks", () => {
  it("reports exposure with the selected variant", () => {
    const callback = vi.fn();
    createExperimentTracker("treatment_a", callback).trackExposure("newsletter_cta", "treatment_b");
    expect(callback).toHaveBeenCalledWith({
      name: "experiment_exposure",
      variant: "treatment_b",
      timestamp: expect.any(Number),
    });
  });
  it("reports a refund as a guardrail", () => {
    const callback = vi.fn();
    createExperimentTracker("treatment_b", callback).trackGuardrail("refund_requested");
    expect(callback).toHaveBeenCalledWith({
      name: "refund_requested",
      variant: "treatment_b",
      timestamp: expect.any(Number),
    });
  });
});
