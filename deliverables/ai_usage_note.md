# AI Usage Note — Iluma Alliance Technical Case Study

*Approximately ½ page — documenting how AI was used, where it was deliberately not used, and specific errors or gaps caught through independent verification.*

---

## 1. Where AI Was Used (and Why)
- **Data profiling & boilerplate acceleration:** Used AI to rapidly scan the four sample files for structural anomalies (`DQ-1` to `DQ-9`) and scaffold clean, modular Python code (`src/`, `tests/`) and standard Excel formulas (`INDEX/MATCH`, `SUMIFS`, `COUNTIFS`).
- **Hypothesis stress-testing:** Used AI as a procurement-analyst sounding board (as suggested in the brief) to challenge assumptions around shelf-life exposure, benchmark lag in Q3, and dimensional extensibility for Task 2.
- **Editorial & visual formatting:** Used AI to tighten executive phrasing in English and refine chart/PDF layout clarity under consistent visual hierarchy.

## 2. Where I Deliberately Chose NOT to Use AI (and Why)
- **Judgment calls on the two deliberate gaps:** Decisions on how to frame missing write-off costs (leading with a conservative `$0` floor before Proportional / 25% / 50% / 100% sensitivity) and missing warehouse rules (Level 1 absolute single-order breaches + Level 2 shared concurrent occupancy with explicit opening-stock/lead-time caveats) were made directly from procurement domain reasoning, not delegated to AI.
- **Data-exclusion & governance boundaries:** Choosing never to silently impute missing `TransportCostUSD`/`DaysInStorage` or silently zero-out `Logistics Services` and `UNKNOWN` materials required human accountability.
- **Final numerical validation:** Every headline metric and both interview walkthrough orders (`PO10005-S` and `PO10011-N`) were verified with direct arithmetic so every number can be reconstructed live.

## 3. Verification Catches: Incorrect or Incomplete AI Outputs
- **Flawed apples-to-apples comparison:** An initial AI-suggested metric compared total `Spot` landed + holding cost directly against raw benchmark unit price alone—unfairly omitting the routine freight (`$0.49–$0.66/u`) and ~24–28 days of storage incurred by `Contract` orders. Catching this led to constructing an explicit `Contract` total-cost baseline per category.
- **Outlier distortion in weighted averages:** Early AI-generated rollups averaged across all physical orders without isolating the 3 massive capacity-breaching `Spot` orders (`PO10072-P`, `PO10139-S`, `PO10156-N`), heavily skewing volume-weighted Raw Materials totals (`-$193.8K` vs. `-$45.0K` excluding outliers). Reporting both order-level medians and outlier-excluded totals resolved this.
- **Silent validation gap in Excel testing:** An initial automated test checked Excel formula evaluation via desktop COM automation, which exited cleanly without verifying cached values on a machine lacking local Excel. Inspecting cached cells directly caught the false pass and prompted adding a deterministic syntax, parenthesis, chronological-benchmark, and reference-baseline audit across all >5,800 formulas.
