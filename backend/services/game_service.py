"""
Game mechanics and interactive assessment engine for the Online Quiz System.
Implements:
- Learning Mode vs. Assessment Mode governance
- Deterministic option shuffling per participant & question
- Streak-rewarded powerup drops (threshold = 3 consecutive correct)
- Hard cap of maximum 3 powerups per student per quiz (TQM Upper Specification Limit)
- Spaced Retrieval Second Chance engine (3-question cooldown, random pick, reshuffled options)
- 50:50 distractor elimination & Double Surge point multiplier
- Strict single-submission Q06 relational integrity (zero duplicate rows)
"""

from __future__ import annotations

import json
import random
import secrets
from typing import Any, Dict, List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session as DbSession

from backend.db_models import Participant, Question, Quiz, Session, Submission
from backend.models import normalize_quiz_mode
from backend.services.grading_service import GradingService


# Core Powerup Configuration for v1
CORE_POWERUPS: List[str] = ["fifty_fifty", "second_chance", "double_surge"]
MAX_POWERUPS: int = 3
STREAK_THRESHOLD: int = 3
SECOND_CHANCE_COOLDOWN: int = 3


def get_shuffled_options(
    options: Optional[List[str]],
    participant_id: int,
    question_id: int,
    attempt: int = 1,
) -> Optional[List[str]]:
    """
    Deterministically shuffles options per participant, question, and attempt.
    Guarantees reproducible question display while preventing adjacent student copying.
    """
    if not options or len(options) <= 1:
        return options
    shuffled = list(options)
    seed = f"{participant_id}_{question_id}_{attempt}"
    rng = random.Random(seed)
    rng.shuffle(shuffled)
    return shuffled


def init_game_state() -> Dict[str, Any]:
    """Default game state structure for a student participant."""
    return {
        "streak": 0,
        "peak_streak": 0,
        "total_powerups_awarded": 0,
        "powerups_used_count": 0,
        "retries_count": 0,
        "inventory": [],
        "history_awarded": [],   # Distinct drop tracking (drawing without replacement)
        "missed_questions": [],  # List[{"question_id": int, "answered_at_index": int, "points": int}]
        "active_effects": {},    # {"double_surge": bool}
        "questions_answered_count": 0,
    }


class GameService:
    def __init__(self, db: DbSession):
        self.db = db

    def get_participant_and_quiz(
        self, session_code: str, participant_id: int
    ) -> tuple[Participant, Session, Quiz]:
        """Load participant, session, and quiz with relational validation."""
        session = self.db.query(Session).filter(Session.session_code == session_code.upper()).first()
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session '{session_code}' not found.",
            )

        participant = self.db.get(Participant, participant_id)
        if not participant or participant.session_id != session.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Participant does not belong to this session.",
            )

        quiz = self.db.get(Quiz, session.quiz_id)
        if not quiz:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Associated quiz not found.",
            )

        return participant, session, quiz

    def check_second_chance_eligibility(
        self, game_state: Dict[str, Any], current_index: int, is_final_round: bool = False
    ) -> List[Dict[str, Any]]:
        """Return list of missed questions that satisfy the 3-question spacing cooldown."""
        missed = game_state.get("missed_questions", [])
        if not missed:
            return []

        if is_final_round:
            return list(missed)

        eligible = []
        for item in missed:
            gap = current_index - item.get("answered_at_index", 0)
            if gap >= SECOND_CHANCE_COOLDOWN:
                eligible.append(item)
        return eligible

    def process_single_answer(
        self,
        session_code: str,
        participant_id: int,
        question_id: int,
        chosen_answer: str,
        question_index: int,
        is_retry: bool = False,
    ) -> Dict[str, Any]:
        """
        Process, grade, and record an individual question answer.
        Updates streak, evaluates powerup thresholds, and ensures Q06 single-submission integrity.
        """
        participant, session, quiz = self.get_participant_and_quiz(session_code, participant_id)

        if session.status != "active":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Session '{session.session_code}' has ended.",
            )

        quiz_mode = normalize_quiz_mode(quiz.mode)

        # Only Learning Mode permits spaced retries
        if quiz_mode != "learning" and is_retry:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Retries are only permitted in Learning Mode.",
            )

        question = self.db.get(Question, question_id)
        if not question or question.quiz_id != quiz.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Question not found in this assessment.",
            )

        game_state = participant.game_state or init_game_state()

        # Grade the response
        is_correct, _, _ = GradingService.evaluate_answer(
            question.question_type,
            chosen_answer,
            question.correct_answer,
            accepted_answers=question.accepted_answers,
        )

        # Calculate Points with Active Multipliers
        active_effects = game_state.get("active_effects", {})
        multiplier = 2 if active_effects.get("double_surge") else 1
        if "double_surge" in active_effects:
            del active_effects["double_surge"]

        points_awarded = (question.points * multiplier) if is_correct else 0

        # Relational Persistence (Strict Q06 Single-Submission Guarantee)
        existing_sub = (
            self.db.query(Submission)
            .filter(
                Submission.participant_id == participant.id,
                Submission.question_id == question.id,
            )
            .first()
        )

        if existing_sub:
            # Update existing submission record (preserving UNIQUE constraint)
            existing_sub.answer_text = chosen_answer.strip()
            existing_sub.is_correct = 1 if is_correct else 0
            existing_sub.points_awarded = points_awarded
        else:
            new_sub = Submission(
                participant_id=participant.id,
                question_id=question.id,
                answer_text=chosen_answer.strip(),
                is_correct=1 if is_correct else 0,
                points_awarded=points_awarded,
            )
            self.db.add(new_sub)

        # Update Game State (Learning Mode only)
        powerup_awarded = None
        if quiz_mode == "learning":
            game_state["questions_answered_count"] = max(
                game_state.get("questions_answered_count", 0), question_index + 1
            )

            if is_retry:
                game_state["retries_count"] = game_state.get("retries_count", 0) + 1
                if is_correct:
                    # Remove from missed questions pool upon successful redemption
                    game_state["missed_questions"] = [
                        m for m in game_state.get("missed_questions", [])
                        if m["question_id"] != question_id
                    ]
            else:
                if is_correct:
                    game_state["streak"] = game_state.get("streak", 0) + 1
                    game_state["peak_streak"] = max(
                        game_state.get("peak_streak", 0), game_state["streak"]
                    )

                    # Streak reward check (Threshold = 3, Cap = 3 total awarded)
                    if game_state["streak"] >= STREAK_THRESHOLD:
                        inventory = game_state.get("inventory", [])
                        total_awarded = game_state.get("total_powerups_awarded", 0)
                        history_awarded = game_state.get("history_awarded", [])

                        if total_awarded < MAX_POWERUPS and len(inventory) < MAX_POWERUPS:
                            # Prioritize powerups not yet awarded in this session (drawing without replacement)
                            unearned = [p for p in CORE_POWERUPS if p not in history_awarded]
                            available = unearned or [p for p in CORE_POWERUPS if p not in inventory] or CORE_POWERUPS
                            awarded = secrets.choice(available)
                            inventory.append(awarded)
                            history_awarded.append(awarded)
                            game_state["inventory"] = inventory
                            game_state["history_awarded"] = history_awarded
                            game_state["total_powerups_awarded"] = total_awarded + 1
                            powerup_awarded = awarded

                        # Reset streak counter after reward trigger
                        game_state["streak"] = 0
                else:
                    game_state["streak"] = 0
                    # Add to missed pool for future spaced recovery
                    missed = game_state.get("missed_questions", [])
                    if not any(m["question_id"] == question_id for m in missed):
                        missed.append({
                            "question_id": question_id,
                            "answered_at_index": question_index,
                            "points": question.points,
                        })
                        game_state["missed_questions"] = missed

        # Check Second Chance readiness
        eligible_missed = self.check_second_chance_eligibility(
            game_state, question_index + 1
        )
        second_chance_ready = (
            "second_chance" in game_state.get("inventory", []) and len(eligible_missed) > 0
        )

        participant.game_state = game_state
        self.db.commit()

        return {
            "question_id": question_id,
            "is_correct": is_correct,
            "points_awarded": points_awarded,
            "streak": game_state.get("streak", 0),
            "peak_streak": game_state.get("peak_streak", 0),
            "powerup_awarded": powerup_awarded,
            "inventory": game_state.get("inventory", []),
            "total_powerups_awarded": game_state.get("total_powerups_awarded", 0),
            "second_chance_ready": second_chance_ready,
            "eligible_missed_count": len(eligible_missed),
            "multiplier": multiplier,
        }

    def activate_powerup(
        self,
        session_code: str,
        participant_id: int,
        powerup_slug: str,
        current_question_id: Optional[int] = None,
        current_question_index: int = 0,
        is_final_round: bool = False,
    ) -> Dict[str, Any]:
        """
        Activate a powerup from the student's inventory.
        Enforces mode restrictions, availability, and Spaced Retrieval constraints.
        """
        participant, session, quiz = self.get_participant_and_quiz(session_code, participant_id)

        if normalize_quiz_mode(quiz.mode) != "learning":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Powerups are only available in Learning Mode.",
            )

        game_state = participant.game_state or init_game_state()
        inventory = game_state.get("inventory", [])

        if powerup_slug not in inventory:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Powerup '{powerup_slug}' is not in your inventory.",
            )

        # ---------------------------------------------------------------------
        # 1. 50:50 (Distractor Elimination)
        # ---------------------------------------------------------------------
        if powerup_slug == "fifty_fifty":
            if not current_question_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Current question ID required for 50:50.",
                )
            question = self.db.get(Question, current_question_id)
            if not question or question.question_type != "mcq" or not question.options:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="50:50 powerup can only be used on Multiple Choice questions.",
                )

            options = list(question.options)
            correct = question.correct_answer.strip()
            incorrect = [opt for opt in options if opt.strip() != correct]

            # Randomly eliminate up to 2 incorrect choices
            rng = secrets.SystemRandom()
            eliminated = rng.sample(incorrect, min(2, len(incorrect)))

            inventory.remove("fifty_fifty")
            game_state["inventory"] = inventory
            game_state["powerups_used_count"] = game_state.get("powerups_used_count", 0) + 1
            participant.game_state = game_state
            self.db.commit()

            return {
                "powerup": "fifty_fifty",
                "eliminated_options": eliminated,
                "inventory": inventory,
            }

        # ---------------------------------------------------------------------
        # 2. Double Surge (2x Points)
        # ---------------------------------------------------------------------
        elif powerup_slug == "double_surge":
            inventory.remove("double_surge")
            game_state["inventory"] = inventory
            game_state["active_effects"] = game_state.get("active_effects", {})
            game_state["active_effects"]["double_surge"] = True
            game_state["powerups_used_count"] = game_state.get("powerups_used_count", 0) + 1
            participant.game_state = game_state
            self.db.commit()

            return {
                "powerup": "double_surge",
                "multiplier": 2,
                "inventory": inventory,
            }

        # ---------------------------------------------------------------------
        # 3. Second Chance (Spaced Retrieval Error Recovery)
        # ---------------------------------------------------------------------
        elif powerup_slug == "second_chance":
            eligible = self.check_second_chance_eligibility(
                game_state, current_question_index, is_final_round=is_final_round
            )

            if not eligible:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Second Chance is on cooldown: must have at least {SECOND_CHANCE_COOLDOWN} questions gap since the missed question.",
                )

            # Random selection if multiple missed questions are eligible
            rng = secrets.SystemRandom()
            chosen_missed = rng.choice(eligible)
            retry_question = self.db.get(Question, chosen_missed["question_id"])

            if not retry_question:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Retry question no longer exists.",
                )

            # Fresh option reshuffle on retry (attempt=2 seed)
            shuffled_options = get_shuffled_options(
                retry_question.options, participant.id, retry_question.id, attempt=2
            )

            inventory.remove("second_chance")
            game_state["inventory"] = inventory
            game_state["powerups_used_count"] = game_state.get("powerups_used_count", 0) + 1
            participant.game_state = game_state
            self.db.commit()

            return {
                "powerup": "second_chance",
                "inventory": inventory,
                "retry_question": {
                    "id": retry_question.id,
                    "question_text": retry_question.question_text,
                    "question_type": retry_question.question_type,
                    "options": shuffled_options,
                    "points": retry_question.points,
                    "attempt": 2,
                },
            }

        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown powerup '{powerup_slug}'.",
            )

    def get_game_status(self, session_code: str, participant_id: int) -> Dict[str, Any]:
        """Fetch current game metrics and powerup inventory."""
        participant, session, quiz = self.get_participant_and_quiz(session_code, participant_id)
        game_state = participant.game_state or init_game_state()

        eligible_missed = self.check_second_chance_eligibility(
            game_state, game_state.get("questions_answered_count", 0)
        )

        return {
            "mode": normalize_quiz_mode(quiz.mode),
            "session_code": session.session_code,
            "participant_id": participant.id,
            "student_name": participant.student_name,
            "streak": game_state.get("streak", 0),
            "peak_streak": game_state.get("peak_streak", 0),
            "inventory": game_state.get("inventory", []),
            "total_powerups_awarded": game_state.get("total_powerups_awarded", 0),
            "max_powerups": MAX_POWERUPS,
            "powerups_used_count": game_state.get("powerups_used_count", 0),
            "retries_count": game_state.get("retries_count", 0),
            "second_chance_ready": (
                "second_chance" in game_state.get("inventory", []) and len(eligible_missed) > 0
            ),
            "missed_questions_count": len(game_state.get("missed_questions", [])),
            "eligible_missed_count": len(eligible_missed),
            "active_multiplier": 2 if game_state.get("active_effects", {}).get("double_surge") else 1,
        }
