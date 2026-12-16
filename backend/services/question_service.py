"""
Business logic service for Question management.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.repositories.cbt_repo import CBTRepository
from backend.repositories.question_repo import QuestionRepository
from backend.repositories.quiz_repo import QuizRepository
from backend.services.grading_service import (
    MAX_QUESTION_TOPIC_LENGTH,
    MAX_SHORT_ANSWER_ALIASES,
    normalize_accepted_answers,
    normalize_question_topic,
)


class QuestionService:
    def __init__(self, db: Session | Any):
        self.question_repo = QuestionRepository(db)
        self.quiz_repo = QuizRepository(db)
        self.cbt_repo = CBTRepository(db)

    def _assert_quiz_paper_unlocked(self, quiz_id: int) -> None:
        locked_session = self.cbt_repo.get_locked_cbt_session_for_quiz(quiz_id)
        if locked_session:
            raise ValueError(
                f"Quiz paper is locked for scheduled CBT Exam '{locked_session.session_code}'. "
                "Questions cannot be added, modified, or deleted."
            )

    def add_question(
        self,
        quiz_id: int,
        question_text: str | Any,
        question_type: Optional[str] = None,
        options: Optional[List[str]] = None,
        correct_answer: Optional[str] = None,
        points: int = 1,
        order_index: int = 0,
        accepted_answers: Optional[List[str]] = None,
        topic: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Add a question to a quiz.
        Validates parent quiz existence and performs duplicate prevention.
        Supports passing individual fields or a QuestionCreate model instance.
        """
        if not isinstance(question_text, str) and hasattr(question_text, "question_text"):
            q_model = question_text
            question_text = q_model.question_text
            question_type = q_model.question_type
            topic = getattr(q_model, "topic", None)
            options = q_model.options
            correct_answer = q_model.correct_answer
            accepted_answers = getattr(q_model, "accepted_answers", None)
            points = getattr(q_model, "points", 1)
            order_index = getattr(q_model, "order_index", 0)

        clean_topic = normalize_question_topic(topic)
        if clean_topic and len(clean_topic) > MAX_QUESTION_TOPIC_LENGTH:
            raise ValueError(f"Topic tag cannot exceed {MAX_QUESTION_TOPIC_LENGTH} characters.")

        # 1. Verify parent quiz exists and paper is not CBT-locked
        quiz = self.quiz_repo.get_by_id(quiz_id)
        if not quiz:
            raise KeyError(f"Quiz with ID {quiz_id} not found.")
        self._assert_quiz_paper_unlocked(quiz_id)

        if question_type != "short_answer" and accepted_answers:
            raise ValueError("Multiple accepted answers are only supported for short_answer questions.")
        if question_type == "short_answer" and accepted_answers:
            merged = normalize_accepted_answers(correct_answer, accepted_answers)
            if len(merged) > MAX_SHORT_ANSWER_ALIASES:
                raise ValueError(
                    f"Short answer questions cannot exceed {MAX_SHORT_ANSWER_ALIASES} accepted answer variants."
                )
            accepted_answers = merged

        # 2. Duplicate Prevention check
        duplicate_matches = self.question_repo.find_duplicate_in_quiz(quiz_id, question_text)
        if duplicate_matches:
            raise ValueError(
                f"An identical question already exists in this quiz (Question #{duplicate_matches[0]['id']}). Duplicate questions are not allowed."
            )

        return self.question_repo.create(
            quiz_id=quiz_id,
            question_text=question_text,
            question_type=question_type,
            options=options,
            correct_answer=correct_answer,
            points=points,
            order_index=order_index,
            accepted_answers=accepted_answers,
            topic=clean_topic,
        )

    def get_question(self, question_id: int) -> Optional[Dict[str, Any]]:
        return self.question_repo.get_by_id(question_id)

    def list_questions(self, quiz_id: int) -> List[Dict[str, Any]]:
        # Verify quiz exists
        if not self.quiz_repo.get_by_id(quiz_id):
            raise KeyError(f"Quiz with ID {quiz_id} not found.")
        return self.question_repo.list_by_quiz(quiz_id)

    def update_question(
        self,
        question_id: int,
        question_text: Optional[str] = None,
        options: Optional[List[str]] = None,
        correct_answer: Optional[str] = None,
        points: Optional[int] = None,
        order_index: Optional[int] = None,
        accepted_answers: Optional[List[str]] = None,
        topic: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        existing = self.question_repo.get_by_id(question_id)
        if not existing:
            return None

        self._assert_quiz_paper_unlocked(existing["quiz_id"])

        if topic is not None:
            cleaned_topic = normalize_question_topic(topic)
            if cleaned_topic and len(cleaned_topic) > MAX_QUESTION_TOPIC_LENGTH:
                raise ValueError(f"Topic tag cannot exceed {MAX_QUESTION_TOPIC_LENGTH} characters.")

        # Duplicate Prevention on question update
        if question_text is not None and question_text.strip().lower() != existing["question_text"].strip().lower():
            duplicates = self.question_repo.find_duplicate_in_quiz(existing["quiz_id"], question_text)
            other_duplicates = [d for d in duplicates if d["id"] != question_id]
            if other_duplicates:
                raise ValueError(
                    f"An identical question already exists in this quiz (Question #{other_duplicates[0]['id']}). Duplicate questions are not allowed."
                )

        # Cross-field consistency on MCQ / short_answer update
        final_options = options if options is not None else existing.get("options")
        final_answer = correct_answer if correct_answer is not None else existing["correct_answer"]
        question_type = existing.get("question_type", "mcq")
        if question_type == "mcq" and final_options:
            if final_answer not in final_options:
                raise ValueError(
                    f"Correct answer '{final_answer}' must be present in the options: {final_options}"
                )
        if question_type != "short_answer" and accepted_answers:
            raise ValueError("Multiple accepted answers are only supported for short_answer questions.")
        if question_type == "short_answer" and accepted_answers is not None:
            merged = normalize_accepted_answers(final_answer, accepted_answers)
            if len(merged) > MAX_SHORT_ANSWER_ALIASES:
                raise ValueError(
                    f"Short answer questions cannot exceed {MAX_SHORT_ANSWER_ALIASES} accepted answer variants."
                )
            accepted_answers = merged

        return self.question_repo.update(
            question_id=question_id,
            question_text=question_text,
            options=options,
            correct_answer=correct_answer,
            points=points,
            order_index=order_index,
            accepted_answers=accepted_answers,
            topic=topic,
        )

    def delete_question(self, question_id: int) -> bool:
        existing = self.question_repo.get_by_id(question_id)
        if existing:
            try:
                self._assert_quiz_paper_unlocked(existing["quiz_id"])
            except ValueError as exc:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
        return self.question_repo.delete(question_id)
