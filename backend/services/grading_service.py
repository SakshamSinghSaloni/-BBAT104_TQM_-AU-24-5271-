"""
Auto-grading and answer evaluation service for the Online Quiz System.

Enforces:
- Normalized, whitespace-trimmed, case-insensitive comparison across question types.
- Exact option matching for multiple-choice questions (mcq).
- Zero-defect grading calculation (customer focus / error prevention).
"""

from __future__ import annotations

from typing import Optional, Tuple, Union

CBT_EVALUATED_STATES = frozenset({"answered", "answered_marked_review"})


def clean_score_value(value: float) -> Union[int, float]:
    """Return int when score is whole-valued, otherwise rounded float (up to 4 decimals)."""
    rounded = round(float(value), 4)
    if rounded.is_integer():
        return int(rounded)
    return rounded


class GradingService:
    @staticmethod
    def evaluate_answer(
        question_type: str, submitted_answer: str, correct_answer: str
    ) -> Tuple[bool, int, str]:
        """
        Evaluate a submitted answer against the correct answer.

        Returns:
            Tuple[is_correct: bool, points_ratio: int (0 or 1), explanation: str]
        """
        clean_submitted = (submitted_answer or "").strip()
        clean_correct = (correct_answer or "").strip()

        if not clean_submitted:
            return False, 0, "No answer provided."

        # Case-insensitive, whitespace-trimmed comparison across all supported question types
        is_match = clean_submitted.casefold() == clean_correct.casefold()
        explanation = "Correct" if is_match else f"Expected '{clean_correct}'"
        return is_match, (1 if is_match else 0), explanation

    @staticmethod
    def evaluate_cbt_response(
        question_type: str,
        points: int,
        negative_marking_ratio: float,
        selected_answer: Optional[str],
        correct_answer: str,
        palette_state: str,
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
            question_type, clean_selected, correct_answer
        )
        if is_correct:
            return True, clean_score_value(points), "Correct"

        ratio = max(0.0, float(negative_marking_ratio or 0.0))
        penalty = -abs(points * ratio) if ratio > 0 else 0.0
        return False, clean_score_value(penalty), explanation

