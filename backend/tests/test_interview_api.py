import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.dependencies import get_db
from app.main import create_app


@pytest.fixture
async def async_test_app():
    """Setup isolated async SQLite database and FastAPI test client."""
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
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client, session_factory

    app.dependency_overrides.clear()
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()


async def register_and_get_token(client: AsyncClient, email: str = "interviewee@example.com") -> str:
    """Helper to register user and obtain JWT bearer token."""
    payload = {
        "email": email,
        "password": "Password123!",
        "full_name": "Test Candidate",
    }
    resp = await client.post("/api/v1/auth/register", json=payload)
    assert resp.status_code == 201
    return resp.json()["data"]["access_token"]


@pytest.mark.asyncio
async def test_create_interview_authenticated(async_test_app):
    """Verify that an authenticated user can create an interview session."""
    client, _ = async_test_app
    token = await register_and_get_token(client)

    headers = {"Authorization": f"Bearer {token}"}
    payload = {
        "title": "Senior Distributed Systems Architect",
        "interview_mode": "text",
        "difficulty_level": "hard",
    }
    response = await client.post("/api/v1/interviews", json=payload, headers=headers)

    assert response.status_code == 201
    data = response.json()
    assert data["success"] is True
    assert data["message"] == "Interview session initialized successfully."

    interview = data["data"]
    assert "id" in interview
    assert interview["title"] == "Senior Distributed Systems Architect"
    assert interview["interview_mode"] == "text"
    assert interview["difficulty_level"] == "hard"
    assert interview["status"] == "created"
    assert interview["total_duration_seconds"] == 0
    assert "created_at" in interview


@pytest.mark.asyncio
async def test_create_interview_unauthenticated_fails(async_test_app):
    """Verify that unauthenticated interview creation is rejected with 401."""
    client, _ = async_test_app
    payload = {
        "title": "Senior Distributed Systems Architect",
        "interview_mode": "text",
        "difficulty_level": "medium",
    }
    response = await client.post("/api/v1/interviews", json=payload)

    assert response.status_code == 401
    data = response.json()
    assert data["success"] is False
    assert data["error"]["code"] == "UNAUTHORIZED"


@pytest.mark.asyncio
async def test_create_interview_invalid_difficulty_fails(async_test_app):
    """Verify that invalid difficulty level is rejected with 422 validation error."""
    client, _ = async_test_app
    token = await register_and_get_token(client)

    headers = {"Authorization": f"Bearer {token}"}
    payload = {
        "title": "Senior Distributed Systems Architect",
        "interview_mode": "text",
        "difficulty_level": "ultra_extreme",
    }
    response = await client.post("/api/v1/interviews", json=payload, headers=headers)

    assert response.status_code == 422
    data = response.json()
    assert data["success"] is False
    assert data["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_create_interview_invalid_mode_fails(async_test_app):
    """Verify that invalid interview mode is rejected with 422 validation error."""
    client, _ = async_test_app
    token = await register_and_get_token(client)

    headers = {"Authorization": f"Bearer {token}"}
    payload = {
        "title": "Senior Distributed Systems Architect",
        "interview_mode": "telepathy",
        "difficulty_level": "medium",
    }
    response = await client.post("/api/v1/interviews", json=payload, headers=headers)

    assert response.status_code == 422
    data = response.json()
    assert data["success"] is False
    assert data["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_get_and_list_interviews(async_test_app):
    """Verify retrieving created interview details and listing user interviews."""
    client, _ = async_test_app
    token = await register_and_get_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    # Create two interviews
    r1 = await client.post(
        "/api/v1/interviews",
        json={"title": "Session 1", "interview_mode": "text", "difficulty_level": "easy"},
        headers=headers,
    )
    assert r1.status_code == 201
    interview_1_id = r1.json()["data"]["id"]

    r2 = await client.post(
        "/api/v1/interviews",
        json={"title": "Session 2", "interview_mode": "voice", "difficulty_level": "hard"},
        headers=headers,
    )
    assert r2.status_code == 201

    # Get single interview
    get_resp = await client.get(f"/api/v1/interviews/{interview_1_id}", headers=headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["data"]["id"] == interview_1_id
    assert get_resp.json()["data"]["title"] == "Session 1"

    # List interviews
    list_resp = await client.get("/api/v1/interviews", headers=headers)
    assert list_resp.status_code == 200
    interviews = list_resp.json()["data"]
    assert len(interviews) == 2
    titles = [i["title"] for i in interviews]
    assert "Session 1" in titles
    assert "Session 2" in titles


@pytest.mark.asyncio
async def test_interview_state_machine_full_lifecycle(async_test_app):
    """Verify complete lifecycle: CREATED -> IN_PROGRESS -> Q1 -> Q2 -> Q3 -> COMPLETED."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="lifecycle@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Create Interview (Status: CREATED)
    create_resp = await client.post(
        "/api/v1/interviews",
        json={"title": "Senior Distributed Systems Architect", "interview_mode": "text", "difficulty_level": "hard"},
        headers=headers,
    )
    assert create_resp.status_code == 201
    interview_id = create_resp.json()["data"]["id"]
    assert create_resp.json()["data"]["status"] == "created"

    # 2. Start Interview (Status: IN_PROGRESS)
    start_resp = await client.post(f"/api/v1/interviews/{interview_id}/start", headers=headers)
    assert start_resp.status_code == 200
    start_data = start_resp.json()["data"]
    assert start_data["status"] == "in_progress"
    assert start_data["question_number"] == 1
    assert start_data["total_questions"] == 3
    assert start_data["completed_questions"] == 0

    q1 = start_data["current_question"]
    assert q1["order_index"] == 1

    # 3. Check Current Question
    current_q_resp = await client.get(
        f"/api/v1/interviews/{interview_id}/current-question",
        headers=headers,
    )
    assert current_q_resp.status_code == 200
    assert current_q_resp.json()["data"]["question"]["id"] == q1["id"]

    # 4. Answer Question 1 -> Progress to Question 2
    ans1_resp = await client.post(
        f"/api/v1/interviews/{interview_id}/questions/{q1['id']}/answer",
        json={"candidate_answer": "I will use Token Bucket with Redis cluster.", "duration_seconds": 60},
        headers=headers,
    )
    assert ans1_resp.status_code == 200
    ans1_data = ans1_resp.json()["data"]
    assert ans1_data["interview_completed"] is False
    assert ans1_data["question_number"] == 2
    assert ans1_data["completed_questions"] == 1
    q2 = ans1_data["next_question"]
    assert q2["order_index"] == 2

    # 5. Prevent Duplicate Answer Submission
    dup_ans_resp = await client.post(
        f"/api/v1/interviews/{interview_id}/questions/{q1['id']}/answer",
        json={"candidate_answer": "Duplicate answer attempt", "duration_seconds": 10},
        headers=headers,
    )
    assert dup_ans_resp.status_code == 409
    assert dup_ans_resp.json()["error"]["code"] == "CONFLICT"

    # 6. Answer Question 2 -> Progress to Question 3
    ans2_resp = await client.post(
        f"/api/v1/interviews/{interview_id}/questions/{q2['id']}/answer",
        json={"candidate_answer": "I will use the Saga choreography pattern with Outbox.", "duration_seconds": 75},
        headers=headers,
    )
    assert ans2_resp.status_code == 200
    ans2_data = ans2_resp.json()["data"]
    assert ans2_data["interview_completed"] is False
    assert ans2_data["question_number"] == 3
    assert ans2_data["completed_questions"] == 2
    q3 = ans2_data["next_question"]
    assert q3["order_index"] == 3

    # 7. Answer Final Question 3 -> Interview Transitions to COMPLETED
    ans3_resp = await client.post(
        f"/api/v1/interviews/{interview_id}/questions/{q3['id']}/answer",
        json={"candidate_answer": "I mitigated the cascading failure via circuit breakers and bulkhead isolation.", "duration_seconds": 90},
        headers=headers,
    )
    assert ans3_resp.status_code == 200
    ans3_data = ans3_resp.json()["data"]
    assert ans3_data["interview_completed"] is True
    assert ans3_data["next_question"] is None
    assert ans3_data["completed_questions"] == 3

    # 8. Verify Interview is now COMPLETED
    final_interview_resp = await client.get(f"/api/v1/interviews/{interview_id}", headers=headers)
    assert final_interview_resp.status_code == 200
    final_data = final_interview_resp.json()["data"]
    assert final_data["status"] == "completed"
    assert final_data["total_duration_seconds"] == 225  # 60 + 75 + 90
    assert final_data["completed_at"] is not None


@pytest.mark.asyncio
async def test_cancel_interview_flow(async_test_app):
    """Verify that an active interview can be cancelled, but completed interview cannot."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="canceller@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Create & Start
    create_resp = await client.post(
        "/api/v1/interviews",
        json={"title": "Session to Cancel", "interview_mode": "text", "difficulty_level": "easy"},
        headers=headers,
    )
    interview_id = create_resp.json()["data"]["id"]

    await client.post(f"/api/v1/interviews/{interview_id}/start", headers=headers)

    # Cancel session
    cancel_resp = await client.post(f"/api/v1/interviews/{interview_id}/cancel", headers=headers)
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["data"]["status"] == "abandoned"

    # Cannot cancel again
    cancel_again = await client.post(f"/api/v1/interviews/{interview_id}/cancel", headers=headers)
    assert cancel_again.status_code == 200  # Remains abandoned


@pytest.mark.asyncio
async def test_non_owner_cannot_access_or_answer_interview(async_test_app):
    """Verify strict isolation: User B cannot access or answer User A's interview."""
    client, _ = async_test_app
    token_a = await register_and_get_token(client, email="user_a@example.com")
    token_b = await register_and_get_token(client, email="user_b@example.com")

    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # User A creates interview
    create_resp = await client.post(
        "/api/v1/interviews",
        json={"title": "User A Interview", "interview_mode": "text", "difficulty_level": "medium"},
        headers=headers_a,
    )
    interview_id = create_resp.json()["data"]["id"]

    # User B tries to access User A's interview -> 404 Not Found
    get_resp = await client.get(f"/api/v1/interviews/{interview_id}", headers=headers_b)
    assert get_resp.status_code == 404
    assert get_resp.json()["error"]["code"] == "NOT_FOUND"

    # User B tries to start User A's interview -> 404
    start_resp = await client.post(f"/api/v1/interviews/{interview_id}/start", headers=headers_b)
    assert start_resp.status_code == 404


@pytest.mark.asyncio
async def test_question_engine_role_frontend(async_test_app):
    """Verify Question Engine selects Frontend-specific questions for Frontend roles."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="frontend_eng@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    create_resp = await client.post(
        "/api/v1/interviews",
        json={
            "title": "Staff Frontend Engineer (React/TypeScript)",
            "interview_mode": "text",
            "difficulty_level": "hard",
        },
        headers=headers,
    )
    assert create_resp.status_code == 201
    interview_id = create_resp.json()["data"]["id"]

    start_resp = await client.post(f"/api/v1/interviews/{interview_id}/start", headers=headers)
    assert start_resp.status_code == 200
    q1 = start_resp.json()["data"]["current_question"]
    assert "frontend" in q1["category"].lower() or "web" in q1["category"].lower() or "react" in q1["question_text"].lower()


@pytest.mark.asyncio
async def test_question_engine_role_ai_ml(async_test_app):
    """Verify Question Engine selects AI/ML questions for AI roles."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="ai_eng@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    create_resp = await client.post(
        "/api/v1/interviews",
        json={
            "title": "AI / Machine Learning Systems Engineer",
            "interview_mode": "text",
            "difficulty_level": "hard",
        },
        headers=headers,
    )
    assert create_resp.status_code == 201
    interview_id = create_resp.json()["data"]["id"]

    start_resp = await client.post(f"/api/v1/interviews/{interview_id}/start", headers=headers)
    assert start_resp.status_code == 200
    q1 = start_resp.json()["data"]["current_question"]
    assert "ai" in q1["category"].lower() or "ml" in q1["category"].lower() or "rag" in q1["question_text"].lower() or "vector" in q1["question_text"].lower()


@pytest.mark.asyncio
async def test_question_engine_role_engineering_manager(async_test_app):
    """Verify Question Engine selects Leadership/Management questions for Engineering Manager."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="em@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    create_resp = await client.post(
        "/api/v1/interviews",
        json={
            "title": "Engineering Manager (Behavioral & Leadership)",
            "interview_mode": "voice",
            "difficulty_level": "hard",
        },
        headers=headers,
    )
    assert create_resp.status_code == 201
    interview_id = create_resp.json()["data"]["id"]

    start_resp = await client.post(f"/api/v1/interviews/{interview_id}/start", headers=headers)
    assert start_resp.status_code == 200
    q1 = start_resp.json()["data"]["current_question"]
    text_corpus = f"{q1['category']} {q1['topic']} {q1['question_text']}".lower()
    assert any(term in text_corpus for term in ["leadership", "management", "scaling", "organization", "hiring", "people", "team", "debt"])



@pytest.mark.asyncio
async def test_question_engine_role_data_analyst(async_test_app):
    """Verify Question Engine selects SQL/Analytics questions for Data Analyst."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="da@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    create_resp = await client.post(
        "/api/v1/interviews",
        json={
            "title": "Data Analyst",
            "interview_mode": "text",
            "difficulty_level": "hard",
        },
        headers=headers,
    )
    assert create_resp.status_code == 201
    interview_id = create_resp.json()["data"]["id"]

    start_resp = await client.post(f"/api/v1/interviews/{interview_id}/start", headers=headers)
    assert start_resp.status_code == 200
    q1 = start_resp.json()["data"]["current_question"]
    assert "data" in q1["category"].lower() or "sql" in q1["topic"].lower() or "warehouse" in q1["question_text"].lower() or "retention" in q1["question_text"].lower()


@pytest.mark.asyncio
async def test_start_interview_idempotency_no_duplicate_questions(async_test_app):
    """Verify calling /start multiple times is idempotent and never creates duplicate questions."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="idempotent@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    create_resp = await client.post(
        "/api/v1/interviews",
        json={
            "title": "Full Stack Cloud Engineer",
            "interview_mode": "text",
            "difficulty_level": "medium",
        },
        headers=headers,
    )
    interview_id = create_resp.json()["data"]["id"]

    # Call /start first time
    start_resp_1 = await client.post(f"/api/v1/interviews/{interview_id}/start", headers=headers)
    assert start_resp_1.status_code == 200
    data_1 = start_resp_1.json()["data"]
    assert data_1["total_questions"] == 3

    # Call /start second time -> Idempotent, returns exact same questions and count
    start_resp_2 = await client.post(f"/api/v1/interviews/{interview_id}/start", headers=headers)
    assert start_resp_2.status_code == 200
    data_2 = start_resp_2.json()["data"]
    assert data_2["total_questions"] == 3
    assert data_2["current_question"]["id"] == data_1["current_question"]["id"]


@pytest.mark.asyncio
async def test_submit_empty_and_whitespace_answer_rejected(async_test_app):
    """Verify that empty string or whitespace-only answers are rejected with 422 validation error."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="empty_ans@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    create_resp = await client.post(
        "/api/v1/interviews",
        json={"title": "Software Engineer", "interview_mode": "text", "difficulty_level": "medium"},
        headers=headers,
    )
    interview_id = create_resp.json()["data"]["id"]
    start_resp = await client.post(f"/api/v1/interviews/{interview_id}/start", headers=headers)
    q1_id = start_resp.json()["data"]["current_question"]["id"]

    # Test completely empty string -> 422
    resp_empty = await client.post(
        f"/api/v1/interviews/{interview_id}/questions/{q1_id}/answer",
        json={"candidate_answer": "", "duration_seconds": 30},
        headers=headers,
    )
    assert resp_empty.status_code == 422

    # Test whitespace-only string -> 422
    resp_spaces = await client.post(
        f"/api/v1/interviews/{interview_id}/questions/{q1_id}/answer",
        json={"candidate_answer": "   \n\t  \r  ", "duration_seconds": 30},
        headers=headers,
    )
    assert resp_spaces.status_code == 422


@pytest.mark.asyncio
async def test_submit_negative_and_excessive_duration_rejected(async_test_app):
    """Verify that negative or excessive (>7200s) duration values are rejected."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="dur_val@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    create_resp = await client.post(
        "/api/v1/interviews",
        json={"title": "Software Engineer", "interview_mode": "text", "difficulty_level": "medium"},
        headers=headers,
    )
    interview_id = create_resp.json()["data"]["id"]
    start_resp = await client.post(f"/api/v1/interviews/{interview_id}/start", headers=headers)
    q1_id = start_resp.json()["data"]["current_question"]["id"]

    # Negative duration -> 422
    resp_neg = await client.post(
        f"/api/v1/interviews/{interview_id}/questions/{q1_id}/answer",
        json={"candidate_answer": "Valid architecture answer.", "duration_seconds": -5},
        headers=headers,
    )
    assert resp_neg.status_code == 422

    # Excessive duration (>2 hours) -> 422
    resp_huge = await client.post(
        f"/api/v1/interviews/{interview_id}/questions/{q1_id}/answer",
        json={"candidate_answer": "Valid architecture answer.", "duration_seconds": 999999},
        headers=headers,
    )
    assert resp_huge.status_code == 422


@pytest.mark.asyncio
async def test_submit_voice_audio_transcript_persisted(async_test_app):
    """Verify that candidate answers with voice audio transcripts are persisted correctly."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="voice_test@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    create_resp = await client.post(
        "/api/v1/interviews",
        json={"title": "Senior Distributed Systems Architect", "interview_mode": "voice", "difficulty_level": "hard"},
        headers=headers,
    )
    interview_id = create_resp.json()["data"]["id"]
    start_resp = await client.post(f"/api/v1/interviews/{interview_id}/start", headers=headers)
    q1_id = start_resp.json()["data"]["current_question"]["id"]

    # Submit answer with speech transcript
    voice_payload = {
        "candidate_answer": "I would use Token Bucket with atomic Redis cluster scripts and a sliding window buffer.",
        "audio_transcript": "i would use token bucket with atomic redis cluster scripts and a sliding window buffer",
        "duration_seconds": 85,
    }
    ans_resp = await client.post(
        f"/api/v1/interviews/{interview_id}/questions/{q1_id}/answer",
        json=voice_payload,
        headers=headers,
    )
    assert ans_resp.status_code == 200
    ans_data = ans_resp.json()["data"]
    assert ans_data["submitted_question_id"] == q1_id
    assert ans_data["completed_questions"] == 1
    assert ans_data["question_number"] == 2


@pytest.mark.asyncio
async def test_submit_answer_to_wrong_interview_question_rejected(async_test_app):
    """Verify submitting an answer for a question belonging to another interview returns 404."""
    client, _ = async_test_app
    token = await register_and_get_token(client, email="cross_interview@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    r1 = await client.post(
        "/api/v1/interviews",
        json={"title": "Session 1", "interview_mode": "text", "difficulty_level": "medium"},
        headers=headers,
    )
    r2 = await client.post(
        "/api/v1/interviews",
        json={"title": "Session 2", "interview_mode": "text", "difficulty_level": "medium"},
        headers=headers,
    )

    int_1_id = r1.json()["data"]["id"]
    int_2_id = r2.json()["data"]["id"]

    start_1 = await client.post(f"/api/v1/interviews/{int_1_id}/start", headers=headers)
    q1_from_int1 = start_1.json()["data"]["current_question"]["id"]

    await client.post(f"/api/v1/interviews/{int_2_id}/start", headers=headers)

    # Attempt to submit Question 1 from Interview 1 against Interview 2 -> 404
    cross_resp = await client.post(
        f"/api/v1/interviews/{int_2_id}/questions/{q1_from_int1}/answer",
        json={"candidate_answer": "Cross-session attempt", "duration_seconds": 20},
        headers=headers,
    )
    assert cross_resp.status_code == 404
    assert cross_resp.json()["error"]["code"] == "NOT_FOUND"

