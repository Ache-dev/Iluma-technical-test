# Iluma Alliance — Procurement Analytics Case Study

> **Applied Data and Analytics Integration — Take-Home Assessment**  
> Evaluating whether opportunistic (`Spot`) purchasing is truly profitable versus scheduled (`Contract`) purchasing once transportation, storage cost, warehouse capacity, and shelf-life risk are accounted for—plus a simple, extensible data model proposal for future procurement and cross-BU reuse.

---

## Deliverables (Open in < 30 Seconds)

| # | Deliverable | Files | Highlights |
|---|---|---|---|
| **1A** | **Working File (Python)** | [`analysis/01_procurement_analysis.ipynb`](analysis/01_procurement_analysis.ipynb) | End-to-end DQ audit (`DQ-1`–`DQ-9`), apples-to-apples costing, write-off & shared capacity sensitivity, walkthrough verification, and 3 executive figures in [`analysis/figures/`](analysis/figures/). |
| **1B** | **Working File (Excel)** | [`analysis/procurement_working_model.xlsx`](analysis/procurement_working_model.xlsx) | 6-tab auditable workbook with >5,800 live standard Excel formulas (`INDEX/MATCH`, `SUMIFS`, `COUNTIFS`, `AVERAGEIFS`), editable Write-off % input (`00_README_Assumptions!B6`), and 1-page walkthrough tab. |
| **2** | **Executive Reasoning (`<= 2` pages)** | [`deliverables/case_study_reasoning.pdf`](deliverables/case_study_reasoning.pdf) ([MD](deliverables/case_study_reasoning.md)) | **Strictly 2 pages:** Page 1 = **Task 1** (Business & Procurement Interpretation); Page 2 = **Task 2** (Data Modeling & Structure with Star Schema diagram). |
| **3** | **AI Usage Note (`~½` page)** | [`deliverables/ai_usage_note.pdf`](deliverables/ai_usage_note.pdf) ([MD](deliverables/ai_usage_note.md)) | Concise reflection on where AI was used, where human judgment deliberately led, and three concrete verification catches from this project. |

---

## Executive Findings at a Glance

Across **117 complete physical orders** (from 165 total POs, explicitly excluding 22 non-storable `Logistics Services`, 18 `UNKNOWN` materials, and 8 physical lines with missing freight/storage fields):

- **Raw Materials `Spot` (`n=19`) destroys value even at `$0` write-off:** A `15.1%` median headline discount is wiped out by `114` median days in storage (`$5.35/u` storage vs. `$1.19/u` on `Contract`), yielding **`-$0.70/u` median net savings (`-$193,793` total; `-$45,008` excluding 2 capacity-breaching outliers)**. **84.2% (16/19)** exceed their shelf life, escalating losses to **`-$508,516`** (Proportional excess-days proxy) and up to **`-$2,418,297`** (100% full-lot write-off).
- **Packaging (`n=15`) & MRO / Spare Parts (`n=10`) `Spot` genuinely create value:** Long shelf lives (`828–2,369` days → **0% expired**) and low daily storage rates deliver **`+$1.39/u` (`+$57,633`)** in Packaging and **`+$2.32/u` (`+$40,112`)** in MRO—completely invariant across 0%–100% write-off scenarios.
- **Warehouse Capacity Control Failures:** Three single `Spot` orders exceed 100% of their warehouse's entire capacity (`PO10072-P`: 105.8%, `PO10139-S`: 103.6%, `PO10156-N`: 101.3%), and shared concurrent occupancy breaches 100% across all three centers in May 2024 under both Block (`123%–197%`) and Linear 50% drawdown (`111%–139%`) models.
- **60-Second Walkthrough Contrast:**
  - *Value Destroyed (`PO10005-S`, Raw Materials):* `$6.54` quoted (20.0% off `$8.18`) `+ $0.48` freight `+ $9.21` storage (`150d × $0.0614`) `= $16.23/u` vs. `$10.27/u` Contract baseline → **`-$5.96/u` (`-$9,374` at 0% WO)** + 108d past 42d shelf life.
  - *Value Created (`PO10011-N`, Packaging):* `$17.59` quoted (17.8% off `$21.39`) `+ $1.19` freight `+ $0.58` storage (`172d × $0.0034`) `= $19.37/u` vs. `$21.97/u` Contract baseline → **`+$2.61/u` (`+$3,135`)** with 862d shelf life remaining.

---

## Repository Structure & Reproduction

```text
.
├── docs/                                     # Original case brief & sample datasets (read-only)
├── src/                                      # Modular Python analytics & workbook/chart builders
│   ├── config.py                             # Paths, analytical constants, and brand tokens
│   ├── data_quality.py                       # Programmatic DQ-1..DQ-9 audit & standardization
│   ├── economics.py                          # Apples-to-apples costing, write-off & capacity models
│   ├── visualization.py                      # Executive charts & walkthrough table
│   └── excel_builder.py                      # Formula-driven Excel workbook generator
├── tests/                                    # Automated unit, walkthrough & formula audit tests
├── analysis/                                 # Deliverable 1 — Working Files & exported figures
├── deliverables/                             # Deliverables 2 & 3 — Executive Reasoning & AI Note
├── requirements.txt                          # Python dependencies
└── README.md                                 # Project overview & reproduction guide
```

To reproduce all calculations, regenerate the Excel model and figures, and run the full automated verification suite:

```bash
pip install -r requirements.txt
pytest -v
```
