# Failure Mode and Effects Analysis (FMEA)

**Project:** Online Quiz System (**QuizzUp**) — Quality-Engineered Multi-Tier Anti-Duplicate Architecture  
**Course:** BBAT104 — Fundamentals of Total Quality Management  
**Baseline:** Baseline No. 9 (Quality Goal Implementation)  
**Milestone:** Stage 8+ — Expanded TQM Quality & Security Governance  
**Standard:** AIAG & VDA FMEA Handbook (Design & Process FMEA)  
**Last Updated:** 2026-12-02  

---

## 1. FMEA Methodology & Scoring Criteria

Failure Mode and Effects Analysis (FMEA) is a systematic, proactive quality technique used to identify potential failure modes, evaluate their causes and effects, and prioritize risk mitigations.

### 1.1 Risk Priority Number (RPN) Formula
The critical metric is the **Risk Priority Number (RPN)**:
$$\text{RPN} = \text{Severity } (S) \times \text{Occurrence } (O) \times \text{Detection } (D)$$

### 1.2 Evaluation Scales (1 to 10)

| Rating | Severity ($S$) | Occurrence ($O$) | Detection ($D$) |
| :---: | :--- | :--- | :--- |
| **1** | **None:** No effect on user experience. | **Extremely Rare:** $< 1$ in $100,000$ operations. | **Almost Certain:** Automated unit tests catch $100\%$. |
| **2–3** | **Minor:** Slight customer annoyance; simple retry. | **Low:** Rare intermittent occurrence ($1$ in $10,000$). | **High:** Unit & integration test suites detect early. |
| **4–6** | **Moderate:** Operation fails; requires manual restart. | **Medium:** Occasional occurrence ($1$ in $1,000$). | **Moderate:** Detected during integration or QA phase. |
| **7–8** | **High:** Primary feature blocked; data corruption. | **High:** Frequent occurrence under normal usage. | **Low:** Difficult to catch; requires manual user report. |
| **9–10** | **Catastrophic:** System crash, integrity breach, exam failure. | **Very High:** Almost inevitable without controls. | **Undetectable:** Silently reaches production unlogged. |

---

## 2. Comprehensive FMEA Matrix (14 Failure Modes)

The following table evaluates **14 critical failure modes** across quiz authoring, assessment delivery, Learning Mode powerups, multi-tenant SaaS isolation, commercial quotas, and Real CBT proctoring **before mitigation (Baseline)** and **after implementing the Multi-Tier Anti-Duplicate & Hardening Architecture (Post-Mitigation)**:

| ID | Process Function | Potential Failure Mode | Potential Effect of Failure | Potential Cause of Failure | Pre $S$ | Pre $O$ | Pre $D$ | **Pre RPN** | Implemented Quality Controls (4-Tier Defense) | Post $S$ | Post $O$ | Post $D$ | **Post RPN** | **$\Delta$ RPN Reduction** |
| :---: | :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **FM-01** | Quiz Authoring | Duplicate Quiz Title created (including spacing/case variants) | Redundant quizzes; instructors launch wrong test version; student confusion. | Lack of canonical uniqueness check or binary collation (`DEF-013`). | 6 | 7 | 6 | **252** | **Tier 1:** `COLLATE NOCASE` `UNIQUE(title)`.<br>**Tier 2:** `" ".join(v.split())` whitespace collapse.<br>**Tier 3:** Canonical search-before-add (`409`). | 3 | 1 | 1 | **3** | **$-98.8\%$** |
| **FM-02** | Question Authoring | Duplicate Question Prompt in same quiz | Skewed exam scoring; duplicate questions waste student exam time. | Rapid clicking; copy-paste with extra spacing or casing differences (`DEF-013`). | 6 | 6 | 6 | **216** | **Tier 1:** `UNIQUE(quiz_id, question_text)` (`COLLATE NOCASE`).<br>**Tier 2:** Whitespace collapse.<br>**Tier 3:** Search-before-add in parent quiz. | 3 | 1 | 1 | **3** | **$-98.6\%$** |
| **FM-03** | Session Registration | Duplicate Student Enrollment (Same Roll No.) | One student joins twice from multiple browsers; grade conflicts. | Impatient join retries; multiple active browser tabs (`DEF-014`). | 8 | 8 | 5 | **320** | **Tier 1:** Composite `UNIQUE(session_id, student_identifier)`.<br>**Tier 3:** Pre-join check (`409`).<br>**Tier 4:** Sticky form name recovery. | 4 | 1 | 1 | **4** | **$-98.8\%$** |
| **FM-04** | Assessment Submission | Duplicate Answer Submission | Skewed leaderboard; race condition in score aggregation. | Double-clicking submit during network latency or Back-button replay. | 7 | 8 | 6 | **336** | **Tier 1:** `uq_participant_question` unique constraint.<br>**Tier 3:** Pre-submit guard (`409`).<br>**Tier 4:** Client double-submit lock + confirm modal. | 4 | 1 | 1 | **4** | **$-98.8\%$** |
| **FM-05** | Question Management | Inconsistent MCQ Options / Missing Answer Key | Exam cannot be graded correctly; auto-grader assigns wrong score. | Instructor defines answer not listed among choices; hidden `required` bug (`DEF-004`). | 8 | 6 | 7 | **336** | **Tier 2:** Pydantic validator enforces `correct_answer in options` (`422`); dynamic JS field toggling (`app.js`). | 3 | 1 | 1 | **3** | **$-99.1\%$** |
| **FM-06** | Assessment Delivery | Academic Compromise via Payload Inspection / Adjacent Copying | Students inspect browser network tab for answers or copy adjacent options. | Endpoint leaks `correct_answer`; static option sequence across desks. | 9 | 7 | 8 | **504** | **Data Isolation Tier:** `SessionService.get_questions_for_student` strips `correct_answer` & applies deterministic shuffling (`get_shuffled_options`). | 2 | 1 | 1 | **2** | **$-99.6\%$** |
| **FM-07** | Automated Grading | False Negative on Valid Short Answer / Skipped Item Block | Unfair zero grades from casing/spaces (`python` vs `Python`) or blocked skips (`DEF-017`). | Exact-match string compare; rigid HTML5 `required` on optional answers. | 7 | 8 | 7 | **392** | **Poka-Yoke Grading:** `.strip().casefold()` normalization; HTML5 `required` removed on exam items (blank cleanly yields `0` pts). | 2 | 1 | 1 | **2** | **$-99.5\%$** |
| **FM-08** | System Admin | Accidental Deletion of Live Quiz / Questions | Total loss of active session data and completed student submissions. | Accidental single-click on delete button without warning. | 9 | 6 | 5 | **270** | **Tier 4 (Poka-Yoke):** Confirmation modal (`data-confirm`) requires secondary confirmation; SQL cascades prevent orphans. | 3 | 1 | 2 | **6** | **$-97.8\%$** |
| **FM-09** | Multi-Tenancy & Auth Cache | Cross-Instructor Quiz Leak, Stat Drift, or Logout bfcache Leak | Wrong instructor edits/deletes peer quizzes (`DEF-011`); stats diverge (`DEF-012`); Back button shows prior user (`DEF-020`). | Global unbounded queries; fragmented stats logic; missing `Cache-Control: no-store`. | 8 | 7 | 6 | **336** | **Tenant & Cache Guards:** `Quiz.creator_id` FK & `403` ownership checks; `get_instructor_stats()` SSOT; HTTP `no-store` anti-bfcache middleware; CSP Level 3 JS. | 3 | 1 | 1 | **3** | **$-99.1\%$** |
| **FM-10** | Session Lifecycle & Learning Engine | Late Submission After Close or Learning Mode Score Inflation | Students submit after deadline (`DEF-016`); duplicate powerup/retry spam breaks `uq_participant_question` (`DEF-019`). | Missing `status == 'active'` gate; uncapped retries or draw-with-replacement drops. | 8 | 6 | 6 | **288** | **State & USL Guards:** Server `session.status != 'active'` rejection + `/join?ended=` eviction; `MAX_POWERUPS = 3` cap; draw-without-replacement; 3-Q cooldown; in-place SQL `UPDATE`. | 3 | 1 | 1 | **3** | **$-99.0\%$** |
| **FM-11** | SaaS Multi-Tenancy & Invites | Cross-Organization Data Access & Duplicate Institute / Invite Rows | Staff views peer org exams; duplicate institute records split rosters; resend invite inserts dup rows. | Global `quizzes.title` index; unbounded invite inserts; unvalidated org switcher. | 8 | 7 | 6 | **336** | **Q06 SaaS Isolation:** Canonical `institutions` deduplication (excluding consumer domains), `UNIQUE(institution_id, email)` token rotation, `UNIQUE(institution_id, title)` via `func.lower()`, HMAC-bound workspace switcher & RBAC (`403`). | 3 | 1 | 1 | **3** | **$-99.1\%$** |
| **FM-12** | CBT Roster & Exam Paper Integrity | Paper Tampering Mid-Exam or Duplicate CSV Candidate Imports | Scheduled CBT questions change between examinees; duplicate roll numbers corrupt hall tickets. | Missing lock check on `QuestionService`/`QuizService`; direct CSV commit without pre-validation. | 9 | 6 | 6 | **324** | **Paper Lock & CSV Q06:** Automatic `paper_locked=True` rejecting edits (`409`); pre-commit CSV dry-run validator + composite `uq_cbt_session_user` / `uq_cbt_session_roll` + unique Admit Codes. | 3 | 1 | 1 | **3** | **$-99.1\%$** |
| **FM-13** | CBT Runner Timer, Resume & Results | Client Clock Spoofing, Disconnect Answer Loss, or Premature Score Leak | Candidate gets extra time on reload; lost drafts on reconnect; answer keys leak before verification. | Client-only JS timer; missing draft buffer; auto-redirecting CBT to instant scorecard. | 9 | 7 | 7 | **441** | **UTC Timer & Delayed Release:** Server `min(server_deadline_utc, scheduled_end_utc)` + `5s` grace cutoff; `cbt_responses` Q06 `UPSERT` (`uq_cbt_participant_question`); concealed submission receipt until `results_published=True` (`403` prior). | 3 | 1 | 1 | **3** | **$-99.3\%$** |
| **FM-14** | Billing Webhooks, Proctoring & DB Portability | Webhook Replay Plan Escalation or PostgreSQL `NOCASE` Migration Failure | Payment replay re-triggers billing; unverified tenant runs CBT; PostgreSQL rejects SQLite `NOCASE`. | Missing webhook idempotency key; two-key KYB gap; SQLite-specific column collation. | 8 | 6 | 7 | **336** | **Two-Key & PG Parity:** Unique `audit_logs.idempotency_key`; KYB + `allow_cbt_mode` two-key gate; rate limiting (`429`); strict CSP + `SECRET_KEY` startup guard; dialect-safe `func.lower()` indexes. | 3 | 1 | 1 | **3** | **$-99.1\%$** |

---

## 3. Quantitative Risk Reduction Analysis

### 3.1 RPN Summary Comparison

```
Baseline Total RPN (14 Failure Modes):  4,687
Post-Mitigation Total RPN:                 45
=====================================================
Overall Risk Reduction:                 99.04%
Average Pre-RPN:                        334.8
Average Post-RPN:                         3.2
```

```mermaid
xychart-beta
    title "Failure Mode Risk Priority Number (RPN) Comparison"
    x-axis ["FM-01", "FM-02", "FM-03", "FM-04", "FM-05", "FM-06", "FM-07", "FM-08", "FM-09", "FM-10", "FM-11", "FM-12", "FM-13", "FM-14"]
    y-axis "Risk Priority Number (RPN)" 0 --> 550
    bar [252, 216, 320, 336, 336, 504, 392, 270, 336, 288, 336, 324, 441, 336]
    bar [3, 3, 4, 4, 3, 2, 2, 6, 3, 3, 3, 3, 3, 3]
```

### 3.2 Key Quality Engineering Findings

1. **Highest Initial Risk Mode (`FM-06` — Answer Key Leakage & Copying):**
   - **Pre-RPN = 504:** Severe academic integrity impact ($S=9$) combined with high stealth ($D=8$).
   - **Post-RPN = 2:** Mitigated via strict answer omission and deterministic option shuffling in `SessionService.get_questions_for_student()`, verified by `test_get_session_questions_omits_answers` and `test_deterministic_option_shuffling`.
2. **Highest Concurrency & Privacy Risk Modes (`FM-04`, `FM-09` — Pre-RPN = 336 each):**
   - Duplicate submissions (`FM-04`) reduced **$-98.8\%$** (`336` $\rightarrow$ `4`) via 4-tier submission locks.
   - Multi-instructor isolation and post-logout bfcache leakage (`FM-09`) reduced **$-99.1\%$** (`336` $\rightarrow$ `3`) via `creator_id` tenant scoping, `get_instructor_stats()` SSOT, and `Cache-Control: no-store` middleware (`DEF-011`, `DEF-012`, `DEF-020`).
3. **Session & Powerup Governance (`FM-10` — Pre-RPN = 288):**
   - Mitigated **$-99.0\%$** (`288` $\rightarrow$ `3`) through closed-session eviction (`DEF-016`), distinct powerup bag drops (`DEF-019`), `MAX_POWERUPS = 3` cap, 3-question cooldowns, and in-place SQL updates preserving zero duplicate rows.
