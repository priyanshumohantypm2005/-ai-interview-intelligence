"""SQLAlchemy database models for all 16 platform entities."""

from app.db.models.answer import Answer
from app.db.models.candidate_skill import CandidateSkill
from app.db.models.coding_submission import CodingSubmission
from app.db.models.evaluation import Evaluation
from app.db.models.interview import Interview
from app.db.models.job import Job
from app.db.models.job_skill import JobSkill
from app.db.models.profile import Profile
from app.db.models.progress import Progress
from app.db.models.question import Question
from app.db.models.resume import Resume
from app.db.models.roadmap import Roadmap
from app.db.models.roadmap_item import RoadmapItem
from app.db.models.skill import Skill
from app.db.models.skill_gap import SkillGap
from app.db.models.user import User

__all__ = [
    "User",
    "Profile",
    "Resume",
    "Skill",
    "CandidateSkill",
    "Job",
    "JobSkill",
    "SkillGap",
    "Interview",
    "Question",
    "Answer",
    "Evaluation",
    "CodingSubmission",
    "Roadmap",
    "RoadmapItem",
    "Progress",
]
