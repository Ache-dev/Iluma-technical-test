# Procurement Analytics Case Study — Is Opportunistic (`Spot`) Buying a Good Deal?

Take-home assessment: Spot vs. Contract purchasing once freight, storage cost, warehouse capacity and shelf life are counted, plus a proposed data model for reuse.

## Deliverables

| Brief item | File |
|---|---|
| Working file (Python) | [`analysis/01_procurement_analysis.ipynb`](analysis/01_procurement_analysis.ipynb) |
| Working file (spreadsheet, visible formulas) | [`analysis/procurement_working_model.xlsx`](analysis/procurement_working_model.xlsx) |
| Reasoning, 2 pages (p.1 Task 1, p.2 Task 2) | [`deliverables/case_study_reasoning.pdf`](deliverables/case_study_reasoning.pdf) · [Markdown](deliverables/case_study_reasoning.md) |
| AI usage note | [`deliverables/ai_usage_note.pdf`](deliverables/ai_usage_note.pdf) · [Markdown](deliverables/ai_usage_note.md) |

## Short answer

It depends on perishability. Net savings against a same-material Contract baseline, before any write-off (117 complete physical orders):

| Spot category | Orders | Total net savings | Expired lots |
|---|---:|---:|---:|
| Raw Materials | 19 | **-$193,793** | 16 |
| Packaging | 15 | **+$39,778** | 0 |
| MRO / Spare Parts | 10 | **+$40,112** | 0 |

- One order (`PO10139-S`) is 71% of the Raw Materials loss, so trust the direction more than the size.
- Raw Materials Spot did pay off in 6 of 19 orders, including all 3 used within shelf life.
- Capacity breaches depend on three very large orders that should be confirmed with buyers.

![Storage duration vs. shelf life](analysis/figures/02_storage_vs_shelflife.png)

## Run it

```bash
pip install -r requirements.txt
pytest -v                      # Excel value reconciliation needs LibreOffice; reported as skipped without it
python -m src.excel_builder    # rebuild the workbook
python scripts/build_pdfs.py   # rebuild the PDFs with headless Edge/Chrome
```

## Layout

- `docs/` — case brief and sample data, unmodified
- `src/` — data quality, economics, charts and workbook builder
- `tests/` — checks on data quality, cost identities and Excel/Python reconciliation
- `analysis/` — notebook, workbook and figures
- `deliverables/` — reasoning and AI note (HTML sources in `deliverables/html/`)
- `scripts/` — PDF build
