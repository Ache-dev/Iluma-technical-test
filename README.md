# Iluma Alliance — Procurement Analytics Case Study

> **Applied Data and Analytics Integration — Take-Home Assessment**  
> Evaluating the true end-to-end economics of opportunistic (`Spot`) vs. scheduled (`Contract`) purchasing across transportation, storage cost, warehouse capacity, and shelf-life risk, plus a reusable dimensional data model proposal.

---

## Repository Structure

```text
.
├── docs/                                     # Original case brief and sample datasets (read-only)
├── src/                                      # Modular, tested Python analytics package
│   ├── config.py                             # Paths, brand styling tokens, and constants
│   ├── data_quality.py                       # Programmatic DQ-1..DQ-9 audit & standardization
│   ├── economics.py                          # Landed/holding costs, write-off & capacity models
│   └── visualization.py                      # Iluma-branded executive charts
├── tests/                                    # Automated unit & reconciliation tests (pytest)
├── analysis/                                 # Deliverable 1 — Reproducible Working Files
│   ├── 01_procurement_analysis.ipynb         # End-to-end Python notebook
│   ├── procurement_working_model.xlsx        # Auditable Excel model with live formulas
│   └── figures/                              # Exported executive charts
├── deliverables/                             # Deliverables 2 & 3 — Written Reasoning & AI Note
│   ├── case_study_reasoning.md               # <= 2 pages (Task 1 & Task 2 clearly separated)
│   ├── case_study_reasoning.pdf              # Branded PDF export (<= 2 pages)
│   ├── ai_usage_note.md                      # ~1/2 page AI usage & verification reflection
│   └── ai_usage_note.pdf                     # Branded PDF export (~1/2 page)
├── requirements.txt                          # Reproducible Python dependencies
└── README.md                                 # Project overview & reproduction guide
```

---

## Deliverables Map

1. **Working Files (`analysis/`):**
   - `analysis/01_procurement_analysis.ipynb` — Programmatic data-quality audit, apples-to-apples economic modeling, sensitivity analysis (write-off and shared capacity), and step-by-step walkthrough verification.
   - `analysis/procurement_working_model.xlsx` — Formula-driven Excel workbook reconciled to the cent against Python.
2. **Written Reasoning (`deliverables/case_study_reasoning.pdf`):**
   - Strictly `<= 2` pages with **Task 1 (Business & Procurement Interpretation)** and **Task 2 (Data Modeling & Structure)** clearly separated.
3. **AI Usage Note (`deliverables/ai_usage_note.pdf`):**
   - `~1/2` page documenting where AI was used, where it was deliberately not used, and specific verification catches.

---

## Quick Start

```bash
pip install -r requirements.txt
pytest -v
```

*(Full numerical findings and walkthrough highlights will be populated upon completion of `TASK-2.1` through `TASK-5.2`.)*
