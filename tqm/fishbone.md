# Pre-Release Internal QA & Design Ishikawa (Fishbone) Analysis

**Project:** Online Quiz System (**QuizzUp**) — Quality-Engineered Multi-Tier Anti-Duplicate Architecture  
**Course:** BBAT104 — Fundamentals of Total Quality Management  
**Baseline:** Baseline No. 9 (Quality Goal Implementation)  
**Milestone:** Stage 8+ — Pre-Release QA Root Cause & Design Prevention Synthesis  
**Scope Notice:** *Proactive design-stage failure analysis paired with internal QA bugs `DEF-001`–`DEF-026`. Not post-launch real-world production telemetry.*  
**Standard:** ISO 9001:2015 Clause 10.2 (Nonconformity and Corrective Action)  
**Last Updated:** 2026-12-16

> [!NOTE]
> **Methodological Scope Clarification:** Unlike a post-deployment customer-incident Fishbone, this 6M Ishikawa model combines **proactive design-time risk mapping** with **internal development and browser QA bugs (`DEF-001`–`DEF-026`)** observed while hardening Goal Q06 (Reduce Duplicate Entries). It feeds directly into the Module-Mapped FMEA ([`fmea.md`](fmea.md)) and 4-Tier Architecture rather than claiming live production field statistics.  

---

## 1. Problem Statement & Context

In academic online examination platforms, **duplicate entries** and **state integrity breaches** represent severe threats to assessment reliability. Unchecked systems fail across multiple vectors:
- **Duplicate Quizzes:** Instructors creating redundant assessments differing only by casing or accidental extra spacing (`DEF-013`).
- **Duplicate Questions:** Identical prompts added within a single quiz, skewing point totals.
- **Duplicate Student Enrollments:** Students joining the same live session from multiple browser tabs or retrying laggy forms (`DEF-014`).
- **Duplicate Submissions & Retries:** Network double-clicks or unguarded practice-mode retries creating duplicate `Submission` rows (`FR-17`).

The **Ishikawa (Fishbone) Diagram** systematically analyzes root causes across the **6M Framework** (Man, Machine, Method, Material, Measurement, Milieu).

---

## 2. High-Resolution Ishikawa Fishbone Diagram

The 300 DPI graphical diagram is saved at `tqm/ishikawa_fishbone.png` (pre-release QA & design scope):

![Pre-Release Internal QA Ishikawa Fishbone Diagram](ishikawa_fishbone.png)

### 2.1 Native Mermaid Representation

```mermaid
flowchart LR
    subgraph 6Ms["Root Causes of Duplicate Entries (6Ms)"]
        direction TB
        
        subgraph TopBranches["Top Causes"]
            direction LR
            subgraph Man["1. MAN (People)"]
                M1["• Double-clicking Submit Button"]
                M2["• Opening Multiple Browser Tabs"]
                M3["• Impatient Retries during Lag"]
                M4["• Instructor Accidental Copy-Paste"]
            end
            
            subgraph Method["2. METHOD (Process)"]
                ME1["• Missing Search-Before-Add Check"]
                ME2["• Absence of Confirmation Dialogs"]
                ME3["• Non-Idempotent REST Endpoints"]
                ME4["• Lack of Atomic Database Transactions"]
            end
            
            subgraph Machine["3. MACHINE (Technology)"]
                MA1["• High Network Latency & Server Lag"]
                MA2["• Unthrottled API Ingestion"]
                MA3["• SQLite File-Lock Concurrency Flaws"]
                MA4["• Browser Cache / bfcache State Leaks"]
            end
        end

        subgraph BottomBranches["Bottom Causes"]
            direction LR
            subgraph Material["4. MATERIAL (Data)"]
                MT1["• Unsanitized Multi-Space Variations"]
                MT2["• Inconsistent Letter Casing (A vs a)"]
                MT3["• Empty / Blank Input Payloads"]
                MT4["• Inconsistent MCQ Option Lists"]
            end
            
            subgraph Measurement["5. MEASUREMENT (Testing)"]
                MS1["• Lack of Edge-Case Concurrency Tests"]
                MS2["• Incomplete Schema Validation Rules"]
                MS3["• Single-Threaded Mock Test Bias"]
                MS4["• Unvalidated UI & Cache Assertions"]
            end
            
            subgraph Milieu["6. MILIEU (Environment)"]
                MI1["• Simultaneous Classroom Exam Starts"]
                MI2["• Flaky Campus Wi-Fi Dropouts"]
                MI3["• Cross-Browser HTML5 DOM Quirks"]
                MI4["• Restricted Execution Sandboxes"]
            end
        end
    end

    Spine(["CENTRAL PROBLEM SPINE"])
    Effect["EFFECT:<br><b>Duplicate Entries in<br>Online Assessments</b>"]

    TopBranches --> Spine
    BottomBranches --> Spine
    Spine --> Effect

    classDef effect fill:#ef4444,stroke:#b91c1c,stroke-width:2px,color:#fff;
    class Effect effect;
```

---

## 3. Detailed Root-Cause Analysis across the 6Ms

| Category (6M) | Specific Root Cause Mechanism | Impact on System | Implemented Engineering Defense (Poka-Yoke) |
| :--- | :--- | :--- | :--- |
| **1. Man (People)** | • **Impatient Double-Clicking:** Rapid clicks on submit/create during latency.<br>• **Multi-Tab Join:** Students opening parallel tabs or retrying after form errors (`DEF-014`). | Multiple identical records or wasted user rework. | **Tier 4 (Poka-Yoke):** `app.js` disables submit buttons immediately (`Processing...`), confirmation modals guard critical actions, and `/join` sticky forms retain valid names while focusing Roll No. |
| **2. Method (Process)** | • **Blind INSERTs & Unguarded Retries:** Legacy inserts without existence checks; Learning Mode retries risking second rows.<br>• **Unclear Tenant/Close State:** Cross-instructor leaks (`DEF-011`) or post-close submissions (`DEF-016`). | Database bloat, accidental deletions, exam integrity leaks. | **Tier 3 (Service):** Canonical Search-Before-Add returns HTTP `409`; Learning Mode *Second Chance* executes SQL `UPDATE` in place; `creator_id` scoping & `status == 'active'` gates enforce strict boundaries. |
| **3. Machine (Technology)** | • **Unthrottled Endpoints & SQLite Locks (`DEF-001`):** Thread lock failures under concurrent writes.<br>• **Client Asset & bfcache Staleness (`DEF-009`, `DEF-020`):** Cached JS or post-logout Back-button HTML leaks. | Integrity crashes, silent UI failures, session privacy leaks. | **Tier 1 & HTTP Middleware:** PostgreSQL pooling / SQLite WAL (`check_same_thread=False`), relational `UNIQUE` indices, CSP Level 3 SSOT (`app.js`), and `Cache-Control: no-store` on HTML routes. |
| **4. Material (Data)** | • **Multi-Whitespace & Casing Variants (`DEF-013`):** `"  Stats   Quiz "` vs `"stats quiz"`.<br>• **Malformed Payloads:** Blank titles or MCQ keys absent from options. | Duplicates bypass binary exact-match constraints. | **Tier 2 & DB Functional Uniqueness:** Pydantic `" ".join(v.split())` canonicalization (`DEF-013`) paired with dialect-safe `func.lower()` unique indexes (SQLite + PostgreSQL parity) and option bounds checks. |
| **5. Measurement (Testing)** | • **Superficial Happy-Path Testing:** Initial testing missed multi-instructor, entitlement gating (`DEF-021`), cache headers, whitespace variants, and powerup drops (`DEF-019`). | Edge-case defects reached manual QA stages. | **152-Test Automated Regression Suite + 36 Manual Checks:** Dedicated tests across `16` modules (`test_pages.py`, `test_game_service.py`, `test_entitlements_and_inr_pricing.py`, `test_diagnostics.py`, `test_phase2..6`, etc.) achieve a `100%` pass rate (`188` checks total). |
| **6. Milieu (Environment)** | • **Classroom Spikes & Wi-Fi Dropouts:** Simultaneous joins and packet retries.<br>• **Hidden HTML5 DOM Quirks (`DEF-004`, `DEF-017`) & Sandbox Loops (`DEF-007`).** | Blocked non-MCQ/skip submissions; flaky test harnesses. | Dynamic JS `required`/`disabled` binding (`DEF-004`), optional answer support (`DEF-017`), idempotent HTTP `409` responses, and documented `BypassSandbox` runner parity. |

---

## 4. Synthesis: How the 4-Tier Defense Directly Counteracts the 6Ms

```
[6M Root Causes] 
       │
       ▼
[Tier 4: Poka-Yoke & HTTP Guards] ──> Blocks Man (Double-click, sticky join) & Machine cache leaks
       │
       ▼
[Tier 2: Pre-Add Canonicalization] ─> Blocks Material (Multi-whitespace, case, empty fields, bad MCQs)
       │
       ▼
[Tier 3: Service & State Guards]  ──> Blocks Method (Blind inserts, closed-room submits, tenant leaks)
       │
       ▼
[Tier 1: Relational DB & func.lower()]  ──> Blocks Machine race conditions & enforces 1 submission/question
       │
       ▼
[ZERO DUPLICATE ENTRIES GUARANTEED]
```
