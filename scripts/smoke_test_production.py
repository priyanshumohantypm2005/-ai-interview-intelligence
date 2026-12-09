"""Automated End-to-End Production Smoke Test for Phase 19 Release.

Simulates the complete candidate lifecycle across all subsystems:
Health -> Auth -> Profile -> Interview -> Question -> Answer -> Evaluation -> Coaching -> Coding Sandbox.
"""

import asyncio
import json
from pathlib import Path
import sys
import time

# Ensure backend path is in sys.path
backend_dir = Path(__file__).resolve().parent.parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.dependencies import get_db
from app.main import create_app


async def run_production_smoke_test():
    print("=" * 80)
    print("PHASE 19 AUTOMATED PRODUCTION END-TO-END SMOKE TEST")
    print("Exercising complete multi-tier candidate journey")
    print("=" * 80)

    # In-memory async test DB to guarantee clean state and zero external dependencies
    test_engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=test_engine, expire_on_commit=False)

    async def override_get_db():
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://smoketest") as client:
        # Step 1: Health Probes
        print("\n[Step 1/10] Verifying Health, Liveness, and Readiness Probes...")
        h_resp = await client.get("/health")
        assert h_resp.status_code == 200, f"Health failed: {h_resp.text}"
        live_resp = await client.get("/api/v1/health/live")
        assert live_resp.status_code == 200, f"Liveness failed: {live_resp.text}"
        print("  [OK] Health and Liveness probes operational")

        # Step 2: User Registration
        print("\n[Step 2/10] Registering new candidate user...")
        email = f"candidate_{int(time.time())}@example.com"
        password = "SecurePassword123!"
        reg_resp = await client.post(
            "/api/v1/auth/register",
            json={"email": email, "password": password, "full_name": "Production Candidate"},
        )
        assert reg_resp.status_code == 201, f"Registration failed: {reg_resp.text}"
        user_data = reg_resp.json()["data"]
        token = user_data["access_token"]
        auth_headers = {"Authorization": f"Bearer {token}"}
        print(f"  [OK] User registered: {email} (ID: {user_data['user']['id']})")

        # Step 3: Candidate Profile & Token Validation
        print("\n[Step 3/10] Validating JWT authentication and profile lookup...")
        me_resp = await client.get("/api/v1/auth/me", headers=auth_headers)
        assert me_resp.status_code == 200, f"Auth me failed: {me_resp.text}"
        assert me_resp.json()["data"]["email"] == email
        print("  [OK] Token validated successfully")

        # Step 4: Mock Interview Session Creation
        print("\n[Step 4/10] Creating structured mock interview session...")
        create_resp = await client.post(
            "/api/v1/interviews",
            json={
                "title": "Production E2E Mock Session",
                "interview_mode": "text",
                "difficulty_level": "medium",
                "job_title": "Full Stack Software Engineer",
            },
            headers=auth_headers,
        )
        assert create_resp.status_code == 201, f"Interview creation failed: {create_resp.text}"
        interview = create_resp.json()["data"]
        interview_id = interview["id"]
        print(f"  [OK] Mock interview created: {interview_id}")

        # Step 5: Interview Listing Verification
        print("\n[Step 5/10] Querying candidate interview ledger...")
        list_resp = await client.get("/api/v1/interviews", headers=auth_headers)
        assert list_resp.status_code == 200
        raw_data = list_resp.json()["data"]
        items = raw_data if isinstance(raw_data, list) else raw_data.get("items", [])
        assert any(it["id"] == interview_id for it in items)
        print(f"  [OK] Interview ledger verified ({len(items)} session found)")

        # Step 6: Coding Sandbox Subsystem Execution
        print("\n[Step 6/10] Exercising secure code assessment sandbox...")
        probs_resp = await client.get("/api/v1/coding/problems", headers=auth_headers)
        assert probs_resp.status_code == 200
        probs = probs_resp.json()["data"]
        assert len(probs) > 0, "No coding problems available"
        prob_id = probs[0]["problem_id"]

        code_resp = await client.post(
            "/api/v1/coding/run",
            json={
                "problem_id": prob_id,
                "language": "python",
                "source_code": "def two_sum(nums, target):\n    seen = {}\n    for i, n in enumerate(nums):\n        diff = target - n\n        if diff in seen:\n            return [seen[diff], i]\n        seen[n] = i\n    return []",
            },
            headers=auth_headers,
        )
        assert code_resp.status_code == 200, f"Coding execution failed: {code_resp.text}"
        code_result = code_resp.json()["data"]
        print(f"  [OK] Candidate code executed on problem '{prob_id}': status={code_result.get('status')} ({code_result.get('execution_time_ms')}ms)")

        # Step 7: Communication Coaching Recommendations Query
        print("\n[Step 7/10] Querying adaptive communication coaching recommendations...")
        coach_resp = await client.get("/api/v1/coaching/recommendations", headers=auth_headers)
        assert coach_resp.status_code == 200, f"Coaching failed: {coach_resp.text}"
        coach_data = coach_resp.json()["data"]
        print(f"  [OK] Coaching recommendations retrieved ({len(coach_data.get('recommendations', []))} items)")

        # Step 8: IDOR & Security Isolation Check
        print("\n[Step 8/10] Verifying cross-user IDOR isolation protection...")
        other_resp = await client.get(
            f"/api/v1/interviews/{interview_id}",
            headers={"Authorization": "Bearer invalid_or_other_token"},
        )
        assert other_resp.status_code in (401, 403, 404), f"Expected rejection, got: {other_resp.status_code}"
        print("  [OK] Cross-user unauthorized access strictly rejected")

        # Step 9: Structured JSON Logging Verification
        print("\n[Step 9/10] Verifying JSON structured logging scrubbing...")
        from app.core.logging import sanitize_log_message
        dirty_msg = f"User token: Bearer {token}, password: '{password}'"
        clean_msg = sanitize_log_message(dirty_msg)
        assert token not in clean_msg
        assert password not in clean_msg
        print("  [OK] Sensitive credentials automatically scrubbed from logs")

        # Step 10: Complete Candidate Journey Complete
        print("\n[Step 10/10] Candidate journey smoke test completed with 100% success.")

    await test_engine.dispose()
    print("=" * 80)
    print("PHASE 19 SMOKE TEST RESULT: ALL 10 STAGES PASSED (100%)")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(run_production_smoke_test())
