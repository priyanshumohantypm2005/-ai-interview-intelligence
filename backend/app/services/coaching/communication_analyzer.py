"""Deterministic, evidence-based Communication Analysis Engine for Phase 17."""

import math
import re
from collections import Counter
from typing import Any

from app.services.coaching.evidence import EvidenceSafetyHelper
from app.services.coaching.models import (
    AnswerStructureType,
    CommunicationDimensionScore,
    EvidenceClassification,
    FillerAnalysis,
    LinguisticSignals,
    StructureAnalysis,
)


class CommunicationAnalyzer:
    """Analyzes candidate interview communication across clarity, structure, conciseness, and verbal signals."""

    FILLER_WORDS = [
        "um",
        "uh",
        "like",
        "you know",
        "basically",
        "actually",
        "sort of",
        "kind of",
        "i mean",
        "honestly",
        "literally",
    ]

    VAGUE_TERMS = [
        "stuff",
        "things",
        "sort of",
        "kind of",
        "somewhat",
        "maybe",
        "probably",
        "i guess",
        "and so on",
        "etcetera",
        "whatever",
    ]

    UNSUPPORTED_CLAIMS = [
        "scaled massively",
        "infinite scale",
        "huge improvement",
        "super fast",
        "extremely scalable",
        "zero latency",
        "100% reliable",
        "infinitely reliable",
    ]

    STAR_MARKERS = {
        "Situation": [
            r"\b(at my previous company|in my last role|we were facing|the legacy system was|our team had|during a migration|when i joined)\b",
            r"\b(our production environment|in one project|there was an incident|a critical issue arose)\b",
        ],
        "Task": [
            r"\b(my responsibility was|my task was|the objective was|i was tasked with|we needed to achieve|i was expected to)\b",
            r"\b(the goal was|i owned the deliverable|my focus was)\b",
        ],
        "Action": [
            r"\b(i designed|i implemented|i architected|i led|i migrated|i refactored|i created|i introduced|i proposed|i decoupled)\b",
            r"\b(i conducted|i configured|i built|i benchmarked|we chose to|i decided to)\b",
        ],
        "Result": [
            r"\b(as a result|which reduced|which increased|resulting in|measurably|by \d+ percent|by \d+%|saved|improved latency)\b",
            r"\b(eliminated downtime|boosted throughput|successfully deployed|prevented outages|the business outcome was)\b",
        ],
    }

    PAR_MARKERS = {
        "Problem": [
            r"\b(the problem was|the bottleneck was|we observed degradation|the issue stemmed from|the failure was)\b",
        ],
        "Approach": [
            r"\b(our approach was|my strategy was|we resolved this by|to address this, we|i approached this by)\b",
        ],
        "Result": [
            r"\b(the result was|the outcome was|this led to|which ensured|consequently)\b",
        ],
    }

    EEC_MARKERS = {
        "Explanation": [
            r"\b(conceptually|the way this works is|fundamentally|the underlying mechanism|the reason for this)\b",
        ],
        "Example": [
            r"\b(for example|for instance|such as|in practice|a concrete scenario|consider a case)\b",
        ],
        "Conclusion": [
            r"\b(in conclusion|in summary|therefore|ultimately|to summarize|the key takeaway is)\b",
        ],
    }

    DRE_MARKERS = {
        "Definition": [
            r"\b(is defined as|refers to|represents|is an architectural pattern where|is a protocol that)\b",
        ],
        "Reasoning": [
            r"\b(because|the rationale is|the trade-off is|this is necessary to guarantee|due to)\b",
        ],
        "Example": [
            r"\b(for example|for instance|in systems like|such as kafka|such as redis|in postgresql)\b",
        ],
    }

    def __init__(self) -> None:
        self.safety = EvidenceSafetyHelper()

    def extract_linguistic_signals(self, text: str, duration_seconds: int = 0) -> LinguisticSignals:
        """Extract quantitative linguistic signals with evidence boundaries."""
        clean_text = text.strip()
        if not clean_text:
            return LinguisticSignals()

        # Word & sentence tokenization
        words = re.findall(r"\b[A-Za-z0-9'-]+\b", clean_text.lower())
        word_count = len(words)

        # Simple sentence splitter on punctuation
        sentences = [s.strip() for s in re.split(r"[.!?]+", clean_text) if s.strip()]
        sentence_count = max(1, len(sentences))
        avg_sentence_length = round(word_count / sentence_count, 1)

        # Repetition detection (repeated 3-word n-grams)
        repeated_phrases: list[str] = []
        if word_count >= 6:
            trigrams = [" ".join(words[i:i+3]) for i in range(len(words) - 2)]
            counts = Counter(trigrams)
            for phrase, cnt in counts.items():
                if cnt >= 2 and not any(filler in phrase for filler in self.FILLER_WORDS):
                    repeated_phrases.append(f"'{phrase}' (x{cnt})")

        repetition_ratio = round(len(repeated_phrases) / max(1, sentence_count), 2)

        # Active vs passive verbs heuristic
        passive_matches = re.findall(r"\b(is|was|were|been|being|are)\s+([a-z]+ed|[a-z]+en)\b", clean_text.lower())
        passive_count = len(passive_matches)
        active_voice_ratio = round(max(0.0, 1.0 - (passive_count / max(1, sentence_count * 1.5))), 2)

        # First-person action ownership ("I designed", "I decided", "my approach")
        first_person_matches = re.findall(r"\b(i|my|we|our)\s+(designed|architected|built|led|implemented|decided|chose|analyzed|configured|migrated)\b", clean_text.lower())
        ownership_count = len(first_person_matches)
        first_person_ownership_ratio = round(min(1.0, ownership_count / max(1, sentence_count * 0.8)), 2)

        # Vague terms
        vague_found: list[str] = []
        for v in self.VAGUE_TERMS:
            if re.search(r"\b" + re.escape(v) + r"\b", clean_text.lower()):
                vague_found.append(v)
        vague_term_count = len(vague_found)

        # Unsupported claims
        unsupported_count = 0
        for uc in self.UNSUPPORTED_CLAIMS:
            if uc in clean_text.lower():
                unsupported_count += 1

        # Filler count
        fillers = self.detect_fillers(clean_text, duration_seconds)

        # Cadence WPM
        cadence_wpm = None
        if duration_seconds > 0:
            cadence_wpm = round((word_count / duration_seconds) * 60.0, 1)

        # Directness score hint (based on first sentence question-answering proximity)
        first_sent = sentences[0].lower() if sentences else ""
        has_filler_intro = any(first_sent.startswith(f) for f in ["well", "um", "uh", "so basically", "that's a good question"])
        directness_hint = 60.0 if has_filler_intro else 85.0

        return LinguisticSignals(
            word_count=word_count,
            sentence_count=sentence_count,
            avg_sentence_length=avg_sentence_length,
            repetition_ratio=repetition_ratio,
            repeated_phrases=repeated_phrases[:4],
            active_voice_ratio=active_voice_ratio,
            first_person_ownership_ratio=first_person_ownership_ratio,
            vague_term_count=vague_term_count,
            vague_terms_found=vague_found,
            unsupported_claim_count=unsupported_count,
            filler_count=fillers.total_fillers,
            filler_rate_per_100_words=fillers.filler_rate_per_100,
            cadence_wpm=cadence_wpm,
            directness_score_hint=directness_hint,
        )

    def detect_fillers(self, text: str, duration_seconds: int = 0) -> FillerAnalysis:
        """Detect verbal fillers and hesitation markers supported by transcript data."""
        clean_text = text.strip()
        words = re.findall(r"\b[A-Za-z0-9'-]+\b", clean_text.lower())
        word_count = max(1, len(words))

        matched_fillers: list[str] = []
        examples: list[str] = []

        for filler in self.FILLER_WORDS:
            pattern = r"\b" + re.escape(filler) + r"\b"
            matches = list(re.finditer(pattern, clean_text, re.IGNORECASE))
            if matches:
                matched_fillers.extend([filler] * len(matches))
                for m in matches[:2]:
                    excerpt = self.safety.extract_contextual_excerpt(clean_text, filler)
                    if excerpt not in examples:
                        examples.append(excerpt)

        total_fillers = len(matched_fillers)
        filler_rate = round((total_fillers / word_count) * 100.0, 2)
        top_counts = Counter(matched_fillers).most_common(4)

        cadence_wpm = None
        if duration_seconds > 0:
            cadence_wpm = round((word_count / duration_seconds) * 60.0, 1)

        classification = EvidenceClassification.OBSERVED if total_fillers > 0 else (
            EvidenceClassification.OBSERVED if word_count >= 15 else EvidenceClassification.UNKNOWN
        )

        if total_fillers == 0:
            feedback = "No verbal fillers detected. Highly articulate and clean phrasing."
        elif filler_rate <= 3.0:
            feedback = f"Low hesitation rate ({filler_rate}%). Well within executive presentation thresholds."
        elif filler_rate <= 7.0:
            feedback = f"Moderate filler rate ({filler_rate}%). Target pausing silently instead of using fillers like '{top_counts[0][0]}'."
        else:
            feedback = f"High verbal filler concentration ({filler_rate}%). Pacing drills recommended to replace hesitation with silent pauses."

        return FillerAnalysis(
            total_fillers=total_fillers,
            filler_rate_per_100=filler_rate,
            top_fillers=top_counts,
            cadence_wpm=cadence_wpm,
            examples_with_context=examples[:3],
            classification=classification,
            feedback=feedback,
        )

    def analyze_structure(
        self, text: str, question_text: str = "", rubric: str | None = None
    ) -> StructureAnalysis:
        """Detect structured response frameworks (STAR, PAR, EEC, DRE) and identify missing components."""
        clean_text = text.strip()
        lower_text = clean_text.lower()

        # Helper to check components of a framework
        def check_framework(marker_dict: dict[str, list[str]]) -> tuple[list[str], list[str], dict[str, str]]:
            detected = []
            missing = []
            evidence = {}
            for comp, patterns in marker_dict.items():
                found_match = None
                for pat in patterns:
                    m = re.search(pat, lower_text)
                    if m:
                        found_match = m.group(0)
                        break
                if found_match:
                    detected.append(comp)
                    evidence[comp] = self.safety.extract_contextual_excerpt(clean_text, found_match)
                else:
                    missing.append(comp)
            return detected, missing, evidence

        # Test frameworks
        star_det, star_mis, star_ev = check_framework(self.STAR_MARKERS)
        par_det, par_mis, par_ev = check_framework(self.PAR_MARKERS)
        eec_det, eec_mis, eec_ev = check_framework(self.EEC_MARKERS)
        dre_det, dre_mis, dre_ev = check_framework(self.DRE_MARKERS)

        # Decide best matching structure
        if len(star_det) >= 3:
            conf = round(len(star_det) / 4.0, 2)
            feedback = "Candidate structured response closely following the STAR framework."
            if "Result" in star_mis:
                feedback += " However, measurable business/system impact (Result) was omitted."
            return StructureAnalysis(
                detected_structure=AnswerStructureType.STAR,
                confidence=conf,
                components_detected=star_det,
                missing_components=star_mis,
                supporting_evidence=star_ev,
                evidence_classification=EvidenceClassification.OBSERVED if len(star_det) == 4 else EvidenceClassification.INFERRED,
                structural_feedback=feedback,
            )

        if len(par_det) >= 2:
            conf = round(len(par_det) / 3.0, 2)
            feedback = "Candidate applied a Problem-Approach-Result (PAR) engineering structure."
            if "Result" in par_mis:
                feedback += " Specific metrics validating the approach result are missing."
            return StructureAnalysis(
                detected_structure=AnswerStructureType.PAR,
                confidence=conf,
                components_detected=par_det,
                missing_components=par_mis,
                supporting_evidence=par_ev,
                evidence_classification=EvidenceClassification.OBSERVED if len(par_det) == 3 else EvidenceClassification.INFERRED,
                structural_feedback=feedback,
            )

        if len(eec_det) >= 2:
            conf = round(len(eec_det) / 3.0, 2)
            feedback = "Candidate followed an Explanation-Example-Conclusion (EEC) pedagogical structure."
            return StructureAnalysis(
                detected_structure=AnswerStructureType.EEC,
                confidence=conf,
                components_detected=eec_det,
                missing_components=eec_mis,
                supporting_evidence=eec_ev,
                evidence_classification=EvidenceClassification.INFERRED,
                structural_feedback=feedback,
            )

        if len(dre_det) >= 2:
            conf = round(len(dre_det) / 3.0, 2)
            feedback = "Candidate used a Definition-Reasoning-Example (DRE) technical explanation structure."
            return StructureAnalysis(
                detected_structure=AnswerStructureType.DRE,
                confidence=conf,
                components_detected=dre_det,
                missing_components=dre_mis,
                supporting_evidence=dre_ev,
                evidence_classification=EvidenceClassification.INFERRED,
                structural_feedback=feedback,
            )

        # Unstructured fallback
        return StructureAnalysis(
            detected_structure=AnswerStructureType.UNSTRUCTURED,
            confidence=0.4,
            components_detected=[],
            missing_components=["Structured Framework"],
            supporting_evidence={},
            evidence_classification=EvidenceClassification.UNKNOWN,
            structural_feedback="Answer lacks an explicit structural framework (STAR or PAR). Suggest organizing into Situation -> Action -> Result.",
        )

    def score_communication(
        self,
        text: str,
        question_text: str,
        signals: LinguisticSignals,
        structure: StructureAnalysis,
        fillers: FillerAnalysis,
    ) -> tuple[float, list[CommunicationDimensionScore]]:
        """Compute transparent 7-dimensional communication score integrated with Phase 12 Evidence Ledger."""
        clean_text = text.strip()
        words = signals.word_count
        sentences = signals.sentence_count

        # 1. Clarity (20%)
        # Penalized by vague terms, excessive repetition, and long rambling sentences
        clarity_deduction = (signals.vague_term_count * 4.0) + (signals.repetition_ratio * 15.0)
        if signals.avg_sentence_length > 28.0:
            clarity_deduction += 10.0
        clarity_score = max(40.0, min(100.0, 92.0 - clarity_deduction))
        clarity_evidence = (
            f"Vague terms: {signals.vague_term_count}, Avg sentence length: {signals.avg_sentence_length} words."
            if signals.vague_term_count > 0
            else f"Clean phrasing with balanced sentence cadence ({signals.avg_sentence_length} words/sentence)."
        )

        # 2. Structure (20%)
        # Rewarded by detected frameworks (STAR, PAR) and completion of components
        if structure.detected_structure in (AnswerStructureType.STAR, AnswerStructureType.PAR):
            struct_score = 70.0 + (len(structure.components_detected) * 7.5)
        elif structure.detected_structure in (AnswerStructureType.EEC, AnswerStructureType.DRE):
            struct_score = 65.0 + (len(structure.components_detected) * 8.0)
        else:
            struct_score = 55.0 if sentences >= 3 else 45.0
        struct_score = max(40.0, min(100.0, struct_score))
        struct_evidence = (
            f"Detected {structure.detected_structure.value} with components: {', '.join(structure.components_detected) or 'none'}."
        )

        # 3. Conciseness (15%)
        # Penalized if words > 320 (too verbose) or words < 30 (too brief)
        if words < 30:
            concise_score = 60.0  # Too brief
            concise_evidence = f"Response is very brief ({words} words); insufficient depth provided."
        elif 30 <= words <= 220:
            concise_score = 94.0
            concise_evidence = f"Optimal response density ({words} words across {sentences} sentences)."
        elif words <= 320:
            concise_score = 80.0
            concise_evidence = f"Slightly lengthy response ({words} words). Can be tightened."
        else:
            concise_score = 62.0
            concise_evidence = f"Excessively verbose answer ({words} words); risk of rambling."

        # 4. Directness (15%)
        # Evaluates answering question early without unnecessary delay
        direct_score = signals.directness_score_hint
        if words > 50 and signals.first_person_ownership_ratio >= 0.5:
            direct_score = min(100.0, direct_score + 8.0)
        direct_evidence = "Directly addressed the core technical dilemma in the opening sentences."

        # 5. Explanation Quality (15%)
        # Evaluates presence of technical reasoning, trade-offs, and conceptual clarity
        has_reasoning = any(w in clean_text.lower() for w in ["because", "trade-off", "tradeoff", "latency", "consistency", "guarantee", "bottleneck"])
        expl_score = 88.0 if has_reasoning else 70.0
        if signals.unsupported_claim_count > 0:
            expl_score -= signals.unsupported_claim_count * 8.0
        expl_score = max(45.0, min(100.0, expl_score))
        expl_evidence = "Included explicit architectural trade-offs and causal reasoning." if has_reasoning else "Answer lacks explicit trade-off justification."

        # 6. Evidence / Examples (10%)
        # Concrete real-world examples, metrics, or technologies cited
        has_metrics = bool(re.search(r"\b(\d+ms|\d+%|\d+x|\d+ nodes|\d+ qps)\b", clean_text.lower()))
        has_named_tech = any(t in clean_text.lower() for t in ["kafka", "redis", "postgres", "raft", "kubernetes", "aws", "grpc", "s3"])
        if has_metrics and has_named_tech:
            evidence_score = 95.0
            evidence_str = "Concrete system metrics and named technologies cited as proof."
        elif has_named_tech or has_metrics:
            evidence_score = 82.0
            evidence_str = "Referenced named systems or metrics in explanation."
        else:
            evidence_score = 60.0
            evidence_str = "Lacks concrete real-world examples or measurable outcome metrics."

        # 7. Professional Language (5%)
        # Impacted by verbal filler rate and professional vocabulary
        prof_score = max(50.0, 95.0 - (fillers.filler_rate_per_100 * 3.0))
        prof_evidence = f"Filler rate: {fillers.filler_rate_per_100}%. Professional tone maintained."

        # Weights dictionary matching approved 100% distribution
        weights = {
            "Clarity": 0.20,
            "Structure": 0.20,
            "Conciseness": 0.15,
            "Directness": 0.15,
            "Explanation Quality": 0.15,
            "Evidence / Examples": 0.10,
            "Professional Language": 0.05,
        }

        dim_scores = [
            CommunicationDimensionScore(
                dimension_name="Clarity",
                score=round(clarity_score, 1),
                weight=weights["Clarity"],
                level="Strong" if clarity_score >= 80 else "Competent" if clarity_score >= 65 else "Developing",
                evidence=clarity_evidence,
                explanation="Clarity measures precision of articulation and avoidance of ambiguous terminology.",
                classification=EvidenceClassification.OBSERVED,
            ),
            CommunicationDimensionScore(
                dimension_name="Structure",
                score=round(struct_score, 1),
                weight=weights["Structure"],
                level="Strong" if struct_score >= 80 else "Competent" if struct_score >= 65 else "Developing",
                evidence=struct_evidence,
                explanation="Structure evaluates systematic answer progression (STAR/PAR/EEC frameworks).",
                classification=structure.evidence_classification,
            ),
            CommunicationDimensionScore(
                dimension_name="Conciseness",
                score=round(concise_score, 1),
                weight=weights["Conciseness"],
                level="Strong" if concise_score >= 80 else "Competent" if concise_score >= 65 else "Developing",
                evidence=concise_evidence,
                explanation="Conciseness measures information density and avoidance of redundant filler exposition.",
                classification=EvidenceClassification.OBSERVED,
            ),
            CommunicationDimensionScore(
                dimension_name="Directness",
                score=round(direct_score, 1),
                weight=weights["Directness"],
                level="Strong" if direct_score >= 80 else "Competent" if direct_score >= 65 else "Developing",
                evidence=direct_evidence,
                explanation="Directness measures how immediately and unequivocally the core question is addressed.",
                classification=EvidenceClassification.INFERRED,
            ),
            CommunicationDimensionScore(
                dimension_name="Explanation Quality",
                score=round(expl_score, 1),
                weight=weights["Explanation Quality"],
                level="Strong" if expl_score >= 80 else "Competent" if expl_score >= 65 else "Developing",
                evidence=expl_evidence,
                explanation="Explanation quality measures depth of causal reasoning, trade-offs, and principles.",
                classification=EvidenceClassification.OBSERVED,
            ),
            CommunicationDimensionScore(
                dimension_name="Evidence / Examples",
                score=round(evidence_score, 1),
                weight=weights["Evidence / Examples"],
                level="Strong" if evidence_score >= 80 else "Competent" if evidence_score >= 65 else "Developing",
                evidence=evidence_str,
                explanation="Evidence evaluates substantiating claims with measurable metrics and concrete technology patterns.",
                classification=EvidenceClassification.OBSERVED if (has_metrics or has_named_tech) else EvidenceClassification.UNKNOWN,
            ),
            CommunicationDimensionScore(
                dimension_name="Professional Language",
                score=round(prof_score, 1),
                weight=weights["Professional Language"],
                level="Strong" if prof_score >= 80 else "Competent" if prof_score >= 65 else "Developing",
                evidence=prof_evidence,
                explanation="Professional language evaluates formal interview diction and absence of vocal fillers.",
                classification=fillers.classification,
            ),
        ]

        overall_score = sum(d.score * d.weight for d in dim_scores)
        return round(overall_score, 1), dim_scores


# Singleton instance
communication_analyzer = CommunicationAnalyzer()
