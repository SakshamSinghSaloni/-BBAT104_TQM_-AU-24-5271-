# Scope Definition

**Project:** Online Quiz System — Q06: Reduce Duplicate Entries  
**Version:** 2.0 | **Date:** 2026-11-20  
**Course:** BBAT104 — Fundamentals of Total Quality Management  
**Architecture:** Unified Web Platform (FastAPI + Jinja2 + SQLAlchemy 2.0 ORM + Alembic)  

---

## 1. Review 1 Deliverables (10 marks)

| Deliverable | Description | Status |
|-------------|------------|:------:|
| GitHub repository | Public repository `BBAT104_TQM_[AU-24-5271]` initialized with structured layout | ✅ Complete |
| System Architecture Flowchart | Mermaid diagram showing client-server architecture, layers, and communication | ✅ Complete |
| SRS Document | Functional and non-functional requirements with IDs, acceptance criteria, traceability | ✅ Complete |
| Scope Definition | This document — clear boundaries for each review phase | ✅ Complete |

---

## 2. Review 2 Deliverables (15 marks)

### 2.1 Base CRUD Modules

| Module | Operations | Entities |
|--------|-----------|----------|
| User Authentication | Register, Login, Session Management, Profile Hardening | User |
| Quiz Management | Create, Read (list + detail), Update, Delete | Quiz |
| Question Management | Create, Read (list + detail), Update, Delete | Question |

**Implementation scope:**
- Backend REST API endpoints (FastAPI) for all CRUD operations.
- Service layer with business logic and multi-tier Q06 validation.
- Repository layer with SQLAlchemy 2.0 ORM queries and transaction handling.
- PostgreSQL / SQLite database with schema, constraints, cascading foreign keys, and Alembic migrations.
- Unified Web Application (FastAPI + Jinja2 SSR + Vanilla JS/CSS) providing a complete, zero-install interface for both Instructors and Students (per Kaizen Cycle 2 / ADR-003).

### 2.2 Q06 Quality Goal Features (4 features)

| # | Feature | Scope |
|---|---------|-------|
| 1 | **Unique ID Constraints** | Database-level PRIMARY KEY, UNIQUE constraints, and composite unique keys preventing duplicate records (`uq_quiz_question_text`, `uq_session_participant`, `uq_participant_question`) |
| 2 | **Pre-add Validation** | Server-side validation of all required fields, data types, whitespace trimming, and acceptable ranges before any INSERT via Pydantic models |
| 3 | **Search Before Add** | Service-layer duplicate-detection queries before creating records; documented duplicate definitions per entity with HTTP 409 Conflict early exits |
| 4 | **Confirmation Dialogs** | Accessible Poka-Yoke modal prompts before delete operations, session terminations, and final test submissions |

### 2.3 Architectural Evolution (Kaizen Cycle 2 Pivot)

Under Kaizen Cycle 2 and ADR-003, the architecture transitioned from an isolated desktop GUI (PySide6) to a **Unified Zero-Install Web Platform** (FastAPI + Jinja2):
- **Instructor Portal:** Authenticated session-cookie dashboard for quiz authoring, live room launch, and real-time student leaderboard monitoring.
- **Student Portal:** Ephemeral PIN-based test taking requiring zero installation or pre-registration, protected by single-submission guards and automatic grading.

---

## 3. Advanced Review Deliverables

### Review 3: FMEA & Risk Audit (15 marks)

| Deliverable | Description | Status |
|-------------|------------|:------:|
| AIAG/VDA FMEA Matrix | 10 failure modes analyzed; 98.97% aggregate RPN reduction documented | ✅ Complete |
| SIPOC Process Flowcharts | High-level and detailed SIPOC swimlanes across all quiz workflows | ✅ Complete |
| Voice of Stakeholder & CTQ Flowdown | Systematic translation of stakeholder needs to engineering CTQs | ✅ Complete |
| Empirical Defect Register | IEEE 829 / ISO 9001 logging with 5-Why root cause analysis | ✅ Complete |

### Review 4: SQC & Continuous Improvement (15 marks)

| Deliverable | Description | Status |
|-------------|------------|:------:|
| Pareto Analysis (80/20) | Identification of Vital Few root-cause categories (62.5% impact) | ✅ Complete |
| Ishikawa Fishbone Diagram | 6M cause-and-effect analysis with 300 DPI publication chart | ✅ Complete |
| Deming PDCA Improvement Cycle | 4 evolutionary Kaizen cycles detailing progressive quality hardening | ✅ Complete |
| Automated QA Suite | 66 automated tests + 13 manual test cases (100% passing) | ✅ Complete |

### Final Demonstration & Viva (10 marks)

| Deliverable | Description | Status |
|-------------|------------|:------:|
| Live Software Demonstration | Zero-install web execution for instructor authoring and student assessment | ✅ Ready |
| Bug-Handling & Poka-Yoke Defense | Live demonstration of HTTP 409 rejection and submission locks | ✅ Ready |
| Oral Viva on TQM Tool Selections | Defense of FMEA, Pareto, Fishbone, and Deming PDCA methodologies | ✅ Ready |

### Documentation & Repository Health (5 marks)

| Deliverable | Description | Status |
|-------------|------------|:------:|
| Comprehensive README | Visual architecture, workflow galleries, and quickstart guide | ✅ Complete |
| High-Resolution Screenshots | 12 standardized 1280×800 UI evidence captures in `screenshots/` | ✅ Complete |
| End-User Manual | Comprehensive manual for instructors and students (`docs/user-manual.md`) | ✅ Complete |
| Commit History & Traceability | $\ge 40$ structured, conventional commits with clear audit trails | ✅ Complete |

---

## 4. Out of Scope

The following items are explicitly **out of scope** for this academic project:

| Item | Reason |
|------|--------|
| Native Mobile Applications | Responsive web interface functions on all standard browsers/viewports; standalone iOS/Android native binaries are not required |
| Hardware Video Proctoring / Biometrics | Beyond assignment scope; focus is on relational and operational duplicate prevention (Q06) |
| Payment or Commercial Billing | Not applicable to educational quality assessment |
| Third-Party LMS Enterprise SSO (LTI / SAML) | Lightweight hybrid authentication (salted bcrypt session cookies + ephemeral PINs) satisfies requirements |
| Complex Multi-Tenant Organizational Roles | Role segregation is scoped to Instructor and Student roles |
| Distributed Message Brokers / Distributed Cache | Single-node async FastAPI + SQLite/PostgreSQL fully meets latency requirements ($< 200\text{ ms}$) without unnecessary infrastructure bloat |

---

## 5. Duplicate Definition per Entity

This section documents what constitutes a "duplicate" for each entity, supporting the Q06 Search Before Add feature.

| Entity | Duplicate Condition | Enforcement Mechanism |
|--------|-------------------|----------------------|
| **User** | Identical email address (case-insensitive, trimmed). | Database UNIQUE constraint (`ix_users_email`) + Service-layer Search Before Add (HTTP 409 Conflict) |
| **Quiz** | Identical quiz title (case-insensitive, trimmed). Duplicate quiz titles are blocked to preserve data integrity. | Database UNIQUE constraint (`ix_quizzes_title`) + Service-layer Search Before Add (HTTP 409 Conflict) |
| **Question** | Same `quiz_id` + identical `question_text`. Questions with same text in different quizzes are allowed. | Database Composite UNIQUE constraint (`uq_quiz_question_text`) + Service-layer check |
| **Session** | Same `session_code` (must be globally unique). Same quiz can have multiple active/archived sessions. | Database UNIQUE constraint (`ix_sessions_session_code`) + Cryptographic generation |
| **Participant** | Same `session_id` + `student_identifier`. A student can participate in multiple different sessions. | Database Composite UNIQUE constraint (`uq_session_participant`) + Service-layer pre-join check |
| **Submission** | Same `participant_id` + `question_id`. Exactly one answer per question per participant. | Database Composite UNIQUE constraint (`uq_participant_question`) + Service-layer check |
