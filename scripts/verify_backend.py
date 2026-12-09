"""Verification script for Phase 3 Database & Phase 4 Authentication & User Management Foundation."""
import asyncio
import uuid
from pathlib import Path
from alembic.config import Config
from alembic.script import ScriptDirectory
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.db.base import Base
import app.db.models  # noqa: F401
from app.main import app


async def verify_endpoints_and_database():
    print("=== [1] Verifying Model Metadata Registration ===")
    expected_tables = {
        "users",
        "profiles",
        "resumes",
        "skills",
        "candidate_skills",
        "jobs",
        "job_skills",
        "skill_gaps",
        "interviews",
        "questions",
        "answers",
        "evaluations",
        "coding_submissions",
        "roadmaps",
        "roadmap_items",
        "progress",
    }
    registered = set(Base.metadata.tables.keys())
    print(f"Registered {len(registered)} tables in SQLAlchemy Base.metadata.")
    assert registered == expected_tables, f"Mismatch: {expected_tables - registered}"
    print("[OK] All 16 Core Entities Registered Successfully")

    print("\n=== [2] Verifying Alembic Migration Discovery ===")
    alembic_ini_path = Path(__file__).parent.parent / "backend" / "alembic.ini"
    alembic_cfg = Config(str(alembic_ini_path))
    script = ScriptDirectory.from_config(alembic_cfg)
    heads = script.get_heads()
    print(f"Discovered migration heads: {heads}")
    assert len(heads) == 1 and heads[0] == "0002_add_last_login_at"
    print("[OK] Alembic Head 0002_add_last_login_at Discovered Successfully")

    print("\n=== [3] Verifying Async Database Execution & Table Schema ===")
    test_engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        res = await conn.execute(text("SELECT count(*) FROM users;"))
        count = res.scalar()
        print(f"Engine query executed: users count = {count}")
        assert count == 0
    await test_engine.dispose()
    print("[OK] Async Database DDL & Query Execution Verified Successfully")

    print("\n=== [4] Verifying HTTP Endpoints & Diagnostics Probes ===")
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Root endpoint
        r1 = await client.get("/")
        print(f"[1] GET / -> Status {r1.status_code}: {r1.json()}")
        assert r1.status_code == 200
        assert "X-Request-ID" in r1.headers
        assert "Phase 4" in r1.json()["phase"]

        # 2. Compatibility health endpoint
        r2 = await client.get("/health")
        print(f"[2] GET /health -> Status {r2.status_code}: {r2.json()}")
        assert r2.status_code == 200

        # 3. API v1 Health Overview
        r3 = await client.get("/api/v1/health")
        print(f"[3] GET /api/v1/health -> Status {r3.status_code}: {r3.json()}")
        assert r3.status_code == 200
        assert r3.json()["status"] == "ok"
        assert "Phase 4" in r3.json()["phase"]

        # 4. API v1 Health Liveness
        r4 = await client.get("/api/v1/health/live")
        print(f"[4] GET /api/v1/health/live -> Status {r4.status_code}: {r4.json()}")
        assert r4.status_code == 200
        assert r4.json()["status"] == "ok"

        # 5. API v1 Health Readiness
        r5 = await client.get("/api/v1/health/ready")
        print(f"[5] GET /api/v1/health/ready -> Status {r5.status_code}: {r5.json()}")
        assert r5.status_code == 200
        assert "database" in r5.json()["checks"]

        # 6. Structured 404 Error Handling
        r6 = await client.get("/api/v1/non-existent")
        print(f"[6] GET /api/v1/non-existent -> Status {r6.status_code}: {r6.json()}")
        assert r6.status_code == 404
        assert r6.json()["success"] is False
        assert r6.json()["error"]["code"] == "NOT_FOUND"

        print("\n=== [5] Verifying Phase 4 Authentication API Endpoints ===")
        unique_email = f"verify_{uuid.uuid4().hex[:8]}@example.com"
        reg_payload = {
            "email": unique_email,
            "password": "StrongPassword123!",
            "full_name": "Verification User",
        }

        # 7. Registration
        r7 = await client.post("/api/v1/auth/register", json=reg_payload)
        print(f"[7] POST /api/v1/auth/register -> Status {r7.status_code}")
        assert r7.status_code == 201
        data7 = r7.json()["data"]
        assert "access_token" in data7
        token = data7["access_token"]
        assert data7["user"]["email"] == unique_email.lower()
        assert data7["user"]["full_name"] == "Verification User"
        assert "password" not in str(r7.json())
        assert "hashed_password" not in str(r7.json())

        # 8. Duplicate Registration (Conflict)
        r8 = await client.post("/api/v1/auth/register", json=reg_payload)
        print(f"[8] POST /api/v1/auth/register (duplicate) -> Status {r8.status_code}")
        assert r8.status_code == 409
        assert r8.json()["error"]["code"] == "CONFLICT"

        # 9. Login
        login_payload = {
            "email": unique_email,
            "password": "StrongPassword123!",
        }
        r9 = await client.post("/api/v1/auth/login", json=login_payload)
        print(f"[9] POST /api/v1/auth/login -> Status {r9.status_code}")
        assert r9.status_code == 200
        data9 = r9.json()["data"]
        assert "access_token" in data9
        login_token = data9["access_token"]

        # 10. Login with bad password
        bad_login = {
            "email": unique_email,
            "password": "WrongPassword123!",
        }
        r10 = await client.post("/api/v1/auth/login", json=bad_login)
        print(f"[10] POST /api/v1/auth/login (bad password) -> Status {r10.status_code}")
        assert r10.status_code == 401
        assert r10.json()["error"]["code"] == "UNAUTHORIZED"

        # 11. Authenticated /me endpoint
        headers = {"Authorization": f"Bearer {login_token}"}
        r11 = await client.get("/api/v1/auth/me", headers=headers)
        print(f"[11] GET /api/v1/auth/me -> Status {r11.status_code}")
        assert r11.status_code == 200
        assert r11.json()["data"]["email"] == unique_email.lower()
        assert r11.json()["data"]["full_name"] == "Verification User"

        # 12. Unauthenticated /me endpoint
        r12 = await client.get("/api/v1/auth/me")
        print(f"[12] GET /api/v1/auth/me (unauthenticated) -> Status {r12.status_code}")
        assert r12.status_code == 401
        assert r12.json()["error"]["code"] == "UNAUTHORIZED"

        # 13. Logout endpoint
        r13 = await client.post("/api/v1/auth/logout")
        print(f"[13] POST /api/v1/auth/logout -> Status {r13.status_code}")
        assert r13.status_code == 200
        assert r13.json()["data"]["status"] == "logged_out"

    print("\n============================================================")
    print("ALL PHASE 3 & PHASE 4 BACKEND & AUTH FOUNDATION CHECKS PASSED!")
    print("============================================================")


if __name__ == "__main__":
    asyncio.run(verify_endpoints_and_database())
