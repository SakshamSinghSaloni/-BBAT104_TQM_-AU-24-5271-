# Deming Plan-Do-Check-Act (PDCA) Continuous Improvement Cycle

**Project:** Online Quiz System (**QuizzUp**) — Quality-Engineered Multi-Tier Anti-Duplicate Architecture  
**Course:** BBAT104 — Fundamentals of Total Quality Management  
**Candidate:** Saksham Singh Saloni (Roll No: AU-24-5271)  
**Baseline:** Baseline No. 9 (Quality Goal Implementation: Q06 Reduce Duplicate Entries)  
**Standard:** ISO 9001:2015 Clause 0.3.2 (PDCA Cycle) & ISO 9004:2018  
**Version:** 3.1 (Synchronized with Multi-Tenant SaaS, INR Billing, Entitlements, Real CBT, Multi-Answer Short Answer, Diagnostic Reports, 18-Mode FMEA, HOQ & 152-Test Suite)  
**Last Updated:** 2026-12-16  

---

## 1. The Evolutionary Deming PDCA Framework

The **Plan-Do-Check-Act (PDCA)** cycle establishes an iterative spiral of continuous improvement (**Kaizen**), where each cycle's verified "Act" phase standardizes improvements into the operational baseline for the next cycle. Across this project, quality engineering evolved through **5 sequential Kaizen cycles**:

```mermaid
flowchart TD
    subgraph C1["Cycle 1: Persistence & Relational Integrity (Stages 1–4)"]
        direction TB
        P1["Plan: Relational schema & uniqueness rules"]
        D1["Do: SQLite tables, SQLAlchemy ORM & repository CRUD"]
        C1_chk["Check: Concurrency lock testing (DEF-001)"]
        A1["Act: Enforce UNIQUE constraints, WAL & Alembic (ADR-002)"]
        P1 --> D1 --> C1_chk --> A1
    end

    subgraph C2["Cycle 2: Desktop Prototype & Usability Audit (Stage 5 Pre-Pivot)"]
        direction TB
        P2["Plan: PySide6 teacher/student desktop GUI"]
        D2["Do: Standalone desktop GUI prototype"]
        C2_chk["Check: Distribution friction & mobile absence"]
        A2["Act: Architectural pivot to zero-install web platform (ADR-003)"]
        P2 --> D2 --> C2_chk --> A2
    end

    subgraph C3["Cycle 3: Unified Web Platform & Q06 Defense (Stages 5–6)"]
        direction TB
        P3["Plan: FastAPI + Jinja2 web app with 4-tier Q06 defense"]
        D3["Do: SSR routes, hybrid auth cookies, Poka-Yoke modals"]
        C3_chk["Check: Automated API/page regression & manual QA sweeps"]
        A3["Act: Native Bcrypt (DEF-002), polymorphic inputs (DEF-003), dynamic JS (DEF-004)"]
        P3 --> D3 --> C3_chk --> A3
    end

    subgraph C4["Cycle 4: Dual Modes, Stage 9 Hardening & TQM Governance (Stages 7–9)"]
        direction TB
        P4["Plan: FMEA (10 modes), Pre-Release QA Pareto (20 defects), Dual Modes & QA"]
        D4["Do: GameService powerups, creator isolation, 4s live polling, QuizzUp UI"]
        C4_chk["Check: 99/99 automated tests + 26/26 manual cases (125 checks); DEF-009..DEF-020"]
        A4["Act: COLLATE NOCASE, no-store anti-bfcache, SSOT stats, 98.98% RPN drop"]
        P4 --> D4 --> C4_chk --> A4
    end

    subgraph C5["Cycle 5: Multi-Tenant SaaS, Proctored CBT & v3.1 Diagnostics"]
        direction TB
        P5["Plan: Phases 0–6 SaaS/CBT, INR tiers, Multi-Alias Short Answer & Topic Diagnostics"]
        D5["Do: 16 ORM tables, Migrations #5–#13, 5-state CBT, Proctor & DiagnosticService"]
        C5_chk["Check: 152/152 automated + 36/36 manual (188 checks), PG --sql & DEF-021..026"]
        A5["Act: func.lower() PG parity, HOQ + 18-mode FMEA (-99.04% RPN) & strict CSP3"]
        P5 --> D5 --> C5_chk --> A5
    end

    C1 -->|Baseline for UI| C2
    C2 -->|Pivot to Web| C3
    C3 -->|Dual Modes & Audit| C4
    C4 -->|SaaS, CBT & Diagnostics| C5
    C5 -.->|Sustained Kaizen| C1

    classDef c1 fill:#eff6ff,stroke:#3b82f6,stroke-width:2px;
    classDef c2 fill:#fefce8,stroke:#eab308,stroke-width:2px;
    classDef c3 fill:#f0fdf4,stroke:#22c55e,stroke-width:2px;
    classDef c4 fill:#f5f3ff,stroke:#6d28d9,stroke-width:2px;
    classDef c5 fill:#ecfeff,stroke:#0891b2,stroke-width:2px;

    class C1 c1;
    class C2 c2;
    class C3 c3;
    class C4 c4;
    class C5 c5;
```

---

## 2. Phase-by-Phase Execution Across the 5 Kaizen Cycles

### 2.1 Kaizen Cycle 1: Database Persistence & Relational Integrity (Stages 1–4)
*Theme: Establishing foundational schema boundaries, transactional integrity, and storage-tier duplicate prevention.*

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                              CYCLE 1 BREAKDOWN                               │
├──────────────────────────────────────────────────────────────────────────────┤
│ PLAN:  - Define 6-table schema: Users, Quizzes, Questions, Sessions,         │
│          Participants, and Submissions.                                      │
│        - Enforce storage-level Q06 uniqueness (`title`, `session_code`,      │
│          `uq_quiz_question_text`, `uq_session_participant`, `uq_part_quest`).│
│                                                                              │
│ DO:    - Implemented SQLAlchemy 2.0 declarative models & CRUD repositories.  │
│        - Initialized Alembic revision tracking (`5280994aae39`).             │
│                                                                              │
│ CHECK: - Executed concurrency harness; found `database is locked` (`DEF-001`).│
│                                                                              │
│ ACT:   - Configured `check_same_thread=False`, WAL mode, `PRAGMA foreign_keys`│
│        - Formalized ADR-002 (SQLAlchemy + Alembic modernization).            │
└──────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 Kaizen Cycle 2: Desktop Prototyping & Usability Audit (Stage 5 Pre-Pivot)
*Theme: Evaluating client ergonomics, environment friction, and classroom delivery feasibility.*

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                              CYCLE 2 BREAKDOWN                               │
├──────────────────────────────────────────────────────────────────────────────┤
│ PLAN:  - Prototype PySide6 desktop GUI clients for teacher & student roles.  │
│ DO:    - Constructed Qt desktop views wired to backend API services.         │
│ CHECK: - VoS review showed 150MB+ Qt install friction & zero mobile support. │
│ ACT:   - Executed ADR-003 pivot to zero-install FastAPI + Jinja2 web app;    │
│          decommissioned legacy desktop apps.                                 │
└──────────────────────────────────────────────────────────────────────────────┘
```

### 2.3 Kaizen Cycle 3: Unified Web Platform & 4-Tier Q06 Defense (Stages 5–6)
*Theme: Delivering the server-rendered web application, hybrid auth, and interface hardening.*

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                              CYCLE 3 BREAKDOWN                               │
├──────────────────────────────────────────────────────────────────────────────┤
│ PLAN:  - Implement unified Jinja2 web platform, ADR-004 hybrid auth, and     │
│          all 4 Q06 defense tiers (DB, Pydantic, SBA HTTP 409, UI Poka-Yoke). │
│                                                                              │
│ DO:    - Built auth, teacher, and student routes (`frontend/routes/`).       │
│        - Built `_confirm_modal.html` and `GradingService` normalization.     │
│                                                                              │
│ CHECK: - Initial regression & manual sweeps surfaced DEF-002 (passlib),      │
│          DEF-003 (arg mismatch), DEF-004 (hidden required freeze), DEF-005   │
│          (question_count key), DEF-006 (ValidationError 500), DEF-007        │
│          (sandbox loopback), DEF-008 (repo alias).                           │
│                                                                              │
│ ACT:   - Switched to native `bcrypt`, dynamic JS switcher in `app.js`,       │
│          explicit ValidationError catchers, and documented test execution.   │
└──────────────────────────────────────────────────────────────────────────────┘
```

### 2.4 Kaizen Cycle 4: Dual Assessment Modes, Stage 9 Hardening & TQM Governance (Stages 7–9)
*Theme: Expanding assessment pedagogy, neutralizing security/ergonomic defects (`DEF-009`–`DEF-020`), and closing TQM audits.*

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                              CYCLE 4 BREAKDOWN                               │
├──────────────────────────────────────────────────────────────────────────────┤
│ PLAN:  - Introduce Dual Assessment Modes (`FR-16`) & Spaced Powerup Engine   │
│          (`FR-17`: 50:50, Double Surge, 3-Q Cooldown Second Chance).         │
│        - Conduct comprehensive manual QA (`TC-MAN-01`..`26`), FMEA (10 modes),│
│          Pre-Release QA Pareto (20 defects), 6M Fishbone & QuizzUp UI.      │
│                                                                              │
│ DO:    - Added Alembic revisions `2cb33e28f368`, `fdc637787403`, `c4fb143acc`.│
│        - Implemented `GameService`, `profile.html` AJAX accordion, 4s live   │
│          session polling, and Deep Purple/Cyan QuizzUp UI (`style.css`).     │
│                                                                              │
│ CHECK: - Discovered & logged DEF-009 (CSP/static cache), DEF-010 (greeting), │
│          DEF-011 (tenant leak), DEF-012 (stats drift), DEF-013 (NOCASE/spaces)│
│          DEF-014 (join form reset), DEF-015 (static analytics), DEF-016      │
│          (post-close leak), DEF-017 (required skips), DEF-018 (jargon leak), │
│          DEF-019 (duplicate powerup drops), DEF-020 (logout bfcache leak).   │
│        - Re-verified full QA suite: 99/99 automated + 26/26 manual passing!  │
│                                                                              │
│ ACT:   - Shipped all 20 defect closures (`DEF-001`–`DEF-020` all CLOSED).    │
│        - Enforced `Cache-Control: no-store`, `Quiz.creator_id` isolation,    │
│          `" ".join(v.split())` + `COLLATE NOCASE`, draw-without-replacement, │
│          and achieved 98.98% FMEA RPN reduction (`3,250` -> `33`).           │
└──────────────────────────────────────────────────────────────────────────────┘
```

### 2.5 Kaizen Cycle 5: Multi-Institutional SaaS & Real CBT Platform (`v3.0` Phases 0–6)
*Theme: Scaling QuizzUp to multi-tenant commercial institutions, Solo Educators, verified Real CBT delivery, live browser-telemetry proctoring, and production hardening.*

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                              CYCLE 5 BREAKDOWN                               │
├──────────────────────────────────────────────────────────────────────────────┤
│ PLAN:  - Establish v3.0 specs across Phases 0–6: 3-Mode taxonomy, multi-org  │
│          tenancy + Solo Tutors, subscriptions/KYB, CBT roster & paper lock,  │
│          5-state NTA runner, Proctor console, and PostgreSQL parity.         │
│                                                                              │
│ DO:    - Implemented Alembic Migrations #5–#13 (`16` ORM tables, INR currency, │
│          multi-alias `short_answer` & `Question.topic` diagnostics).         │
│        - Delivered CSV Q06 dry-run rosters, 5-state NTA CBT runner, server   │
│          UTC countdown + auto-submit, live Proctor interventions, Official   │
│          Controller Publish + CSV/PDF gradebooks, unified `DiagnosticService`│
│          (Student/Topic/Type Pareto + clickable cross-filters & atomic PDF), │
│          rate limiting & strict CSP.                                         │
│        - Closed DEF-021..DEF-026 (tier gating, INR UI, copy/actions,      │
│          live member sync, CBT live monitors, and route-scoped /docs CSP).   │
│                                                                              │
│ CHECK: - Verified cross-tenant Proctor & Diagnostics scoping plus offline    │
│          `--sql` PostgreSQL DDL across all 13 migrations (`0 NOCASE`).       │
│        - Executed full regression + Edge E2E suite (152 tests + 36 manual).  │
│                                                                              │
│ ACT:   - Enforced `func.lower()` functional indexes for SQLite/PostgreSQL    │
│          parity, prod `SECRET_KEY` check, HOQ & 18-mode FMEA (99.04% drop). │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Mapping Project Stages into the 5 Kaizen Cycles

| Kaizen Cycle | Focus & Scope | Mapped Stages | Key Verified Outputs |
| :---: | :--- | :---: | :--- |
| **Cycle 1** | Schema Architecture & Persistence | **Stages 1–4** | `docs/database-design.md`, `ADR-002`, initial Alembic baseline (`5280994aae39`), WAL pragmas |
| **Cycle 2** | Desktop Prototype & Pivot | **Stage 5 (Pre-Pivot)** | `docs/voice-of-stakeholder.md` (21 voices), `29` legacy unit tests, `ADR-003 (Web Pivot)` |
| **Cycle 3** | Unified Web App & Q06 Defense | **Stages 5–6** | `ADR-004`, Jinja2 SSR Web App, 4-Tier Q06 Architecture, `DEF-001`–`008` closed |
| **Cycle 4** | Dual Modes, Hardening & TQM Audit | **Stages 7–9** | Dual Modes + Powerups, QuizzUp UI, Alembic `#2`–`#4`, **99 Automated + 26 Manual Tests**, 10-Mode FMEA (`98.98%` drop), `DEF-009`–`020` closed |
| **Cycle 5** | Multi-Tenant SaaS, Real CBT & Diagnostics (`v3.1`) | **v3.0–v3.1** | Migrations `#5`–`#13` (`16` tables, INR, multi-alias & topic diagnostics), **152 Automated + 36 Manual Tests (`188`)**, `DEF-021`–`026` closed (`26` total), HOQ & 18-Mode FMEA (`99.04%` drop) |

---

## 4. TQM Quality Artefact Synthesis

| TQM Artefact | Location | PDCA Quadrant | Verified Scope |
| :--- | :--- | :---: | :--- |
| **Stakeholder Matrix** | [`docs/stakeholders.md`](../docs/stakeholders.md) / [`Stakeholder Excel`](BBAT104_Stakeholder_Analysis_[AU-24-5271].xlsx) | **Plan** | 11-column traceability across `SH-01`–`SH-12` (`25` rows, `M01`–`M13`) & `VoS-01`–`VoS-33`. |
| **SIPOC Process Map** | [`tqm/sipoc.md`](sipoc.md) | **Plan** | Scopes Authoring, Classroom/Learning & SaaS/Real CBT workflows and CTQs. |
| **FMEA Matrix** | [`tqm/fmea.md`](fmea.md) / [`FMEA Excel`](BBAT104_FMEA_Module_Risk_Matrix_[AU-24-5271].xlsx) | **Plan / Act** | Maps all **18 failure modes (`FM-01`–`FM-18`)** across `M01`–`M13` (`5,830 → 56`); **99.04% RPN reduction**. |
| **Pre-Release QA Pareto** | [`tqm/pareto.md`](pareto.md) | **Check / Act** | Internal QA stratification of **`DEF-001`–`DEF-026`** *(pre-release dev/QA only, not field telemetry)*. |
| **Pre-Release 6M Fishbone** | [`tqm/fishbone.md`](fishbone.md) | **Check / Act** | Proactive + internal QA 6M root causes (`ishikawa_fishbone.png` at 300 DPI). |
| **Empirical Defect Register** | [`docs/defect-log.md`](../docs/defect-log.md) | **Check** | Documents all **26 closed defects (`DEF-001`–`DEF-026`)** with 5-Whys RCA. |
| **House of Quality (HOQ)** | [`tqm/hoq.md`](hoq.md) / [`HOQ Excel`](BBAT104_House_of_Quality_HOQ_[AU-24-5271].xlsx) | **Plan / Check** | `10 × 10` QFD matrix + roof (`EC-01` **14.9%**, `EC-10` **13.7%**, `EC-07` **11.9%** priorities) & 300 DPI diagram. |
| **QA & Verification Report** | [`docs/testing.md`](../docs/testing.md) | **Check** | **152 automated tests** (`16` modules, JUnit XML) + **36 manual tests** = **188 checks (100% pass)**. |
| **User Manual** | [`docs/user-manual.md`](../docs/user-manual.md) | **Act / Standardize** | Complete instructor, student, CBT, Q06, diagnostics & admin operating manual (19 screenshots). |

---

## 5. Sustained Quality & Future Production Kaizen Roadmap

1. **Automated CI Quality Gates:** Execute all **152 automated tests** (`pytest tests/ -v`) on every commit/PR to block regressions before merge.
2. **Adaptive Live Polling & WebSocket Telemetry:** Upgrade the implemented 4-second live session polling (`DEF-015`) to WebSockets or adaptive backoff for multi-hundred-student exam rooms.
3. **Additional Learning Powerup Expansion (`Focus Hint`, `Streak Saver`):** Introduce optional powerups deferred beyond `v3.1` while maintaining `MAX_POWERUPS = 3` balance controls and strict `HTTP 403` isolation from `class_test` & `cbt` modes.
4. **Automated Session TTL Cleanup:** Schedule periodic expiration of idle sessions (`status='active'` older than 24h) to keep active teacher dashboards focused.
5. **Automated WCAG Contrast & Axe Audits:** Periodically verify Deep Purple UI tokens (`frontend/static/css/style.css`) against WCAG 2.1 AA across all `33` templates ([`docs/testing.md`](../docs/testing.md)).
