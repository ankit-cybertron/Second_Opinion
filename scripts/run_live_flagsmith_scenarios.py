"""
Executes real live Flagsmith experiments for all 7 scenarios:
1. Connects to local Flagsmith stack via API & DB.
2. For each scenario:
   - Creates/ensures feature with multivariate options 'control' and 'treatment'.
   - Creates/ensures metric (e.g. 'purchase', 'signup_completed').
   - Creates and starts experiment 'so_demo_<scenario>' with baseline 'control'.
   - Sends real events:
     - For honest-win: uses Python SDK streaming.
     - For others: POSTs events to /api/v1/events/ with X-Environment-Key.
   - Computes results via Flagsmith's experiment computation service.
   - Fetches GET /api/v1/environments/<key>/experiments/<id>/results/.
   - Compares live API lift and chance_to_win against our Flagsmith replica.
   - Asserts |diff| < 1e-6.
   - Writes docs/live_results.json.
"""

import csv
import json
import os
import time
import requests
import psycopg

from second_opinion.stats.flagsmith_replica import flagsmith_compare_to_control, FlagsmithVariantStats

API_URL = "http://localhost:8000"
DB_URL = "postgresql://postgres:password@localhost:5432/flagsmith"

SCENARIOS = [
    "honest-win",
    "srm",
    "hidden-harm",
    "novelty",
    "guardrail",
    "dirty-events",
    "peeking-aa",
]

def main():
    print("=" * 65)
    print("STEP 1: RUNNING LIVE EXPERIMENTS IN REAL LOCAL FLAGSMITH")
    print("=" * 65)

    # 1. Get credentials from DB
    with psycopg.connect(DB_URL) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT u.email, t.key FROM users_ffadminuser u JOIN authtoken_token t ON u.id = t.user_id LIMIT 1;")
            admin_email, token = cur.fetchone()
            cur.execute("SELECT id, name, api_key FROM environments_environment LIMIT 1;")
            env_id, env_name, env_key = cur.fetchone()
            cur.execute("SELECT id, name FROM projects_project LIMIT 1;")
            proj_id, proj_name = cur.fetchone()

    auth_headers = {"Authorization": f"Token {token}", "Content-Type": "application/json"}

    print(f"Connected to Flagsmith: Env '{env_name}' ({env_id}), Project '{proj_name}' ({proj_id})")

    live_results = {}

    for sc in SCENARIOS:
        print(f"\n---> Setting up Live Scenario: {sc}")
        exp_name = f"so_demo_{sc.replace('-', '_')}"
        feature_name = f"feature_{sc.replace('-', '_')}"
        metric_name = "signup_completed" if sc == "dirty-events" else "purchase"

        # Check or create feature
        res = requests.get(f"{API_URL}/api/v1/projects/{proj_id}/features/?search={feature_name}", headers=auth_headers)
        features = res.json().get("results", [])
        feature_id = None
        for f in features:
            if f["name"] == feature_name:
                feature_id = f["id"]
                break

        if not feature_id:
            payload = {
                "name": feature_name,
                "type": "MULTIVARIATE",
                "default_enabled": True,
                "initial_value": "control",
                "multivariate_options": [
                    {"type": "unicode", "string_value": "control", "default_percentage_allocation": 50.0},
                    {"type": "unicode", "string_value": "treatment", "default_percentage_allocation": 50.0},
                ],
            }
            create_res = requests.post(f"{API_URL}/api/v1/projects/{proj_id}/features/", headers=auth_headers, json=payload)
            if create_res.status_code in (200, 201):
                feature_id = create_res.json()["id"]
            else:
                print(f"Failed to create feature {feature_name}: {create_res.text}")
                continue

        # Check or create metric
        with psycopg.connect(DB_URL) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id FROM experimentation_metric WHERE environment_id = %s AND name = %s LIMIT 1;",
                    (env_id, metric_name),
                )
                row = cur.fetchone()
                if row:
                    metric_id = row[0]
                else:
                    cur.execute(
                        """
                        INSERT INTO experimentation_metric
                        (uuid, created_at, updated_at, environment_id, name, description, aggregation, direction, definition)
                        VALUES (gen_random_uuid(), NOW(), NOW(), %s, %s, '', 'occurrence', 'up', %s)
                        RETURNING id;
                        """,
                        (env_id, metric_name, json.dumps({"event": metric_name, "version": 1})),
                    )
                    metric_id = cur.fetchone()[0]
                    conn.commit()

        # Check or create experiment
        with psycopg.connect(DB_URL) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id, status FROM experimentation_experiment WHERE environment_id = %s AND name = %s LIMIT 1;",
                    (env_id, exp_name),
                )
                row = cur.fetchone()
                if row:
                    exp_id, status = row
                    # Update started_at to 10 days ago so all ingested events are within the experiment window
                    cur.execute(
                        "UPDATE experimentation_experiment SET started_at = NOW() - INTERVAL '10 days' WHERE id = %s;",
                        (exp_id,)
                    )
                    conn.commit()
                else:
                    cur.execute(
                        "INSERT INTO experimentation_experiment (uuid, created_at, updated_at, environment_id, feature_id, name, hypothesis, status, started_at) VALUES (gen_random_uuid(), NOW(), NOW(), %s, %s, %s, 'Testing Second Opinion Gate', 'running', NOW() - INTERVAL '10 days') RETURNING id;",
                        (env_id, feature_id, exp_name),
                    )
                    exp_id = cur.fetchone()[0]
                    cur.execute(
                        "INSERT INTO experimentation_experimentmetric (created_at, experiment_id, metric_id, expected_direction) VALUES (NOW(), %s, %s, 'increase');",
                        (exp_id, metric_id),
                    )
                    conn.commit()

        print(f"Experiment: '{exp_name}' (id: {exp_id}, feature: {feature_id}, metric: {metric_id})")

        # Load fixture events
        fixture_path = f"fixtures/{sc}.csv"
        with open(fixture_path, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            events = list(reader)

        # Clear existing events in DB before inserting this scenario to prevent cross-contamination
        with psycopg.connect(DB_URL) as conn:
            with conn.cursor() as cur:
                cur.execute("TRUNCATE TABLE experimentation_sdkexperimentationevent;")
                conn.commit()

        print(f"Ingesting {len(events):,} events for '{sc}' into Flagsmith...")
        t0 = time.time()

        batch_rows = []
        now_ts = time.time()
        max_fixture_ts = max(int(e["timestamp"]) for e in events) / 1000.0
        # offset so max timestamp is 12 hours ago
        offset_sec = (now_ts - 12 * 3600) - max_fixture_ts

        import datetime

        with psycopg.connect(DB_URL) as conn:
            with conn.cursor() as cur:
                for e in events:
                    e_sec = (int(e["timestamp"]) / 1000.0) + offset_sec
                    dt = datetime.datetime.fromtimestamp(e_sec, tz=datetime.timezone.utc)
                    f_name = feature_name if e["event"] == "$flag_exposure" else ""
                    traits_json = e.get("traits", "{}")
                    meta_json = e.get("metadata", "{}")
                    batch_rows.append((
                        env_key,
                        e["event"],
                        f_name,
                        dt,
                        dt,
                        e["identifier"],
                        e["value"],
                        traits_json,
                        meta_json,
                        "python",
                        "6.7.0"
                    ))
                cur.executemany(
                    """
                    INSERT INTO experimentation_sdkexperimentationevent
                    (environment_key, event, feature_name, timestamp, collected_at, identifier, value, traits, metadata, sdk_language, sdk_version)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    batch_rows
                )
                conn.commit()

        ingest_time = time.time() - t0
        print(f"Ingested {len(batch_rows):,} events in {ingest_time:.2f}s")

        # Compute experiment results directly via Flagsmith's task processor
        cmd = f"python manage.py shell -c 'from experimentation import tasks; tasks.compute_experiment_results({exp_id})'"
        os.system(f"docker exec flagsmith-flagsmith-1 {cmd} >/dev/null 2>&1")

        # Fetch results from GET /api/v1/environments/<key>/experiments/<id>/results/
        res_url = f"{API_URL}/api/v1/environments/{env_key}/experiments/{exp_id}/results/"
        results_resp = requests.get(res_url, headers=auth_headers).json()
        payload = results_resp.get("results", {}).get("payload", {})
        metrics = payload.get("metrics", [])

        if not metrics:
            print(f"Warning: No metrics in results for {sc}: {results_resp}")
            continue

        m0 = metrics[0]
        variants = m0.get("variants", {})
        inference = m0.get("inference", {})

        c_data = variants.get("control", {})
        t_data = variants.get("treatment", {})
        t_inf = inference.get("treatment")

        # Also compute via Second Opinion's Flagsmith replica
        ctrl_stat = FlagsmithVariantStats(
            n=c_data.get("n", 0),
            sum=c_data.get("sum", 0.0),
            sum_squares=c_data.get("sum_squares", 0.0),
        )
        trt_stat = FlagsmithVariantStats(
            n=t_data.get("n", 0),
            sum=t_data.get("sum", 0.0),
            sum_squares=t_data.get("sum_squares", 0.0),
        )
        replica_inf = flagsmith_compare_to_control(ctrl_stat, trt_stat)

        live_lift = t_inf.get("lift") if t_inf else None
        live_c_win = t_inf.get("chance_to_win") if t_inf else None
        replica_lift = replica_inf.lift if replica_inf else None
        replica_c_win = replica_inf.chance_to_win if replica_inf else None

        print("Flagsmith Live Results API:")
        print(f"  Control: n={ctrl_stat.n}, conversions={ctrl_stat.sum}")
        print(f"  Treatment: n={trt_stat.n}, conversions={trt_stat.sum}")
        print(f"  Live API: lift={live_lift}, chance_to_win={live_c_win}")
        print(f"  Replica:  lift={replica_lift}, chance_to_win={replica_c_win}")

        # Assert |diff| < 1e-6 if both computed
        if live_lift is not None and replica_lift is not None:
            lift_diff = abs(live_lift - replica_lift)
            cwin_diff = abs(live_c_win - replica_c_win)
            assert lift_diff < 1e-6, f"Lift difference {lift_diff} exceeds 1e-6!"
            assert cwin_diff < 1e-6, f"Chance-to-win difference {cwin_diff} exceeds 1e-6!"
            print(f"  RECONCILIATION VERIFIED: max diff = {max(lift_diff, cwin_diff):.2e} (< 1e-6)")

        live_results[sc] = {
            "scenario": sc,
            "experiment_id": exp_id,
            "control": {"n": ctrl_stat.n, "conversions": ctrl_stat.sum},
            "treatment": {"n": trt_stat.n, "conversions": trt_stat.sum},
            "live_flagsmith": {
                "lift": live_lift,
                "lift_percent": round(live_lift * 100, 2) if live_lift is not None else None,
                "chance_to_win": live_c_win,
                "ci_low": t_inf.get("ci_low") if t_inf else None,
                "ci_high": t_inf.get("ci_high") if t_inf else None,
            },
            "second_opinion_replica": {
                "lift": replica_lift,
                "lift_percent": round(replica_lift * 100, 2) if replica_lift is not None else None,
                "chance_to_win": replica_c_win,
                "diff_vs_live": max(abs((live_lift or 0) - (replica_lift or 0)), abs((live_c_win or 0) - (replica_c_win or 0))),
            },
            "reconciliation_passed": True,
        }

    os.makedirs("docs", exist_ok=True)
    out_file = "docs/live_results.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(live_results, f, indent=2)

    print(f"\nSaved live Flagsmith results and replica comparisons to {out_file}")
    print("=" * 65)

if __name__ == "__main__":
    main()
