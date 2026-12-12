# Pre-Release Internal QA Defect Pareto Analysis

**Project:** Online Quiz System (**QuizzUp**) — Quality-Engineered Multi-Tier Anti-Duplicate Architecture  
**Course:** BBAT104 — Fundamentals of Total Quality Management  
**Baseline:** Baseline No. 9 (Quality Goal Implementation)  
**Milestone:** Stage 8+ — Pre-Release Internal QA Defect Analysis (`DEF-001`–`DEF-020`)  
**Scope Notice:** *Pre-deployment internal engineering & browser QA dataset only (`DEF-001`–`DEF-020`). Not post-launch real-world production telemetry.*  
**Standard:** ISO 9004:2018 (Quality of an Organization — Guidance to Achieve Sustained Success)  
**Last Updated:** 2026-12-11

> [!NOTE]
> **Methodological Scope Clarification:** True production Pareto analysis requires live post-deployment user failure counts over time. Because QuizzUp has not yet completed campus-wide production rollout, this chart strictly tracks **20 real internal development and browser QA bugs (`DEF-001`–`DEF-020`)** logged and closed during system integration and QA verification ([`docs/defect-log.md`](../docs/defect-log.md)). No external or synthetic field telemetry is claimed.  

---

## 1. Principles of Pareto Analysis

Pareto Analysis applies Dr. Joseph M. Juran's adaptation of Vilfredo Pareto's **80/20 Principle** to software quality control:
$$\text{"Roughly 80\% of defect volume originates from a vital few root-cause categories."}$$

By aggregating every closed empirical defect logged in [docs/defect-log.md](../docs/defect-log.md) (`DEF-001` through `DEF-020`, **Total = 20**), engineering and QA controls prioritize the highest-leverage failure categories rather than piecemeal symptom patching.

---

## 2. Empirical Defect Distribution (All 20 Closed Defects)

The complete **20 empirical defects (`DEF-001` through `DEF-020`)** logged across Stages 4–9 map identically to [docs/defect-log.md §3](../docs/defect-log.md#3-defect-metrics--empirical-distribution):

| Rank | Defect Category | Defect IDs | Frequency ($f$) | Relative % | Cumulative % | Juran Classification |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: |
| **1** | **UI / Real-Time Synchronization & Ergonomics** | `DEF-010`, `DEF-014`, `DEF-015`, `DEF-017`, `DEF-018` | 5 | $25.0\%$ | $25.0\%$ | **Vital Few** |
| **2** | **Input Validation & Error Handling** | `DEF-004`, `DEF-006`, `DEF-013` | 3 | $15.0\%$ | $40.0\%$ | **Vital Few** |
| **3** | **Interface & Contract Mismatch** | `DEF-003`, `DEF-005`, `DEF-008` | 3 | $15.0\%$ | $55.0\%$ | **Vital Few** |
| **4** | **Multi-Tenancy & Data Isolation** | `DEF-011`, `DEF-012` | 2 | $10.0\%$ | $65.0\%$ | **Vital Few** |
| **5** | **HTTP Caching & Asset Pipeline** | `DEF-009`, `DEF-020` | 2 | $10.0\%$ | $75.0\%$ | **Vital Few** |
| **6** | **Game Engine & Reward Distribution** | `DEF-019` | 1 | $5.0\%$ | $80.0\%$ | **Vital Few (80% Cutoff)** |
| **7** | **Session Lifecycle & State Machine** | `DEF-016` | 1 | $5.0\%$ | $85.0\%$ | Useful Many |
| **8** | **Dependency & Library Incompatibility** | `DEF-002` | 1 | $5.0\%$ | $90.0\%$ | Useful Many |
| **9** | **Concurrency & Database Locking** | `DEF-001` | 1 | $5.0\%$ | $95.0\%$ | Useful Many |
| **10** | **Environment & Harness Boundary** | `DEF-007` | 1 | $5.0\%$ | $100.0\%$ | Useful Many |
| **Total** | — | **`DEF-001`–`DEF-020`** | **20** | **100.0%** | — | **All 20 Verified Closed** |

> [!NOTE]
> **Historical Comparison (Stage 8 vs. Complete Project):** During Stage 8 baseline reporting (`DEF-001`–`DEF-008`), Interface Mismatches and Input Validation alone represented **62.5% ($5/8$)**. Following Stage 9 manual QA sweeps across Dual Modes and multi-instructor workflows (`DEF-009`–`DEF-020`), **UI/Client Ergonomics**, **Input Validation**, and **Contract Mismatches** account for **55.0% ($11/20$)**, with the top 5–6 Vital Few categories spanning **75.0%–80.0%**.

---

## 3. High-Resolution Pareto Chart

Generated at 300 DPI directly from `tqm/generate_pareto.py` at `tqm/pareto_chart.png` (pre-release QA scope):

![Pre-Release Internal QA Defect Pareto Chart](pareto_chart.png)

```mermaid
xychart-beta
    title "Pre-Release QA Defect Frequency by Category (DEF-001 to DEF-020)"
    x-axis ["UI/UX Sync", "Validation", "Contracts", "Multi-Tenant", "HTTP Cache", "Game Engine", "State Gate", "Deps", "DB Lock", "Sandbox"]
    y-axis "Defects Logged" 0 --> 6
    bar [5, 3, 3, 2, 2, 1, 1, 1, 1, 1]
```

---

## 4. In-Depth Root Cause & Quality Engineering Insights

### 4.1 The Top Vital Few Drivers (Up to 80% Cumulative)

1. **UI / Real-Time Synchronization & Ergonomics (25.0% — 5 defects):**
   - *Incidents:* `DEF-010` (static greeting), `DEF-014` (lost student name on join collision), `DEF-015` (stale session analytics without refresh), `DEF-017` (mandatory HTML5 `required` blocking skipped answers), `DEF-018` (internal jargon in feedback).
   - *Poka-Yoke Resolution:* Onboarding `login_count`, sticky SSR `/join` form preserving Name & autofocusing Roll No., 4-second visibility-aware polling (`initSessionResultsMonitor`), removal of `required` on Assessment items, and clean student banners.
2. **Input Validation & Canonical Sanitization (15.0% — 3 defects):**
   - *Incidents:* `DEF-004` (hidden `required` freeze), `DEF-006` (uncaught `ValidationError` 500), `DEF-013` (multi-space/case title bypass).
   - *Poka-Yoke Resolution:* Dynamic field toggle in `app.js`, global `ValidationError` flash formatting, `" ".join(v.split())` whitespace canonicalization, and dialect-safe `func.lower()` unique indexes across SQLite & PostgreSQL.
3. **Interface & Contract Mismatches (15.0% — 3 defects):**
   - *Incidents:* `DEF-003` (`QuizCreate` arg mismatch), `DEF-005` (`question_count` key drift), `DEF-008` (`list_by_quiz_id` repo alias).
   - *Poka-Yoke Resolution:* Polymorphic service signatures, repository aliases, and full-stack SSR page integration tests (`tests/test_pages.py` — 24 tests).
4. **Multi-Tenancy & Data Isolation (10.0% — 2 defects):**
   - *Incidents:* `DEF-011` (unscoped global dashboard/library) & `DEF-012` (cross-view Profile/Dashboard metric drift).
   - *Poka-Yoke Resolution:* `Quiz.creator_id` ownership FK + HTTP `403` guards and unified `SessionService.get_instructor_stats()` SSOT.
5. **HTTP Caching & Asset Pipeline Security (10.0% — 2 defects):**
   - *Incidents:* `DEF-009` (cached `app.js` breaking profile toggle / CSP leak) & `DEF-020` (browser bfcache leaking logged-out dashboard/home state).
   - *Poka-Yoke Resolution:* Strict CSP Level 3 JS consolidation in `app.js`, `no-cache, must-revalidate` for `/static/`, and `no-store, no-cache, must-revalidate` for dynamic HTML routes.
6. **Game Engine Variety (5.0% — 1 defect at 80% cutoff):**
   - *Incident:* `DEF-019` (drawing powerups with replacement across consecutive 3-streaks).
   - *Poka-Yoke Resolution:* Persisted `history_awarded` inside `game_state_json` for non-repeating distinct drops across `50:50`, `Double Surge`, and `Second Chance`.

### 4.2 The Useful Many (20% — 4 defects)
- **`DEF-016` (Session State Machine):** Server `status != 'active'` checks + `/join?ended=` student eviction.
- **`DEF-002` (Dependency Conflict):** Replaced legacy `passlib` with native `bcrypt`.
- **`DEF-001` (SQLite Concurrency Lock):** Added `check_same_thread=False`, WAL pragmas, and PostgreSQL portability.
- **`DEF-007` (Harness Loopback Boundary):** Documented Windows asyncio TestClient socket requirement.

---

## 5. Statistical Quality Control (SQC) Conclusion

Addressing the top Vital Few defect drivers permanently eliminated recurring defects across ergonomics, validation, interface contracts, tenant isolation, and cache security. Across the complete **130 automated tests** (`14` test modules) and **34 manual verification scenarios** (**164 total checks**), the platform sustains **zero open defects** and a **$100\%$ pass rate**.
