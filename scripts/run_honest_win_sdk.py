"""
Run honest-win scenario through the real Flagsmith Python SDK.
Simulates identities calling client.get_experiment_flag() and client.track_event().
"""

import os
import random
from flagsmith import Flagsmith
from flagsmith.analytics import EventProcessorConfig

ENV_KEY = os.getenv("FLAGSMITH_ENV_KEY", "<redacted>")
FEATURE_NAME = "search_bar_test"

def run_honest_win_sdk(n_users: int = 2000, seed: int = 42):
    rng = random.Random(seed)

    client = Flagsmith(
        environment_key=ENV_KEY,
        api_url="http://localhost:8000/api/v1/",
        enable_events=True,
        event_processor_config=EventProcessorConfig(
            events_api_url="http://localhost:8000/api/",
            max_buffer_items=200,
            flush_interval_seconds=1.0,
        ),
    )

    print(f"Streaming {n_users} users through Flagsmith Python SDK (feature='{FEATURE_NAME}')...")
    counts = {"variant_a": 0, "variant_b": 0}
    conversions = {"variant_a": 0, "variant_b": 0}

    for i in range(n_users):
        ident = f"hw_sdk_user_{i:04d}"
        tier = "pro" if rng.random() < 0.3 else "free"
        flag = client.get_experiment_flag(FEATURE_NAME, ident, traits={"tier": tier})
        variant = getattr(flag, "variant", None) or "variant_a"

        if variant in counts:
            counts[variant] += 1

        # Honest win: variant_a (control) = 8% conversion, variant_b (treatment) = 11% conversion
        conv_rate = 0.08 if variant == "variant_a" else 0.11
        if rng.random() < conv_rate:
            client.track_event(
                event="conversion",
                identifier=ident,
                value=1,
                traits={"tier": tier},
            )
            conversions[variant] += 1

        if (i + 1) % 200 == 0:
            client.flush_events()
            print(f"  Processed {i+1}/{n_users} identities... (Arm counts: {counts}, Conversions: {conversions})")

    client.flush_events()
    client.close()
    print("Done streaming honest-win through Flagsmith SDK!")
    print(f"Final Arm Counts: {counts}")
    print(f"Final Conversions: {conversions}")

if __name__ == "__main__":
    run_honest_win_sdk()
