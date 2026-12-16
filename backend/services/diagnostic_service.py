"""
Shared Assessment Diagnostic Aggregation & Export Service.

Provides uniform Student-level, Topic-level, and Question-Type-level struggle
analytics (TQM Pareto ordering) plus RFC-4180 CSV and Courier PDF exports across
Classroom (class_test), Learning Mode (learning), and Real CBT (cbt) sessions.
"""

from __future__ import annotations

import csv
import io
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple
from fastapi import HTTPException, Response, status

from backend.services.grading_service import (
    DEFAULT_QUESTION_TOPIC,
    clean_score_value,
    normalize_question_topic,
)
from backend.utils.pdf_export import generate_gradesheet_pdf, paginate_report_blocks

# Proficiency threshold constants (confirmed review rubric)
STRUGGLING_THRESHOLD_PCT = 50.0
PROFICIENT_THRESHOLD_PCT = 75.0

QUESTION_TYPE_LABELS: Dict[str, str] = {
    "mcq": "MCQ",
    "true_false": "True / False",
    "short_answer": "Short Answer",
}


def format_question_type_label(question_type: str) -> str:
    """Return human-readable label for a question type identifier."""
    clean = str(question_type or "").strip().lower()
    return QUESTION_TYPE_LABELS.get(clean, clean.replace("_", " ").title() or "Unknown")


def classify_proficiency_band(accuracy_pct: Optional[float]) -> Tuple[str, str]:
    """
    Map an accuracy percentage to a canonical proficiency band label and CSS key.

    Bands:
    - < 50%    -> ("Struggling", "struggling")
    - 50–74.9% -> ("Developing", "developing")
    - >= 75%   -> ("Proficient", "proficient")
    - None     -> ("Not Attempted", "not_attempted")
    """
    if accuracy_pct is None:
        return "Not Attempted", "not_attempted"
    if accuracy_pct < STRUGGLING_THRESHOLD_PCT:
        return "Struggling", "struggling"
    if accuracy_pct < PROFICIENT_THRESHOLD_PCT:
        return "Developing", "developing"
    return "Proficient", "proficient"


def _compute_group_counts(
    items: List[Dict[str, Any]],
    sub_by_q: Dict[int, Any],
) -> Dict[str, Any]:
    """Evaluate correctness counts for one student across a subset of questions."""
    total = len(items)
    correct = 0
    wrong = 0
    unattempted = 0
    for q in items:
        sub = sub_by_q.get(q["id"])
        if sub is None or sub.is_correct is None:
            unattempted += 1
        elif sub.is_correct == 1:
            correct += 1
        else:
            wrong += 1

    acc_pct = round((correct / total * 100.0), 1) if total > 0 else 0.0
    band, band_key = classify_proficiency_band(acc_pct if total > 0 else None)
    return {
        "correct": correct,
        "wrong": wrong,
        "unattempted": unattempted,
        "total": total,
        "accuracy_pct": acc_pct,
        "band": band,
        "band_key": band_key,
    }


def _aggregate_dimension(
    *,
    questions: List[Dict[str, Any]],
    evaluated_students: List[Dict[str, Any]],
    group_key_fn: Callable[[Dict[str, Any]], str],
    label_fn: Callable[[str], str],
    key_field_name: str,
) -> List[Dict[str, Any]]:
    """
    Shared Pareto aggregator for Question Type and Topic diagnostic dimensions.

    Counts how many evaluated students struggled (< 50% mastery) in each group
    and sorts worst-performing groups first.
    """
    grouped_questions: Dict[str, List[Dict[str, Any]]] = {}
    for q in questions:
        k = group_key_fn(q)
        grouped_questions.setdefault(k, []).append(q)

    total_evaluated = len(evaluated_students)
    rows: List[Dict[str, Any]] = []

    for dim_key, dim_questions in grouped_questions.items():
        q_count = len(dim_questions)
        total_responses = q_count * total_evaluated
        correct_total = 0
        wrong_total = 0
        unattempted_total = 0
        struggling_students: List[str] = []
        developing_count = 0
        proficient_count = 0

        for st in evaluated_students:
            counts = _compute_group_counts(dim_questions, st["_sub_by_q"])
            correct_total += counts["correct"]
            wrong_total += counts["wrong"]
            unattempted_total += counts["unattempted"]

            if counts["band_key"] == "struggling":
                struggling_students.append(st["display_name"])
            elif counts["band_key"] == "developing":
                developing_count += 1
            elif counts["band_key"] == "proficient":
                proficient_count += 1

        struggling_count = len(struggling_students)
        struggling_pct = (
            round((struggling_count / total_evaluated * 100.0), 1)
            if total_evaluated > 0
            else 0.0
        )
        avg_accuracy = (
            round((correct_total / total_responses * 100.0), 1)
            if total_responses > 0
            else 0.0
        )
        band, band_key = classify_proficiency_band(avg_accuracy if total_responses > 0 else None)

        row: Dict[str, Any] = {
            key_field_name: dim_key,
            "label": label_fn(dim_key),
            "question_count": q_count,
            "evaluated_students": total_evaluated,
            "struggling_students_count": struggling_count,
            "struggling_students_pct": struggling_pct,
            "developing_students_count": developing_count,
            "proficient_students_count": proficient_count,
            "struggling_student_names": struggling_students,
            "total_responses": total_responses,
            "correct_count": correct_total,
            "wrong_count": wrong_total,
            "unattempted_count": unattempted_total,
            "missed_count": wrong_total + unattempted_total,
            "average_accuracy_pct": avg_accuracy,
            "band": band,
            "band_key": band_key,
        }
        rows.append(row)

    # Sort Pareto worst-first: lowest average accuracy -> highest struggling student count -> label
    rows.sort(
        key=lambda r: (
            r["average_accuracy_pct"] if total_evaluated > 0 else 101.0,
            -r["struggling_students_count"],
            str(r["label"]).lower(),
        )
    )
    return rows


def build_assessment_diagnostics(
    *,
    session_id: int,
    session_code: str,
    quiz_id: int,
    quiz_title: str,
    quiz_mode: str,
    questions: List[Dict[str, Any]],
    subjects: Iterable[Dict[str, Any]],
    submissions: List[Any],
    results_published: Optional[bool] = None,
) -> Dict[str, Any]:
    """
    Build a unified Assessment Diagnostic Report across Student, Topic, and Question-Type levels.

    `subjects` accepts normalized descriptors with keys:
      - `participant_id`: Optional[int]
      - `display_name`: str
      - `identifier`: str (roll number or student ID)
      - `attempt_status`: str (e.g. 'joined', 'active', 'submitted', 'expired_auto_submitted', 'enrolled')
      - `has_attempted`: bool
      - `disqualified`: bool (optional)
      - `official_score`: Optional[Union[int, float]] (optional pre-computed official score)
    """
    subs_by_part_and_q: Dict[int, Dict[int, Any]] = {}
    for s in submissions:
        subs_by_part_and_q.setdefault(s.participant_id, {})[s.question_id] = s

    # Pre-group questions once so topic and question-type lookups stay O(1)
    topics_map: Dict[str, List[Dict[str, Any]]] = {}
    types_map: Dict[str, List[Dict[str, Any]]] = {}
    for q in questions:
        topic_name = normalize_question_topic(q.get("topic")) or DEFAULT_QUESTION_TOPIC
        q_type = str(q.get("question_type") or "mcq").strip().lower()
        topics_map.setdefault(topic_name, []).append(q)
        types_map.setdefault(q_type, []).append(q)

    max_score = sum(int(q.get("points", 1) or 1) for q in questions)
    total_questions = len(questions)

    student_diagnostics: List[Dict[str, Any]] = []
    evaluated_for_dimensions: List[Dict[str, Any]] = []

    for subj in subjects:
        pid = subj.get("participant_id")
        sub_by_q = subs_by_part_and_q.get(pid, {}) if pid is not None else {}
        has_attempted = bool(subj.get("has_attempted"))
        disqualified = bool(subj.get("disqualified", False))

        if subj.get("official_score") is not None:
            official_score = clean_score_value(subj["official_score"])
        else:
            official_score = clean_score_value(sum(s.points_awarded for s in sub_by_q.values()))

        score_pct = (
            round((float(official_score) / max_score * 100.0), 1)
            if max_score > 0 and has_attempted
            else 0.0
        )

        if not has_attempted:
            band, band_key = classify_proficiency_band(None)
            student_diagnostics.append({
                "participant_id": pid,
                "display_name": subj["display_name"],
                "identifier": subj.get("identifier") or "",
                "attempt_status": subj.get("attempt_status") or "not_started",
                "has_attempted": False,
                "disqualified": disqualified,
                "score": 0,
                "max_score": max_score,
                "score_percentage": 0.0,
                "correct_count": 0,
                "wrong_count": 0,
                "unattempted_count": total_questions,
                "total_questions": total_questions,
                "accuracy_pct": 0.0,
                "band": band,
                "band_key": band_key,
                "needs_attention": False,
                "weak_question_types": [],
                "weak_topics": [],
                "question_type_breakdown": [],
                "topic_breakdown": [],
                "trouble_summary": "Not attempted yet",
            })
            continue

        overall = _compute_group_counts(questions, sub_by_q)

        qtype_breakdown: List[Dict[str, Any]] = []
        weak_qtypes: List[Dict[str, Any]] = []
        for q_type_key, group_qs in sorted(types_map.items(), key=lambda kv: format_question_type_label(kv[0])):
            stats = _compute_group_counts(group_qs, sub_by_q)
            entry = {
                "question_type": q_type_key,
                "label": format_question_type_label(q_type_key),
                **stats,
            }
            qtype_breakdown.append(entry)
            if stats["band_key"] == "struggling":
                weak_qtypes.append(entry)

        topic_breakdown: List[Dict[str, Any]] = []
        weak_topics: List[Dict[str, Any]] = []
        for topic_name, group_qs in sorted(topics_map.items(), key=lambda kv: kv[0].lower()):
            stats = _compute_group_counts(group_qs, sub_by_q)
            entry = {
                "topic": topic_name,
                "label": topic_name,
                **stats,
            }
            topic_breakdown.append(entry)
            if stats["band_key"] == "struggling":
                weak_topics.append(entry)

        weak_qtypes.sort(key=lambda x: (x["accuracy_pct"], -x["total"], x["label"].lower()))
        weak_topics.sort(key=lambda x: (x["accuracy_pct"], -x["total"], x["label"].lower()))
        qtype_breakdown.sort(key=lambda x: (x["accuracy_pct"], x["label"].lower()))
        topic_breakdown.sort(key=lambda x: (x["accuracy_pct"], x["label"].lower()))

        trouble_parts: List[str] = [
            f"{item['label']} ({item['correct']}/{item['total']})" for item in weak_qtypes
        ] + [
            f"Topic: {item['topic']} ({item['correct']}/{item['total']})" for item in weak_topics
        ]
        needs_attention = overall["band_key"] == "struggling" or bool(weak_qtypes or weak_topics)

        row_data = {
            "participant_id": pid,
            "display_name": subj["display_name"],
            "identifier": subj.get("identifier") or "",
            "attempt_status": subj.get("attempt_status") or "submitted",
            "has_attempted": True,
            "disqualified": disqualified,
            "score": official_score,
            "max_score": max_score,
            "score_percentage": score_pct,
            "correct_count": overall["correct"],
            "wrong_count": overall["wrong"],
            "unattempted_count": overall["unattempted"],
            "total_questions": total_questions,
            "accuracy_pct": overall["accuracy_pct"],
            "band": overall["band"],
            "band_key": overall["band_key"],
            "needs_attention": needs_attention,
            "weak_question_types": weak_qtypes,
            "weak_topics": weak_topics,
            "question_type_breakdown": qtype_breakdown,
            "topic_breakdown": topic_breakdown,
            "trouble_summary": ", ".join(trouble_parts) if trouble_parts else "No weak areas (<50%)",
            "_sub_by_q": sub_by_q,
        }
        evaluated_for_dimensions.append(row_data)
        student_diagnostics.append(row_data)

    question_type_diagnostics = _aggregate_dimension(
        questions=questions,
        evaluated_students=evaluated_for_dimensions,
        group_key_fn=lambda q: str(q.get("question_type") or "mcq").strip().lower(),
        label_fn=format_question_type_label,
        key_field_name="question_type",
    )
    topic_diagnostics = _aggregate_dimension(
        questions=questions,
        evaluated_students=evaluated_for_dimensions,
        group_key_fn=lambda q: normalize_question_topic(q.get("topic")) or DEFAULT_QUESTION_TOPIC,
        label_fn=lambda name: name,
        key_field_name="topic",
    )

    # Strip internal lookup map before serialization & sort students (struggling / attention-needed first)
    for row in student_diagnostics:
        row.pop("_sub_by_q", None)

    student_diagnostics.sort(
        key=lambda r: (
            0 if r["has_attempted"] else 1,
            r["accuracy_pct"] if r["has_attempted"] else 101.0,
            0 if r["needs_attention"] else 1,
            str(r["display_name"]).lower(),
        )
    )

    evaluated_count = len(evaluated_for_dimensions)
    struggling_overall_count = sum(
        1 for r in student_diagnostics if r["has_attempted"] and r["band_key"] == "struggling"
    )
    developing_count = sum(
        1 for r in student_diagnostics if r["has_attempted"] and r["band_key"] == "developing"
    )
    proficient_count = sum(
        1 for r in student_diagnostics if r["has_attempted"] and r["band_key"] == "proficient"
    )
    students_with_troubles_count = sum(
        1 for r in student_diagnostics if r["has_attempted"] and r["needs_attention"]
    )
    avg_accuracy = (
        round(
            sum(r["accuracy_pct"] for r in student_diagnostics if r["has_attempted"]) / evaluated_count,
            1,
        )
        if evaluated_count > 0
        else 0.0
    )

    weakest_type = (
        question_type_diagnostics[0]
        if evaluated_count > 0 and question_type_diagnostics
        else None
    )
    weakest_topic = (
        topic_diagnostics[0]
        if evaluated_count > 0 and topic_diagnostics
        else None
    )

    return {
        "session_id": session_id,
        "session_code": session_code,
        "quiz_id": quiz_id,
        "quiz_title": quiz_title,
        "quiz_mode": quiz_mode,
        "results_published": results_published,
        "thresholds": {
            "struggling_below_pct": STRUGGLING_THRESHOLD_PCT,
            "developing_range_pct": [STRUGGLING_THRESHOLD_PCT, PROFICIENT_THRESHOLD_PCT - 0.1],
            "proficient_min_pct": PROFICIENT_THRESHOLD_PCT,
        },
        "summary": {
            "total_roster": len(student_diagnostics),
            "evaluated_students": evaluated_count,
            "not_attempted_students": len(student_diagnostics) - evaluated_count,
            "total_questions": total_questions,
            "max_score": max_score,
            "average_accuracy_pct": avg_accuracy,
            "struggling_overall_count": struggling_overall_count,
            "developing_count": developing_count,
            "proficient_count": proficient_count,
            "students_with_troubles_count": students_with_troubles_count,
            "weakest_question_type": weakest_type,
            "weakest_topic": weakest_topic,
        },
        "question_type_diagnostics": question_type_diagnostics,
        "topic_diagnostics": topic_diagnostics,
        "student_diagnostics": student_diagnostics,
    }


def build_diagnostic_csv(report: Dict[str, Any]) -> Tuple[str, bytes]:
    """Export an Assessment Diagnostic Report to multi-section RFC-4180 CSV."""
    summary = report["summary"]
    buf = io.StringIO()
    writer = csv.writer(buf)

    writer.writerow(["SECTION", "Assessment Diagnostic Report"])
    writer.writerow(["Session Code", report["session_code"]])
    writer.writerow(["Quiz Title", report["quiz_title"]])
    writer.writerow(["Mode", report["quiz_mode"]])
    writer.writerow(["Evaluated Students", summary["evaluated_students"]])
    writer.writerow(["Total Roster", summary["total_roster"]])
    writer.writerow(["Average Accuracy (%)", f"{summary['average_accuracy_pct']}%"])
    writer.writerow(["Students Struggling Overall (<50%)", summary["struggling_overall_count"]])
    writer.writerow(["Students With Trouble Areas (<50% Topic/Type)", summary["students_with_troubles_count"]])
    writer.writerow([])

    writer.writerow(["[QUESTION_TYPE_DIAGNOSTICS]"])
    writer.writerow([
        "Question Type",
        "Questions",
        "Evaluated Students",
        "Struggling Students (<50%)",
        "Struggling %",
        "Correct",
        "Wrong",
        "Unattempted",
        "Average Accuracy %",
        "Band",
        "Struggling Student Names",
    ])
    for row in report["question_type_diagnostics"]:
        writer.writerow([
            row["label"],
            row["question_count"],
            row["evaluated_students"],
            row["struggling_students_count"],
            f"{row['struggling_students_pct']}%",
            row["correct_count"],
            row["wrong_count"],
            row["unattempted_count"],
            f"{row['average_accuracy_pct']}%",
            row["band"],
            "; ".join(row["struggling_student_names"]),
        ])
    writer.writerow([])

    writer.writerow(["[TOPIC_DIAGNOSTICS]"])
    writer.writerow([
        "Topic",
        "Questions",
        "Evaluated Students",
        "Struggling Students (<50%)",
        "Struggling %",
        "Correct",
        "Wrong",
        "Unattempted",
        "Average Accuracy %",
        "Band",
        "Struggling Student Names",
    ])
    for row in report["topic_diagnostics"]:
        writer.writerow([
            row["topic"],
            row["question_count"],
            row["evaluated_students"],
            row["struggling_students_count"],
            f"{row['struggling_students_pct']}%",
            row["correct_count"],
            row["wrong_count"],
            row["unattempted_count"],
            f"{row['average_accuracy_pct']}%",
            row["band"],
            "; ".join(row["struggling_student_names"]),
        ])
    writer.writerow([])

    writer.writerow(["[STUDENT_TROUBLE_MATRIX]"])
    writer.writerow([
        "Student Name",
        "Identifier / Roll No",
        "Attempt Status",
        "Score",
        "Max Score",
        "Correct",
        "Wrong",
        "Unattempted",
        "Mastery Accuracy %",
        "Proficiency Band",
        "Weak Question Types (<50%)",
        "Weak Topics (<50%)",
    ])
    for st in report["student_diagnostics"]:
        weak_types_str = "; ".join(
            f"{t['label']} ({t['correct']}/{t['total']})" for t in st["weak_question_types"]
        )
        weak_topics_str = "; ".join(
            f"{t['topic']} ({t['correct']}/{t['total']})" for t in st["weak_topics"]
        )
        writer.writerow([
            st["display_name"],
            st["identifier"],
            st["attempt_status"],
            st["score"],
            st["max_score"],
            st["correct_count"],
            st["wrong_count"],
            st["unattempted_count"],
            f"{st['accuracy_pct']}%",
            st["band"],
            weak_types_str,
            weak_topics_str,
        ])

    filename = f"diagnostics_{report['session_code']}.csv"
    return filename, buf.getvalue().encode("utf-8")


def _wrap_prefixed_items(prefix: str, items: List[str], *, width: int = 88) -> List[str]:
    """
    Render a list of comma-separated labels with clean hanging indentation so
    every continuation line stays inside the Courier printable column width.
    """
    if not items:
        return []
    indent = " " * len(prefix)
    lines: List[str] = []
    current = prefix
    for idx, token in enumerate(items):
        sep = "" if current == prefix else ", "
        candidate = f"{current}{sep}{token}"
        if len(candidate) <= width or current == prefix:
            current = candidate
        else:
            lines.append(f"{current},")
            current = f"{indent}{token}"
        if idx == len(items) - 1 and current.strip():
            lines.append(current)
    return lines


def build_diagnostic_pdf(report: Dict[str, Any]) -> Tuple[str, bytes]:
    """Generate a printable multi-page Courier PDF Assessment Diagnostic Report."""
    summary = report["summary"]
    doc_title = f"QuizzUp Assessment Diagnostic Report - {report['quiz_title']}"
    subtitle = (
        f"Session: {report['session_code']} | Mode: {report['quiz_mode'].upper()} | "
        f"Evaluated: {summary['evaluated_students']}/{summary['total_roster']} | "
        f"Avg Acc: {summary['average_accuracy_pct']}% | "
        f"Struggling(<50%): {summary['struggling_overall_count']}"
    )
    divider = "=" * 88
    thin_rule = "-" * 88

    intro_blocks: List[List[str]] = [
        [
            doc_title,
            subtitle,
            "Bands: Struggling (<50%) | Developing (50-74%) | Proficient (>=75%)",
            divider,
        ]
    ]

    # Section 1: Question-Type Struggle Summary (Pareto worst-first)
    qtype_block: List[str] = [
        "1. QUESTION-TYPE STRUGGLE BREAKDOWN (WORST-FIRST)",
        f"{'TYPE':<22} {'QS':<4} {'STRUGGLING (<50%)':<22} {'MISSED':<10} {'AVG ACC':<9} {'BAND'}",
        thin_rule,
    ]
    if report["question_type_diagnostics"]:
        for row in report["question_type_diagnostics"]:
            strug = f"{row['struggling_students_count']}/{row['evaluated_students']} ({row['struggling_students_pct']}%)"
            missed = f"{row['missed_count']}/{row['total_responses']}"
            qtype_block.append(
                f"{row['label'][:21]:<22} {str(row['question_count']):<4} "
                f"{strug[:21]:<22} {missed[:9]:<10} "
                f"{str(row['average_accuracy_pct']) + '%':<9} {row['band']}"
            )
    else:
        qtype_block.append("No questions available.")
    qtype_block.append("")
    intro_blocks.append(qtype_block)

    # Section 2: Topic / Concept Struggle Summary (Pareto worst-first)
    topic_block: List[str] = [
        "2. TOPIC / CONCEPT STRUGGLE BREAKDOWN (PARETO WORST-FIRST)",
        f"{'TOPIC / CONCEPT':<26} {'QS':<4} {'STRUGGLING (<50%)':<20} {'MISSED':<10} {'AVG ACC':<9} {'BAND'}",
        thin_rule,
    ]
    if report["topic_diagnostics"]:
        for row in report["topic_diagnostics"]:
            strug = f"{row['struggling_students_count']}/{row['evaluated_students']} ({row['struggling_students_pct']}%)"
            missed = f"{row['missed_count']}/{row['total_responses']}"
            topic_block.append(
                f"{row['topic'][:25]:<26} {str(row['question_count']):<4} "
                f"{strug[:19]:<20} {missed[:9]:<10} "
                f"{str(row['average_accuracy_pct']) + '%':<9} {row['band']}"
            )
    else:
        topic_block.append("No topics available.")
    topic_block.append("")
    intro_blocks.append(topic_block)

    # Section 3: Student Diagnostic Matrix (atomic per-student blocks; repeats header on overflow)
    student_col_header = f"{'STUDENT':<20} {'ID':<12} {'SCORE':<7} {'MASTERY':<8} {'BAND':<14} {'WEAK GAPS'}"
    section3_header = [
        "3. STUDENT DIAGNOSTIC BREAKDOWN (STRUGGLING FIRST)",
        student_col_header,
        thin_rule,
    ]
    continuation_header = [
        "3. STUDENT DIAGNOSTIC BREAKDOWN (CONTINUED)",
        student_col_header,
        thin_rule,
    ]

    student_blocks: List[List[str]] = []
    if not report["student_diagnostics"]:
        student_blocks.append(section3_header + ["No participants recorded for this session."])
    else:
        for idx, st in enumerate(report["student_diagnostics"]):
            blk: List[str] = list(section3_header) if idx == 0 else []
            score_txt = f"{st['score']}/{st['max_score']}" if st["has_attempted"] else "-"
            acc_txt = f"{st['accuracy_pct']}%" if st["has_attempted"] else "-"

            n_types = len(st["weak_question_types"])
            n_topics = len(st["weak_topics"])
            if not st["has_attempted"]:
                gaps_label = "Waiting for submission"
            elif not st["needs_attention"]:
                gaps_label = "None (all >= 50%)"
            else:
                parts: List[str] = []
                if n_types:
                    parts.append(f"{n_types} Type{'s' if n_types != 1 else ''}")
                if n_topics:
                    parts.append(f"{n_topics} Topic{'s' if n_topics != 1 else ''}")
                gaps_label = ", ".join(parts)

            blk.append(
                f"{st['display_name'][:19]:<20} "
                f"{(st['identifier'] or '-')[:11]:<12} "
                f"{score_txt[:6]:<7} "
                f"{acc_txt[:7]:<8} "
                f"{st['band'][:13]:<14} "
                f"{gaps_label}"
            )
            if st["has_attempted"] and (n_types or n_topics):
                if n_types:
                    type_items = [
                        f"{t['label']} ({t['correct']}/{t['total']})"
                        for t in st["weak_question_types"]
                    ]
                    blk.extend(_wrap_prefixed_items("  Types : ", type_items, width=88))
                if n_topics:
                    topic_items = [
                        f"{t['topic']} ({t['correct']}/{t['total']})"
                        for t in st["weak_topics"]
                    ]
                    blk.extend(_wrap_prefixed_items("  Topics: ", topic_items, width=88))
                blk.append("  " + ". " * 42)
            student_blocks.append(blk)

    pages = paginate_report_blocks(
        intro_blocks,
        student_blocks,
        continuation_header=continuation_header,
        lines_per_page=44,
    )
    pdf_bytes = generate_gradesheet_pdf(
        title=doc_title,
        subtitle=subtitle,
        lines=[],
        pages_override=pages,
    )
    filename = f"diagnostics_{report['session_code']}.pdf"
    return filename, pdf_bytes


def export_diagnostic_report(report: Dict[str, Any], fmt: str) -> Tuple[str, str, bytes]:
    """Dispatch diagnostic report export to RFC-4180 CSV or Courier PDF."""
    clean_fmt = (fmt or "").strip().lower()
    if clean_fmt == "csv":
        filename, content = build_diagnostic_csv(report)
        return filename, "text/csv; charset=utf-8", content
    if clean_fmt == "pdf":
        filename, content = build_diagnostic_pdf(report)
        return filename, "application/pdf", content
    raise ValueError("Unsupported diagnostic export format. Choose 'csv' or 'pdf'.")


def diagnostic_export_http_response(report: Dict[str, Any], fmt: str) -> Response:
    """Build a downloadable HTTP attachment Response for a CSV or PDF diagnostic report."""
    try:
        filename, media_type, content = export_diagnostic_report(report, fmt)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

