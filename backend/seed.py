"""
Seed script to populate initial sample data for demonstration and interactive testing.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from backend.database import SessionLocal, init_db
from backend.db_models import (
    CBTExamConfig,
    CBTRegistration,
    Institution,
    InstitutionMembership,
    Question,
    Quiz,
    Session,
    User,
)
from backend.repositories.institution_repo import InstitutionRepository
from backend.repositories.subscription_repo import SubscriptionRepository
from backend.services.auth_service import hash_password
from backend.services.super_admin_service import ensure_super_admin


def _ensure_user(
    db, *, email: str, name: str, password: str, role: str = "teacher"
) -> User:
    clean_email = email.strip().lower()
    user = db.query(User).filter(User.email == clean_email).first()
    if not user:
        user = User(
            email=clean_email,
            password_hash=hash_password(password),
            name=name,
            role=role,
            platform_role="user",
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    else:
        user.name = name
        user.password_hash = hash_password(password)
        db.commit()
    return user


def _ensure_membership(
    db, *, user_id: int, institution_id: int, role: str
) -> InstitutionMembership:
    inst_repo = InstitutionRepository(db)
    existing = inst_repo.get_membership(user_id, institution_id)
    if existing:
        if existing.role != role or existing.status != "active":
            return inst_repo.update_membership(existing, role=role, status="active")
        return existing
    return inst_repo.create_membership(
        user_id=user_id,
        institution_id=institution_id,
        role=role,
        status="active",
    )


def seed_v3_demo(db) -> None:
    """Populate idempotent multi-role SaaS & Real CBT demo state for Review walkthroughs."""
    now_dt = datetime.now(timezone.utc)
    now = now_dt.isoformat()

    # 1. Platform Super Admin
    ensure_super_admin(
        db,
        email="superadmin@quizzup.io",
        name="Platform Super Admin",
        password="supersecret123",
    )

    # 2. KYB-Verified Institution on Institutional Pro plan
    inst_repo = InstitutionRepository(db)
    sub_repo = SubscriptionRepository(db)
    inst = inst_repo.get_by_canonical_name("apex engineering university")
    if not inst:
        inst = inst_repo.create_institution(
            name="Apex Engineering University",
            canonical_name="apex engineering university",
            slug="apex-engineering-university",
            inst_type="university",
            official_domain="apex.edu",
            join_code="APEX2026",
            verification_status="verified",
        )
    else:
        inst.verification_status = "verified"
        inst.join_code = inst.join_code or "APEX2026"
        inst.updated_at = now
        db.commit()

    pro_plan = sub_repo.get_plan_by_code("institutional_pro")
    assert pro_plan is not None
    sub_repo.upsert_subscription(
        institution_id=inst.id,
        plan_id=pro_plan.id,
        status="active",
        starts_at=now,
        ends_at=(now_dt + timedelta(days=90)).isoformat(),
    )

    # 3. Institution Staff (Admin, Exam Controller, Proctor)
    admin_user = _ensure_user(
        db, email="admin@apex.edu", name="Dr. Elena Vance", password="password123"
    )
    controller_user = _ensure_user(
        db, email="controller@apex.edu", name="Prof. Rajesh Nair", password="password123"
    )
    proctor_user = _ensure_user(
        db, email="proctor@apex.edu", name="Ms. Priya Sharma", password="password123"
    )
    _ensure_membership(
        db, user_id=admin_user.id, institution_id=inst.id, role="institution_admin"
    )
    _ensure_membership(
        db, user_id=controller_user.id, institution_id=inst.id, role="exam_controller"
    )
    _ensure_membership(
        db, user_id=proctor_user.id, institution_id=inst.id, role="proctor"
    )

    # 4. Learning Mode Quiz + Active Room LRN101 (4 Qs to showcase 3-streak & Spaced Second Chance)
    learning_quiz = (
        db.query(Quiz)
        .filter(
            Quiz.institution_id == inst.id,
            Quiz.title == "Kaizen & Statistical Quality Drill",
        )
        .first()
    )
    if not learning_quiz:
        learning_quiz = Quiz(
            title="Kaizen & Statistical Quality Drill",
            description="Interactive Learning Mode drill featuring streaks, powerups, and spaced retrieval.",
            mode="learning",
            institution_id=inst.id,
            creator_id=admin_user.id,
            created_at=now,
            updated_at=now,
        )
        db.add(learning_quiz)
        db.commit()
        db.refresh(learning_quiz)

        lrn_questions = [
            Question(
                quiz_id=learning_quiz.id,
                question_text="Which TQM tool identifies the vital 20% of causes driving 80% of defects?",
                question_type="mcq",
                topic="Pareto & Root Cause",
                options_json=json.dumps(["Pareto Chart", "Gantt Chart", "Scatter Matrix", "PERT Network"]),
                correct_answer="Pareto Chart",
                points=2,
                order_index=1,
                created_at=now,
            ),
            Question(
                quiz_id=learning_quiz.id,
                question_text="Poka-Yoke refers to mistake-proofing mechanisms that prevent human errors before persistence.",
                question_type="true_false",
                topic="Mistake-Proofing (Poka-Yoke)",
                options_json=json.dumps(["True", "False"]),
                correct_answer="True",
                points=2,
                order_index=2,
                created_at=now,
            ),
            Question(
                quiz_id=learning_quiz.id,
                question_text="What does RPN stand for in Failure Mode and Effects Analysis?",
                question_type="mcq",
                topic="FMEA & Risk Analysis",
                options_json=json.dumps([
                    "Risk Priority Number",
                    "Root Process Node",
                    "Reliability Performance Norm",
                    "Regression Probability Net",
                ]),
                correct_answer="Risk Priority Number",
                points=2,
                order_index=3,
                created_at=now,
            ),
            Question(
                quiz_id=learning_quiz.id,
                question_text="Which 4-step iterative cycle is known as the Deming continuous improvement loop?",
                question_type="short_answer",
                topic="PDCA & Continuous Improvement",
                options_json=None,
                correct_answer="PDCA",
                accepted_answers_json=json.dumps(["PDCA", "Plan-Do-Check-Act", "Plan Do Check Act", "Deming Cycle"]),
                points=2,
                order_index=4,
                created_at=now,
            ),
        ]
        db.add_all(lrn_questions)
        db.commit()
    else:
        lrn_topic_map = {
            1: "Pareto & Root Cause",
            2: "Mistake-Proofing (Poka-Yoke)",
            3: "FMEA & Risk Analysis",
            4: "PDCA & Continuous Improvement",
        }
        changed = False
        for q in db.query(Question).filter(Question.quiz_id == learning_quiz.id).all():
            if not q.topic and q.order_index in lrn_topic_map:
                q.topic = lrn_topic_map[q.order_index]
                changed = True
            if q.correct_answer == "PDCA" and not q.accepted_answers_json:
                q.accepted_answers_json = json.dumps(["PDCA", "Plan-Do-Check-Act", "Plan Do Check Act", "Deming Cycle"])
                changed = True
        if changed:
            db.commit()

    lrn_session = db.query(Session).filter(Session.session_code == "LRN101").first()
    if not lrn_session:
        lrn_session = Session(
            quiz_id=learning_quiz.id,
            session_code="LRN101",
            status="active",
            started_at=now,
        )
        db.add(lrn_session)
        db.commit()
    else:
        lrn_session.status = "active"
        lrn_session.ended_at = None
        db.commit()

    # 5. Scheduled Real CBT Exam CBT101 with Verified Candidates & Admit Codes
    cbt_quiz = (
        db.query(Quiz)
        .filter(
            Quiz.institution_id == inst.id,
            Quiz.title == "BBAT104 Comprehensive CBT Examination",
        )
        .first()
    )
    if not cbt_quiz:
        cbt_quiz = Quiz(
            title="BBAT104 Comprehensive CBT Examination",
            description="Scheduled Real CBT assessment with negative marking, NTA 5-state palette, and live browser proctoring.",
            mode="cbt",
            institution_id=inst.id,
            creator_id=controller_user.id,
            created_at=now,
            updated_at=now,
        )
        db.add(cbt_quiz)
        db.commit()
        db.refresh(cbt_quiz)

        cbt_questions = [
            Question(
                quiz_id=cbt_quiz.id,
                question_text="In AIAG/VDA FMEA, how is the Risk Priority Number (RPN) calculated?",
                question_type="mcq",
                topic="FMEA & Risk Analysis",
                options_json=json.dumps([
                    "Severity x Occurrence x Detection",
                    "Severity + Occurrence + Detection",
                    "Frequency x Cost x Duration",
                    "Defect Rate / Sample Size",
                ]),
                correct_answer="Severity x Occurrence x Detection",
                points=4,
                order_index=1,
                created_at=now,
            ),
            Question(
                quiz_id=cbt_quiz.id,
                question_text="Which Quality Goal Q06 defense checks for existing canonical titles before database insertion?",
                question_type="mcq",
                topic="Quality Goals (Q06)",
                options_json=json.dumps([
                    "Search-Before-Add (HTTP 409)",
                    "Lazy Client Polling",
                    "CSS Contrast Normalization",
                    "Static Asset Caching",
                ]),
                correct_answer="Search-Before-Add (HTTP 409)",
                points=4,
                order_index=2,
                created_at=now,
            ),
            Question(
                quiz_id=cbt_quiz.id,
                question_text="A House of Quality (HOQ) links stakeholder WHATs to engineering HOWs using a relationship matrix and correlation roof.",
                question_type="true_false",
                topic="House of Quality (HOQ)",
                options_json=json.dumps(["True", "False"]),
                correct_answer="True",
                points=2,
                order_index=3,
                created_at=now,
            ),
            Question(
                quiz_id=cbt_quiz.id,
                question_text="Name the diagram that categorizes root causes across the 6Ms (Man, Machine, Method, Material, Measurement, Milieu).",
                question_type="short_answer",
                topic="Pareto & Root Cause",
                options_json=None,
                correct_answer="Ishikawa",
                accepted_answers_json=json.dumps([
                    "Ishikawa",
                    "Fishbone",
                    "Fishbone Diagram",
                    "Ishikawa Diagram",
                    "Cause and Effect",
                ]),
                points=2,
                order_index=4,
                created_at=now,
            ),
        ]
        db.add_all(cbt_questions)
        db.commit()
    else:
        cbt_topic_map = {
            1: "FMEA & Risk Analysis",
            2: "Quality Goals (Q06)",
            3: "House of Quality (HOQ)",
            4: "Pareto & Root Cause",
        }
        changed = False
        for q in db.query(Question).filter(Question.quiz_id == cbt_quiz.id).all():
            if not q.topic and q.order_index in cbt_topic_map:
                q.topic = cbt_topic_map[q.order_index]
                changed = True
            if q.correct_answer == "Ishikawa" and not q.accepted_answers_json:
                q.accepted_answers_json = json.dumps([
                    "Ishikawa",
                    "Fishbone",
                    "Fishbone Diagram",
                    "Ishikawa Diagram",
                    "Cause and Effect",
                ])
                changed = True
        if changed:
            db.commit()

    cbt_session = db.query(Session).filter(Session.session_code == "CBT101").first()
    start_utc = (now_dt - timedelta(minutes=5)).isoformat()
    end_utc = (now_dt + timedelta(days=30)).isoformat()
    if not cbt_session:
        cbt_session = Session(
            quiz_id=cbt_quiz.id,
            session_code="CBT101",
            status="scheduled",
            started_at=now,
        )
        db.add(cbt_session)
        db.flush()
        cfg = CBTExamConfig(
            session_id=cbt_session.id,
            scheduled_start_utc=start_utc,
            scheduled_end_utc=end_utc,
            duration_minutes=45,
            late_join_cutoff_minutes=43200,
            negative_marking_ratio=0.25,
            paper_locked=True,
            open_registration_enabled=True,
            results_published=False,
            approved_by_controller_id=controller_user.id,
            created_at=now,
            updated_at=now,
        )
        db.add(cfg)
        db.commit()
        db.refresh(cbt_session)
    else:
        cbt_session.status = "scheduled"
        cbt_session.ended_at = None
        cfg = db.query(CBTExamConfig).filter(CBTExamConfig.session_id == cbt_session.id).first()
        if cfg:
            cfg.scheduled_start_utc = start_utc
            cfg.scheduled_end_utc = end_utc
            cfg.late_join_cutoff_minutes = 43200
            cfg.paper_locked = True
            cfg.updated_at = now
        db.commit()

    demo_candidates = [
        ("AU-24-5271", "Saksham Singh Saloni", "saksham@apex.edu", "ADM-CBT101-5271"),
        ("AU-24-5272", "Riya Mehta", "riya@apex.edu", "ADM-CBT101-5272"),
        ("AU-24-5273", "Arjun Kapoor", "arjun@apex.edu", "ADM-CBT101-5273"),
    ]
    for roll_no, cand_name, cand_email, admit_code in demo_candidates:
        cand_user = _ensure_user(
            db, email=cand_email, name=cand_name, password="password123", role="cbt_candidate"
        )
        _ensure_membership(
            db, user_id=cand_user.id, institution_id=inst.id, role="cbt_candidate"
        )
        existing_reg = (
            db.query(CBTRegistration)
            .filter(
                CBTRegistration.session_id == cbt_session.id,
                CBTRegistration.roll_number == roll_no,
            )
            .first()
        )
        if not existing_reg:
            reg = CBTRegistration(
                session_id=cbt_session.id,
                institution_id=inst.id,
                user_id=cand_user.id,
                roll_number=roll_no,
                admit_code=admit_code,
                eligibility_status="enrolled",
                created_at=now,
                updated_at=now,
            )
            db.add(reg)
            db.commit()

    print("v3.0 Demo Environment ready:")
    print("  Super Admin       : superadmin@quizzup.io / supersecret123")
    print("  Institution Admin : admin@apex.edu / password123 (Apex Engineering University)")
    print("  Exam Controller   : controller@apex.edu / password123")
    print("  Proctor           : proctor@apex.edu / password123")
    print("  Learning PIN      : LRN101 (/join)")
    print("  Real CBT Check-In : Session CBT101 | Admit Codes ADM-CBT101-5271..5273 (/cbt/checkin)")


def seed(include_v3_demo: bool = False):
    init_db()
    db = SessionLocal()
    try:
        SubscriptionRepository(db).ensure_default_plans()

        # 1. Create Demo Teacher + Solo Workspace if not exists
        from backend.services.institution_service import InstitutionService

        teacher = _ensure_user(
            db,
            email="teacher@university.edu",
            name="Prof. Alex Smith",
            password="password123",
            role="teacher",
        )
        print("Demo teacher ready: teacher@university.edu / password123")

        demo_inst, _ = InstitutionService(db).provision_solo_workspace(teacher)

        # 2. Create Demo Quiz if not exists
        quiz = db.query(Quiz).filter(Quiz.title == "TQM Quality Fundamentals Midterm").first()
        now = datetime.now(timezone.utc).isoformat()
        if not quiz:
            quiz = Quiz(
                title="TQM Quality Fundamentals Midterm",
                description="Assessment on Total Quality Management, continuous improvement, and quality engineering.",
                mode="class_test",
                institution_id=demo_inst.id,
                creator_id=teacher.id,
                created_at=now,
                updated_at=now,
            )
            db.add(quiz)
            db.commit()
            db.refresh(quiz)

            # Add Questions
            q1 = Question(
                quiz_id=quiz.id,
                question_text="What does TQM stand for?",
                question_type="mcq",
                topic="TQM Fundamentals",
                options_json=json.dumps([
                    "Total Quality Management",
                    "Technical Quantity Measurement",
                    "Team Quality Matrix",
                    "Total Quantity Method",
                ]),
                correct_answer="Total Quality Management",
                points=1,
                order_index=1,
                created_at=now,
            )
            q2 = Question(
                quiz_id=quiz.id,
                question_text="Relational database unique constraints eliminate duplicate records at the storage level.",
                question_type="true_false",
                topic="Quality Goals (Q06)",
                options_json=json.dumps(["True", "False"]),
                correct_answer="True",
                points=1,
                order_index=2,
                created_at=now,
            )
            q3 = Question(
                quiz_id=quiz.id,
                question_text="Which country originated the Kaizen continuous improvement philosophy?",
                question_type="short_answer",
                topic="PDCA & Continuous Improvement",
                options_json=None,
                correct_answer="Japan",
                points=2,
                order_index=3,
                created_at=now,
            )
            db.add_all([q1, q2, q3])
            db.commit()
            print("Created sample quiz with 3 questions.")

            # Create an active demo session
            demo_session = Session(
                quiz_id=quiz.id,
                session_code="TQM101",
                status="active",
                started_at=now,
            )
            db.add(demo_session)
            db.commit()
            print("Created active session: Code 'TQM101'")
        else:
            quiz.description = "Assessment on Total Quality Management, continuous improvement, and quality engineering."
            tqm_topic_map = {
                1: "TQM Fundamentals",
                2: "Quality Goals (Q06)",
                3: "PDCA & Continuous Improvement",
            }
            for q in db.query(Question).filter(Question.quiz_id == quiz.id).all():
                if q.order_index == 2:
                    q.question_text = "Relational database unique constraints eliminate duplicate records at the storage level."
                if not q.topic and q.order_index in tqm_topic_map:
                    q.topic = tqm_topic_map[q.order_index]
            tqm_sess = db.query(Session).filter(Session.session_code == "TQM101").first()
            if tqm_sess:
                tqm_sess.status = "active"
                tqm_sess.ended_at = None
            else:
                db.add(
                    Session(
                        quiz_id=quiz.id,
                        session_code="TQM101",
                        status="active",
                        started_at=now,
                    )
                )
            db.commit()
            print("Quiz and active session 'TQM101' ready.")

        if include_v3_demo:
            seed_v3_demo(db)

    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed QuizzUp database with baseline and optional v3.0 demo data.")
    parser.add_argument(
        "--demo-v3",
        action="store_true",
        help="Also provision Super Admin, KYB-verified institution, Learning PIN LRN101, and scheduled Real CBT CBT101.",
    )
    args = parser.parse_args()
    seed(include_v3_demo=args.demo_v3)
