"""
SQLAlchemy Data Access Repository for Quiz entities.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.db_models import Question, Quiz
from backend.models import DEFAULT_QUIZ_MODE, normalize_quiz_mode


class QuizRepository:
    def __init__(self, db: Session):
        self.db = db

    def _to_dict(self, quiz: Quiz) -> Dict[str, Any]:
        """Convert a Quiz ORM model instance to dictionary representation."""
        q_count = len(quiz.questions) if quiz.questions is not None else 0
        return {
            "id": quiz.id,
            "title": quiz.title,
            "description": quiz.description,
            "mode": normalize_quiz_mode(getattr(quiz, "mode", None)),
            "institution_id": getattr(quiz, "institution_id", None),
            "creator_id": getattr(quiz, "creator_id", None),
            "created_at": quiz.created_at,
            "updated_at": quiz.updated_at,
            "question_count": q_count,
            "questions": [q.id for q in quiz.questions] if quiz.questions else [],
        }

    def create(
        self,
        title: str,
        description: Optional[str] = None,
        mode: str = DEFAULT_QUIZ_MODE,
        creator_id: Optional[int] = None,
        institution_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        quiz = Quiz(
            title=title.strip(),
            description=description.strip() if description else None,
            mode=normalize_quiz_mode(mode),
            institution_id=institution_id,
            creator_id=creator_id,
            created_at=now,
            updated_at=now,
        )
        self.db.add(quiz)
        self.db.commit()
        self.db.refresh(quiz)
        return self._to_dict(quiz)

    def get_by_id(self, quiz_id: int) -> Optional[Dict[str, Any]]:
        stmt = select(Quiz).where(Quiz.id == quiz_id)
        quiz = self.db.scalars(stmt).first()
        if not quiz:
            return None
        return self._to_dict(quiz)

    def list_all(self) -> List[Dict[str, Any]]:
        stmt = select(Quiz).order_by(Quiz.id.desc())
        quizzes = self.db.scalars(stmt).all()
        return [self._to_dict(q) for q in quizzes]

    def list_by_institution(self, institution_id: int) -> List[Dict[str, Any]]:
        """List all quizzes belonging to a specific institution."""
        stmt = select(Quiz).where(Quiz.institution_id == institution_id).order_by(Quiz.id.desc())
        quizzes = self.db.scalars(stmt).all()
        return [self._to_dict(q) for q in quizzes]

    def list_unscoped(self) -> List[Dict[str, Any]]:
        """List quizzes not attached to an institution (legacy unauthenticated API compatibility)."""
        stmt = select(Quiz).where(Quiz.institution_id.is_(None)).order_by(Quiz.id.desc())
        quizzes = self.db.scalars(stmt).all()
        return [self._to_dict(q) for q in quizzes]

    def list_by_creator(
        self, creator_id: int, institution_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """List all quizzes created by a specific instructor (optionally scoped to active workspace)."""
        stmt = select(Quiz).where(Quiz.creator_id == creator_id)
        if institution_id is not None:
            stmt = stmt.where(Quiz.institution_id == institution_id)
        stmt = stmt.order_by(Quiz.id.desc())
        quizzes = self.db.scalars(stmt).all()
        return [self._to_dict(q) for q in quizzes]

    def find_by_title(
        self, title: str, institution_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Find quiz by title within the same tenant scope to prevent duplicate titles
        (case-insensitive and whitespace-canonical). Two distinct institutions may share a title.
        """
        clean = " ".join(title.split())
        stmt = select(Quiz).where(func.lower(Quiz.title) == func.lower(clean))
        if institution_id is not None:
            stmt = stmt.where(Quiz.institution_id == institution_id)
        else:
            stmt = stmt.where(Quiz.institution_id.is_(None))
        quizzes = self.db.scalars(stmt).all()
        return [self._to_dict(q) for q in quizzes]

    def update(
        self,
        quiz_id: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        mode: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        quiz = self.db.get(Quiz, quiz_id)
        if not quiz:
            return None

        if title is not None:
            quiz.title = title.strip()
        if description is not None:
            quiz.description = description.strip() if description else None
        if mode is not None:
            quiz.mode = normalize_quiz_mode(mode)

        quiz.updated_at = datetime.now(timezone.utc).isoformat()
        self.db.commit()
        self.db.refresh(quiz)
        return self._to_dict(quiz)

    def delete(self, quiz_id: int) -> bool:
        quiz = self.db.get(Quiz, quiz_id)
        if not quiz:
            return False
        self.db.delete(quiz)
        self.db.commit()
        return True
