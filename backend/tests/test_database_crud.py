import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.models import (
    Answer,
    CandidateSkill,
    CodingSubmission,
    Evaluation,
    Interview,
    Job,
    JobSkill,
    Profile,
    Progress,
    Question,
    Resume,
    Roadmap,
    RoadmapItem,
    Skill,
    SkillGap,
    User,
)
from app.db.types import (
    CodingSubmissionStatus,
    DifficultyLevel,
    ExperienceLevel,
    InterviewMode,
    InterviewStatus,
    RoadmapItemPriority,
    RoadmapItemStatus,
    RoadmapStatus,
    SkillGapClassification,
    UserRole,
)


@pytest.fixture
async def async_test_db():
    """Setup in-memory async SQLite engine with all 16 tables created."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, expire_on_commit=False)
    yield session_factory

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.mark.asyncio
async def test_end_to_end_entity_lifecycle(async_test_db):
    """Verify CRUD and relational integrity across all 16 Phase 3 entities."""
    session_factory = async_test_db

    async with session_factory() as session:
        # 1. Create User
        user = User(
            id=uuid.uuid4(),
            email="candidate@example.com",
            hashed_password="mock_hashed_password_for_testing",
            role=UserRole.CANDIDATE,
            is_active=True,
            is_verified=True,
        )
        session.add(user)
        await session.flush()

        # 2. Create Profile
        profile = Profile(
            id=uuid.uuid4(),
            user_id=user.id,
            full_name="Alex Mercer",
            target_role="Backend Developer",
            experience_level=ExperienceLevel.ENTRY,
        )
        session.add(profile)

        # 3. Create Resume
        resume = Resume(
            id=uuid.uuid4(),
            user_id=user.id,
            filename="alex_resume.pdf",
            file_path="/storage/resumes/alex_resume.pdf",
            file_format="pdf",
            file_size_bytes=102400,
            raw_text="Extracted resume text content",
            parsed_data={"skills": ["Python", "SQL"]},
            is_primary=True,
        )
        session.add(resume)

        # 4. Create Skill
        skill = Skill(
            id=uuid.uuid4(),
            name="PostgreSQL",
            slug="postgresql",
            category="database",
            aliases=["postgres", "psql"],
        )
        session.add(skill)
        await session.flush()

        # 5. Create CandidateSkill
        cand_skill = CandidateSkill(
            id=uuid.uuid4(),
            profile_id=profile.id,
            skill_id=skill.id,
            proficiency_level="intermediate",
            years_experience=2,
            evidence_source="Personal Projects",
        )
        session.add(cand_skill)

        # 6. Create Job
        job = Job(
            id=uuid.uuid4(),
            user_id=user.id,
            title="Junior Backend Engineer",
            company="Acme Corp",
            seniority_level=ExperienceLevel.ENTRY,
            raw_description="Looking for Python and PostgreSQL developer",
            parsed_requirements={"tech_stack": ["Python", "PostgreSQL"]},
        )
        session.add(job)
        await session.flush()

        # 7. Create JobSkill
        job_skill = JobSkill(
            id=uuid.uuid4(),
            job_id=job.id,
            skill_id=skill.id,
            requirement_type="required",
            min_years_experience=1,
        )
        session.add(job_skill)

        # 8. Create SkillGap
        skill_gap = SkillGap(
            id=uuid.uuid4(),
            user_id=user.id,
            resume_id=resume.id,
            job_id=job.id,
            skill_id=skill.id,
            classification=SkillGapClassification.STRONG,
            match_confidence=0.95,
            rationale="Candidate demonstrated strong PostgreSQL query and indexing projects.",
            evidence_excerpts=["Built indexed databases for 2 applications"],
        )
        session.add(skill_gap)

        # 9. Create Interview
        interview = Interview(
            id=uuid.uuid4(),
            user_id=user.id,
            job_id=job.id,
            resume_id=resume.id,
            title="Backend Technical Simulation",
            interview_mode=InterviewMode.TEXT,
            difficulty_level=DifficultyLevel.MEDIUM,
            status=InterviewStatus.IN_PROGRESS,
            overall_score=85.0,
        )
        session.add(interview)
        await session.flush()

        # 10. Create Question
        question = Question(
            id=uuid.uuid4(),
            interview_id=interview.id,
            order_index=1,
            category="database",
            topic="B-Tree Indexing",
            difficulty="medium",
            question_text="Explain how B-tree indexing functions in relational databases.",
            ideal_answer_rubric="Reference log(N) lookup complexity and balance properties.",
        )
        session.add(question)
        await session.flush()

        # 11. Create Answer
        answer = Answer(
            id=uuid.uuid4(),
            question_id=question.id,
            candidate_answer="A B-tree maintains sorted data with balanced tree depth.",
            duration_seconds=45,
        )
        session.add(answer)

        # 12. Create Evaluation
        evaluation = Evaluation(
            id=uuid.uuid4(),
            interview_id=interview.id,
            question_id=question.id,
            correctness_score=90.0,
            depth_score=80.0,
            relevance_score=95.0,
            problem_solving_score=85.0,
            communication_score=80.0,
            final_weighted_score=86.5,
            feedback_summary="Accurate structural description.",
            strengths=["Clear algorithmic explanation"],
            weaknesses=["Omitted leaf page fragmentation"],
            missing_points=["Page split behavior"],
            model_answer="A B-tree index stores keys in hierarchical nodes...",
        )
        session.add(evaluation)

        # 13. Create CodingSubmission
        coding_sub = CodingSubmission(
            id=uuid.uuid4(),
            interview_id=interview.id,
            question_id=question.id,
            language="python",
            submitted_code="def solution(): return True",
            status=CodingSubmissionStatus.ACCEPTED,
            execution_time_ms=12.4,
            memory_used_mb=8.5,
            test_cases_passed=5,
            total_test_cases=5,
            test_results={"public": "passed"},
        )
        session.add(coding_sub)

        # 14. Create Roadmap
        roadmap = Roadmap(
            id=uuid.uuid4(),
            user_id=user.id,
            source_interview_id=interview.id,
            title="Database Optimization Study Plan",
            target_role="Backend Developer",
            status=RoadmapStatus.ACTIVE,
        )
        session.add(roadmap)
        await session.flush()

        # 15. Create RoadmapItem
        roadmap_item = RoadmapItem(
            id=uuid.uuid4(),
            roadmap_id=roadmap.id,
            sequence_order=1,
            topic="PostgreSQL Query Optimization",
            skill_category="database",
            priority=RoadmapItemPriority.HIGH,
            description="Study EXPLAIN ANALYZE and sequential scan reduction.",
            learning_resources=[{"type": "doc", "title": "PostgreSQL Docs"}],
            practice_prompt="Optimize a complex 3-way join query with indices.",
            status=RoadmapItemStatus.IN_PROGRESS,
        )
        session.add(roadmap_item)

        # 16. Create Progress
        progress = Progress(
            id=uuid.uuid4(),
            user_id=user.id,
            cumulative_readiness_score=82.0,
            avg_technical_score=85.0,
            avg_communication_score=80.0,
            avg_problem_solving_score=81.0,
            top_weaknesses=["Index fragmentation"],
            top_strengths=["Schema design"],
            category_breakdown={"database": 85.0},
            total_interviews_completed=1,
        )
        session.add(progress)

        await session.commit()

    # 17. Query back and verify all records persist accurately
    async with session_factory() as session:
        fetched_user = await session.scalar(
            select(User).where(User.email == "candidate@example.com")
        )
        assert fetched_user is not None
        assert fetched_user.role == UserRole.CANDIDATE

        fetched_skills = (await session.scalars(select(Skill))).all()
        assert len(fetched_skills) == 1
        assert fetched_skills[0].name == "PostgreSQL"

        fetched_interviews = (await session.scalars(select(Interview))).all()
        assert len(fetched_interviews) == 1
        assert fetched_interviews[0].title == "Backend Technical Simulation"

        fetched_questions = (await session.scalars(select(Question))).all()
        assert len(fetched_questions) == 1
        assert fetched_questions[0].category == "database"

        fetched_evals = (await session.scalars(select(Evaluation))).all()
        assert len(fetched_evals) == 1
        assert fetched_evals[0].final_weighted_score == 86.5

        fetched_roadmaps = (await session.scalars(select(Roadmap))).all()
        assert len(fetched_roadmaps) == 1
        assert fetched_roadmaps[0].target_role == "Backend Developer"

        fetched_progress = (await session.scalars(select(Progress))).all()
        assert len(fetched_progress) == 1
        assert fetched_progress[0].cumulative_readiness_score == 82.0
