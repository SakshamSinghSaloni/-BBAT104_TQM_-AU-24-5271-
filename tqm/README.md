# Total Quality Management (TQM) Artefacts

**Course:** BBAT104 — Fundamentals of Total Quality Management  
**Baseline:** Baseline No. 9 (Quality Goal Implementation)  
**Project:** Online Quiz System (**QuizzUp**) — Quality-Engineered Multi-Tier Anti-Duplicate Architecture  
**Milestone:** Stage 8+ — Synchronized TQM Quality & Hardening Artefacts  
**Standard Compliance:** ISO 9001:2015, ISO 9004:2018, AIAG & VDA FMEA Standard  
**Last Updated:** 2026-12-02  

---

## Executive Index of TQM Artefacts

This directory contains the formal Total Quality Management analysis and empirical verification documents synchronized with all 9 modules, **20 closed defects (`DEF-001`–`DEF-020`)**, **99 automated tests**, and **26 manual test scenarios**:

| Artefact | Document | Graphical Assets | Key Highlights & Outcomes |
| :--- | :--- | :--- | :--- |
| **1. SIPOC Process Map** | [sipoc.md](sipoc.md) | Mermaid Flowcharts | High-level process boundaries, inputs/outputs, and CTQ measures covering *Auth & Authoring*, *Assessment Mode*, and *Learning Mode* lifecycles. |
| **2. FMEA Matrix** | [fmea.md](fmea.md) | Mermaid Risk Chart | Expanded Failure Mode and Effects Analysis evaluating **10 failure modes (`FM-01`–`FM-10`)**. Quantifies a **$98.98\%$ overall RPN risk reduction** ($3,250 \rightarrow 33$). |
| **3. Pareto Analysis** | [pareto.md](pareto.md) | [pareto_chart.png](pareto_chart.png) (300 DPI) | Statistical Quality Control (SQC) Pareto distribution across **all 20 empirical defects (`DEF-001`–`DEF-020`)** matching `docs/defect-log.md §3`. Top 3 categories = $55.0\%$; Top 6 = $80.0\%$. |
| **4. Ishikawa (Fishbone)** | [fishbone.md](fishbone.md) | [ishikawa_fishbone.png](ishikawa_fishbone.png) (300 DPI) | Cause-and-Effect root-cause analysis across the **6M framework** (Man, Machine, Method, Material, Measurement, Milieu), including canonical `NOCASE` & anti-bfcache defenses. |
| **5. Deming PDCA Cycle** | [pdca.md](pdca.md) | Mermaid Cyclic Flowchart | Synthesis of all **4 evolutionary Kaizen cycles** spanning DB foundation, desktop-to-web pivot, 4-tier Q06 defense, Dual Modes, and Stage 9 hardening. |

---

## Regenerating Visual Assets

To regenerate the high-resolution 300 DPI charts:

```powershell
# In project root:
.\venv\Scripts\activate

# 1. Regenerate Pareto Chart (20 Empirical Defects):
python tqm/generate_pareto.py

# 2. Regenerate Ishikawa Fishbone Diagram (6M Framework):
python tqm/generate_fishbone.py
```
