"""Controlled Local Performance & Concurrency Benchmarking Harness for Phase 18."""

import asyncio
import json
import math
import sys
import time
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.db.base import Base
from app.db.dependencies import get_db
from app.main import create_app

ITERATIONS = 40
CONCURRENCY = 5


def calculate_percentile(data: list[float], percentile: float) -> float:
    """Calculate the given percentile from sorted list of latencies in ms."""
    if not data:
        return 0.0
    k = (len(data) - 1) * (percentile / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return data[int(k)]
    d0 = data[int(f)] * (c - k)
    d1 = data[int(c)] * (k - f)
    return d0 + d1


async def run_benchmark():
    print("=" * 75)
    print("PHASE 18 CONTROLLED LOCAL PERFORMANCE & CONCURRENCY BENCHMARK")
    print(f"Iterations Per Endpoint: {ITERATIONS} | Concurrency Level: {CONCURRENCY}")
    print("=" * 75)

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
    async with AsyncClient(transport=transport, base_url="http://benchmark") as client:
        # Step 1: Health check probe
        health_resp = await client.get("/health")
        print(f"[1/5] Health Check Probe: status={health_resp.status_code}, payload={health_resp.text}")
        assert health_resp.status_code == 200

        # Step 2: Register test user
        email = f"benchmark_user_{int(time.time())}@example.com"
        password = "BenchPassword123!"
        reg_resp = await client.post(
            "/api/v1/auth/register",
            json={"email": email, "password": password, "full_name": "Benchmark User"},
        )
        assert reg_resp.status_code == 201, f"User registration failed: {reg_resp.text}"
        token = reg_resp.json()["data"]["access_token"]
        print(f"[2/5] Test user registered successfully: {email}")

        auth_headers = {"Authorization": f"Bearer {token}"}

        # Step 3: Seed an interview session for candidate queries
        create_resp = await client.post(
            "/api/v1/interviews",
            json={"title": "Benchmark Interview Session", "interview_mode": "text", "difficulty_level": "medium"},
            headers=auth_headers,
        )
        assert create_resp.status_code == 201, f"Interview creation failed: {create_resp.text}"
        interview_id = create_resp.json()["data"]["id"]
        print(f"[3/5] Seeded benchmark interview session: {interview_id}")

        endpoints = [
            {
                "name": "Health Probe (Liveness)",
                "method": "GET",
                "path": "/health",
                "headers": {},
                "json": None,
            },
            {
                "name": "User Authentication (Bcrypt 12 rounds)",
                "method": "POST",
                "path": "/api/v1/auth/login",
                "headers": {},
                "json": {"email": email, "password": password},
            },
            {
                "name": "Token Validation & Profile Lookup",
                "method": "GET",
                "path": "/api/v1/auth/me",
                "headers": auth_headers,
                "json": None,
            },
            {
                "name": "Interview Listing (DB Query + Serialization)",
                "method": "GET",
                "path": "/api/v1/interviews",
                "headers": auth_headers,
                "json": None,
            },
            {
                "name": "Coaching Recommendations Query",
                "method": "GET",
                "path": "/api/v1/coaching/recommendations",
                "headers": auth_headers,
                "json": None,
            },
        ]

        results = []

        print("\n[4/5] Running controlled load benchmark across endpoints...")
        for ep in endpoints:
            latencies: list[float] = []
            errors = 0

            sem = asyncio.Semaphore(CONCURRENCY)

            async def single_request():
                nonlocal errors
                async with sem:
                    t0 = time.perf_counter()
                    try:
                        if ep["method"] == "GET":
                            r = await client.get(ep["path"], headers=ep["headers"])
                        else:
                            r = await client.post(ep["path"], json=ep["json"], headers=ep["headers"])
                        dur_ms = (time.perf_counter() - t0) * 1000.0
                        if r.status_code in (200, 201):
                            latencies.append(dur_ms)
                        else:
                            errors += 1
                    except Exception:
                        errors += 1

            t_start = time.perf_counter()
            tasks = [single_request() for _ in range(ITERATIONS)]
            await asyncio.gather(*tasks)
            total_time = time.perf_counter() - t_start

            latencies.sort()
            p50 = calculate_percentile(latencies, 50)
            p95 = calculate_percentile(latencies, 95)
            p99 = calculate_percentile(latencies, 99)
            throughput = len(latencies) / total_time if total_time > 0 else 0

            ep_result = {
                "endpoint": ep["name"],
                "path": ep["path"],
                "method": ep["method"],
                "requests": ITERATIONS,
                "concurrency": CONCURRENCY,
                "errors": errors,
                "success_rate_pct": ((ITERATIONS - errors) / ITERATIONS) * 100.0,
                "p50_ms": round(p50, 2),
                "p95_ms": round(p95, 2),
                "p99_ms": round(p99, 2),
                "throughput_rps": round(throughput, 1),
            }
            results.append(ep_result)
            print(f"  -> {ep['name']:<42} | p50: {ep_result['p50_ms']:>6.2f}ms | p95: {ep_result['p95_ms']:>6.2f}ms | p99: {ep_result['p99_ms']:>6.2f}ms | {ep_result['throughput_rps']:>6.1f} RPS | errors: {errors}")

        output_data = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "phase": 18,
            "architecture": "FastAPI + SQLAlchemy AsyncSession + SQLite in-memory",
            "iterations_per_endpoint": ITERATIONS,
            "concurrency": CONCURRENCY,
            "results": results,
        }
        with open("phase18_performance_results.json", "w") as f:
            json.dump(output_data, f, indent=2)

        print("\n[5/5] Benchmark completed successfully.")
        print("=" * 80)
        print("PHASE 18 PERFORMANCE BENCHMARK SCORECARD")
        print("=" * 80)
        print(f"{'Endpoint':<42} {'p50 (ms)':<10} {'p95 (ms)':<10} {'p99 (ms)':<10} {'RPS':<8} {'Success %'}")
        print("-" * 80)
        for r in results:
            print(f"{r['endpoint']:<42} {r['p50_ms']:<10} {r['p95_ms']:<10} {r['p99_ms']:<10} {r['throughput_rps']:<8} {r['success_rate_pct']}%")
        print("=" * 80)
        print("Saved raw metrics to: phase18_performance_results.json")

    await test_engine.dispose()


if __name__ == "__main__":
    asyncio.run(run_benchmark())
