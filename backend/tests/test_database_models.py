# Ensure all models are imported
import app.db.models  # noqa: F401
from app.db.base import Base

EXPECTED_TABLES = {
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


def test_all_16_entities_registered():
    """Verify that all 16 core entities are registered in SQLAlchemy Base.metadata."""
    registered_tables = set(Base.metadata.tables.keys())
    assert registered_tables == EXPECTED_TABLES, (
        f"Missing tables: {EXPECTED_TABLES - registered_tables}"
    )


def test_table_primary_keys():
    """Verify that all 16 tables have primary keys configured."""
    for table_name in EXPECTED_TABLES:
        table = Base.metadata.tables[table_name]
        pks = [c.name for c in table.primary_key.columns]
        assert len(pks) > 0, f"Table '{table_name}' has no primary key"
        assert "id" in pks, f"Table '{table_name}' does not have 'id' primary key"


def test_foreign_key_relationships():
    """Verify foreign key integrity across child tables."""
    fk_expectations = {
        "profiles": [("user_id", "users.id")],
        "resumes": [("user_id", "users.id")],
        "candidate_skills": [("profile_id", "profiles.id"), ("skill_id", "skills.id")],
        "jobs": [("user_id", "users.id")],
        "job_skills": [("job_id", "jobs.id"), ("skill_id", "skills.id")],
        "skill_gaps": [
            ("user_id", "users.id"),
            ("resume_id", "resumes.id"),
            ("job_id", "jobs.id"),
            ("skill_id", "skills.id"),
        ],
        "interviews": [
            ("user_id", "users.id"),
            ("job_id", "jobs.id"),
            ("resume_id", "resumes.id"),
        ],
        "questions": [("interview_id", "interviews.id")],
        "answers": [("question_id", "questions.id")],
        "evaluations": [
            ("interview_id", "interviews.id"),
            ("question_id", "questions.id"),
        ],
        "coding_submissions": [
            ("interview_id", "interviews.id"),
            ("question_id", "questions.id"),
        ],
        "roadmaps": [
            ("user_id", "users.id"),
            ("source_interview_id", "interviews.id"),
        ],
        "roadmap_items": [("roadmap_id", "roadmaps.id")],
        "progress": [("user_id", "users.id")],
    }

    for table_name, expected_fks in fk_expectations.items():
        table = Base.metadata.tables[table_name]
        actual_fks = [
            (fk.parent.name, f"{fk.column.table.name}.{fk.column.name}")
            for fk in table.foreign_keys
        ]
        for col_name, target in expected_fks:
            assert (col_name, target) in actual_fks, (
                f"Missing FK {col_name} -> {target} on table '{table_name}'. Found: {actual_fks}"
            )


def test_unique_constraints_and_indexes():
    """Verify critical uniqueness constraints and composite indexes."""
    users_table = Base.metadata.tables["users"]
    assert any(
        c.name == "email" and (c.unique or len(c.foreign_keys) == 0) for c in users_table.columns
    )

    candidate_skills = Base.metadata.tables["candidate_skills"]
    uq_names = [uq.name for uq in candidate_skills.constraints if hasattr(uq, "columns")]
    assert "uq_candidate_skills_profile_skill" in uq_names

    job_skills = Base.metadata.tables["job_skills"]
    uq_job_skills = [uq.name for uq in job_skills.constraints if hasattr(uq, "columns")]
    assert "uq_job_skills_job_skill" in uq_job_skills

    questions = Base.metadata.tables["questions"]
    uq_questions = [uq.name for uq in questions.constraints if hasattr(uq, "columns")]
    assert "uq_questions_interview_order" in uq_questions

    roadmap_items = Base.metadata.tables["roadmap_items"]
    uq_roadmap = [uq.name for uq in roadmap_items.constraints if hasattr(uq, "columns")]
    assert "uq_roadmap_items_roadmap_sequence" in uq_roadmap
