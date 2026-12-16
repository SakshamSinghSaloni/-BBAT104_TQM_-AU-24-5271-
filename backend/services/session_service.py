"""
Session lifecycle and quiz administration service.
Manages quiz sessions, student participant entry, answer submission, auto-grading, and results aggregation.
"""

from __future__ import annotations

import json
import secrets
from typing import Any, Dict, List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session as DbSession

from backend.db_models import Participant, Quiz, Session, Submission
from backend.models import AnswerSubmission, StudentQuizResult, SubmissionDetailResponse, normalize_quiz_mode
from backend.repositories.question_repo import QuestionRepository
from backend.repositories.quiz_repo import QuizRepository
from backend.repositories.session_repo import SessionRepository
from backend.services.diagnostic_service import build_assessment_diagnostics
from backend.services.grading_service import GradingService, clean_score_value


def generate_session_code() -> str:
    """Generate a high-entropy, human-friendly 6-character session code."""
    # Exclude ambiguous glyphs: 0, O, 1, I
    charset = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(charset) for _ in range(6))


class SessionService:
    def __init__(self, db: DbSession):
        self.db = db
        self.session_repo = SessionRepository(db)
        self.quiz_repo = QuizRepository(db)
        self.question_repo = QuestionRepository(db)

    def create_session(self, quiz_id: int) -> Session:
        """
        Launch a new session for a quiz.
        Generates a collision-free unique session code.
        """
        quiz = self.quiz_repo.get_by_id(quiz_id)
        if not quiz:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Quiz with ID {quiz_id} does not exist.",
            )

        if quiz.get("institution_id") is not None:
            from backend.services.quota_service import PlanQuotaService

            PlanQuotaService(self.db).assert_operational_tenant(quiz["institution_id"])

        if normalize_quiz_mode(quiz.get("mode")) == "cbt":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Real CBT Assessment sessions cannot launch via ad-hoc PINs; "
                    "schedule them via Exam Controller (/controller/cbt) with a verified "
                    "candidate roster. Switch the quiz to Class / Unit Test or Learning Mode "
                    "to host an open PIN session."
                ),
            )

        # Generate unique code with collision retry
        for _ in range(10):
            code = generate_session_code()
            if not self.session_repo.get_session_by_code(code):
                return self.session_repo.create_session(quiz_id, code)

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate a unique session code.",
        )

    def get_session(self, session_id: int) -> Session:
        """Retrieve session by primary key ID."""
        session = self.session_repo.get_session_by_id(session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session with ID {session_id} not found.",
            )
        return session

    def get_session_by_code(self, session_code: str) -> Session:
        """Retrieve session by code."""
        session = self.session_repo.get_session_by_code(session_code)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session with code '{session_code.upper()}' does not exist.",
            )
        return session

    def list_sessions_for_quiz(self, quiz_id: int) -> List[Session]:
        """List all sessions created for a specific quiz."""
        return self.session_repo.list_sessions_by_quiz(quiz_id)

    def list_all_sessions(
        self,
        creator_id: Optional[int] = None,
        institution_id: Optional[int] = None,
        *,
        role: Optional[str] = None,
    ) -> List[Session]:
        """List sessions scoped by institution workspace and role (or creator)."""
        if institution_id is not None:
            if role in ("institution_admin", "exam_controller") or creator_id is None:
                return self.session_repo.list_sessions_by_institution(institution_id)
            return self.session_repo.list_sessions_by_creator(creator_id, institution_id=institution_id)
        if creator_id is not None:
            return self.session_repo.list_sessions_by_creator(creator_id)
        return self.session_repo.list_all_sessions()

    def list_sessions_by_creator(
        self, creator_id: int, institution_id: Optional[int] = None
    ) -> List[Session]:
        """List sessions created by a specific instructor."""
        return self.session_repo.list_sessions_by_creator(creator_id, institution_id=institution_id)

    @staticmethod
    def group_active_sessions_by_quiz(sessions: List[Session]) -> Dict[int, List[Session]]:
        """Group active sessions by quiz_id, preserving caller ordering (newest-first)."""
        grouped: Dict[int, List[Session]] = {}
        for session in sessions:
            if session.status == "active":
                grouped.setdefault(session.quiz_id, []).append(session)
        return grouped

    def get_instructor_stats(
        self,
        instructor_id: int,
        institution_id: Optional[int] = None,
        *,
        role: Optional[str] = None,
    ) -> Dict[str, int]:
        """
        Single Source of Truth (SSOT) for workspace & instructor activity metrics.
        Authoritatively computes statistics for Dashboard and Profile views.
        """
        if institution_id is not None and role in ("institution_admin", "exam_controller"):
            quizzes = self.quiz_repo.list_by_institution(institution_id)
            sessions = self.session_repo.list_sessions_by_institution(institution_id)
        else:
            quizzes = self.quiz_repo.list_by_creator(instructor_id, institution_id=institution_id)
            sessions = self.session_repo.list_sessions_by_creator(instructor_id, institution_id=institution_id)

        total_quizzes = len(quizzes)
        active_sessions = sum(1 for s in sessions if s.status == "active")
        total_participants = sum(len(s.participants) for s in sessions)
        total_submissions = sum(
            sum(len(p.submissions) for p in s.participants) for s in sessions
        )

        return {
            "total_quizzes": total_quizzes,
            "total_sessions": len(sessions),
            "active_sessions": active_sessions,
            "total_participants": total_participants,
            "total_submissions": total_submissions,
        }

    def end_session(self, session_id: int) -> Session:
        """Terminate an active session."""
        session = self.session_repo.end_session(session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session with ID {session_id} not found.",
            )
        return session

    def join_session(self, session_code: str, student_name: str, student_identifier: str) -> Participant:
        """
        Register a student into an active session.
        Validates session status and prevents duplicate participants.
        """
        clean_name = (student_name or "").strip()
        clean_id = (student_identifier or "").strip().upper()

        if not clean_name or not clean_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Student name and Student ID cannot be empty.",
            )

        session = self.get_session_by_code(session_code)
        if session.quiz and normalize_quiz_mode(session.quiz.mode) == "cbt":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Real CBT exams require verified Candidate Admit Code check-in via /cbt/checkin rather than public PIN join.",
            )
        if session.status != "active":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Session '{session.session_code}' has ended and is no longer accepting participants.",
            )

        # Check if student has already joined this session
        existing = self.session_repo.get_participant_by_session_and_identifier(session.id, clean_id)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Student ID '{clean_id}' has already joined session '{session.session_code}'.",
            )

        if session.quiz and session.quiz.institution_id is not None:
            from backend.services.quota_service import PlanQuotaService

            PlanQuotaService(self.db).assert_can_join_session(session.quiz.institution_id)

        return self.session_repo.create_participant(
            session_id=session.id,
            student_name=clean_name,
            student_identifier=clean_id,
        )

    def get_questions_for_student(
        self, session_code: str, participant_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve questions for the student's test-taking view.
        Omits 'correct_answer' to preserve assessment integrity.
        Deterministically shuffles options per participant when participant_id is supplied.
        """
        session = self.get_session_by_code(session_code)
        questions = self.question_repo.list_by_quiz(session.quiz_id)

        clean_questions = []
        for q in questions:
            raw_options = q.get("options")
            if raw_options and participant_id is not None:
                from backend.services.game_service import get_shuffled_options
                shuffled_options = get_shuffled_options(raw_options, participant_id, q["id"])
            else:
                shuffled_options = raw_options

            clean_questions.append({
                "id": q["id"],
                "question_text": q["question_text"],
                "question_type": q["question_type"],
                "options": shuffled_options,
                "points": q["points"],
                "order_index": q["order_index"],
            })
        return clean_questions

    def submit_answers(
        self,
        session_code: str,
        participant_id: int,
        answers: List[AnswerSubmission],
    ) -> StudentQuizResult:
        """Process, grade, and record student answers."""
        session = self.get_session_by_code(session_code)
        if session.quiz and normalize_quiz_mode(session.quiz.mode) == "cbt":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Real CBT exams require verified Candidate Admit Code check-in via /cbt/checkin rather than public PIN join.",
            )
        if session.status != "active":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Session '{session.session_code}' has ended and is no longer accepting submissions.",
            )

        participant = self.session_repo.get_participant_by_id(participant_id)
        if not participant or participant.session_id != session.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Participant does not belong to this session.",
            )

        # Verify participant hasn't already submitted answers for this quiz
        existing_submissions = self.session_repo.list_submissions_by_participant(participant_id)
        if existing_submissions:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Participant '{participant.student_identifier}' has already submitted this quiz.",
            )

        questions = {q["id"]: q for q in self.question_repo.list_by_quiz(session.quiz_id)}

        total_score = 0
        max_possible_score = sum(q["points"] for q in questions.values())
        details: List[SubmissionDetailResponse] = []

        # Map submitted answers by question_id
        submitted_map = {a.question_id: a.answer_text for a in answers}
        to_persist: list[dict[str, Any]] = []

        for q_id, question in questions.items():
            user_ans = submitted_map.get(q_id, "")
            is_correct, _, _ = GradingService.evaluate_answer(
                question["question_type"],
                user_ans,
                question["correct_answer"],
                accepted_answers=question.get("accepted_answers"),
            )
            points_awarded = question["points"] if is_correct else 0
            total_score += points_awarded

            to_persist.append({
                "participant_id": participant_id,
                "question_id": q_id,
                "answer_text": user_ans,
                "is_correct": 1 if is_correct else 0,
                "points_awarded": points_awarded,
            })

            details.append(
                SubmissionDetailResponse(
                    question_id=q_id,
                    question_text=question["question_text"],
                    submitted_answer=user_ans,
                    correct_answer=question["correct_answer"],
                    accepted_answers=question.get("accepted_answers"),
                    is_correct=is_correct,
                    points_awarded=points_awarded,
                    max_points=question["points"],
                )
            )

        # Atomically persist all submissions in a single batch commit
        if to_persist:
            self.session_repo.create_submissions_batch(to_persist)

        pct = round((total_score / max_possible_score * 100), 1) if max_possible_score > 0 else 0.0

        return StudentQuizResult(
            participant_id=participant.id,
            student_name=participant.student_name,
            student_identifier=participant.student_identifier,
            total_score=total_score,
            max_score=max_possible_score,
            percentage=pct,
            details=details,
        )

    def get_session_results(self, session_id: int) -> Dict[str, Any]:
        """
        Aggregate comprehensive analytics for an instructor review.
        Computes leaderboard, per-question accuracy, and summary statistics.
        """
        session = self.get_session(session_id)
        quiz = self.quiz_repo.get_by_id(session.quiz_id)
        participants = self.session_repo.list_participants_by_session(session_id)
        questions = self.question_repo.list_by_quiz(session.quiz_id)
        all_submissions = self.session_repo.list_submissions_by_session(session_id)

        # Build map of (participant_id, question_id) -> submission
        sub_map = {(s.participant_id, s.question_id): s for s in all_submissions}

        max_score = sum(q["points"] for q in questions)
        participant_results = []
        scores = []

        for p in participants:
            p_subs = [s for s in all_submissions if s.participant_id == p.id]
            has_submitted = len(p_subs) > 0
            p_score = clean_score_value(sum(s.points_awarded for s in p_subs))
            scores.append(p_score)
            pct = round((p_score / max_score * 100), 1) if max_score > 0 else 0.0

            gs = p.game_state or {}
            participant_results.append({
                "participant_id": p.id,
                "student_name": p.student_name,
                "student_identifier": p.student_identifier,
                "score": p_score,
                "max_score": max_score,
                "percentage": pct,
                "has_submitted": has_submitted,
                "joined_at": p.joined_at,
                "peak_streak": gs.get("peak_streak", 0),
                "powerups_used": gs.get("powerups_used_count", 0),
                "retries": gs.get("retries_count", 0),
            })

        # Sort leaderboard descending by score
        participant_results.sort(key=lambda x: x["score"], reverse=True)

        # Question analytics
        question_stats = []
        for q in questions:
            q_subs = [s for s in all_submissions if s.question_id == q["id"]]
            total_answers = len(q_subs)
            correct_answers = sum(1 for s in q_subs if s.is_correct == 1)
            acc_rate = round((correct_answers / total_answers * 100), 1) if total_answers > 0 else 0.0
            question_stats.append({
                "question_id": q["id"],
                "question_text": q["question_text"],
                "question_type": q["question_type"],
                "points": q["points"],
                "total_responses": total_answers,
                "correct_responses": correct_answers,
                "accuracy_rate": acc_rate,
            })

        avg_score = round(sum(scores) / len(scores), 2) if scores else 0.0

        return {
            "session_id": session.id,
            "session_code": session.session_code,
            "status": session.status,
            "started_at": session.started_at,
            "ended_at": session.ended_at,
            "quiz_id": quiz["id"] if quiz else session.quiz_id,
            "quiz_title": quiz["title"] if quiz else "Unknown Quiz",
            "quiz_mode": normalize_quiz_mode(quiz.get("mode") if quiz else None),
            "total_participants": len(participants),
            "total_submissions": len([p for p in participant_results if p["has_submitted"]]),
            "max_score": max_score,
            "average_score": avg_score,
            "highest_score": clean_score_value(max(scores)) if scores else 0,
            "leaderboard": participant_results,
            "question_stats": question_stats,
        }

    def get_session_diagnostics(self, session_id: int) -> Dict[str, Any]:
        """Compute Student, Topic, and Question-Type diagnostic breakdown for a session."""
        session = self.get_session(session_id)
        quiz = self.quiz_repo.get_by_id(session.quiz_id)
        participants = self.session_repo.list_participants_by_session(session_id)
        questions = self.question_repo.list_by_quiz(session.quiz_id)
        all_submissions = self.session_repo.list_submissions_by_session(session_id)

        part_ids_with_subs = {s.participant_id for s in all_submissions}
        subjects = [
            {
                "participant_id": p.id,
                "display_name": p.student_name,
                "identifier": p.student_identifier or "",
                "attempt_status": (
                    p.attempt_status
                    if getattr(p, "attempt_status", None) and p.attempt_status != "active"
                    else ("submitted" if p.id in part_ids_with_subs else "joined")
                ),
                "has_attempted": p.id in part_ids_with_subs,
            }
            for p in participants
        ]

        return build_assessment_diagnostics(
            session_id=session.id,
            session_code=session.session_code,
            quiz_id=quiz["id"] if quiz else session.quiz_id,
            quiz_title=quiz["title"] if quiz else "Unknown Quiz",
            quiz_mode=normalize_quiz_mode(quiz.get("mode") if quiz else None),
            questions=questions,
            subjects=subjects,
            submissions=all_submissions,
            results_published=None,
        )
