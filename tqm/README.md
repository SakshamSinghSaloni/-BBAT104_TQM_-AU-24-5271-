# TQM & SQC Engineering Artefacts (`QuizzUp v3.1`)

This directory houses the complete **Total Quality Management (TQM)** and **Statistical Quality Control (SQC)** toolkit for **Project BBAT104 (`QuizzUp` — Online Quiz & Proctored Assessment System)**, governed under Quality Goal **`Q06: Reduce Duplicate Entries`**, authored by **Saksham Singh Saloni (`AU-24-5271`)**.

---

## 1. Review 3 & 4 Interactive Excel Workbooks & Visualizations

| Deliverable | Format | Key Contents & Live Formulas |
| :--- | :--- | :--- |
| **[Stakeholder Analysis Workbook](BBAT104_Stakeholder_Analysis_[AU-24-5271].xlsx)** | `.xlsx` (4 sheets + Chart) | Complete 11-column **Stakeholder-to-Module Traceability Matrix** (25 rows across `M01`–`M13`), Stakeholder Register (`SH-01`–`SH-12`), `VoS-01`–`VoS-33` CTQ flowdown, and `COUNTIF` Summary Dashboard |
| **[Module-Mapped FMEA Workbook](BBAT104_FMEA_Module_Risk_Matrix_[AU-24-5271].xlsx)** | `.xlsx` (3 sheets + Chart) | All **18 Failure Modes (`FM-01`–`FM-18`)** mapped to individual modules (`M01`–`M13`) & SIPOC processes with live `=S*O*D` RPN formulas, `SUMIF`/`COUNTIF`/`AVERAGEIF` module roll-up (`5,830 → 56`, **99.04%** drop), and AIAG/VDA S/O/D scales |
| **[House of Quality (HOQ) Workbook](BBAT104_House_of_Quality_HOQ_[AU-24-5271].xlsx)** | `.xlsx` (2 sheets + Chart) | Complete `10 × 10` QFD matrix (`CR-01`–`CR-10` vs. `EC-01`–`EC-10`) with live `SUMPRODUCT` & `RANK` formulas, competitive benchmarking, and Technical Roof Correlation Matrix |
| **[House of Quality Diagram](hoq_diagram.png)** | PNG (300 DPI) | Visual House of Quality diagram with roof synergies (`++`/`+`), mitigated trade-off (`-`), weighted technical priorities (`#1 EC-01`), and competitive assessment curve |
| **[Pre-Release QA Pareto Chart](pareto_chart.png)** | PNG (300 DPI) | Internal development & browser QA Pareto (`DEF-001`–`DEF-026` pre-deployment scope only — not field telemetry) |
| **[Pre-Release QA Fishbone Diagram](ishikawa_fishbone.png)** | PNG (300 DPI) | Proactive 6M & internal QA root-cause breakdown for **Duplicate Entries, Race Conditions & Stale State** |

---

## 2. Markdown Reports & Reproducible Python Generators

| Document | Generator Script | Scope & Verification Summary |
| :--- | :--- | :--- |
| **[House of Quality Report](hoq.md)** | [`generate_hoq.py`](generate_hoq.py) | QFD prioritization (`EC-01` **14.9%** + `EC-10` **13.7%** + `EC-07` **11.9%** = **40.5%** top engineering leverage) & roof mitigation analysis (`152/152` pytest + `13` PG migrations) |
| **[SIPOC Process Diagrams](sipoc.md)** | — | End-to-end **Supplier → Input → Process → Output → Customer** flows across all 3 lifecycles (Authoring, Ephemeral Live Room, and SaaS + Proctored Real CBT + Diagnostics) + `188` verification checks |
| **[FMEA Risk Assessment](fmea.md)** | [`generate_fmea_excel.py`](generate_fmea_excel.py) | Module- and process-mapped FMEA (`FM-01`–`FM-18`): total RPN reduced from **5,830** (`avg 323.9`) to **56** (`avg 3.1`) — **99.04%** reduction |
| **[Pre-Release QA Pareto (80/20)](pareto.md)** | [`generate_pareto.py`](generate_pareto.py) | Internal QA stratification of **`DEF-001`–`DEF-026`**: UI/Sync (`30.8%`) + Multi-Tenancy (`15.4%`) + Validation/Contracts (`23.1%`) + Cache/CSP (`11.5%`) = **80.8% Top 5** *(pre-release QA only)* |
| **[Pre-Release QA Fishbone (6M)](fishbone.md)** | [`generate_fishbone.py`](generate_fishbone.py) | Proactive + internal QA 6M breakdown (Man, Method, Machine, Material, Measurement, Milieu) mapped to 4-Tier Poka-Yoke defenses *(pre-release scope)* |
| **[PDCA Continuous Improvement Log](pdca.md)** | — | **5 Cycles** (`v1.0` PySide6 Desktop → `v2.0` Web/FastAPI → `v2.1` Streaks/Anti-Leak → `v2.2` Analytics/Logout Cache → `v3.0` Multi-Tenant SaaS & Proctored CBT) |
| **[Stakeholder Excel Generator](generate_stakeholder_excel.py)** | [`excel_styles.py`](excel_styles.py) | Reproducible `openpyxl` generator for the 4-sheet Stakeholder & VoS workbook |

---

## 3. Regenerating All TQM Artefacts

*Requires optional TQM build packages (`openpyxl`, `matplotlib`, `numpy` — installed inside `venv`):*

```powershell
.\venv\Scripts\python.exe -m tqm.generate_stakeholder_excel
.\venv\Scripts\python.exe -m tqm.generate_fmea_excel
.\venv\Scripts\python.exe -m tqm.generate_hoq
.\venv\Scripts\python.exe -m tqm.generate_pareto
.\venv\Scripts\python.exe -m tqm.generate_fishbone
```
