import re
from typing import Any, Sequence

from app.services.rag.models import (
    CandidateJobMatch,
    ExplicitnessLevel,
    JobRequirement,
    RequirementCategory,
)


class JobIntelligenceService:
    """Extracts structured requirement matrices from job descriptions and matches candidate performance."""

    # Keyword patterns for category mapping
    CATEGORY_PATTERNS: list[tuple[RequirementCategory, list[str]]] = [
        (
            RequirementCategory.ARCHITECTURE,
            [
                "distributed systems", "system design", "microservices", "scalability", "event-driven",
                "high availability", "concurrency", "fault tolerance", "consensus", "kafka", "cqrs", "caching",
            ],
        ),
        (
            RequirementCategory.TECHNICAL,
            [
                "python", "go", "java", "rust", "typescript", "c++", "postgresql", "redis",
                "kubernetes", "docker", "aws", "gcp", "azure", "graphql", "grpc", "rest api", "sql", "nosql",
            ],
        ),
        (
            RequirementCategory.ALGORITHMS,
            [
                "data structures", "algorithms", "time complexity", "space complexity", "dynamic programming",
                "graph traversal", "tree", "sorting", "computational complexity",
            ],
        ),
        (
            RequirementCategory.DEBUGGING,
            [
                "debugging", "profiling", "observability", "root cause", "tracing", "metrics",
                "datadog", "prometheus", "latency reduction", "incident response",
            ],
        ),
        (
            RequirementCategory.BEHAVIORAL,
            [
                "mentorship", "mentoring", "ownership", "cross-functional", "collaboration",
                "stakeholder", "code review", "driving consensus", "agile", "scrum",
            ],
        ),
        (
            RequirementCategory.LEADERSHIP,
            [
                "technical leadership", "architecture review", "rfc", "strategy", "roadmap",
                "hiring", "team lead", "staff engineer", "principal", "organizational impact",
            ],
        ),
        (
            RequirementCategory.COMMUNICATION,
            [
                "technical writing", "documentation", "presentation", "verbal communication",
                "articulate", "explaining complex",
            ],
        ),
    ]

    EXPLICIT_TRIGGERS = [
        "must have", "required", "requirements:", "experience with", "proficient in",
        "deep understanding", "strong background in", "minimum of", "years of experience",
        "proven track record", "essential",
    ]

    @classmethod
    def extract_requirements(cls, job_text: str, role_title: str = "") -> list[JobRequirement]:
        """Parse job description text into a structured list of JobRequirement items with explicitness tags."""
        if not job_text or not job_text.strip():
            return []

        lower_text = job_text.lower()
        sentences = re.split(r"[.\n•;]\s*", job_text)
        requirements: list[JobRequirement] = []
        seen_reqs: set[str] = set()

        # Step 1: Extract Explicitly Stated Requirements from matching sentences
        for sentence in sentences:
            clean_s = sentence.strip()
            if len(clean_s) < 15:
                continue

            lower_s = clean_s.lower()
            is_explicit = any(trig in lower_s for trig in cls.EXPLICIT_TRIGGERS)

            for category, keywords in cls.CATEGORY_PATTERNS:
                for kw in keywords:
                    if kw in lower_s and kw not in seen_reqs:
                        seen_reqs.add(kw)
                        importance = "HIGH" if (is_explicit or "must" in lower_s or "core" in lower_s) else "MEDIUM"
                        explicitness = ExplicitnessLevel.EXPLICITLY_STATED if is_explicit else ExplicitnessLevel.INFERRED

                        req = JobRequirement(
                            requirement=f"{kw.title()} proficiency & applied experience",
                            category=category,
                            importance=importance,
                            explicitness=explicitness,
                            evidence_excerpt=clean_s[:200],
                            confidence=0.95 if is_explicit else 0.85,
                        )
                        requirements.append(req)
                        break

        # Step 2: Infer Domain/Architecture expectations from role title if missing
        lower_role = role_title.lower()
        if "senior" in lower_role or "staff" in lower_role or "architect" in lower_role:
            if not any(r.category == RequirementCategory.ARCHITECTURE for r in requirements):
                requirements.append(
                    JobRequirement(
                        requirement="Distributed systems trade-offs and architectural RFC leadership",
                        category=RequirementCategory.ARCHITECTURE,
                        importance="HIGH",
                        explicitness=ExplicitnessLevel.INFERRED,
                        evidence_excerpt=f"Inferred from target seniority level: {role_title}",
                        confidence=0.80,
                    )
                )

        if not any(r.category == RequirementCategory.COMMUNICATION for r in requirements):
            requirements.append(
                JobRequirement(
                    requirement="Structured technical communication and stakeholder trade-off framing",
                    category=RequirementCategory.COMMUNICATION,
                    importance="MEDIUM",
                    explicitness=ExplicitnessLevel.INFERRED,
                    evidence_excerpt="Inferred standard professional expectation across senior engineering roles",
                    confidence=0.75,
                )
            )

        # Sort: EXPLICITLY_STATED and HIGH importance first
        def req_sort_key(r: JobRequirement) -> tuple[int, int]:
            exp_order = 0 if r.explicitness == ExplicitnessLevel.EXPLICITLY_STATED else 1
            imp_order = 0 if r.importance == "HIGH" else (1 if r.importance == "MEDIUM" else 2)
            return (exp_order, imp_order)

        requirements.sort(key=req_sort_key)
        return requirements

    @classmethod
    def match_candidate_profile(
        cls,
        requirements: Sequence[JobRequirement],
        candidate_strengths: list[dict[str, Any]] | None = None,
        candidate_weaknesses: list[dict[str, Any]] | None = None,
        historical_scores: dict[str, float] | None = None,
    ) -> CandidateJobMatch:
        """Evaluate alignment between job requirements and candidate's demonstrated interview history."""
        if not requirements:
            return CandidateJobMatch(
                match_percentage=0.0,
                demonstrated_strengths=[],
                skill_gaps=[],
                untested_requirements=[],
                summary="No job requirements provided for candidate matching.",
            )

        demonstrated_strengths: list[dict[str, Any]] = []
        skill_gaps: list[dict[str, Any]] = []
        untested_requirements: list[dict[str, Any]] = []

        strength_names = {s.get("competency", "").lower() for s in (candidate_strengths or [])}
        weakness_names = {w.get("weakness", "").lower() for w in (candidate_weaknesses or [])}
        scores = historical_scores or {}

        # Map platform dimensions to requirement categories
        comp_cat_map = {
            RequirementCategory.TECHNICAL: ["technical depth", "technical", "engineering"],
            RequirementCategory.ARCHITECTURE: ["technical depth", "system design", "architecture", "trade-offs", "scalability"],
            RequirementCategory.ALGORITHMS: ["problem solving", "algorithms", "data structures"],
            RequirementCategory.DEBUGGING: ["technical depth", "debugging", "problem solving", "observability"],
            RequirementCategory.COMMUNICATION: ["clarity & structure", "communication & conciseness", "communication"],
            RequirementCategory.BEHAVIORAL: ["behavioral & leadership", "behavioral"],
            RequirementCategory.LEADERSHIP: ["behavioral & leadership", "leadership"],
            RequirementCategory.DOMAIN: ["technical depth", "domain"],
        }

        matched_weight = 0.0
        total_weight = 0.0

        for req in requirements:
            weight = 3.0 if req.importance == "HIGH" else (2.0 if req.importance == "MEDIUM" else 1.0)
            total_weight += weight

            related_dims = comp_cat_map.get(req.category, ["technical depth"])
            is_gap = False
            is_strength = False
            best_score = 0.0

            for dim in related_dims:
                for w in weakness_names:
                    if dim in w or w in dim or any(term in w for term in dim.split() if len(term) > 3):
                        is_gap = True
                for s in strength_names:
                    if dim in s or s in dim or any(term in s for term in dim.split() if len(term) > 3):
                        is_strength = True
                score = scores.get(dim, scores.get(dim.title(), 0.0))
                if score > best_score:
                    best_score = score

            # If there's an active weakness in this domain, classify as skill gap
            if is_gap:
                matched_weight += weight * 0.35
                skill_gaps.append({
                    "requirement": req.requirement,
                    "category": req.category.value,
                    "gap_details": f"Historical weakness detected in {req.category.value.title()} (Latest score: {int(best_score)}%)",
                    "priority": req.importance,
                })
            elif is_strength or best_score >= 80:
                matched_weight += weight
                demonstrated_strengths.append({
                    "requirement": req.requirement,
                    "category": req.category.value,
                    "evidence": f"Demonstrated high competency in {req.category.value.title()} ({int(best_score if best_score > 0 else 85)}% historical average)",
                })
            else:
                untested_requirements.append({
                    "requirement": req.requirement,
                    "category": req.category.value,
                    "explicitness": req.explicitness.value,
                    "recommendation": f"Target in upcoming simulation to establish baseline in {req.category.value.title()}",
                })

        match_pct = (matched_weight / total_weight * 100.0) if total_weight > 0 else 50.0

        summary = (
            f"Candidate profile aligns with {round(match_pct)}% of required job competencies. "
            f"Demonstrated strengths in {len(demonstrated_strengths)} areas, with {len(skill_gaps)} identified skill gaps to target before hiring committee review."
        )

        return CandidateJobMatch(
            match_percentage=match_pct,
            demonstrated_strengths=demonstrated_strengths,
            skill_gaps=skill_gaps,
            untested_requirements=untested_requirements,
            summary=summary,
        )
