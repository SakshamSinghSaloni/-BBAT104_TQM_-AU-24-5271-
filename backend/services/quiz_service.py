"""
Business logic service for Quiz management.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.models import DEFAULT_QUIZ_MODE, normalize_quiz_mode
from backend.repositories.cbt_repo import CBTRepository
from backend.repositories.quiz_repo import QuizRepository


class QuizService:
    def __init__(self, db: Session | Any):
        self.repo = QuizRepository(db)
        self.cbt_repo = CBTRepository(db)

    def _assert_not_paper_locked(self, quiz_id: int) -> None:
        locked_session = self.cbt_repo.get_locked_cbt_session_for_quiz(quiz_id)
        if locked_session:
            raise ValueError(
                f"Quiz paper is locked for scheduled CBT Exam '{locked_session.session_code}'. "
                "Metadata, mode, and questions cannot be altered while the exam is active or scheduled."
            )

    def create_quiz(
        self,
        title: str | Any,
        description: Optional[str] = None,
        mode: str = DEFAULT_QUIZ_MODE,
        creator_id: Optional[int] = None,
        institution_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Create a new quiz record scoped to an institution (or unscoped in standalone unit/API tests).
        Enforces canonical whitespace & case-insensitive title uniqueness within scope.
        """
        if not isinstance(title, str) and hasattr(title, "title"):
            description = getattr(title, "description", description)
            mode = getattr(title, "mode", mode)
            creator_id = getattr(title, "creator_id", creator_id)
            institution_id = getattr(title, "institution_id", institution_id)
            title = title.title

        normalized_mode = normalize_quiz_mode(mode)

        # Tenant-scoped Duplicate Prevention check
        existing = self.repo.find_by_title(title, institution_id=institution_id)
        if existing:
            raise ValueError(
                f"A quiz with title '{title}' already exists (Quiz #{existing[0]['id']}). Duplicate quizzes are not allowed."
            )

        return self.repo.create(
            title=title,
            description=description,
            mode=normalized_mode,
            creator_id=creator_id,
            institution_id=institution_id,
        )

    def get_quiz(self, quiz_id: int) -> Optional[Dict[str, Any]]:
        return self.repo.get_by_id(quiz_id)

    def list_quizzes(
        self,
        creator_id: Optional[int] = None,
        institution_id: Optional[int] = None,
        *,
        role: Optional[str] = None,
        unscoped_only: bool = False,
    ) -> List[Dict[str, Any]]:
        if institution_id is not None:
            if role in ("institution_admin", "exam_controller") or creator_id is None:
                return self.repo.list_by_institution(institution_id)
            return self.repo.list_by_creator(creator_id, institution_id=institution_id)
        if creator_id is not None:
            return self.repo.list_by_creator(creator_id)
        if unscoped_only:
            return self.repo.list_unscoped()
        return self.repo.list_all()

    @staticmethod
    def assert_quiz_access(quiz: Dict[str, Any], ctx: Optional[Any]) -> None:
        """
        Enforce strict multi-tenant boundary and RBAC role checks on a quiz resource.
        Unauthenticated requests may only touch unscoped legacy quizzes (`institution_id is None`).
        """
        quiz_inst_id = quiz.get("institution_id")
        if ctx is None:
            if quiz_inst_id is not None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication required to access institutional quizzes.",
                )
            return

        if not ctx.is_active_member:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Active institution membership is required.",
            )

        if ctx.role not in ("institution_admin", "instructor", "exam_controller"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{ctx.role}' is not permitted to author or modify quizzes.",
            )

        if quiz_inst_id is not None and quiz_inst_id != ctx.institution_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: this quiz belongs to another institution.",
            )

        # Within an org, non-admin instructors only modify quizzes they own (if creator_id is tracked)
        if (
            ctx.role == "instructor"
            and quiz.get("creator_id") is not None
            and quiz["creator_id"] != ctx.user.id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access or modify another instructor's quiz.",
            )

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

        self._assert_not_paper_locked(quiz_id)

        # Duplicate Prevention on title update within same institution scope
        if title is not None and title.strip().lower() != existing["title"].strip().lower():
            duplicates = self.repo.find_by_title(title, institution_id=existing.get("institution_id"))
            if duplicates:
                raise ValueError(
                    f"A quiz with title '{title}' already exists (Quiz #{duplicates[0]['id']}). Duplicate quizzes are not allowed."
                )

        return self.repo.update(quiz_id, title=title, description=description, mode=mode)

    def delete_quiz(self, quiz_id: int) -> bool:
        try:
            self._assert_not_paper_locked(quiz_id)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
        return self.repo.delete(quiz_id)
