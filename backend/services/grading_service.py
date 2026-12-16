"""
Auto-grading and answer evaluation service for the Online Quiz System.

Enforces:
- Normalized, whitespace-trimmed, case-insensitive comparison across question types.
- Multiple accepted canonical aliases for short_answer questions.
- Exact option matching for multiple-choice questions (mcq).
- Zero-defect grading calculation (customer focus / error prevention).
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple, Union

CBT_EVALUATED_STATES = frozenset({"answered", "answered_marked_review"})
MAX_SHORT_ANSWER_ALIASES = 10
MAX_QUESTION_TOPIC_LENGTH = 100
DEFAULT_QUESTION_TOPIC = "General"


def normalize_answer_text(value: Optional[str]) -> str:
    """Collapse internal runs of whitespace and trim surrounding whitespace."""
    return " ".join(str(value or "").split())


def normalize_question_topic(value: Optional[str]) -> Optional[str]:
    """Normalize an optional question topic tag, returning None when blank."""
    cleaned = normalize_answer_text(value)
    return cleaned or None


def normalize_accepted_answers(
    correct_answer: Optional[str],
    accepted_answers: Optional[Sequence[Optional[str]]] = None,
) -> List[str]:
    """
    Build an ordered, case-insensitively deduplicated list of accepted answers.

    Guarantees that a non-empty canonical `correct_answer` appears first,
    followed by any unique non-empty aliases in author order.
    """
    raw_items: List[Optional[str]] = [correct_answer]
    if accepted_answers:
        raw_items.extend(accepted_answers)

    unique_values: List[str] = []
    seen_folded: set[str] = set()
    for raw in raw_items:
        cleaned = normalize_answer_text(raw)
        if not cleaned:
            continue
        folded = cleaned.casefold()
        if folded not in seen_folded:
            seen_folded.add(folded)
            unique_values.append(cleaned)
    return unique_values


def clean_score_value(value: float) -> Union[int, float]:
    """Return int when score is whole-valued, otherwise rounded float (up to 4 decimals)."""
    rounded = round(float(value), 4)
    if rounded.is_integer():
        return int(rounded)
    return rounded


class GradingService:
    @staticmethod
    def evaluate_answer(
        question_type: str,
        submitted_answer: str,
        correct_answer: str,
        accepted_answers: Optional[Sequence[Optional[str]]] = None,
    ) -> Tuple[bool, int, str]:
        """
        Evaluate a submitted answer against the primary answer and any accepted aliases.

        Returns:
            Tuple[is_correct: bool, points_ratio: int (0 or 1), explanation: str]
        """
        clean_submitted = normalize_answer_text(submitted_answer)
        clean_correct = normalize_answer_text(correct_answer)

        if not clean_submitted:
            return False, 0, "No answer provided."

        if question_type == "short_answer" and accepted_answers:
            candidates = normalize_accepted_answers(clean_correct, accepted_answers)
        else:
            candidates = [clean_correct] if clean_correct else []

        submitted_folded = clean_submitted.casefold()
        is_match = any(submitted_folded == cand.casefold() for cand in candidates)
        if is_match:
            return True, 1, "Correct"

        expected_label = " | ".join(candidates) if len(candidates) > 1 else clean_correct
        return False, 0, f"Expected '{expected_label}'"

    @staticmethod
    def evaluate_cbt_response(
        question_type: str,
        points: int,
        negative_marking_ratio: float,
        selected_answer: Optional[str],
        correct_answer: str,
        palette_state: str,
        accepted_answers: Optional[Sequence[Optional[str]]] = None,
    ) -> Tuple[Optional[bool], Union[int, float], str]:
        """
        Evaluate one NTA 5-state CBT question response with optional negative marking.

        Only `answered` and `answered_marked_review` with a non-empty answer are evaluated.
        All other states (`not_visited`, `not_answered`, `marked_review`) yield 0 points and 0 penalty.
        """
        clean_selected = (selected_answer or "").strip()
        if palette_state not in CBT_EVALUATED_STATES or not clean_selected:
            return None, 0, "Unanswered"

        is_correct, _, explanation = GradingService.evaluate_answer(
            question_type,
            clean_selected,
            correct_answer,
            accepted_answers=accepted_answers,
        )
        if is_correct:
            return True, clean_score_value(points), "Correct"

        ratio = max(0.0, float(negative_marking_ratio or 0.0))
        penalty = -abs(points * ratio) if ratio > 0 else 0.0
        return False, clean_score_value(penalty), explanation

