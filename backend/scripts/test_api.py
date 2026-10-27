"""Developer diagnostic script for LeetForge Phase 7 FastAPI REST API & SSE Streaming.

Exercises /api/v1/health, /api/v1/problems/{id}, /api/v1/solves, status polling,
and Server-Sent Events (SSE) streaming using FastAPI TestClient.

Usage:
    python backend/scripts/test_api.py 1
"""

import argparse
import json
import sys
import time

from fastapi.testclient import TestClient

from app.api.jobs import get_job_manager
from app.config import get_settings
from app.graph.workflow import GraphDependencies
from app.main import app



def main() -> None:
    # Explicitly enable execution for local developer diagnostic
    get_settings().enable_code_execution = True

    parser = argparse.ArgumentParser(description="LeetForge Phase 7 FastAPI Diagnostic")
    parser.add_argument("problem_id", type=int, nargs="?", default=1, help="Numeric LeetCode problem ID (default: 1)")
    parser.add_argument(
        "--reference",
        action="store_true",
        help="Use deterministic reference solution fallback if live Gemini quota is exhausted.",
    )
    args = parser.parse_args()
    problem_id = args.problem_id
    use_reference = args.reference

    if use_reference:
        try:
            from scripts.test_reflection import _solutions_generator_with_fallback
        except ModuleNotFoundError:
            from test_reflection import _solutions_generator_with_fallback

        manager = get_job_manager()
        original_create_job = manager.create_job

        async def _reference_create_job(problem_id: int, max_repairs: int = 3, deps=None):
            custom_deps = deps or GraphDependencies(
                generate_solutions_fn=_solutions_generator_with_fallback,
                max_repair_attempts=max_repairs,
            )
            return await original_create_job(problem_id, max_repairs=max_repairs, deps=custom_deps)

        manager.create_job = _reference_create_job

    client = TestClient(app)

    print("=" * 65)
    print("LeetForge Phase 7 — FastAPI Integration & API Verification")
    print("=" * 65)
    if use_reference:
        print("Reference Mode:      ENABLED (fallback to verified C++ solutions)")

    # 1. Health Checks
    print("\n[Step 1] Verifying Health Endpoints...")
    res_root = client.get("/health")
    print(f"  GET /health:         HTTP {res_root.status_code} -> {res_root.json()}")
    assert res_root.status_code == 200

    res_v1 = client.get("/api/v1/health")
    print(f"  GET /api/v1/health:  HTTP {res_v1.status_code} -> {res_v1.json()}")
    assert res_v1.status_code == 200

    # 2. Problem Metadata Retrieval
    print(f"\n[Step 2] Fetching Problem #{problem_id} Metadata (/api/v1/problems/{problem_id})...")
    res_prob = client.get(f"/api/v1/problems/{problem_id}")
    print(f"  HTTP {res_prob.status_code}")
    if res_prob.status_code == 200:
        prob = res_prob.json()
        print(f"  Title:      {prob.get('title')} ({prob.get('difficulty')})")
        print(f"  Slug:       {prob.get('slug')}")
        print(f"  Examples:   {len(prob.get('examples', []))} official examples")
    else:
        print(f"  Error:      {res_prob.json()}")

    # 3. Create Solve Job
    print(f"\n[Step 3] Submitting Solve Job (POST /api/v1/solves)...")
    res_solve = client.post("/api/v1/solves", json={"problem_id": problem_id, "max_repairs": 3})
    print(f"  HTTP {res_solve.status_code}")
    assert res_solve.status_code == 202
    job_info = res_solve.json()
    job_id = job_info["job_id"]
    print(f"  Job ID:     {job_id}")
    print(f"  Status:     {job_info['status']}")

    # 4. Stream Events (SSE)
    print(f"\n[Step 4] Streaming Server-Sent Events (GET /api/v1/solves/{job_id}/events)...")
    with client.stream("GET", f"/api/v1/solves/{job_id}/events") as sse_stream:
        print(f"  Connected to SSE stream (HTTP {sse_stream.status_code})")
        for line in sse_stream.iter_lines():
            if line.startswith("data: "):
                raw_data = line.removeprefix("data: ")
                try:
                    event = json.loads(raw_data)
                    stage = event.get("stage", "unknown")
                    evt_type = event.get("event", "")
                    msg = event.get("message", "")
                    print(f"    [{stage}] {evt_type}: {msg}")
                    if evt_type in ("job_completed", "job_failed"):
                        break
                except Exception:
                    print(f"    {line}")

    # 5. Poll Final Status
    print(f"\n[Step 5] Polling Final Status (GET /api/v1/solves/{job_id})...")
    res_final = client.get(f"/api/v1/solves/{job_id}")
    print(f"  HTTP {res_final.status_code}")
    final_data = res_final.json()
    print(f"  Final Status:    {final_data.get('status')}")
    print(f"  Current Stage:   {final_data.get('current_stage')}")
    if final_data.get("evaluation"):
        verdict = final_data["evaluation"].get("overall_verdict")
        print(f"  Verdict:         {verdict}")
    if final_data.get("warnings"):
        print(f"  Warnings:        {len(final_data['warnings'])} warnings")
    if final_data.get("error"):
        print(f"  Error:           {final_data['error']}")

    print("\n" + "=" * 65)
    print("FastAPI Diagnostic Verification Complete.")
    print("=" * 65)


if __name__ == "__main__":
    main()
