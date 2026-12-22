# Iluma Alliance — Procurement Analytics Case Study

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-1A322F?style=flat-square&logo=python&logoColor=FAF36F)](requirements.txt)
[![Automated Tests](https://img.shields.io/badge/Pytest-6%2F6%20Passing-1A322F?style=flat-square)](tests/)
[![Excel Model](https://img.shields.io/badge/Excel%20Formulas-%3E5%2C800%20Live%20Audited-0D2535?style=flat-square)](analysis/procurement_working_model.xlsx)
[![Executive Reasoning](https://img.shields.io/badge/Executive%20Brief-Strictly%202%20Pages%20(PDF)-1A322F?style=flat-square)](deliverables/case_study_reasoning.pdf)

> **Applied Data and Analytics Integration — Take-Home Assessment**  
> An end-to-end, auditable evaluation of whether opportunistic (`Spot`) purchasing truly outperforms scheduled (`Contract`) purchasing once **inbound freight, daily holding costs, physical warehouse capacity, and shelf-life expiry risk** are accounted for—paired with a **lightweight, extensible Star Schema** designed for cross-business-unit reuse.

**Quick Navigation:** [Deliverables Map](#1-deliverables-map-open-in--30-seconds) · [Analytical Funnel](#2-analytical--data-quality-funnel) · [Task 1: Executive Findings & Visuals](#3-task-1--business--procurement-interpretation) · [60-Second Walkthrough](#4-interview-walkthrough-calculator-verifiable-in--60-seconds) · [Data Quality & Deliberate Gaps](#5-data-quality-audit-dq-1-to-dq-9--deliberate-brief-gaps) · [Task 2: Data Model & Architecture](#6-task-2--data-modeling--extensible-architecture) · [Repository & Reproduction](#7-repository-architecture--reproduction-guide)

---

## 1. Deliverables Map (Open in < 30 Seconds)

All figures across the Executive PDF, Markdown reports, Jupyter Notebook, and formula-driven Excel workbook are **reconciled to the cent (`< $0.01 USD`)**.

| # | Case Deliverable | Primary File(s) | Scope & Audit Highlights |
|---|---|---|---|
| **1A** | **Working File (Python)** | [`analysis/01_procurement_analysis.ipynb`](analysis/01_procurement_analysis.ipynb) | Read-only ingestion of `docs/`, programmatic `DQ-1`–`DQ-9` audit, apples-to-apples costing, write-off & shared capacity sensitivity, walkthrough verification, and [`analysis/figures/`](analysis/figures/). |
| **1B** | **Working File (Excel)** | [`analysis/procurement_working_model.xlsx`](analysis/procurement_working_model.xlsx) | 6-tab auditable workbook with **>5,800 live standard Excel formulas** (`INDEX/MATCH`, `SUMIFS`, `COUNTIFS`, `AVERAGEIFS`), dynamic Write-off % input (`00_README_Assumptions!B6`), and 1-page walkthrough tab. |
| **2** | **Executive Reasoning (`<= 2` pages)** | [`deliverables/case_study_reasoning.pdf`](deliverables/case_study_reasoning.pdf) · [`[MD]`](deliverables/case_study_reasoning.md) | **Strictly 2 pages:** Page 1 = **Task 1** (Business & Procurement Interpretation); Page 2 = **Task 2** (Data Modeling & Structure with Star Schema). |
| **3** | **AI Usage Note (`~½` page)** | [`deliverables/ai_usage_note.pdf`](deliverables/ai_usage_note.pdf) · [`[MD]`](deliverables/ai_usage_note.md) | Concise reflection (~½ page) covering where AI accelerated work, where human judgment led, and three concrete errors/omissions caught during verification. |

---

## 2. Analytical & Data Quality Funnel

No records in `docs/` were modified, and no anomalies were silently dropped or imputed. Every transformation is tracked via explicit boolean flags (`dq_*`) from raw ingestion to final deliverables:

```mermaid
flowchart LR
    classDef forest fill:#1A322F,stroke:#1A322F,color:#FFFFFF,font-weight:bold
    classDef navy fill:#0D2535,stroke:#0D2535,color:#FFFFFF
    classDef neutral fill:#F4F5F5,stroke:#1A322F,color:#1A322F
    classDef alert fill:#FBE9E7,stroke:#B83A2D,color:#8E251B
    classDef accent fill:#FAF36F,stroke:#1A322F,color:#1A322F,font-weight:bold

    A["Raw SAP & Aux Extracts (165 PO Lines in docs/)"]:::forest --> B["Conformed Layer (DQ-1..DQ-9 Flags & Code Normalization)"]:::navy

    B --> C["Excluded Non-Storable: 22 Logistics Services + 18 UNKNOWN"]:::alert
    B --> D["Physical Goods Subtotal (125 Storable PO Lines)"]:::neutral

    D --> E["Excluded Incomplete: 8 Physical POs Missing Freight or Days"]:::alert
    D --> F["Core Physical Universe (117 Complete Physical POs)"]:::accent

    F --> G["Apples-to-Apples Costing + Write-off & Capacity Sensitivity"]:::forest
    G --> H["Reconciled Outputs: Notebook + Excel + 2-Page PDF"]:::navy
```

---

## 3. Task 1 — Business & Procurement Interpretation

### Executive Verdict
Opportunistic (`Spot`) purchasing is **not uniformly profitable or unprofitable—its economics split sharply by material perishability and daily holding cost**:
- **Money Lost in `Raw Materials` (`n = 19`):** Even under a conservative **`$0` write-off floor**, prolonged storage (`114` median days vs. `24` days on `Contract`, at high daily rates of `$0.0265–$0.0629/u/day`) adds **`$5.35/u` median holding cost**, wiping out the `15.1%` headline price discount (`-$0.70/u` median net; **`-$193,793`** total at 0% write-off, or **`-$45,008`** excluding 2 capacity-breaching outliers). Worse, **84.2% (16/19)** exceed their `42–90` day shelf life, exposing the business to **`-$508,516`** (Proportional excess-days proxy) up to **`-$2,418,297`** (100% full-batch write-off).
  Conditions: 6 of 19 saved money before write-off, including all 3 consumed within shelf life; median break-even stay is about 76 days. One order (`PO10139-S`) is 71% of the loss.
- **Value Created in `Packaging` (`n = 15`) & `MRO / Spare Parts` (`n = 10`):** Long shelf lives (`828–2,369` days → **0% expired**) and ~7–10× lower storage rates (`$0.0034–$0.0118/u/day`) keep holding costs modest (`$0.58/u` and `$0.84/u`), preserving **`+$1.39/u` (`+$57,633` total)** in Packaging and **`+$2.32/u` (`+$40,112` total)** in MRO—**completely invariant across 0%–100% write-off scenarios**.

### Category × Buying Mode Economic Summary (`n = 117` Complete Physical POs)

> **Apples-to-Apples Baseline:** Rather than comparing full `Spot` landed + holding cost against raw benchmark unit price alone (which unfairly ignores routine `Contract` freight and storage), each order's effective unit cost (`UnitPrice + Transport/Qty + Days × StorageRate`) is benchmarked against a `Contract` total-cost baseline: `ReferencePrice + Category Median Contract Transport/u + (Category Median Contract Days × StorageRate)`.

| Category | Buying Mode | Orders | Median Stay (vs. Shelf Life) | Expired % | Median Discount vs. Bench | Median Storage (`$/u`) | Median Net Savings (`$/u`, 0% WO) | Total Net Savings (`0% WO`) | Total Net Savings (`Prop. WO`) | Total Net Savings (`100% WO`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Raw Materials** | Contract | 35 | 24d (65d) | 2.9% | +0.5% | $1.19 | +$0.12 | +$15,689 | +$14,091 | +$9,765 |
| **Raw Materials** | **Spot** | **19** | **114d (65d)** | **84.2%** | **+15.1%** | **$5.35** | **-$0.70** | **-$193,793** | **-$508,516** | **-$2,418,297** |
| **Packaging** | Contract | 8 | 27.5d (1,179d) | 0.0% | +1.3% | $0.21 | +$0.19 | +$3,913 | +$3,913 | +$3,913 |
| **Packaging** | **Spot** | **15** | **142d (1,179d)** | **0.0%** | **+15.2%** | **$0.58** | **+$1.39** | **+$57,633** | **+$57,633** | **+$57,633** |
| **MRO / Spare Parts** | Contract | 30 | 25d (1,301d) | 0.0% | +1.5% | $0.23 | +$0.24 | +$16,029 | +$16,029 | +$16,029 |
| **MRO / Spare Parts** | **Spot** | **10** | **107.5d (1,387d)** | **0.0%** | **+14.4%** | **$0.84** | **+$2.32** | **+$40,112** | **+$40,112** | **+$40,112** |

### Executive Visuals

#### 1. Unit Cost Decomposition (`Contract` vs. `Spot`)
![Unit Cost Decomposition](analysis/figures/01_unit_cost_decomposition.png)

#### 2. Storage Duration vs. Material Shelf Life
![Storage vs Shelf Life](analysis/figures/02_storage_vs_shelflife.png)

#### 3. Shared Warehouse Capacity Utilization Across All Three Centers
![Warehouse Capacity Utilization](analysis/figures/03_warehouse_capacity_utilization.png)

### Recommended Pre-Buy "Spot Go / No-Go" Guardrail

```mermaid
flowchart TD
    classDef forest fill:#1A322F,stroke:#1A322F,color:#FFFFFF,font-weight:bold
    classDef navy fill:#0D2535,stroke:#0D2535,color:#FFFFFF
    classDef alert fill:#FBE9E7,stroke:#B83A2D,color:#8E251B,font-weight:bold
    classDef accent fill:#FAF36F,stroke:#1A322F,color:#1A322F,font-weight:bold

    Start["Candidate Opportunistic (Spot) Offer"]:::navy --> G0{"Physical Storable Item & Valid Benchmark?"}
    G0 -- "No (Service / UNKNOWN / Unverified)" --> Reject["HOLD / ROUTE TO MASTER DATA & CONTRACT"]:::alert
    G0 -- "Yes" --> G1{"Gate 1: Net Landed + Holding Savings > $0 vs. Contract?"}
    G1 -- "No" --> Reject
    G1 -- "Yes" --> G2{"Gate 2: Projected Days in Storage <= 80% of ShelfLifeDays?"}
    G2 -- "No (High Expiry Risk - Typical Raw Materials)" --> Reject
    G2 -- "Yes" --> G3{"Gate 3: Projected Center Occupancy <= 85% Capacity?"}
    G3 -- "No (Capacity Breach Risk)" --> Split["CAP / SPLIT VOLUME OR DEFER DELIVERY"]:::alert
    G3 -- "Yes" --> Approve["APPROVE SPOT PO (Target: Packaging & MRO)"]:::accent
```

---

## 4. Interview Walkthrough (Calculator-Verifiable in < 60 Seconds)

Both representative `Spot` orders can be verified directly on tab `05_Walkthrough_Example` of [`analysis/procurement_working_model.xlsx`](analysis/procurement_working_model.xlsx):

| Step / Metric | `PO10005-S` — Raw Materials (Value Destroyed) | `PO10011-N` — Packaging (Value Created) |
|---|---:|---:|
| **Material & Center** | `MAT-1005` Amino Acid Blend (`South Plant`) | `MAT-1009` PP Woven Bags 25kg (`North Plant`) |
| **Order Quantity** | `1,572` units | `1,203` units |
| **Reference Benchmark Price** | `$8.18 / u` | `$21.39 / u` |
| **Quoted `Spot` Unit Price** | `$6.54 / u` (**20.0% headline discount**) | `$17.59 / u` (**17.8% headline discount**) |
| **`+` Inbound Transport / Unit** | `+$0.48 / u` (`$754.74 / 1,572`) | `+$1.19 / u` (`$1,432.91 / 1,203`) |
| **`+` Holding Cost / Unit** | **`+$9.21 / u`** (`150d × $0.0614/u/d`) | **`+$0.58 / u`** (`172d × $0.0034/u/d`) |
| **`=` Effective `Spot` Unit Cost (0% WO)** | **`$16.23 / u`** | **`$19.37 / u`** |
| **Apples-to-Apples `Contract` Baseline** | `$10.27 / u` (`$8.18 + $0.61 + 24d×$0.0614`) | `$21.97 / u` (`$21.39 + $0.49 + 27.5d×$0.0034`) |
| **Net Savings / (Loss) per Unit (0% WO)** | **`-$5.96 / u` (`-$9,374` total)** | **`+$2.61 / u` (`+$3,135` total)** |
| **Shelf-Life & Write-off Exposure** | **Expired:** `150d > 42d` (+108d overdue; up to `$10,281` WO) | **Safe:** `172d << 1,034d` (862d buffer; **0% expiry risk**) |

---

## 5. Data Quality Audit (`DQ-1` to `DQ-9`) & Deliberate Brief Gaps

### Explicit Decisions on the Two Deliberate Brief Gaps
1. **Gap 1 — Missing Expiry / Disposal Cost (`Write-off`):** Evaluated first at a conservative **`$0` write-off floor** (proving `Raw Materials Spot` already loses money before any spoilage penalty), followed by explicit sensitivity layers on expired lots (`DaysInStorage > ShelfLifeDays`): **Proportional** (`(Days - ShelfLife) / Days`, simulating gradual drawdown), **25%**, **50%**, and **100%** (strict regulated-lot rejection).
2. **Gap 2 — Warehouse Storage Capacity Rules:** Analyzed at two transparent levels:
   - *Level 1 (Absolute single-order breach):* **3 `Spot` orders** individually exceed 100% of their entire center's capacity even if the warehouse were completely empty: `PO10072-P` (`19,043 > 18,000 u`, **105.8%**), `PO10139-S` (`43,496 > 42,000 u`, **103.6%**), and `PO10156-N` (`60,785 > 60,000 u`, **101.3%**).
   - *Level 2 (Shared concurrent occupancy):* Modeling active physical lots across `[OrderDate, OrderDate + DaysInStorage)` exceeds 100% capacity at **all 3 centers in H1 2024** under both a **Block upper bound** (peaks in May: `196.7%` Port `P` [96d], `142.7%` South `S` [95d], `123.1%` North `N` [92d]) and a **50% Linear drawdown proxy** (peaks February–March: `139.5%` `P`, `121.1%` `S`, `110.7%` `N`). *Explicit caveats:* Jan-1 opening stock, delivery lead times, and zone fungibility are unobserved.

### Programmatic Data Quality Ledger (`DQ-1` to `DQ-9`)

| Flag ID | Anomaly Detected | Flagged Rows | Analytical Treatment |
|---|---|---:|---|
| `DQ-1` | Leading zeros in `MaterialCode` (`MAT-01004`, `MAT-01015`) | **16** | Normalized to canonical `MAT-XXXX` while preserving `MaterialCode_raw`; achieves 100% master join. |
| `DQ-2` | `POSampleID` suffix vs. `Center` conflict (`PO10045-S`→`P`, `PO10121-N`→`S`) | **2** | Flagged (`dq_center_mismatch`); retained `Center` in base run and raised as Task 2 governance rule. |
| `DQ-3` | `OrderDate` outside Jan–Sep 2024 window (`PO10088-S` on `2023-12-18`) | **1** | Flagged (`dq_outside_window`); plausible Jan-2024 delivery (`Contract` PO, negligible impact). |
| `DQ-4` | Missing `TransportCostUSD` (4), `DaysInStorage` (5), `NegotiatorID` (12) | **4 / 5 / 12** | Never silently imputed; 8 incomplete physical rows excluded from complete total-cost rollups. |
| `DQ-5` | `Logistics Services` (22) & `UNKNOWN` (18) carrying `DaysInStorage` | **40** | Excluded from physical holding/capacity (`NaN`, never `$0` in physical averages); flagged for MDM cleanup. |
| `DQ-6` | Single `Spot` order exceeding 100% of center capacity | **3** | Reported as operational control breach; all category metrics verified both **with and without** these 3 outliers. |
| `DQ-7` | Missing direct `(MaterialCode, Center)` benchmark (15 of 75 pairs absent; Q3 lag) | **28** | Matched latest benchmark `<= OrderDate`; missing pairs use material/category `Contract` median fallback. |
| `DQ-8` | Manual `BuyingMode` label anomalies (`PO10054-N` Contract expired; 2 Spot > bench) | **1 (+2)** | Highlighted as confidence limit in Task 1 and replaced by deterministic SAP rule in Task 2 (`dim_buying_mode`). |
| `DQ-9` | Duplicated `BatchNumber` across distinct POs and centers | **6** | Flagged (`dq_duplicate_batch`); motivates composite `po_line_key` + daily batch snapshot in Task 2. |

---

## 6. Task 2 — Data Modeling & Extensible Architecture

*(Design proposal only—intentionally not implemented in production pipelines per brief instructions.)*

### Three-Layer Lakehouse Flow

```mermaid
flowchart LR
    classDef forest fill:#1A322F,stroke:#1A322F,color:#FFFFFF,font-weight:bold
    classDef navy fill:#0D2535,stroke:#0D2535,color:#FFFFFF
    classDef neutral fill:#F4F5F5,stroke:#1A322F,color:#1A322F
    classDef accent fill:#FAF36F,stroke:#1A322F,color:#1A322F,font-weight:bold

    S1["SAP ERP (POs, Goods Receipts, Outline Agreements)"]:::neutral --> L1["1. Raw / Landing (Immutable Extracts & Raw Keys)"]:::navy
    S2["Auxiliary Masters (Benchmarks, Capacities, Shelf Life)"]:::neutral --> L1
    L1 --> L2["2. Conformed / Silver (dbt: Canonical Codes, Physical Filter, DQ Flags)"]:::forest
    L2 --> L3["3. Analytics Mart / Gold (Extensible Multi-BU Star Schema)"]:::accent
    L3 --> C1["Python / Jupyter (Sensitivity & Outlier R&D)"]:::neutral
    L3 --> C2["Excel / Power BI (Self-Service Spot Go/No-Go Simulator)"]:::neutral
```

### Gold Analytics Mart — Extensible Star Schema

```mermaid
erDiagram
    fact_purchase_order_line {
        string po_line_key PK
        string po_number
        int order_date_key FK
        int delivery_date_key FK
        string material_key FK
        string center_key FK
        string supplier_key FK
        string negotiator_key FK
        string buying_mode_key FK
        string business_unit_key FK
        decimal order_quantity
        string base_uom
        decimal unit_price_usd
        string batch_number
        string dq_status_flag
    }

    fact_order_cost_component {
        string cost_component_key PK
        string po_line_key FK
        string cost_type "Purchase | Transport | Storage | WriteOff | Duties"
        string cost_basis "Actual | Estimated | Modeled"
        decimal amount_usd
        string assumption_version
    }

    fact_batch_inventory_snapshot {
        string snapshot_key PK
        string po_line_key FK
        int snapshot_date_key FK
        string center_key FK
        decimal qty_on_hand
        decimal qty_consumed
        decimal qty_expired_written_off
    }

    fact_price_benchmark {
        string benchmark_key PK
        string material_key FK
        string center_key FK
        int effective_date_key FK
        string price_type "Previous | Planned | MarketIndex"
        decimal reference_price_usd
    }

    dim_material {
        string material_key PK
        string canonical_material_code
        string category
        string material_group
        boolean is_physical_storable
        int shelf_life_days
        decimal storage_cost_per_unit_per_day
        date valid_from
        date valid_to
    }

    dim_center {
        string center_key PK
        string center_code
        string business_unit_key
        decimal storage_capacity_units
        string storage_zone_type
    }

    dim_buying_mode {
        string buying_mode_key PK
        string sap_doc_type
        string analytical_buying_mode
        string classification_rule
    }

    dim_material ||--o{ fact_purchase_order_line : "classifies"
    dim_center ||--o{ fact_purchase_order_line : "receives"
    dim_buying_mode ||--o{ fact_purchase_order_line : "governs"
    fact_purchase_order_line ||--o{ fact_order_cost_component : "breaks down costs"
    fact_purchase_order_line ||--o{ fact_batch_inventory_snapshot : "tracks lifecycle"
    dim_material ||--o{ fact_price_benchmark : "benchmarks"
    dim_center ||--o{ fact_price_benchmark : "scopes"
```

- **Zero-migration cost extensibility:** `fact_order_cost_component` stores cost elements vertically (`cost_type` + `cost_basis` = `Actual | Modeled`), allowing customs duties, insurance, working capital, or disposal fees to be added without altering table schemas.
- **True shared capacity & spoilage tracking:** `fact_batch_inventory_snapshot` decouples purchase transactions from physical warehouse drawdown and expiry.
- **Cross-BU readiness:** Conformed `business_unit_key`, `canonical_material_code` (`SCD Type 2` in `dim_material`), standardized `base_uom`, and USD normalization prevent SAP code collisions across business units.

---

## 7. Repository Architecture & Reproduction Guide

```text
.
├── docs/                                     # Original case brief & sample datasets (strictly read-only)
├── src/                                      # Clean, modular Python analytics package
│   ├── config.py                             # Paths, analytical constants, and brand tokens
│   ├── data_quality.py                       # Programmatic DQ-1..DQ-9 audit & conformed PO table
│   ├── economics.py                          # Apples-to-apples costing, write-off & shared capacity models
│   ├── visualization.py                      # Executive charts & walkthrough verification table
│   └── excel_builder.py                      # 6-tab formula-driven Excel working model generator
├── tests/                                    # Automated pytest verification & reconciliation suite
│   ├── test_data_quality.py                  # Asserts exact DQ-1..DQ-9 counts & 165-row join integrity
│   ├── test_economics.py                     # Asserts cost identities, NaN service exclusion & monotonicity
│   ├── test_walkthrough_and_charts.py        # Independent hand-arithmetic check & PNG export assertions
│   └── test_excel_model.py                   # Audits >5,800 Excel formulas, parens & Python baseline parity
├── analysis/                                 # Deliverable 1 — Reproducible Working Files
│   ├── 01_procurement_analysis.ipynb         # Executed end-to-end Jupyter Notebook
│   ├── procurement_working_model.xlsx        # Formula-driven Excel model for Procurement managers
│   └── figures/                              # Exported high-DPI executive figures
├── deliverables/                             # Deliverables 2 & 3 — Executive Reasoning & AI Note
│   ├── case_study_reasoning.pdf              # Strictly 2-page branded PDF (Task 1 = p.1, Task 2 = p.2)
│   ├── case_study_reasoning.md               # Markdown source for Task 1 & Task 2 reasoning
│   ├── ai_usage_note.pdf                     # ~1/2-page branded PDF reflection on AI usage & verification
│   └── ai_usage_note.md                      # Markdown source for AI usage note
├── requirements.txt                          # Reproducible Python dependencies
└── README.md                                 # Executive landing page & reproduction guide
```

### Quick Start & Automated Verification

```bash
pip install -r requirements.txt
pytest -v                  # Excel value reconciliation needs LibreOffice; skipped (and reported) without it
python scripts/build_pdfs.py  # rebuild the PDFs with headless Edge/Chrome
```

| Test Module | What It Guarantees |
|---|---|
| `tests/test_data_quality.py` | `165` raw → `165` conformed rows (no Cartesian join fan-out), 100% category match after normalizing `16` leading-zero codes, and exact `DQ-1`–`DQ-9` counts. |
| `tests/test_economics.py` | Exact cost identity (`Purchase + Transport + Storage == TotalCost`), strict `NaN` exclusion on non-storable services/`UNKNOWN`, write-off monotonicity (`0% <= Prop <= 100%`), and outlier robustness. |
| `tests/test_walkthrough_and_charts.py` | Independent calculator arithmetic on `PO10005-S` and `PO10011-N` (`diff < 1e-9`) and verified high-DPI PNG generation. |
| `tests/test_excel_model.py` | Balanced parentheses, zero error literals, chronological benchmark date ordering (`d1 <= d2 <= d3`), dynamic `WriteOffRate` linkage, and exact baseline parity across **>5,800 live Excel formulas**. |
