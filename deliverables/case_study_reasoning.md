# Procurement Analytics Case Study — Executive Reasoning

---

## Task 1 — Business & Procurement Interpretation

### Executive Verdict
Opportunistic (`Spot`) purchasing is **not uniformly good or bad—its profitability is structurally split by material perishability and storage cost**. Across the **117 complete physical orders** (from 165 total POs, excluding 22 non-storable `Logistics Services`, 18 `UNKNOWN` materials, and 8 physical lines with missing transport/storage fields), `Spot` purchasing **loses money in `Raw Materials`** even under a zero-write-off floor, while **genuinely creating value in `Packaging` and `MRO / Spare Parts`**—provided order sizes respect warehouse capacity and are checked against current benchmarks.

### Claim 1: Raw Materials `Spot` Loses Money via Holding & Expiry Costs; Packaging and MRO Create Net Savings
- **How we measured it (apples-to-apples):** Rather than comparing total `Spot` cost against a raw benchmark price alone (which unfairly ignores `Contract` freight and routine ~24–28d storage), every physical order's effective unit cost—`UnitPrice + TransportCost/Qty + (DaysInStorage × StorageCost/u/day)`—was benchmarked against a `Contract` total-cost baseline: `ReferencePrice + Category Median Contract Transport/u + (Category Median Contract Days × StorageCost/u/day)`. Reference prices use the latest `(MaterialCode, Center)` benchmark on or before `OrderDate` (if no benchmark precedes the order, the earliest later one is used: 12 of 117 orders; missing pairs fall back to the same material's `Contract` median price, else its benchmarks at other centers).
- **Evidence across categories (n = 117 complete physical POs):**

| Category | Mode | Orders | Median Days (vs. Shelf Life) | Expired % | Median Discount vs. Bench | Median Storage ($/u) | Median Net Savings ($/u, 0% WO) | Total Net Savings (0% WO) | Total Net Savings (Prop. WO) | Total Net Savings (100% WO) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Raw Materials** | Contract | 35 | 24d (65d) | 2.9% | +0.5% | $1.19 | +$0.12 | +$15,689 | +$14,091 | +$9,765 |
| **Raw Materials** | **Spot** | **19** | **114d (65d)** | **84.2%** | **+15.1%** | **$5.35** | **-$0.70** | **-$193,793** | **-$508,516** | **-$2,418,297** |
| **Packaging** | Contract | 8 | 27.5d (1,179d) | 0.0% | +1.3% | $0.21 | +$0.19 | +$3,913 | +$3,913 | +$3,913 |
| **Packaging** | **Spot** | **15** | **142d (1,179d)** | **0.0%** | **+15.2%** | **$0.58** | **+$0.89** | **+$39,778** | **+$39,778** | **+$39,778** |
| **MRO / Spare Parts** | Contract | 30 | 25d (1,301d) | 0.0% | +1.5% | $0.23 | +$0.24 | +$16,029 | +$16,029 | +$16,029 |
| **MRO / Spare Parts** | **Spot** | **10** | **107.5d (1,387d)** | **0.0%** | **+14.4%** | **$0.84** | **+$2.32** | **+$40,112** | **+$40,112** | **+$40,112** |

- **Step-by-step walkthrough (verifiable in <60s):**
  - *Value Destroyed — `PO10005-S` (Amino Acid Blend, Raw Materials, 1,572 u):* Quoted `$6.54` vs. `$8.18` benchmark (**20.0% headline discount**), `+ $0.48` transport (`$754.74/1,572`), `+ $9.21` storage (`150d × $0.0614`) `= $16.23/u` effective cost vs. `$10.27/u` `Contract` baseline → **-$5.96/u (-$9,374 at 0% write-off)**, plus 108 days overdue past its 42-day shelf life (up to `$10,281` additional write-off exposure).
  - *Value Created — `PO10011-N` (PP Woven Bags 25kg, Packaging, 1,203 u):* Quoted `$17.59` vs. `$21.39` benchmark (**17.8% discount**), `+ $1.19` transport, `+ $0.58` storage (`172d × $0.0034`) `= $19.37/u` vs. `$21.97/u` `Contract` baseline → **+$2.61/u (+$3,135)** with 862 days of shelf life remaining (**0% expiry risk**).
- **Conditions and limits:** 6 of 19 Raw Materials `Spot` orders saved money before write-off, including all 3 consumed within shelf life (34–57 days); the median break-even stay against `Contract` is about 76 days. The sample is small and `PO10139-S` alone is 71% of the loss (without it: -$56.4K), so trust the direction more than the size.
- **Explicit treatment of Deliberate Gap 1 (Write-off):** The 100% scenario is a theoretical upper bound, not an expected loss: `DaysInStorage` runs until consumption, so these lots were used. Because disposal/spoilage cost is absent, we evaluate a conservative **$0 write-off floor** first, then sensitivity layers (`Proportional = (Days - ShelfLife)/Days` simulating gradual consumption, `25%`, `50%`, and `100%` full-lot rejection). Even excluding the 2 massive Raw Material capacity outliers (`n=17`), Raw Materials `Spot` remains negative at **-$0.70/u median (-$45,008 at 0% WO; -$147,952 Proportional; -$272,941 at 100% WO)**.

### Claim 2: Operational Control & Capacity Breaches Amplify `Spot` Risk Across All Three Centers
- **Explicit treatment of Deliberate Gap 2 (Capacity):**
  - *Level 1 (Absolute single-order breach):* Three `Spot` orders individually exceed 100% of their warehouse's entire capacity—`PO10072-P` (`19,043 > 18,000 u`, 105.8%), `PO10139-S` (`43,496 > 42,000 u`, 103.6%), and `PO10156-N` (`60,785 > 60,000 u`, 101.3%)—which cannot fit as recorded. Without these three orders no center exceeds 100% (Block peaks 30% North, 39% South, 91% Port), so confirm first that they are not data-entry errors or split deliveries.
  - *Level 2 (Shared concurrent occupancy):* Modeling active physical POs over `[OrderDate, OrderDate + DaysInStorage)` (assuming zero Jan-1 opening stock and `OrderDate` as receipt), all three centers exceed 100% in H1 2024 under both a Block upper bound, peaking in May (**196.7%** Port `P` [96d], **142.7%** South `S` [95d], **123.1%** North `N` [92d]), and a 50% Linear drawdown proxy, peaking February–March (**139.5%** `P`, **121.1%** `S`, **110.7%** `N`).
- **Data quality & governance findings (`DQ-1` to `DQ-9`):** We normalized 16 leading-zero codes (`MAT-01004`/`MAT-01015`), flagged 2 `POSampleID`/Center conflicts (`PO10045-S`, `PO10121-N`), 1 Dec-2023 order (`PO10088-S`), 28 lines lacking a direct `(Material, Center)` benchmark, 2 Packaging `Spot` orders priced *above* benchmark (`PO10018-P`, `PO10122-S`), 1 `Contract` order behaving like an expired `Spot` buy (`PO10054-N`: 89d > 65d), 6 rows with duplicated `BatchNumber`, and 40 non-storable orders carrying populated `DaysInStorage`.
- **Confidence limits & decision rule:** High confidence that long shelf life protects Packaging/MRO; moderate confidence on the Raw Materials loss before write-off and on exact dollar write-offs and concurrent capacity peaks due to missing opening stock, lead times, Q3 benchmark refreshes, and actual disposal policy. **Actionable guardrail:** Require pre-buy sign-off for any `Spot` order confirming `(a)` net savings after holding cost > 0, `(b)` projected stay `<= 80%` of `ShelfLifeDays`, and `(c)` projected center utilization `<= 85%`.

---

## Task 2 — Data Modeling and Structure

### Proposed Architecture: 3-Layer Lakehouse + Extensible Star Schema
To make this analysis repeatable across Procurement and combinable with other business units without rebuilding SAP pipelines, we propose a lightweight three-layer analytical model:
1. **Raw / Landing:** Immutable SAP and auxiliary extracts preserving original keys (`MaterialCode_raw`, `POSampleID`) for full auditability.
2. **Conformed / Silver (DQ & Standardization):** Canonical `MaterialCode` normalization, `Center` conflict resolution, physical vs. service separation (`is_physical_storable`), and explicit `dq_flags`—directly addressing `DQ-1` through `DQ-9`.
3. **Analytics Mart / Gold (Star Schema):**

| Table | Role | Grain & Primary Key | Key Attributes & Extensibility Design |
|---|---|---|---|
| `fact_purchase_order_line` | Core Fact | 1 row per PO line (`po_line_key`) | `order_date_key`, `delivery_date_key`, `material_key`, `center_key`, `supplier_key`, `negotiator_key`, `buying_mode_key`, `business_unit_key`, `order_quantity`, `base_uom`, `unit_price_usd`, `batch_number`, `dq_status_flag` |
| `fact_order_cost_component` | Cost Fact (Narrow) | 1 row per PO line × cost type (`cost_component_key`) | `po_line_key`, `cost_type` (`Purchase`, `Transport`, `Storage`, `WriteOff`, `Duties`, `Handling`), `cost_basis` (`Actual`, `Estimated`, `Modeled`), `amount_usd`, `assumption_version` |
| `fact_batch_inventory_snapshot` | Inventory Fact | 1 row per batch × center × day (`snapshot_key`) | `po_line_key`, `snapshot_date_key`, `center_key`, `qty_on_hand`, `qty_consumed`, `qty_expired_written_off` — solves shared capacity & true spoilage |
| `fact_price_benchmark` | Benchmark Fact | 1 row per material × center × effective date | `material_key`, `center_key`, `effective_date_key`, `price_type` (`Previous`, `Planned`, `MarketIndex`), `reference_price_usd` |
| `dim_material` | Dimension (SCD2) | 1 row per material version (`material_key`) | `canonical_material_code`, `category`, `material_group`, `is_physical_storable`, `shelf_life_days`, `storage_cost_per_unit_per_day`, `valid_from`, `valid_to` |
| `dim_center` | Dimension | 1 row per storage center (`center_key`) | `center_code`, `center_name`, `business_unit_key`, `storage_capacity_units`, `storage_zone_type` (bulk silo, cold, ambient, spare parts) |
| `dim_buying_mode` | Dimension | 1 row per buying rule (`buying_mode_key`) | `sap_doc_type`, `analytical_buying_mode` (`Contract`/`Spot`), `classification_rule` — replaces manual business tagging |

### Why This Design Scales Cleanly
- **Adding new cost components:** Because `fact_order_cost_component` is vertical (`cost_type` + `cost_basis`), adding customs duties, working capital cost, insurance, or disposal fees requires **zero schema changes** and never breaks downstream queries.
- **Adding materials, categories, or centers:** Decoupled in `dim_material` (SCD Type 2 to preserve historical storage rates and shelf-life changes) and `dim_center` (including `storage_zone_type` for non-fungible storage).
- **Combining with other business units:** Conformed `business_unit_key`, `canonical_material_code`, standardized `base_uom`, and USD normalization allow cross-BU spend and warehouse consolidation without SAP code collisions.

### Key Data Questions That Shape the Model
1. Does `OrderDate` represent PO creation or physical goods receipt (GR)? *(Determines when `DaysInStorage` starts and whether `PO10088-S` was received in Jan 2024.)*
2. What deterministic SAP rule (document type, outline agreement link, price/volume variance) can replace the manual `BuyingMode` tag (`DQ-8`)?
3. What is the real business grain of `BatchNumber`, given repeats across distinct POs and centers (`DQ-9`)?
4. Is center capacity fungible across categories, or partitioned into dedicated zones (bulk grain silos vs. oil tanks vs. spare-parts racks)?
5. What does `DaysInStorage` represent on `Logistics Services` (`MAT-1019`–`1022`)—e.g., invoice-to-service lag—and how should `UNKNOWN` (`MAT-1023`–`1025`) be governed?
6. What is the authoritative center when `POSampleID` suffix conflicts with `Center` (`DQ-2`), and what is the actual accounting/operational write-off policy upon expiry?

### Recommended Tooling by Role
- **SQL + dbt (on the existing Data Lakehouse):** Versioned Raw → Silver → Gold transformations with automated data-quality tests (`not_null`, canonical code format, `Center` consistency, capacity/shelf-life bounds).
- **Python + Jupyter:** Exploratory analytics, write-off/capacity sensitivity modeling, and outlier diagnostics.
- **Excel / Power BI connected to the Gold Mart:** Self-service Procurement "Spot Go / No-Go" calculator with transparent formulas and live center utilization checks before placing opportunistic orders.
