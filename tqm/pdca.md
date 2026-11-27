# Deming Plan-Do-Check-Act (PDCA) Continuous Improvement Cycle

**Project:** Online Quiz System — Quality-Engineered Multi-Tier Anti-Duplicate Architecture  
**Course:** BBAT104 — Fundamentals of Total Quality Management  
**Candidate:** Saksham Singh Saloni (Roll No: AU-24-5271)  
**Baseline:** Baseline No. 9 (Quality Goal Implementation: Q06 Reduce Duplicate Entries)  
**Standard:** ISO 9001:2015 Clause 0.3.2 (PDCA Cycle) & ISO 9004:2018 (Quality Management Quality of an Organization)  
**Version:** 2.0 (Evolutionary 4-Cycle Kaizen Architecture)  
**Last Updated:** 2026-11-27  

---

## 1. The Evolutionary Deming PDCA Framework

The **Plan-Do-Check-Act (PDCA)** cycle, established by Dr. W. Edwards Deming, represents the core operational doctrine of Total Quality Management (TQM). Rather than treating quality as a single static checkpoint, the Deming Cycle establishes an iterative spiral of continuous improvement (**Kaizen**), where the "Act" phase of each cycle standardizes successful interventions and provides the baseline requirements for the subsequent cycle.

In this project, software development and quality engineering evolved across **four distinct, sequential Kaizen cycles**, progressively elevating the system from a prototype script to an enterprise-grade, web-based assessment platform:

```mermaid
flowchart TD
    subgraph C1["Cycle 1: Persistence & Relational Integrity (Stages 1–4)"]
        direction TB
        P1["Plan: Relational schema & uniqueness rules"]
        D1["Do: SQLite tables & repository CRUD"]
        C1_chk["Check: Collision & lock testing (DEF-001)"]
        A1["Act: Enforce UNIQUE constraints & Alembic (ADR-002)"]
        P1 --> D1 --> C1_chk --> A1
    end

    subgraph C2["Cycle 2: Desktop Prototype & Usability Audit (Stage 5 Pre-Pivot)"]
        direction TB
        P2["Plan: PySide6 teacher/student desktop GUI"]
        D2["Do: Standalone desktop GUI components"]
        C2_chk["Check: Distribution friction & mobile absence"]
        A2["Act: Architectural pivot to unified web platform (ADR-003)"]
        P2 --> D2 --> C2_chk --> A2
    end

    subgraph C3["Cycle 3: Zero-Install Web Platform & Q06 Defense (Stage 5 & Stage 6)"]
        direction TB
        P3["Plan: Zero-install web app with 4-tier Q06 defense"]
        D3["Do: FastAPI + Jinja2 + pure CSS + signed session cookies"]
        C3_chk["Check: 66 automated tests + 13 manual scenarios (100% pass)"]
        A3["Act: Interface fixes (DEF-002..DEF-008), native Bcrypt, Poka-Yoke"]
        P3 --> D3 --> C3_chk --> A3
    end

    subgraph C4["Cycle 4: TQM Governance, Risk Control & Standardization (Stages 7–8 & Post-Stage 8)"]
        direction TB
        P4["Plan: FMEA, Pareto 80/20, Ishikawa 6M analysis"]
        D4["Do: 300 DPI Pareto/Fishbone charts & IEEE 829 defect logging"]
        C4_chk["Check: 98.97% RPN drop, 62.5% Vital Few contract root causes"]
        A4["Act: DEF-009 CSP refactor, User Manual, lock 66-test suite"]
        P4 --> D4 --> C4_chk --> A4
    end

    C1 -->|Baseline for UI| C2
    C2 -->|Pivot to Web| C3
    C3 -->|Quality Audit| C4
    C4 -.->|Sustained Kaizen| C1

    classDef c1 fill:#eff6ff,stroke:#3b82f6,stroke-width:2px;
    classDef c2 fill:#fefce8,stroke:#eab308,stroke-width:2px;
    classDef c3 fill:#f0fdf4,stroke:#22c55e,stroke-width:2px;
    classDef c4 fill:#fef2f2,stroke:#ef4444,stroke-width:2px;

    class C1 c1;
    class C2 c2;
    class C3 c3;
    class C4 c4;
```

---

## 2. Phase-by-Phase Execution Across the 4 Kaizen Cycles

### 2.1 Kaizen Cycle 1: Database Persistence & Relational Integrity (Stages 1–4)
*Theme: Establishing foundational schema boundaries, transactional integrity, and storage-tier duplicate prevention.*

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                              CYCLE 1 BREAKDOWN                               │
├──────────────────────────────────────────────────────────────────────────────┤
│ PLAN:  - Define entity-relationship schema across Users, Quizzes, Questions, │
│          Sessions, Participants, and Answers.                                │
│        - Identify storage-level uniqueness rules to support Quality Goal Q06 │
│          (UNIQUE quiz titles, UNIQUE participant roll numbers per session).  │
│                                                                              │
│ DO:    - Implement SQLite schema with raw SQL scripts and repository classes.│
│        - Author database initialization routines and CRUD abstractions.      │
│                                                                              │
│ CHECK: - Execute initial concurrency test harness.                           │
│        - Observed failure: SQLite locked under simultaneous writes (DEF-001).│
│        - Identified lack of schema migration tracking and collision hazards. │
│                                                                              │
│ ACT:   - Upgraded persistence layer to SQLAlchemy 2.0 ORM with Alembic.      │
│        - Documented ADR-002 (Database Modernization).                        │
│        - Enabled WAL (Write-Ahead Logging) mode and thread check bypasses.   │
│        - Hardened Tier 1 Storage Defense: UNIQUE constraints at schema level.│
└──────────────────────────────────────────────────────────────────────────────┘
```

- **Traceable Deliverables:** [`docs/decisions/ADR-002-database-upgrade.md`](file:///d:/AU/Notes/Semester%205/TQM/Project/BBAT104_TQM_[AU-24-5271]/docs/decisions/ADR-002-database-upgrade.md) (Commit `fb79ba5`), Alembic migration scripts.
- **TQM Verification:** `tests/test_database.py` (All 4 database integrity tests passing).

---

### 2.2 Kaizen Cycle 2: Desktop Prototyping & Usability Bottlenecks (Stage 5 Pre-Pivot)
*Theme: Evaluating client ergonomics, environment dependencies, and classroom delivery feasibility.*

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                              CYCLE 2 BREAKDOWN                               │
├──────────────────────────────────────────────────────────────────────────────┤
│ PLAN:  - Conceptualize standalone graphical interfaces for educators and     │
│          students using PySide6 (Qt for Python).                             │
│        - Draft initial desktop screen layouts for question authoring and     │
│          live scoreboards.                                                   │
│                                                                              │
│ DO:    - Constructed standalone PySide6 teacher client and student viewer.   │
│        - Wired local Qt event loop to backend service modules.               │
│                                                                              │
│ CHECK: - Conducted Voice of Stakeholder usability evaluation (VoS-01..17).   │
│        - Critical Defect Identified: Classroom distribution friction.        │
│          Requiring students to install Python runtimes and 150MB+ Qt wheels  │
│          on personal laptops (Windows, macOS, Linux) resulted in high setup  │
│          failure rates and completely excluded mobile/tablet participants.   │
│                                                                              │
│ ACT:   - Formalized strategic architectural pivot in ADR-003 (Web Pivot).    │
│        - Decommissioned legacy desktop directory (`apps/`).                  │
│        - Committed to a zero-install, server-rendered web application model. │
└──────────────────────────────────────────────────────────────────────────────┘
```

- **Traceable Deliverables:** [`docs/decisions/ADR-003-web-pivot.md`](file:///d:/AU/Notes/Semester%205/TQM/Project/BBAT104_TQM_[AU-24-5271]/docs/decisions/ADR-003-web-pivot.md) (Commit `16d62c3`), [`docs/voice-of-stakeholder.md`](file:///d:/AU/Notes/Semester%205/TQM/Project/BBAT104_TQM_[AU-24-5271]/docs/voice-of-stakeholder.md) (Commit `6d261f9`).
- **TQM Principle:** *Customer-Driven Quality* — Pivoting technology to eliminate customer operational friction.

---

### 2.3 Kaizen Cycle 3: Zero-Install Web Platform & Q06 Defense Stack (Stage 5 & Stage 6)
*Theme: Engineering the unified server-rendered web app, hybrid auth, and the 4-tier anti-duplicate defense.*

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                              CYCLE 3 BREAKDOWN                               │
├──────────────────────────────────────────────────────────────────────────────┤
│ PLAN:  - Architect unified web application: FastAPI + Jinja2 + pure CSS.     │
│        - Formulate the 4-tier defense hierarchy for Quality Goal Q06:        │
│          * Tier 1: Storage UNIQUE constraints (Alembic/SQLite)               │
│          * Tier 2: Pre-Add Input Boundary Sanitization (Pydantic models)     │
│          * Tier 3: Service-Layer Search-Before-Add (SBA) Checks              │
│          * Tier 4: Client-Side UI Mistake-Proofing / Poka-Yoke (app.js)      │
│        - Design secure session-cookie authentication (ADR-004).              │
│                                                                              │
│ DO:    - Built server-rendered route controllers (`frontend/routes/`).       │
│        - Engineered modern responsive design (`frontend/static/css/`).       │
│        - Implemented client Poka-Yoke confirmation dialogs (`app.js`).       │
│        - Added automated multi-type grading (MCQ, True/False, Short Answer). │
│                                                                              │
│ CHECK: - Authored and executed comprehensive automated test suite (pytest).  │
│        - Verified 66 automated tests across unit, auth, session, and page    │
│          suites, achieving a 100% pass rate.                                 │
│        - Formulated and verified 13 manual end-to-end browser scenarios      │
│          (`TC-MAN-01` through `TC-MAN-13`).                                  │
│        - Logged empirical defects: DEF-002 (Bcrypt), DEF-003 (Pydantic arg), │
│          DEF-004 (HTML5 required freeze), DEF-005 (template count key),      │
│          DEF-006 (ValidationError 500), DEF-008 (repository alias).          │
│                                                                              │
│ ACT:   - Adopted direct native `bcrypt` hashing, removing passlib (DEF-002). │
│        - Hardened Question/Quiz services with polymorphic inputs (DEF-003).  │
│        - Upgraded dynamic input disable/require switcher in `app.js` (DEF-004)│
│        - Added global `ValidationError` handlers returning HTTP 400 flashes. │
│        - Standardized generic privacy placeholders across all UI templates.  │
└──────────────────────────────────────────────────────────────────────────────┘
```

- **Traceable Deliverables:** [`docs/manual-test-plan.md`](file:///d:/AU/Notes/Semester%205/TQM/Project/BBAT104_TQM_[AU-24-5271]/docs/manual-test-plan.md) (Commit `65ddcfb`), [`docs/testing.md`](file:///d:/AU/Notes/Semester%205/TQM/Project/BBAT104_TQM_[AU-24-5271]/docs/testing.md) (Commit `9188629`), [`test-results/automated-results.xml`](file:///d:/AU/Notes/Semester%205/TQM/Project/BBAT104_TQM_[AU-24-5271]/test-results/automated-results.xml).
- **TQM Verification:** **66 Automated Tests Passing (100%)**, **13 Manual Test Cases Passing (100%)**, All 4 Q06 Defense Tiers Empirically Validated.

---

### 2.4 Kaizen Cycle 4: TQM Governance, Risk Control & Standardization (Stages 7–8 & Post-Stage 8)
*Theme: Formalizing statistical quality control, FMEA risk mitigation, root-cause synthesis, and long-term maintainability.*

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                              CYCLE 4 BREAKDOWN                               │
├──────────────────────────────────────────────────────────────────────────────┤
│ PLAN:  - Define quantitative quality metrics aligned with ISO 9001:2015.     │
│        - Plan failure mode mitigation via FMEA across 8 potential failures.  │
│        - Scope Pareto 80/20 analysis across empirical defect classifications.│
│        - Plan Ishikawa 6M cause-and-effect investigation for duplicate entries│
│                                                                              │
│ DO:    - Calculated pre- and post-mitigation RPNs for Failure Modes FM-01..08│
│        - Generated publication-grade 300 DPI Pareto chart & Fishbone diagram.│
│        - Documented full empirical defect register (`DEF-001` to `DEF-009`). │
│        - Authored comprehensive User Manual (`docs/user-manual.md`).         │
│                                                                              │
│ CHECK: - FMEA Verification: Confirmed overall RPN drop from 2,626 to 27      │
│          (a 98.97% total risk priority reduction).                           │
│        - Pareto Verification: Proved 62.5% of empirical defects originated   │
│          from Interface/Contract Mismatches and Validation Constraints.      │
│        - Teacher Profile Field Audit: Caught stale-cache bug on profile edit │
│          button; resolved via DEF-009 root cause analysis (5-Whys).          │
│                                                                              │
│ ACT:   - Standardized teacher profile UI: 2×2 dynamic impact grid, accordion │
│          progressive disclosure, and asynchronous AJAX forms (zero reload).  │
│        - Architectural Refactor (DEF-009): Enforced strict Content Security  │
│          Policy (CSP Level 3) compliance by removing all inline event        │
│          handlers and duplicate scripts, consolidating SSOT in `app.js`.     │
│        - Automated Cache Invalidation: Integrated FastAPI HTTP middleware    │
│          serving `Cache-Control: no-cache, must-revalidate` for static assets│
│        - Locked 66-test automated suite and updated documentation in lockstep│
└──────────────────────────────────────────────────────────────────────────────┘
```

- **Traceable Deliverables:** [`tqm/fmea.md`](file:///d:/AU/Notes/Semester%205/TQM/Project/BBAT104_TQM_[AU-24-5271]/tqm/fmea.md), [`tqm/pareto.md`](file:///d:/AU/Notes/Semester%205/TQM/Project/BBAT104_TQM_[AU-24-5271]/tqm/pareto.md), [`tqm/fishbone.md`](file:///d:/AU/Notes/Semester%205/TQM/Project/BBAT104_TQM_[AU-24-5271]/tqm/fishbone.md), [`docs/defect-log.md`](file:///d:/AU/Notes/Semester%205/TQM/Project/BBAT104_TQM_[AU-24-5271]/docs/defect-log.md), [`docs/user-manual.md`](file:///d:/AU/Notes/Semester%205/TQM/Project/BBAT104_TQM_[AU-24-5271]/docs/user-manual.md).
- **TQM Metric:** **98.97% RPN Reduction**, **Vital Few Root Causes Neutralized**, **Zero Unhandled Defects**.

---

## 3. Mapping the 8 Pipeline Stages into the 4 Kaizen Cycles

The prescribed 8 university project stages map directly into the 4 evolutionary Kaizen cycles as shown below:

| Kaizen Cycle | Focus & Scope | Mapped Stages | Key Concrete Output |
| :---: | :--- | :---: | :--- |
| **Cycle 1** | Schema Architecture & Relational Persistence | **Stages 1–4** | `docs/stakeholders.md`, `docs/SRS.md`, `ADR-002`, Alembic SQLite Migrations |
| **Cycle 2** | Desktop Prototype & Usability Evaluation | **Stage 5 (Pre-Pivot)** | `docs/voice-of-stakeholder.md`, `ADR-003 (Web Pivot Decision)` |
| **Cycle 3** | Zero-Install Web Platform & Q06 Defense | **Stage 5 & Stage 6** | `ADR-004`, Jinja2 SSR Web Platform, 66 Automated Tests, 13 Manual Tests |
| **Cycle 4** | TQM Governance, Risk Control & Standardization | **Stages 7–8 & Post-Stage 8** | FMEA (98.97% drop), Pareto (300 DPI), Fishbone (6M), DEF-009 CSP Refactor, User Manual |

---

## 4. TQM Quality Artefact Synthesis in the PDCA Model

Every TQM artefact developed throughout the project serves a distinct purpose within the iterative Deming framework:

| TQM Artefact | Location | PDCA Quadrant | Primary Quality Function |
| :--- | :--- | :---: | :--- |
| **SIPOC Process Map** | [`tqm/sipoc.md`](file:///d:/AU/Notes/Semester%205/TQM/Project/BBAT104_TQM_[AU-24-5271]/tqm/sipoc.md) | **Plan** | Scopes system boundaries, high-level inputs/outputs, and customer satisfaction criteria. |
| **FMEA Matrix** | [`tqm/fmea.md`](file:///d:/AU/Notes/Semester%205/TQM/Project/BBAT104_TQM_[AU-24-5271]/tqm/fmea.md) | **Plan / Act** | Proactively identifies failure modes; quantifies 98.97% RPN reduction from mitigations. |
| **Pareto Chart** | [`tqm/pareto.md`](file:///d:/AU/Notes/Semester%205/TQM/Project/BBAT104_TQM_[AU-24-5271]/tqm/pareto.md) | **Check / Act** | Identifies the "Vital Few" root causes (62.5% contract/validation mismatches) driving defects. |
| **Ishikawa Diagram** | [`tqm/fishbone.md`](file:///d:/AU/Notes/Semester%205/TQM/Project/BBAT104_TQM_[AU-24-5271]/tqm/fishbone.md) | **Check / Act** | Traces multi-variable root causes of duplicate entries across the 6Ms. |
| **Defect Register** | [`docs/defect-log.md`](file:///d:/AU/Notes/Semester%205/TQM/Project/BBAT104_TQM_[AU-24-5271]/docs/defect-log.md) | **Check** | Empirically documents all 9 defects (DEF-001 to DEF-009) with 5-Whys root cause analysis. |
| **User Manual** | [`docs/user-manual.md`](file:///d:/AU/Notes/Semester%205/TQM/Project/BBAT104_TQM_[AU-24-5271]/docs/user-manual.md) | **Act / Standardize** | Codifies operational procedures, error alerts, and administrator instructions. |

---

## 5. Sustained Quality & Production Kaizen Roadmap

To institutionalize continuous quality beyond academic submission, the PDCA cycle establishes the following production operational standards:

1. **Automated Continuous Integration (CI) Quality Gates:**
   - Execute all **66 automated tests** via pre-commit hooks and GitHub Actions. Any test regression or test coverage drop below $90\%$ automatically blocks deployment.
2. **Automated Session Cleanup Daemon:**
   - Implement a lightweight background worker to transition abandoned sessions (`status='active'`) to `status='ended'` after 24 hours of inactivity, preventing memory and table bloat.
3. **Bi-Directional Telemetry via WebSockets:**
   - Upgrade the instructor live leaderboard from manual reloads to WebSocket streaming for instantaneous classroom scoreboard updates.
4. **Automated Asset Hashing & Bundling:**
   - Evolve static asset cache control from HTTP headers to build-time content hashing (`app.[hash].js`), supporting immutable HTTP caching (`max-age=31536000, immutable`).
5. **Accessibility Conformance Auditing:**
   - Conduct periodic automated axe-core accessibility audits to ensure full WCAG 2.1 AA compliance for visually impaired learners.

---

*End of Deming PDCA Continuous Improvement Cycle — Online Quiz Assessment System (BBAT104 Baseline No. 9)*
