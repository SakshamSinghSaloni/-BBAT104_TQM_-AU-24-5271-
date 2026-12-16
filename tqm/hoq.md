# House of Quality (HOQ / QFD) — QuizzUp `v3.1`

**Project:** `QuizzUp` Online Quiz & Proctored Assessment System (`BBAT104`)  
**Quality Goal:** `Q06` — Reduce Duplicate Entries (with Zero-Defect SaaS & CBT Execution)  
**Interactive Excel Workbook:** [`BBAT104_House_of_Quality_HOQ_[AU-24-5271].xlsx`](BBAT104_House_of_Quality_HOQ_[AU-24-5271].xlsx) (live `SUMPRODUCT` and `RANK` formulas across 2 sheets)  
**Generator Script:** [`generate_hoq.py`](generate_hoq.py)  

---

## 1. House of Quality Diagram

![House of Quality (QFD) Diagram — QuizzUp Online Quiz System](hoq_diagram.png)

---

## 2. Customer Requirements ("WHATs") & Competitive Benchmarking

Derived from the 33 requirements in [`docs/voice-of-stakeholder.md`](../docs/voice-of-stakeholder.md) (`VoS-01`–`VoS-33`) and consolidated into 10 core Customer Requirements evaluated on a `1` (Poor) to `5` (Best-in-Class) benchmarking scale across three states:
- **Uncontrolled Web Form:** Typical ad-hoc online form without database uniqueness, tenant scoping, or duplicate guards.
- **Legacy `v1.0` (`QuizSystem`):** Single-machine PySide6 desktop app prior to the `v2.0` web pivot and `v3.0` SaaS/CBT release.
- **`QuizzUp v3.1` (Delivered):** Multi-tenant FastAPI web application with 4-tier duplicate defense, Learning Mode, Proctored Real CBT, and Assessment Diagnostic Reports.

| ID | Customer Requirement ("WHAT") | Imp. (1–5) | Uncontrolled Form | Legacy `v1.0` | `QuizzUp v3.1` |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `CR-01` | Zero duplicate quizzes & questions across tenants | **5** | 1 | 2 | **5** |
| `CR-02` | Zero duplicate enrollments & exam submissions | **5** | 1 | 2 | **5** |
| `CR-03` | Mistake-proof confirmations & sticky error recovery | **4** | 1 | 2 | **5** |
| `CR-04` | Fair normalized grading & skipped-item tolerance | **4** | 2 | 3 | **5** |
| `CR-05` | Hidden answer keys & anti-copy option shuffling | **5** | 1 | 3 | **5** |
| `CR-06` | Strict tenant isolation & logout cache protection | **5** | 1 | 1 | **5** |
| `CR-07` | Engaging Learning Mode streaks without score abuse | **4** | 1 | 1 | **5** |
| `CR-08` | Tamper-proof CBT timer, 5-state palette & resume | **5** | 1 | 1 | **5** |
| `CR-09` | Live browser proctoring & delayed CBT publish | **4** | 1 | 1 | **5** |
| `CR-10` | Cross-DB portability & zero-install browser access | **4** | 3 | 1 | **5** |
| | **Benchmark Average (1–5)** | | **1.3** | **1.7** | **5.0** |

---

## 3. Engineering Characteristics ("HOWs") & Priority Weights

Weighted using standard QFD matrix values (`●` Strong = `9`, `◎` Moderate = `3`, `▽` Weak = `1`), calculated as $\text{Absolute Weight}_j = \sum_{i=1}^{10} (\text{Importance}_i \times w_{i,j})$.

| EC ID | Engineering Characteristic ("HOW") | Opt. Dir | Target Specification (Verified in `v3.1`) | Abs. Weight | Rel. % | Priority Rank |
| :--- | :--- | :---: | :--- | :---: | :---: | :---: |
| **`EC-01`** | DB `UNIQUE` & `func.lower()` Constraints | ▲ | 0 duplicate rows; PostgreSQL/SQLite parity | **172** | **14.9%** | **#1** |
| **`EC-10`** | Automated Regression & Alembic CI Gate | ▲ | `152/152` pytest + `13` PG `--sql` migrations | **159** | **13.7%** | **#2** |
| **`EC-07`** | Tenant Scoping, CSP3 & `no-store` Headers | ▲ | 0 cross-tenant leaks / bfcache leaks | **138** | **11.9%** | **#3** |
| **`EC-04`** | Poka-Yoke Modals & Submit Locks | ▲ | 100% destructive/submit actions confirmed | **133** | **11.5%** | **#4** |
| **`EC-03`** | Search-Before-Add HTTP `409` Guards | ▲ | 100% pre-insert semantic collision block | **130** | **11.2%** | **#5** |
| **`EC-08`** | Server UTC Timer & `cbt_responses` Upsert | ▲ | 0 lost answers across disconnects/reloads | **93** | **8.0%** | **#6** |
| **`EC-05`** | Answer Stripping & Seeded Shuffling | ▲ | 0 answer-key leaks; deterministic shuffle | **91** | **7.9%** | **#7** |
| **`EC-02`** | Pydantic Whitespace & Bounds Validation | ▲ | 100% ingress trimmed & bounds-checked (`422`) | **90** | **7.8%** | **#8** |
| **`EC-09`** | Proctor Telemetry & `AuditLog` Trail | ▲ | 100% audited CBT interventions & heartbeats | **85** | **7.3%** | **#9** |
| **`EC-06`** | Normalized Skip-Tolerant Grading | ◎ | `strip().casefold()` deterministic scoring (`<100 ms`) | **67** | **5.8%** | **#10** |
| | **Total QFD Importance Score** | | | **1,158** | **100.0%** | |

*Key insight:* Just three foundational technical disciplines — **`EC-01` DB Uniqueness (`14.9%`)**, **`EC-10` Regression & Migration CI (`13.7%`)**, and **`EC-07` Tenant Isolation & Security Headers (`11.9%`)** — account for **40.5%** of all customer value delivery, directly mirroring `Q06` (Reduce Duplicate Entries) as the primary architectural driver.

---

## 4. Technical Roof Correlation Analysis (Synergies & Trade-Offs)

The roof triangle identifies how engineering controls reinforce or compete with one another:

- **Strong Positive Synergies (`++`):**
  - `EC-01` × `EC-02` × `EC-03`: Pydantic whitespace collapsing (`EC-02`) ensures Search-Before-Add HTTP `409` checks (`EC-03`) and case-insensitive SQL `UNIQUE` indexes (`EC-01`) agree on identical canonical keys.
  - `EC-01` × `EC-08`: Idempotent CBT answer auto-save (`EC-08`) depends directly on `UNIQUE(participant_id, question_id)` (`EC-01`) inside `cbt_responses` to eliminate duplicate response rows during rapid option switching or reconnects.
  - `EC-01` × `EC-10`: Cross-DB `func.lower()` functional index behavior (`EC-01`) is regression-locked by running PostgreSQL offline SQL migration validation (`EC-10`).
- **Supporting Synergies (`+`):**
  - `EC-03` × `EC-04` (HTTP `409` feedback paired with sticky Poka-Yoke modals), `EC-01` × `EC-07` (composite tenant-scoped uniqueness `(institution_id, lower(title))`), `EC-05` × `EC-08` (seeded PRNG shuffling remains deterministic across CBT reloads), `EC-07` × `EC-09` (tenant scoping enforces proctor authorization and `AuditLog` accountability).
- **Mitigated Trade-Off (`-`):**
  - `EC-08` × `EC-09` (**CBT Auto-Save Frequency vs. Telemetry Write Contention**): High-frequency candidate answer upserts (`EC-08`) alongside real-time proctor heartbeats, blur/tab-switch beacons, and 10-second polling (`EC-09`) can elevate SQLite write-lock contention or server load in large halls.
  - **Implemented Engineering Mitigation:** Event-driven answer saves (`POST .../save` on selection change rather than unconditional polling), client-side debounced telemetry beacons, single-row `cbt_responses` upsert scoped by `participant_id`, and slowapi HTTP `429` rate limiting.
