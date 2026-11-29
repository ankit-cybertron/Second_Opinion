import type { ExperimentCallback, ExperimentEvent, Variant } from "./types";

// A replaceable mock transport: no email addresses or payment information are collected.
export function createExperimentTracker(variant: Variant, onExperimentEvent?: ExperimentCallback) {
  function emit(name: string): ExperimentEvent {
    const event = { name, variant, timestamp: Date.now() };
    onExperimentEvent?.(event);
    return event;
  }
  return {
    trackExposure: (_flagKey: string, exposedVariant: Variant) => {
      const event = { name: "experiment_exposure", variant: exposedVariant, timestamp: Date.now() };
      onExperimentEvent?.(event);
      return event;
    },
    trackConversion: (
      eventName: string,
      _metadata: Record<string, string | number | boolean> = {},
    ) => emit(eventName),
    trackGuardrail: (eventName: string) => emit(eventName),
  };
}
