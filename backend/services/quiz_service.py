"""
Business logic service for Quiz management.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from backend.models import DEFAULT_QUIZ_MODE, normalize_quiz_mode
from backend.repositories.quiz_repo import QuizRepository


class QuizService:
    def __init__(self, db: Session | Any):
        self.repo = QuizRepository(db)

    def create_quiz(
        self,
        title: str | Any,
        description: Optional[str] = None,
        mode: str = DEFAULT_QUIZ_MODE,
        creator_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Create a new quiz record.
        Includes verification check to audit duplicate titles.
        Supports passing title string or a model instance.
        """
        if not isinstance(title, str) and hasattr(title, "title"):
            description = getattr(title, "description", description)
            mode = getattr(title, "mode", mode)
            creator_id = getattr(title, "creator_id", creator_id)
            title = title.title

        normalized_mode = normalize_quiz_mode(mode)

        # Duplicate Prevention check
        existing = self.repo.find_by_title(title)
        if existing:
            raise ValueError(
                f"A quiz with title '{title}' already exists (Quiz #{existing[0]['id']}). Duplicate quizzes are not allowed."
            )

        return self.repo.create(
            title=title, description=description, mode=normalized_mode, creator_id=creator_id
        )

    def get_quiz(self, quiz_id: int) -> Optional[Dict[str, Any]]:
        return self.repo.get_by_id(quiz_id)

    def list_quizzes(self, creator_id: Optional[int] = None) -> List[Dict[str, Any]]:
        if creator_id is not None:
            return self.repo.list_by_creator(creator_id)
        return self.repo.list_all()

    def update_quiz(
        self,
        quiz_id: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        mode: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        # Verify quiz exists
        existing = self.repo.get_by_id(quiz_id)
        if not existing:
            return None

        # Duplicate Prevention on title update
        if title is not None and title.strip().lower() != existing["title"].strip().lower():
            duplicates = self.repo.find_by_title(title)
            if duplicates:
                raise ValueError(
                    f"A quiz with title '{title}' already exists (Quiz #{duplicates[0]['id']}). Duplicate quizzes are not allowed."
                )

        return self.repo.update(quiz_id, title=title, description=description, mode=mode)

    def delete_quiz(self, quiz_id: int) -> bool:
        return self.repo.delete(quiz_id)
