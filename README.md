# Procurement Analytics Case Study

**Question:** once transport, storage cost, warehouse capacity and shelf life are counted, was the low price of an opportunistic (`Spot`) purchase really a good deal?

## Deliverables

| Brief item | File |
|---|---|
| Working file: notebook | [`analysis/01_procurement_analysis.ipynb`](analysis/01_procurement_analysis.ipynb) |
| Working file: spreadsheet with visible formulas | [`analysis/procurement_working_model.xlsx`](analysis/procurement_working_model.xlsx) |
| Reasoning, 2 pages (p.1 Task 1, p.2 Task 2) | [PDF](deliverables/case_study_reasoning.pdf) · [Markdown](deliverables/case_study_reasoning.md) |
| AI usage note | [PDF](deliverables/ai_usage_note.pdf) · [Markdown](deliverables/ai_usage_note.md) |

## Short answer

**It depends on how perishable the material is.** Net savings of Spot orders against a same-material Contract baseline, on 117 physical orders with complete data:

| Category | Spot orders | Expired lots | No write-off | Proportional write-off | 100% write-off |
|---|---:|---:|---:|---:|---:|
| Raw Materials | 19 | 16 | **-$193,793** | -$508,516 | -$2,418,297 |
| Packaging | 15 | 0 | **+$39,778** | +$39,778 | +$39,778 |
| MRO / Spare Parts | 10 | 0 | **+$40,112** | +$40,112 | +$40,112 |

- **Packaging and MRO:** long shelf lives keep the discount intact under every write-off scenario.
- **Raw Materials:** long storage erodes the discount. 6 of 19 orders still saved money before write-off, including all 3 used within shelf life. The median break-even stay is about 76 days.
- **Confidence:** one order (`PO10139-S`) is 71% of the Raw Materials loss, so trust the direction more than the size.

**Suggested check before a Spot purchase:** net savings after holding cost are positive, expected stay is at most 80% of shelf life, and projected warehouse occupancy is at most 85%.

![Unit cost by category and buying mode](analysis/figures/01_unit_cost_decomposition.png)
![Days in storage vs. shelf life](analysis/figures/02_storage_vs_shelflife.png)

## How the numbers are built

```
Spot unit cost     = unit price + transport / quantity + days in storage × daily storage rate
Contract baseline  = reference price + median Contract transport per unit (category)
                     + median Contract days (category) × daily storage rate
Net savings        = (baseline − Spot unit cost) × quantity
```

The reference price is the latest benchmark for the material and center on or before the order date. If none precedes the order, the earliest later one is used (12 of 117). If the pair has no benchmark, the same material's Contract median price is used, or else its benchmarks at other centers.

Example, `PO10005-S`: $6.54 + $0.48 + 150 days × $0.0614 = **$16.23 per unit**, against a baseline of $10.27.

## The two gaps left open by the brief

- **Write-off cost:** not provided. Results are shown at $0 first, then proportional to the days past shelf life, and at 100% of the lot value (the notebook also shows 25% and 50%). The 100% case is a theoretical upper bound, not an expected loss: days in storage run until the batch was used.
- **Storage capacity:** tested per order and as shared occupancy. Three orders are each larger than their whole warehouse. With shared occupancy all three centers exceed 100%, but **without those three orders none does**, so they should be confirmed with buyers first. The estimate assumes no opening stock and receipt on the order date.

![Estimated warehouse occupancy](analysis/figures/03_warehouse_capacity_utilization.png)

## Data quality

Source files are not modified. Each issue is flagged rather than silently fixed:

| Issue | Rows | Treatment |
|---|---:|---|
| Leading zeros in material codes | 16 | Normalized, raw code kept |
| Order ID suffix differs from center | 2 | Flagged, `Center` column used |
| Order date outside Jan–Sep 2024 | 1 | Flagged, kept |
| Missing transport cost / storage days | 4 / 5 | Physical orders excluded from totals |
| Services and unknown materials with storage days | 40 | Excluded from storage and capacity |
| Single order above warehouse capacity | 3 | Reported, results also checked without them |
| Order without its own center benchmark | 28 | Fallback rule above |
| `Contract` order stored past shelf life | 1 | Noted as a labelling risk |
| Rows sharing a batch number | 6 | Flagged, raised as a data model question |

## Task 2: data model

A three-layer design (raw, conformed, analytics) with one purchase order line fact, a narrow cost component table so new costs are new rows, daily batch inventory snapshots for shared capacity, price benchmarks, and material, center and buying mode dimensions. It is a proposal and is not implemented. Details are on page 2 of the [reasoning PDF](deliverables/case_study_reasoning.pdf).

## Run it

Python 3.11 or later.

```bash
pip install -r requirements.txt
pytest -v                      # Excel/Python reconciliation needs LibreOffice; reported as skipped without it
python -m src.excel_builder    # rebuild the workbook
python scripts/build_pdfs.py   # rebuild the PDFs with headless Edge or Chrome
```

| Folder | Content |
|---|---|
| `docs/` | Case brief and sample data, unmodified |
| `src/` | Data quality, economics, charts, workbook builder |
| `tests/` | Data quality, cost identities, Excel/Python reconciliation |
| `analysis/` | Notebook, workbook, figures |
| `deliverables/` | Reasoning and AI note, with HTML sources |
| `scripts/` | PDF build |
