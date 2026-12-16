# Failure Mode and Effects Analysis (FMEA) — `QuizzUp v3.1`

**Quality Goal:** `Q06` — Reduce Duplicate Entries (with Zero-Defect Proctored CBT & Multi-Tenant Isolation)  
**Standard:** AIAG & VDA Process / Software FMEA (`RPN = Severity (S) × Occurrence (O) × Detection (D)`, each `1–10`)  
**Interactive Excel Deliverable:** [`BBAT104_FMEA_Module_Risk_Matrix_[AU-24-5271].xlsx`](BBAT104_FMEA_Module_Risk_Matrix_[AU-24-5271].xlsx) (live `=S*O*D`, `SUMIF`/`COUNTIF`/`AVERAGEIF` module roll-up chart, and S/O/D rubric)  
**Generator Script:** [`generate_fmea_excel.py`](generate_fmea_excel.py)

---

## 1. Executive Risk Reduction Summary

Across **`FM-01`–`FM-18`**, every high-severity failure mode in **Authoring (`Lifecycle 1`)**, **Live Classroom & Learning Mode (`Lifecycle 2`)**, **Multi-Tenant SaaS & Real CBT (`Lifecycle 3`)**, and **Cross-Cutting Platform Security/Operations** has been mapped directly to its owning module (`M01`–`M13`) and mitigated via database invariants, Pydantic validation, Search-Before-Add HTTP `409` checks, and browser Poka-Yoke controls:

| Metric | Pre-Control Baseline | Post-Control (`QuizzUp v3.1`) | Improvement |
| :--- | :---: | :---: | :---: |
| **Evaluated Failure Modes (`M01`–`M13`)** | `18` | `18` | **100% Module Coverage** |
| **Total Cumulative RPN** | **5,830** | **56** | **-99.04% Reduction** |
| **Average RPN per Failure Mode** | **323.9** | **3.1** | **-99.04% Reduction** |
| **Highest Single RPN** | `504` (`FM-06`, `M04`) | `6` (`FM-03`, `FM-04`, `FM-08`) | **>=98.4% Peak Drop** |

---

## 2. Module- & Process-Mapped FMEA Register (`FM-01` to `FM-18`)

> **Legend:** **S** = Severity (`1–10`) | **O** = Occurrence (`1–10`) | **D** = Detection (`1–10`) | **RPN** = `S × O × D`.  
> Every module `M01`–`M13` has at least one tracked failure mode verified by the automated `pytest` (`152` tests across `16` modules) and manual browser QA (`36` scenarios) suites.

| FM ID | Module | SIPOC Process | Failure Mode & Cause | Pre (S/O/D) | Pre RPN | Engineered 4-Tier Q06 & Poka-Yoke Controls | Post (S/O/D) | Post RPN | RPN Drop |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- | :---: | :---: | :---: |
| **`FM-01`** | `M02` Quiz & Question Bank | Lifecycle 1: Quiz Authoring | Duplicate quiz title via spacing/casing variations (`DEF-013`) | `6 / 7 / 6` | **252** | Tier 1: `func.lower(title)` tenant unique index; Tier 2: `' '.join(v.split())` collapse; Tier 3: Search-Before-Add HTTP `409` | `3 / 1 / 1` | **3** | **98.8%** |
| **`FM-02`** | `M02` Quiz & Question Bank | Lifecycle 1: Question Authoring | Duplicate question prompt inserted inside the same quiz (`DEF-013`) | `6 / 6 / 6` | **216** | Tier 1: `(quiz_id, lower(question_text))` unique index; Tier 2: Whitespace collapse; Tier 3: Scoped Search-Before-Add (`409`) | `3 / 1 / 1` | **3** | **98.6%** |
| **`FM-03`** | `M03` Session & Access Control | Lifecycle 2: Ephemeral Student Join | Duplicate Roll No. enrollment or Roll No. typo lock-out (`DEF-014`) | `8 / 8 / 5` | **320** | Tier 1: `uq_session_participant(session_id, student_identifier)`; Tier 3: Pre-join `409`; Tier 4: Poka-Yoke Roll No. modal & sticky form | `4 / 1 / 1` | **4** | **98.8%** |
| **`FM-04`** | `M04` Proctored Assessment | Lifecycle 2: Batch Assessment Submit | Duplicate answer rows during network jitter / Back-button replay | `7 / 8 / 6` | **336** | Tier 1: `uq_participant_question`; Tier 3: Pre-submit guard (`409`); Tier 4: Double-submit JS lock & confirmation modal | `4 / 1 / 1` | **4** | **98.8%** |
| **`FM-05`** | `M02` Quiz & Question Bank | Lifecycle 1: Question Configuration | Inconsistent MCQ options or missing answer key; HTML5 form freeze (`DEF-004`) | `8 / 6 / 7` | **336** | Tier 2: Pydantic validator enforces `2–6` options & key membership (`422`); Dynamic JS field toggling in `app.js` | `3 / 1 / 1` | **3** | **99.1%** |
| **`FM-06`** | `M04` Proctored Assessment | Lifecycle 2: Secure Delivery | Academic compromise via network payload inspection or copying | `9 / 7 / 8` | **504** | Student question fetch strips `correct_answer`; deterministic seeded option shuffle per `(participant_id, question_id, attempt)` | `2 / 1 / 1` | **2** | **99.6%** |
| **`FM-07`** | `M04` Proctored Assessment | Lifecycle 2: Automated Grading | False negatives on casing/whitespace, valid synonyms (`Ishikawa`/`Fishbone`), or blocked skips (`DEF-017`) | `7 / 8 / 7` | **392** | `.strip().casefold()` + multi-key `accepted_answers_json` (up to `10` aliases on `short_answer`); removed static HTML5 `required` (`0` pts blank) | `2 / 1 / 1` | **2** | **99.5%** |
| **`FM-08`** | `M02` Quiz & Question Bank | Lifecycle 1: Quiz / Question Deletion | Accidental permanent deletion of live quiz or question bank | `9 / 6 / 5` | **270** | Tier 4 Poka-Yoke: Custom secondary confirmation modal (`data-confirm`); SQL `ON DELETE CASCADE` child cleanup | `3 / 1 / 2` | **6** | **97.8%** |
| **`FM-09`** | `M01` Instructor Auth | Lifecycle 1: Signup, Auth & Logout | Duplicate instructor signup, passlib auth crash (`DEF-002`), or logout bfcache leak (`DEF-020`) | `8 / 7 / 6` | **336** | `ix_users_email` + `409`; native `bcrypt`; HTTP-only signed cookie; `Cache-Control: no-store` anti-bfcache middleware | `3 / 1 / 1` | **3** | **99.1%** |
| **`FM-10`** | `M05` Learning Mode & Streaks | Lifecycle 2: Stepper & Retries | Duplicate powerup drops, Class Test abuse (`DEF-016`), or closed-room retries (`DEF-019`) | `8 / 6 / 6` | **288** | `MAX_POWERUPS=3`; draw-without-replacement bag; `403` `mode==learning` gate; 3-Q spaced cooldown; SQL `UPDATE`; active gate | `3 / 1 / 1` | **3** | **99.0%** |
| **`FM-11`** | `M09` Multi-Tenant & RBAC | Lifecycle 3: SaaS Onboarding & Invites | Cross-organization data leaks, duplicate institutions, or stacked invite rows | `8 / 7 / 6` | **336** | Canonical org dedupe (`409`); consumer domain exclusion; token-rotating invites; `UNIQUE(institution_id, lower(title))`; RBAC | `3 / 1 / 1` | **3** | **99.1%** |
| **`FM-12`** | `M11` CBT Roster & Paper Lock | Lifecycle 3: Scheduling & CSV Import | Mid-exam paper edits or duplicate candidate roll numbers in CSV imports | `9 / 6 / 6` | **324** | Auto `paper_locked=True` blocks mutations (`409`); pre-commit CSV dry-run validator + `uq_cbt_session_user`/`roll` + unique Admit Codes | `3 / 1 / 1` | **3** | **99.1%** |
| **`FM-13`** | `M12` Real CBT Runner | Lifecycle 3: CBT Execution & Resume | Client clock manipulation or lost candidate answers on browser reload/disconnect | `9 / 7 / 7` | **441** | Server `min(server_deadline_utc, scheduled_end_utc)` + `5 s` grace; `cbt_responses` UPSERT (`uq_cbt_participant_question`); single resume | `3 / 1 / 1` | **3** | **99.3%** |
| **`FM-14`** | `M10` Plans, Quotas & Super Admin | Lifecycle 3: Webhooks & KYB Gate | Webhook replay plan escalation, quota bypass, or unverified CBT launch | `8 / 6 / 7` | **336** | `UNIQUE(audit_logs.idempotency_key)`; `PlanQuotaService` hard caps (`402`/`403`); KYB `verified` + `allow_cbt_mode`; CLI-only `super_admin` | `3 / 1 / 1` | **3** | **99.1%** |
| **`FM-15`** | `M06` Analytics & MIS Reports | Lifecycle 1/2/3: Live Monitor & Diagnostics | Dashboard/Profile drift (`DEF-012`), stale static results (`DEF-015`), or unreadable diagnostic dumps | `6 / 7 / 6` | **252** | SSOT `get_instructor_stats()`; 4 s polling + `DiagnosticService` (`<50%`/`50-74%`/`>=75%`) Pareto CSV/atomic-PDF reports | `2 / 1 / 1` | **2** | **99.2%** |
| **`FM-16`** | `M07` Security & Q06 Defense | Cross-Cutting: CSP & Rate Limiting | Inline XSS/CSP violations, stale JS cache (`DEF-009`), rate abuse, or weak secret | `8 / 6 / 6` | **288** | Strict CSP Level 3 (`0` inline handlers across `33` templates + scoped `/docs` CSP); static `no-cache`; `429` rate limits; prod `SECRET_KEY >= 32` | `3 / 1 / 1` | **3** | **99.0%** |
| **`FM-17`** | `M08` QA, TQM & Platform Ops | Cross-Cutting: DB & Migrations | SQLite concurrent write lock (`DEF-001`) or PostgreSQL `COLLATE NOCASE` migration fail | `8 / 6 / 6` | **288** | SQLite WAL + `check_same_thread=False`; dialect-safe `func.lower()` indexes across `13` Alembic revisions (`PG --sql` verified) | `3 / 1 / 1` | **3** | **99.0%** |
| **`FM-18`** | `M13` Proctor & Official Publish | Lifecycle 3: Proctoring & Release | Unaudited proctor time/force-submit interventions or premature CBT key exposure | `9 / 5 / 7` | **315** | Concealed `/submitted` view until `results_published=True` (`403` prior); Poka-Yoke confirm + mandatory `AuditLog` + CSV/PDF export | `3 / 1 / 1` | **3** | **99.0%** |
| **TOTAL** | **`M01`–`M13` (18 Modes)** | **All 3 Lifecycles + Cross-Cutting** | **Full End-to-End Platform Risk Profile** | **Avg `323.9`** | **5,830** | **Engineered 4-Tier Q06 Defense + Poka-Yoke + RBAC + Cross-DB Parity** | **Avg `3.1`** | **56** | **99.04%** |

---

## 3. Module Risk Roll-Up Summary (`M01`–`M13`)

| Module ID | Module Name | Mapped Failure Modes | Mode Count | Pre RPN | Post RPN | Reduction |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: |
| `M01` | Instructor Authentication & Account Management | `FM-09` | 1 | `336` | `3` | `99.1%` |
| `M02` | Quiz & Question Bank Management | `FM-01`, `FM-02`, `FM-05`, `FM-08` | 4 | `1,074` | `15` | `98.6%` |
| `M03` | Live Session & Participant Access Control | `FM-03` | 1 | `320` | `4` | `98.8%` |
| `M04` | Proctored Assessment & Auto-Grading Engine | `FM-04`, `FM-06`, `FM-07` | 3 | `1,232` | `8` | `99.4%` |
| `M05` | Learning Mode, Streaks & Spaced Powerup Engine | `FM-10` | 1 | `288` | `3` | `99.0%` |
| `M06` | Analytics, Leaderboards & Reports (MIS) | `FM-15` | 1 | `252` | `2` | `99.2%` |
| `M07` | Data Integrity, Security & Q06 Defense Architecture | `FM-16` | 1 | `288` | `3` | `99.0%` |
| `M08` | Quality Assurance, TQM Governance & Platform Ops | `FM-17` | 1 | `288` | `3` | `99.0%` |
| `M09` | Multi-Institutional Onboarding, Solo & RBAC | `FM-11` | 1 | `336` | `3` | `99.1%` |
| `M10` | Subscription Plans, Quotas & Super Admin | `FM-14` | 1 | `336` | `3` | `99.1%` |
| `M11` | CBT Roster, Scheduling, Admit Cards & Paper Lock | `FM-12` | 1 | `324` | `3` | `99.1%` |
| `M12` | Real CBT Runner (Timer, 5-State Palette, Autosave) | `FM-13` | 1 | `441` | `3` | `99.3%` |
| `M13` | Proctor Console & Controller Official Publish | `FM-18` | 1 | `315` | `3` | `99.0%` |
| **Total** | **All 13 Project Modules** | **`FM-01`–`FM-18`** | **18** | **5,830** | **56** | **99.04%** |

---

## 4. Verification Cross-Reference

- **Automated Verification:** `152/152` tests passing across `16` test modules ([`docs/testing.md`](../docs/testing.md)).
- **Manual Browser Verification:** `36/36` end-to-end QA scenarios passing ([`docs/manual-test-plan.md`](../docs/manual-test-plan.md)).
- **Cross-DB DDL Parity:** Zero SQLite-only `COLLATE NOCASE` clauses across all `13` Alembic migrations (`f4a9c2e81b15`); `100%` PostgreSQL offline DDL compatibility.
