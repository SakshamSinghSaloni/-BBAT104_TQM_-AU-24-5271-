# Pre-Release Internal QA Defect Pareto Analysis

**Project:** Online Quiz System (**QuizzUp**) — Quality-Engineered Multi-Tier Anti-Duplicate Architecture  
**Course:** BBAT104 — Fundamentals of Total Quality Management  
**Baseline:** Baseline No. 9 (Quality Goal Implementation)  
**Milestone:** Stage 8+ — Pre-Release Internal QA Defect Analysis (`DEF-001`–`DEF-026`)  
**Scope Notice:** *Pre-deployment internal engineering & browser QA dataset only (`DEF-001`–`DEF-026`). Not post-launch real-world production telemetry.*  
**Standard:** ISO 9004:2018 (Quality of an Organization — Guidance to Achieve Sustained Success)  
**Last Updated:** 2026-12-16

> [!NOTE]
> **Methodological Scope Clarification:** True production Pareto analysis requires live post-deployment user failure counts over time. Because QuizzUp has not yet completed campus-wide production rollout, this chart strictly tracks **26 real internal development and browser QA bugs (`DEF-001`–`DEF-026`)** logged and closed during system integration and QA verification ([`docs/defect-log.md`](../docs/defect-log.md)). No external or synthetic field telemetry is claimed.  

---

## 1. Principles of Pareto Analysis

Pareto Analysis applies Dr. Joseph M. Juran's adaptation of Vilfredo Pareto's **80/20 Principle** to software quality control:
$$\text{"Roughly 80\% of defect volume originates from a vital few root-cause categories."}$$

By aggregating every closed empirical defect logged in [docs/defect-log.md](../docs/defect-log.md) (`DEF-001` through `DEF-026`, **Total = 26**), engineering and QA controls prioritize the highest-leverage failure categories rather than piecemeal symptom patching.

---

## 2. Empirical Defect Distribution (All 26 Closed Defects)

The complete **26 empirical defects (`DEF-001` through `DEF-026`)** logged across development and pre-release QA consolidate the verified closure records from [docs/defect-log.md](../docs/defect-log.md#2-detailed-empirical-defect-records) (see summary in [§3](../docs/defect-log.md#3-defect-metrics--empirical-distribution)):

| Rank | Defect Category | Defect IDs | Frequency ($f$) | Relative % | Cumulative % | Juran Classification |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: |
| **1** | **UI / Real-Time Synchronization & Ergonomics** | `DEF-010`, `DEF-014`, `DEF-015`, `DEF-017`, `DEF-018`, `DEF-022`, `DEF-023`, `DEF-025` | 8 | $30.8\%$ | $30.8\%$ | **Vital Few** |
| **2** | **Multi-Tenancy & Data Isolation** | `DEF-011`, `DEF-012`, `DEF-021`, `DEF-024` | 4 | $15.4\%$ | $46.2\%$ | **Vital Few** |
| **3** | **Input Validation & Error Handling** | `DEF-004`, `DEF-006`, `DEF-013` | 3 | $11.5\%$ | $57.7\%$ | **Vital Few** |
| **4** | **Interface & Contract Mismatch** | `DEF-003`, `DEF-005`, `DEF-008` | 3 | $11.5\%$ | $69.2\%$ | **Vital Few** |
| **5** | **HTTP Caching, CSP & Asset Pipeline** | `DEF-009`, `DEF-020`, `DEF-026` | 3 | $11.5\%$ | $80.8\%$ | **Vital Few (~80% Cutoff)** |
| **6** | **Game Engine & Reward Distribution** | `DEF-019` | 1 | $3.8\%$ | $84.6\%$ | Useful Many |
| **7** | **Session Lifecycle & State Machine** | `DEF-016` | 1 | $3.8\%$ | $88.5\%$ | Useful Many |
| **8** | **Dependency & Library Incompatibility** | `DEF-002` | 1 | $3.8\%$ | $92.3\%$ | Useful Many |
| **9** | **Concurrency & Database Locking** | `DEF-001` | 1 | $3.8\%$ | $96.2\%$ | Useful Many |
| **10** | **Environment & Harness Boundary** | `DEF-007` | 1 | $3.8\%$ | $100.0\%$ | Useful Many |
| **Total** | — | **`DEF-001`–`DEF-026`** | **26** | **100.0%** | — | **All 26 Verified Closed** |

> [!NOTE]
> **Historical Comparison (Stage 8 vs. Complete Project):** During Stage 8 baseline reporting (`DEF-001`–`DEF-008`), Interface Mismatches and Input Validation alone represented **62.5% ($5/8$)**. Following Stage 9 & pre-release walkthrough QA sweeps (`DEF-009`–`DEF-026`), **UI/Real-Time Sync & Ergonomics**, **Multi-Tenancy/Onboarding**, **Input Validation**, **Contract Mismatches**, and **HTTP Caching/CSP** represent the **Top 5 Vital Few categories covering 80.8% ($21/26$)** of all pre-release defects.

---

## 3. High-Resolution Pareto Chart

Generated at 300 DPI directly from `tqm/generate_pareto.py` at `tqm/pareto_chart.png` (pre-release QA scope):

![Pre-Release Internal QA Defect Pareto Chart](pareto_chart.png)

```mermaid
xychart-beta
    title "Pre-Release QA Defect Frequency by Category (DEF-001 to DEF-026)"
    x-axis ["UI/UX Sync", "Multi-Tenant", "Validation", "Contracts", "Cache/CSP", "Game Engine", "State Gate", "Deps", "DB Lock", "Sandbox"]
    y-axis "Defects Logged" 0 --> 9
    bar [8, 4, 3, 3, 3, 1, 1, 1, 1, 1]
```

---

## 4. In-Depth Root Cause & Quality Engineering Insights

### 4.1 The Top Vital Few Drivers (Up to 80% Cumulative)

1. **UI / Real-Time Synchronization & Ergonomics (30.8% — 8 defects):**
   - *Incidents:* `DEF-010` (static greeting), `DEF-014` (lost student name on join collision), `DEF-015` (stale session analytics without refresh), `DEF-017` (mandatory HTML5 `required` blocking skipped answers), `DEF-018` (internal jargon in feedback), `DEF-022` (USD billing display, `/mo` wrap & raw backticks), `DEF-023` (redundant badge, overlapping `Copied!`, duplicate active launch button & Learning click friction), `DEF-025` (static CBT Controller/Proctor/Receipt screens & Q4-to-Q1 wrap dead-end).
   - *Poka-Yoke Resolution:* Onboarding `login_count`, sticky `/join` recovery, 4-second differential polling (`initSessionResultsMonitor`, `initControllerCbtMonitor`, `initProctorConsoleMonitor` with form focus guard, `initCbtSubmittedMonitor`), Learning 1.5s auto-advance, timed `#sessionCodeBadge` flash, `_quiz_session_actions.html`, INR (`en-IN`) formatting, and `<code>/join</code>`.
2. **Multi-Tenancy, Data Isolation & Entitlements (15.4% — 4 defects):**
   - *Incidents:* `DEF-011` (unscoped global dashboard/library), `DEF-012` (cross-view Profile/Dashboard metric drift), `DEF-021` (unentitled CBT/Proctor tabs & routes exposed on Solo/Starter tiers), `DEF-024` (static membership roster, missing `[Remove]` action & `/auth/register?tab=join` onboarding loop).
   - *Poka-Yoke Resolution:* `Quiz.creator_id` ownership FK + HTTP `403` guards, unified `SessionService.get_instructor_stats()` SSOT, plan-aware `TenantContext` gating (`HTTP 402`), bidirectional live membership/workspace polling + pending badge, hard member remove, and unassigned Solo/Join recovery.
3. **Input Validation & Canonical Sanitization (11.5% — 3 defects):**
   - *Incidents:* `DEF-004` (hidden `required` freeze), `DEF-006` (uncaught `ValidationError` 500), `DEF-013` (multi-space/case title bypass).
   - *Poka-Yoke Resolution:* Dynamic field toggle in `app.js`, global `ValidationError` flash formatting, `" ".join(v.split())` whitespace canonicalization, and dialect-safe `func.lower()` unique indexes across SQLite & PostgreSQL.
4. **Interface & Contract Mismatches (11.5% — 3 defects):**
   - *Incidents:* `DEF-003` (`QuizCreate` arg mismatch), `DEF-005` (`question_count` key drift), `DEF-008` (`list_by_quiz_id` repo alias).
   - *Poka-Yoke Resolution:* Polymorphic service signatures, repository aliases, and full-stack SSR page integration tests (`tests/test_pages.py` — 30 tests).
5. **HTTP Caching, CSP & Asset Pipeline Security (11.5% — 3 defects):**
   - *Incidents:* `DEF-009` (cached `app.js` breaking profile toggle / CSP leak), `DEF-020` (browser bfcache leaking logged-out state), `DEF-026` (global strict CSP blocking Swagger UI `/docs` and ReDoc `/redoc`).
   - *Poka-Yoke Resolution:* Strict CSP Level 3 JS consolidation (`app.js`), route-scoped `DOCS_CSP_HEADER` for `/docs` & `/redoc`, `no-cache` for `/static/`, and `no-store` for dynamic HTML routes.

### 4.2 The Useful Many (19.2% — 5 defects)
- **`DEF-019` (Game Engine Variety):** Non-repeating distinct drops across `50:50`, `Double Surge`, and `Second Chance`.
- **`DEF-016` (Session State Machine):** Server `status != 'active'` checks + `/join?ended=` student eviction.
- **`DEF-002` (Dependency Conflict):** Replaced legacy `passlib` with native `bcrypt`.
- **`DEF-001` (SQLite Concurrency Lock):** Added `check_same_thread=False`, WAL pragmas, and PostgreSQL portability.
- **`DEF-007` (Harness Loopback Boundary):** Documented Windows asyncio TestClient socket requirement.

---

## 5. Statistical Quality Control (SQC) Conclusion

Addressing the top Vital Few defect drivers permanently eliminated recurring defects across ergonomics, multi-tenant onboarding, validation, interface contracts, and CSP/cache boundaries. Across the complete **152 automated tests** (`16` test modules) and **36 manual verification scenarios** (**188 total checks**), the platform sustains **zero open defects** and a **$100\%$ pass rate**.
