"""Rubric definitions, question-type classification, and calibration standards for Phase 12 evaluation."""

import enum
import re
from dataclasses import dataclass, field
from typing import Any


class QuestionType(str, enum.Enum):
    """Categorical classification of interview questions for targeted rubric selection."""

    SYSTEM_DESIGN = "system_design"
    ALGORITHMS = "algorithms"
    DEBUGGING = "debugging"
    BEHAVIORAL = "behavioral"
    COMMUNICATION = "communication"


class SeniorityLevel(str, enum.Enum):
    """Candidate seniority expectations."""

    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"
    STAFF = "staff"


class PerformanceLevel(str, enum.Enum):
    """Qualitative performance tier for an evaluated dimension."""

    EXEMPLARY = "Exemplary"
    STRONG = "Strong"
    COMPETENT = "Competent"
    DEVELOPING = "Developing"
    UNSATISFACTORY = "Unsatisfactory"


@dataclass
class DimensionRubricDefinition:
    """Standard definition of an evaluated dimension within a rubric."""

    name: str
    weight: float
    description: str
    senior_expectation: str
    key_signals: list[str] = field(default_factory=list)


@dataclass
class RubricTemplate:
    """Complete rubric definition for a question type."""

    question_type: QuestionType
    title: str
    dimensions: list[DimensionRubricDefinition]


# Standard dimension definitions per question type
RUBRIC_TEMPLATES: dict[QuestionType, RubricTemplate] = {
    QuestionType.SYSTEM_DESIGN: RubricTemplate(
        question_type=QuestionType.SYSTEM_DESIGN,
        title="System Architecture & Distributed Design Rubric",
        dimensions=[
            DimensionRubricDefinition(
                name="Architecture & Modularity",
                weight=0.25,
                description="High-level architecture, component separation, and interface boundaries.",
                senior_expectation="Clear boundary separation, modular components, stateless services, and clean API contracts.",
                key_signals=["layer", "service", "boundary", "modular", "api", "stateless", "interface", "gateway", "microservice", "component"],
            ),
            DimensionRubricDefinition(
                name="Scalability & Performance",
                weight=0.25,
                description="Capacity estimation, horizontal partitioning, caching, and throughput optimization.",
                senior_expectation="Proactive bottleneck mitigation, sharding/partitioning strategies, cache invalidation, and latency budgets.",
                key_signals=["cache", "redis", "shard", "sharding", "partition", "horizontal", "throughput", "latency", "index", "b-tree", "load balancer"],
            ),
            DimensionRubricDefinition(
                name="Tradeoffs & Constraints",
                weight=0.20,
                description="Explicit evaluation of alternatives, CAP theorem trade-offs, and cost-complexity balance.",
                senior_expectation="Addresses consistency vs availability, synchronous vs asynchronous trade-offs, and operational complexity.",
                key_signals=["tradeoff", "trade-off", "vs", "versus", "consistency", "availability", "compromise", "overhead", "simplicity", "complexity"],
            ),
            DimensionRubricDefinition(
                name="Reliability & Failure Handling",
                weight=0.15,
                description="Resilience, fault tolerance, circuit breakers, idempotency, and disaster recovery.",
                senior_expectation="Anticipates cascading failure, defines circuit breakers, fallback patterns, dead-letter queues, and retries.",
                key_signals=["failover", "circuit breaker", "retry", "fallback", "idempotent", "idempotency", "replication", "health check", "recovery", "resilience"],
            ),
            DimensionRubricDefinition(
                name="Clarity & Structure",
                weight=0.15,
                description="Logical progression, structured requirements scoping, and technical conciseness.",
                senior_expectation="Top-down framing: Scope -> High-Level Design -> Deep Dive -> Edge Cases.",
                key_signals=["first", "next", "second", "specifically", "in terms of", "finally", "step", "summary"],
            ),
        ],
    ),
    QuestionType.ALGORITHMS: RubricTemplate(
        question_type=QuestionType.ALGORITHMS,
        title="Algorithms & Computational Problem Solving Rubric",
        dimensions=[
            DimensionRubricDefinition(
                name="Correctness & Edge Cases",
                weight=0.30,
                description="Functional correctness, boundary conditions, empty inputs, and overflow handling.",
                senior_expectation="Demonstrates airtight logic across null, single-element, duplicates, and extreme boundary values.",
                key_signals=["edge case", "boundary", "null", "empty", "overflow", "negative", "duplicate", "valid", "invariant"],
            ),
            DimensionRubricDefinition(
                name="Complexity & Efficiency",
                weight=0.25,
                description="Rigorous Big-O time and space complexity analysis and optimal choice of data structures.",
                senior_expectation="Derives accurate worst/average time and auxiliary space complexity with data structure trade-offs.",
                key_signals=["o(n)", "o(log n)", "o(1)", "complexity", "time complexity", "space complexity", "memory", "optimal", "hash map", "heap", "tree"],
            ),
            DimensionRubricDefinition(
                name="Algorithmic Reasoning",
                weight=0.20,
                description="Logical derivation from brute-force baseline to optimal algorithmic strategy.",
                senior_expectation="Clearly explores approaches (e.g., dynamic programming, two pointers, sliding window, binary search).",
                key_signals=["approach", "strategy", "sliding window", "two pointer", "dynamic programming", "binary search", "greedy", "recurse", "iteration"],
            ),
            DimensionRubricDefinition(
                name="Code & Logic Structure",
                weight=0.15,
                description="Clean abstraction, modular helper routines, and maintainable implementation structure.",
                senior_expectation="Organized structure with readable variable names, invariants, and proper separation of subroutines.",
                key_signals=["function", "helper", "loop", "condition", "clean", "modular", "structure", "return"],
            ),
            DimensionRubricDefinition(
                name="Communication & Explanation",
                weight=0.10,
                description="Walking through examples, verbalizing mental models, and clarifying assumptions.",
                senior_expectation="Proactively clarifies constraints and dry-runs test inputs to verify logic.",
                key_signals=["for example", "trace", "input", "output", "assume", "constraint", "walkthrough"],
            ),
        ],
    ),
    QuestionType.DEBUGGING: RubricTemplate(
        question_type=QuestionType.DEBUGGING,
        title="Incident Triage & Production Debugging Rubric",
        dimensions=[
            DimensionRubricDefinition(
                name="Diagnosis & Hypothesis Formation",
                weight=0.30,
                description="Systematic formulation of testable hypotheses from symptoms, logs, and telemetry.",
                senior_expectation="Avoids guessing; forms prioritized hypotheses based on error rates, latency spikes, and recent deployments.",
                key_signals=["hypothesis", "symptom", "log", "metric", "telemetry", "trace", "alert", "error rate", "cpu", "memory leak", "thread"],
            ),
            DimensionRubricDefinition(
                name="Root Cause Isolation",
                weight=0.25,
                description="Methodical narrowing of blast radius and isolating causative code or infrastructure component.",
                senior_expectation="Uses bisecting, distributed tracing, profiling, and network isolation to pinpoint root cause.",
                key_signals=["isolate", "bisect", "profiling", "reproduce", "stack trace", "commit", "deployment", "root cause", "blast radius"],
            ),
            DimensionRubricDefinition(
                name="Remediation & Mitigation",
                weight=0.20,
                description="Distinguishing immediate hotfix/rollback mitigation from long-term architectural prevention.",
                senior_expectation="Executes safe immediate mitigation (rollback, feature flag, rate limit) before investigating permanent fix.",
                key_signals=["mitigate", "rollback", "feature flag", "hotfix", "patch", "drain", "circuit breaker", "temporary", "permanent"],
            ),
            DimensionRubricDefinition(
                name="Verification & Prevention",
                weight=0.15,
                description="Confirming resolution, regression tests, blameless post-mortems, and monitoring alerts.",
                senior_expectation="Establishes regression tests, SLI/SLO alerts, runbooks, and post-mortem corrective action items.",
                key_signals=["verify", "post-mortem", "alert", "monitor", "regression test", "action item", "prevent", "runbook", "sla"],
            ),
            DimensionRubricDefinition(
                name="Communication & Incident Ownership",
                weight=0.10,
                description="Clear stakeholder communication, cadence, and calm technical leadership under pressure.",
                senior_expectation="Provides crisp status updates with impact assessment, ETA, and mitigation steps.",
                key_signals=["update", "stakeholder", "impact", "status", "communication", "ownership", "calm"],
            ),
        ],
    ),
    QuestionType.BEHAVIORAL: RubricTemplate(
        question_type=QuestionType.BEHAVIORAL,
        title="Behavioral Leadership & Team Collaboration Rubric",
        dimensions=[
            DimensionRubricDefinition(
                name="Ownership & Accountability",
                weight=0.25,
                description="Taking personal responsibility for outcomes, post-mortems, and difficult initiatives.",
                senior_expectation="Embraces blameless accountability, drives ambiguous initiatives end-to-end, and champions team success.",
                key_signals=["ownership", "responsible", "accountability", "initiative", "blameless", "drove", "led", "champion"],
            ),
            DimensionRubricDefinition(
                name="Collaboration & Conflict Resolution",
                weight=0.25,
                description="Navigating technical disagreements, cross-functional alignment, and empathy.",
                senior_expectation="De-escalates conflict through objective data, seeks common ground, and fosters psychological safety.",
                key_signals=["conflict", "disagreement", "alignment", "stakeholder", "consensus", "compromise", "listen", "empathy", "partner"],
            ),
            DimensionRubricDefinition(
                name="Action & Execution (STAR)",
                weight=0.20,
                description="Specific personal actions taken within the situation, rather than passive or vague team actions.",
                senior_expectation="Explicitly delineates personal technical and organizational actions taken to resolve challenges.",
                key_signals=["i did", "i proposed", "i implemented", "action", "step", "decided", "executed", "strategy"],
            ),
            DimensionRubricDefinition(
                name="Impact & Measurable Result",
                weight=0.15,
                description="Quantifiable business, operational, or customer outcomes resulting from actions.",
                senior_expectation="Cites concrete metrics (e.g. latency reduced by 40%, revenue protected, zero regressions).",
                key_signals=["result", "metric", "percent", "%", "outcome", "improved", "reduced", "delivered", "saved", "impact"],
            ),
            DimensionRubricDefinition(
                name="Reflection & Growth Mindset",
                weight=0.15,
                description="Constructive self-critique, lessons learned, and systemic improvements implemented after the fact.",
                senior_expectation="Demonstrates thoughtful hindsight: what would be done differently, and what preventive safeguards were built.",
                key_signals=["learned", "lesson", "in hindsight", "differently", "retrospective", "growth", "evolved"],
            ),
        ],
    ),
    QuestionType.COMMUNICATION: RubricTemplate(
        question_type=QuestionType.COMMUNICATION,
        title="Technical Communication & Framing Rubric",
        dimensions=[
            DimensionRubricDefinition(
                name="Clarity & Articulation",
                weight=0.30,
                description="Precision of technical language, avoiding ambiguity, and logical flow of concepts.",
                senior_expectation="Articulates complex technical concepts with exact terminology and accessible analogies.",
                key_signals=["specifically", "meaning", "in other words", "concrete", "precise", "clear", "clarify"],
            ),
            DimensionRubricDefinition(
                name="Structure & Pacing",
                weight=0.25,
                description="Top-down framing, progressive disclosure, and logical sequencing of points.",
                senior_expectation="Follows structured narrative: Executive Summary -> Architecture -> Trade-offs -> Conclusion.",
                key_signals=["first", "second", "third", "to summarize", "in conclusion", "overview", "detail"],
            ),
            DimensionRubricDefinition(
                name="Conciseness & Signal-to-Noise",
                weight=0.20,
                description="High informational density, avoiding filler words and repetitive preamble.",
                senior_expectation="Delivers high-signal responses without unnecessary conversational tangents or hedging.",
                key_signals=["succinct", "direct", "summary", "bottom line", "key point"],
            ),
            DimensionRubricDefinition(
                name="Audience Adaptation",
                weight=0.15,
                description="Calibrating level of abstraction according to technical depth of the question.",
                senior_expectation="Balances executive architectural summaries with deep-dive technical implementation details.",
                key_signals=["from an architectural perspective", "at the code level", "for the team", "business context"],
            ),
            DimensionRubricDefinition(
                name="Assertiveness & Technical Presence",
                weight=0.10,
                description="Confidently defending technical recommendations while remaining receptive to feedback.",
                senior_expectation="States recommendations with conviction backed by empirical data and sound reasoning.",
                key_signals=["recommend", "propose", "evidence shows", "based on", "confident", "prefer"],
            ),
        ],
    ),
}


def detect_question_type(category: str, topic: str, question_text: str, context_notes: str | None = None) -> QuestionType:
    """Classify interview question into one of the canonical QuestionType categories."""
    combined = f"{category} {topic} {question_text} {context_notes or ''}".lower()

    # Behavioral indicators
    if any(k in combined for k in ["behavioral", "leadership", "star", "conflict", "teamwork", "disagreement", "tell me about a time"]):
        return QuestionType.BEHAVIORAL

    # Debugging / Incident indicators
    if any(k in combined for k in ["debug", "incident", "triage", "outage", "post-mortem", "troubleshoot", "root cause", "memory leak", "latency spike"]):
        return QuestionType.DEBUGGING

    # Algorithm / Coding indicators
    if any(k in combined for k in ["algorithm", "complexity", "big-o", "data structure", "binary search", "dynamic programming", "graph", "tree", "array", "string manipulation", "leetcode"]):
        return QuestionType.ALGORITHMS

    # Communication indicators
    if any(k in combined for k in ["explain to", "stakeholder", "executive summary", "presentation", "communication"]):
        return QuestionType.COMMUNICATION

    # Default to System Design (core competency of distributed engineering platform)
    return QuestionType.SYSTEM_DESIGN


def get_seniority_expectation(seniority: str) -> dict[str, Any]:
    """Retrieve calibration standard thresholds according to candidate seniority."""
    s = seniority.lower().strip()
    if "junior" in s or "entry" in s or "associate" in s:
        return {
            "level": SeniorityLevel.JUNIOR,
            "depth_multiplier": 1.10,  # More generous on deep architectural gaps
            "min_concepts_expected": 3,
            "tradeoff_required": False,
            "failure_handling_required": False,
            "description": "Foundational correctness, basic concepts, direct answer to prompt.",
        }
    elif "staff" in s or "principal" in s or "director" in s:
        return {
            "level": SeniorityLevel.STAFF,
            "depth_multiplier": 0.90,  # Higher standard for depth & tradeoffs
            "min_concepts_expected": 6,
            "tradeoff_required": True,
            "failure_handling_required": True,
            "description": "Multi-system coordination, strategic trade-offs, operational failure budgets, and organizational impact.",
        }
    elif "mid" in s:
        return {
            "level": SeniorityLevel.MID,
            "depth_multiplier": 1.0,
            "min_concepts_expected": 4,
            "tradeoff_required": True,
            "failure_handling_required": False,
            "description": "Solid implementation mechanics, practical trade-offs, and edge case handling.",
        }
    else:
        # Default: Senior
        return {
            "level": SeniorityLevel.SENIOR,
            "depth_multiplier": 0.95,
            "min_concepts_expected": 5,
            "tradeoff_required": True,
            "failure_handling_required": True,
            "description": "High-level architecture, scalability, explicit failure handling, and operational metrics.",
        }


def get_difficulty_factor(difficulty: str) -> float:
    """Return scaling factor for difficulty level without manufacturing artificial scores."""
    d = difficulty.lower().strip()
    if d == "hard":
        return 1.05  # Slight calibration credit for tackling advanced architectural problems
    elif d == "easy":
        return 0.95  # Stricter baseline expectations on introductory topics
    return 1.0  # Medium
