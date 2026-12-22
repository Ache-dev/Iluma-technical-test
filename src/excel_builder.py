"""Build the auditable, formula-driven Iluma-branded Excel working model."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.formula import ArrayFormula
import pandas as pd

from src.config import ANALYSIS_DIR, BRAND_COLORS
from src.data_quality import load_raw_datasets

OUTPUT_XLSX = ANALYSIS_DIR / "procurement_working_model.xlsx"

# Iluma Alliance Excel visual styles (Arial for universal evaluator compatibility)
_FILL_FOREST = PatternFill("solid", fgColor=BRAND_COLORS["forest"].lstrip("#"))
_FILL_NAVY = PatternFill("solid", fgColor=BRAND_COLORS["navy"].lstrip("#"))
_FILL_SURFACE = PatternFill("solid", fgColor=BRAND_COLORS["surface"].lstrip("#"))
_FILL_INPUT = PatternFill("solid", fgColor=BRAND_COLORS["yellow"].lstrip("#"))
_FILL_ALERT = PatternFill("solid", fgColor="FBE9E7")
_FILL_WHITE = PatternFill("solid", fgColor="FFFFFF")

_FONT_TITLE = Font(name="Arial", size=14, bold=True, color=BRAND_COLORS["forest"].lstrip("#"))
_FONT_SUBTITLE = Font(name="Arial", size=10, italic=True, color=BRAND_COLORS["slate"].lstrip("#"))
_FONT_HDR = Font(name="Arial", size=10, bold=True, color="FFFFFF")
_FONT_BOLD = Font(name="Arial", size=10, bold=True, color=BRAND_COLORS["forest"].lstrip("#"))
_FONT_BODY = Font(name="Arial", size=10, color="1F2933")
_FONT_INPUT = Font(name="Arial", size=10, bold=True, color=BRAND_COLORS["forest"].lstrip("#"))

_THIN_GRAY = Side(style="thin", color=BRAND_COLORS["cool_gray"].lstrip("#"))
_MED_FOREST = Side(style="medium", color=BRAND_COLORS["forest"].lstrip("#"))
_BORDER_CELL = Border(left=_THIN_GRAY, right=_THIN_GRAY, top=_THIN_GRAY, bottom=_THIN_GRAY)
_BORDER_INPUT = Border(left=_MED_FOREST, right=_MED_FOREST, top=_MED_FOREST, bottom=_MED_FOREST)


def _style_header_row(ws, row_idx: int, max_col: int, fill=_FILL_FOREST) -> None:
    ws.row_dimensions[row_idx].height = 24
    for c in range(1, max_col + 1):
        cell = ws.cell(row=row_idx, column=c)
        cell.fill = fill
        cell.font = _FONT_HDR
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = _BORDER_CELL


def _auto_fit_columns(ws, min_width: int = 11, max_width: int = 34) -> None:
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        longest = 0
        for cell in col:
            val = cell.value
            if val is None:
                continue
            s = str(val)
            # Don't expand columns based on long formula strings
            if s.startswith("="):
                longest = max(longest, 14)
            else:
                longest = max(longest, len(s))
        ws.column_dimensions[col_letter].width = max(min_width, min(max_width, longest + 3))


def _contract_median_expr(value_col: str, match_col: str, match_cell: str, last_row: int) -> str:
    """Array expression: median of value_col over complete physical Contract orders."""
    rng = lambda c: f"'03_Order_Economics'!${c}$2:${c}${last_row}"
    return (
        f'MEDIAN(IF(({rng("S")}=1)*({rng("C")}="Contract")*({rng(match_col)}={match_cell}),'
        f'{rng(value_col)}))'
    )


def _median_contract(cell, value_col: str, match_col: str, match_cell: str, last_row: int) -> None:
    expr = _contract_median_expr(value_col, match_col, match_cell, last_row)
    cell.value = ArrayFormula(cell.coordinate, f"={expr}")


def build_working_workbook(output_path: Path | None = None) -> Path:
    """Create analysis/procurement_working_model.xlsx with 6 formula-driven sheets."""
    out = output_path or OUTPUT_XLSX
    out.parent.mkdir(parents=True, exist_ok=True)

    ds = load_raw_datasets()
    po_raw = ds["po_raw"].copy()
    materials = ds["materials"].copy()
    benchmarks = ds["benchmarks"].copy()
    capacities = ds["capacities"].copy()

    # Real dates, not text: the benchmark lookup and date-window flag compare against them
    po_raw["OrderDate"] = pd.to_datetime(po_raw["OrderDate"])

    wb = openpyxl.Workbook()
    wb.calculation.fullCalcOnLoad = True
    # Remove default sheet
    wb.remove(wb.active)

    # ------------------------------------------------------------------
    # TAB 1: 00_README_Assumptions
    # ------------------------------------------------------------------
    ws0 = wb.create_sheet("00_README_Assumptions")
    ws0.views.sheetView[0].showGridLines = True
    ws0["A1"] = "Iluma Alliance — Procurement Analytics Working Model"
    ws0["A1"].font = _FONT_TITLE
    ws0["A2"] = "Auditable, formula-driven workbook reconciled against analysis/01_procurement_analysis.ipynb (all amounts in USD)."
    ws0["A2"].font = _FONT_SUBTITLE

    ws0["A4"] = "Editable Model Parameters (Yellow cells drive live formulas across tabs)"
    ws0["A4"].font = _FONT_BOLD
    ws0["A5"], ws0["B5"], ws0["C5"] = "Parameter", "Value", "Description"
    _style_header_row(ws0, 5, 3)

    params = [
        ("Write-off Rate on Expired Lots", 0.00, "Set 0% (conservative base), 25%, 50%, or 100% (full rejection) for DaysInStorage > ShelfLifeDays"),
        ("Warehouse Capacity Alert Threshold", 1.00, "Flags single orders exceeding this share of center StorageCapacityUnits"),
    ]
    for i, (pname, pval, pdesc) in enumerate(params, start=6):
        ws0.cell(i, 1, pname).font = _FONT_BOLD
        c_val = ws0.cell(i, 2, pval)
        c_val.font = _FONT_INPUT
        c_val.fill = _FILL_INPUT
        c_val.border = _BORDER_INPUT
        c_val.number_format = "0.0%"
        c_val.alignment = Alignment(horizontal="center")
        ws0.cell(i, 3, pdesc).font = _FONT_BODY
        ws0.cell(i, 1).border = _BORDER_CELL
        ws0.cell(i, 3).border = _BORDER_CELL

    ws0["A10"] = "Workbook Guide & Navigation"
    ws0["A10"].font = _FONT_BOLD
    ws0["A11"], ws0["B11"], ws0["C11"] = "Tab", "Purpose", "Audit Notes"
    _style_header_row(ws0, 11, 3, fill=_FILL_NAVY)
    guide_rows = [
        ("01_Raw_POs", "Untouched copy of all 165 PO lines from purchase_metadata_SAMPLE.xlsx", "Read-only raw inputs"),
        ("02_Ref_Tables", "Material master, center capacities, price benchmarks & Contract baseline medians", "Lookup source for INDEX/MATCH"),
        ("03_Order_Economics", "165-row calculation engine with 100% live Excel formulas & DQ flags", "Zero hardcoded calculated values"),
        ("04_Category_Summary", "Dynamic Category x BuyingMode summary, write-off sensitivity & capacity breaches", "SUMIFS / COUNTIFS / AVERAGEIFS"),
        ("05_Walkthrough_Example", "1-page step-by-step arithmetic walkthrough (PO10005-S & PO10011-N)", "Interview-ready reconciliation"),
    ]
    for i, (tname, tpurp, tnote) in enumerate(guide_rows, start=12):
        for col_i, val in enumerate((tname, tpurp, tnote), start=1):
            c = ws0.cell(i, col_i, val)
            c.font = _FONT_BOLD if col_i == 1 else _FONT_BODY
            c.border = _BORDER_CELL
            if i % 2 == 1:
                c.fill = _FILL_SURFACE

    # ------------------------------------------------------------------
    # TAB 2: 01_Raw_POs
    # ------------------------------------------------------------------
    ws1 = wb.create_sheet("01_Raw_POs")
    raw_cols = list(po_raw.columns)
    for c_idx, cname in enumerate(raw_cols, start=1):
        ws1.cell(1, c_idx, cname)
    _style_header_row(ws1, 1, len(raw_cols))

    for r_idx, row in enumerate(po_raw.itertuples(index=False), start=2):
        for c_idx, val in enumerate(row, start=1):
            cell = ws1.cell(r_idx, c_idx)
            if val is None or (isinstance(val, float) and val != val):
                cell.value = None
            elif hasattr(val, "to_pydatetime"):
                cell.value = val.to_pydatetime()
                cell.number_format = "yyyy-mm-dd"
            else:
                cell.value = val
            cell.font = _FONT_BODY
            cell.border = _BORDER_CELL
    ws1.freeze_panes = "A2"

    # ------------------------------------------------------------------
    # TAB 3: 02_Ref_Tables
    # ------------------------------------------------------------------
    ws2 = wb.create_sheet("02_Ref_Tables")

    # Table A: Materials (A1:J26) — includes Col J: ContractFallbackUnitPrice
    mat_cols = list(materials.columns) + ["ContractFallbackUnitPrice"]
    for c_idx, cname in enumerate(mat_cols, start=1):
        ws2.cell(1, c_idx, cname)
    _style_header_row(ws2, 1, len(mat_cols))
    for r_idx, row in enumerate(materials.itertuples(index=False), start=2):
        vals = list(row) + [None]  # column J gets a live formula below
        for c_idx, val in enumerate(vals, start=1):
            c = ws2.cell(r_idx, c_idx, None if (isinstance(val, float) and val != val) else val)
            c.font = _FONT_BODY
            c.border = _BORDER_CELL

    # Table B: Center Capacities (L1:N4)
    cap_start = 12
    for offset, cname in enumerate(capacities.columns):
        ws2.cell(1, cap_start + offset, cname)
    for c_idx in range(cap_start, cap_start + 3):
        cell = ws2.cell(1, c_idx)
        cell.fill, cell.font, cell.border = _FILL_FOREST, _FONT_HDR, _BORDER_CELL
    for r_idx, row in enumerate(capacities.itertuples(index=False), start=2):
        for offset, val in enumerate(row):
            c = ws2.cell(r_idx, cap_start + offset, val)
            c.font, c.border = _FONT_BODY, _BORDER_CELL

    # Table C: Price Benchmarks (P1:X61) — Col P = Key (MaterialCode&"|"&Center)
    bm_start = 16
    bm_cols = ["LookupKey"] + list(benchmarks.columns)
    for offset, cname in enumerate(bm_cols):
        cell = ws2.cell(1, bm_start + offset, cname)
        cell.fill, cell.font, cell.border = _FILL_NAVY, _FONT_HDR, _BORDER_CELL
    for r_idx, row in enumerate(benchmarks.itertuples(index=False), start=2):
        ws2.cell(r_idx, bm_start, f'=Q{r_idx}&"|"&R{r_idx}').font = _FONT_BODY
        ws2.cell(r_idx, bm_start).border = _BORDER_CELL
        for offset, val in enumerate(row, start=1):
            c = ws2.cell(r_idx, bm_start + offset)
            if isinstance(val, str) and len(val) == 10 and val[4] == "-" and val[7] == "-":
                import datetime
                c.value = datetime.date.fromisoformat(val)
                c.number_format = "yyyy-mm-dd"
            else:
                c.value = None if (isinstance(val, float) and val != val) else val
            c.font, c.border = _FONT_BODY, _BORDER_CELL

    # Table D: Category Contract Baselines (Z1:AB4)
    cb_start = 26
    for offset, cname in enumerate(["Category", "ContractMedianTransportPerUnit", "ContractMedianStorageDays"]):
        cell = ws2.cell(1, cb_start + offset, cname)
        cell.fill, cell.font, cell.border = _FILL_FOREST, _FONT_HDR, _BORDER_CELL
    for r_idx, cat in enumerate(["Raw Materials", "Packaging", "MRO / Spare Parts"], start=2):
        ws2.cell(r_idx, cb_start, cat).font = _FONT_BOLD
        for col, src_col, fmt in ((cb_start + 1, "W", "$#,##0.0000"), (cb_start + 2, "K", "0.0")):
            _median_contract(ws2.cell(r_idx, col), src_col, "G", f"Z{r_idx}", len(po_raw) + 1)
            ws2.cell(r_idx, col).number_format = fmt
        for offset in range(3):
            ws2.cell(r_idx, cb_start + offset).border = _BORDER_CELL

    # Fallback price: material Contract median, else its benchmarks at any center, else category median
    last = len(po_raw) + 1
    for r_idx in range(2, len(materials) + 2):
        by_mat = _contract_median_expr("I", "F", f"A{r_idx}", last)
        by_cat = _contract_median_expr("I", "G", f"C{r_idx}", last)
        ref = f"J{r_idx}"
        is_mat = f"$Q$2:$Q${len(benchmarks) + 1}=A{r_idx}"
        prices = ",".join(f"IF({is_mat},${c}$2:${c}${len(benchmarks) + 1})" for c in "SUW")
        ws2[ref] = ArrayFormula(ref, f'=IFERROR({by_mat},IFERROR(MEDIAN({prices}),IFERROR({by_cat},"")))')

    ws2.freeze_panes = "A2"

    # ------------------------------------------------------------------
    # TAB 4: 03_Order_Economics (165 rows, 100% live Excel formulas)
    # ------------------------------------------------------------------
    ws3 = wb.create_sheet("03_Order_Economics")
    headers3 = [
        "POSampleID",                  # A
        "OrderDate",                   # B
        "BuyingMode",                  # C
        "Center",                      # D
        "MaterialCode_Raw",            # E
        "MaterialCode_Clean",          # F
        "Category",                    # G
        "OrderQuantity",               # H
        "UnitPriceUSD",                # I
        "TransportCostUSD",            # J
        "DaysInStorage",               # K
        "ShelfLifeDays",               # L
        "StorageCostPerUnitPerDay",    # M
        "CenterCapacityUnits",         # N
        "DQ_CodeNormalized",           # O
        "DQ_CenterMismatch",           # P
        "DQ_OutsideWindow",            # Q
        "DQ_OverCapacity",             # R
        "InCorePhysical",              # S
        "ReferencePriceUSD",           # T
        "DiscountPct_vs_Bench",        # U
        "PurchaseCostUSD",             # V
        "TransportPerUnit",            # W
        "StoragePerUnit",              # X
        "StorageCostUSD",              # Y
        "TotalCost_NoWriteOff",        # Z
        "EffectiveUnitCost_0pct",      # AA
        "IsExpired",                   # AB
        "WriteOffUSD_Dynamic",         # AC
        "TotalCost_Dynamic",           # AD
        "ContractRef_EffectiveUnitCost", # AE
        "NetSavingsPerUnit_0pct",      # AF
        "NetSavingsUSD_Dynamic",       # AG
        "NetSavingsUSD_Prop",          # AH
        "NetSavingsUSD_100pct",        # AI
    ]
    for c_idx, h in enumerate(headers3, start=1):
        ws3.cell(1, c_idx, h)
    _style_header_row(ws3, 1, len(headers3))

    n_rows = len(po_raw)
    for r in range(2, n_rows + 2):
        # Temporal benchmark lookup formula (exact match to Python match_price_benchmarks)
        key_expr = f'F{r}&"|"&D{r}'
        bm_row = f"MATCH({key_expr},'02_Ref_Tables'!$P$2:$P$61,0)"
        p1 = f"INDEX('02_Ref_Tables'!$S$2:$S$61,{bm_row})"
        d1 = f"INDEX('02_Ref_Tables'!$T$2:$T$61,{bm_row})"
        p2 = f"INDEX('02_Ref_Tables'!$U$2:$U$61,{bm_row})"
        d2 = f"INDEX('02_Ref_Tables'!$V$2:$V$61,{bm_row})"
        p3 = f"INDEX('02_Ref_Tables'!$W$2:$W$61,{bm_row})"
        d3 = f"INDEX('02_Ref_Tables'!$X$2:$X$61,{bm_row})"
        ref_price_formula = f'=IFERROR(IF(B{r}>={d3},{p3},IF(B{r}>={d2},{p2},{p1})),"")'

        fallback_p_expr = f"INDEX('02_Ref_Tables'!$J$2:$J$26,MATCH(F{r},'02_Ref_Tables'!$A$2:$A$26,0))"
        c_trans_expr = f"INDEX('02_Ref_Tables'!$AA$2:$AA$4,MATCH(G{r},'02_Ref_Tables'!$Z$2:$Z$4,0))"
        c_days_expr = f"INDEX('02_Ref_Tables'!$AB$2:$AB$4,MATCH(G{r},'02_Ref_Tables'!$Z$2:$Z$4,0))"

        formulas = [
            f"='01_Raw_POs'!A{r}",
            f"='01_Raw_POs'!E{r}",
            f"='01_Raw_POs'!F{r}",
            f"='01_Raw_POs'!D{r}",
            f"='01_Raw_POs'!C{r}",
            f'=IF(LEFT(E{r},5)="MAT-0","MAT-"&MID(E{r},6,10),E{r})',
            f"=INDEX('02_Ref_Tables'!$C$2:$C$26,MATCH(F{r},'02_Ref_Tables'!$A$2:$A$26,0))",
            f"='01_Raw_POs'!G{r}",
            f"='01_Raw_POs'!H{r}",
            f'=IF(\'01_Raw_POs\'!I{r}="","",\'01_Raw_POs\'!I{r})',
            f'=IF(\'01_Raw_POs\'!J{r}="","",\'01_Raw_POs\'!J{r})',
            f'=IF(INDEX(\'02_Ref_Tables\'!$H$2:$H$26,MATCH(F{r},\'02_Ref_Tables\'!$A$2:$A$26,0))="","",INDEX(\'02_Ref_Tables\'!$H$2:$H$26,MATCH(F{r},\'02_Ref_Tables\'!$A$2:$A$26,0)))',
            f'=IF(INDEX(\'02_Ref_Tables\'!$I$2:$I$26,MATCH(F{r},\'02_Ref_Tables\'!$A$2:$A$26,0))="","",INDEX(\'02_Ref_Tables\'!$I$2:$I$26,MATCH(F{r},\'02_Ref_Tables\'!$A$2:$A$26,0)))',
            f"=INDEX('02_Ref_Tables'!$N$2:$N$4,MATCH(D{r},'02_Ref_Tables'!$L$2:$L$4,0))",
            f"=IF(F{r}<>E{r},1,0)",
            f"=IF(RIGHT(A{r},1)<>D{r},1,0)",
            f"=IF(OR(B{r}<DATE(2024,1,1),B{r}>DATE(2024,9,30)),1,0)",
            f'=IF(AND(OR(G{r}="Raw Materials",G{r}="Packaging",G{r}="MRO / Spare Parts"),H{r}>N{r}*\'00_README_Assumptions\'!$B$7),1,0)',
            f'=IF(AND(OR(G{r}="Raw Materials",G{r}="Packaging",G{r}="MRO / Spare Parts"),ISNUMBER(J{r}),ISNUMBER(K{r})),1,0)',
            ref_price_formula,
            f'=IF(ISNUMBER(T{r}),(T{r}-I{r})/T{r},"")',
            f'=IF(S{r}=1,H{r}*I{r},"")',
            f'=IF(S{r}=1,J{r}/H{r},"")',
            f'=IF(S{r}=1,K{r}*M{r},"")',
            f'=IF(S{r}=1,H{r}*X{r},"")',
            f'=IF(S{r}=1,V{r}+J{r}+Y{r},"")',
            f'=IF(S{r}=1,Z{r}/H{r},"")',
            f"=IF(AND(S{r}=1,K{r}>L{r}),1,0)",
            f'=IF(AB{r}=1,V{r}*\'00_README_Assumptions\'!$B$6,IF(S{r}=1,0,""))',
            f'=IF(S{r}=1,Z{r}+AC{r},"")',
            f'=IF(S{r}=1,IF(ISNUMBER(T{r}),T{r},{fallback_p_expr})+{c_trans_expr}+{c_days_expr}*M{r},"")',
            f'=IF(S{r}=1,AE{r}-AA{r},"")',
            f'=IF(S{r}=1,AE{r}*H{r}-AD{r},"")',
            f'=IF(S{r}=1,AE{r}*H{r}-(Z{r}+IF(AB{r}=1,V{r}*(K{r}-L{r})/K{r},0)),"")',
            f'=IF(S{r}=1,AE{r}*H{r}-(Z{r}+IF(AB{r}=1,V{r},0)),"")',
        ]
        for c_idx, f_str in enumerate(formulas, start=1):
            c = ws3.cell(r, c_idx, f_str)
            c.font = _FONT_BODY
            c.border = _BORDER_CELL
            if r % 2 == 1:
                c.fill = _FILL_SURFACE

        ws3.cell(r, 2).number_format = "yyyy-mm-dd"
        ws3.cell(r, 8).number_format = "#,##0"
        for col_usd in (9, 10, 20, 22, 23, 24, 25, 26, 27, 29, 30, 31, 32, 33, 34, 35):
            ws3.cell(r, col_usd).number_format = "$#,##0.00"
        ws3.cell(r, 13).number_format = "$#,##0.0000"
        ws3.cell(r, 14).number_format = "#,##0"
        ws3.cell(r, 21).number_format = "0.0%"

    ws3.freeze_panes = "E2"

    # ------------------------------------------------------------------
    # TAB 5: 04_Category_Summary (100% live SUMIFS / COUNTIFS / AVERAGEIFS)
    # ------------------------------------------------------------------
    ws4 = wb.create_sheet("04_Category_Summary")
    ws4["A1"] = "Executive Summary — Category x Buying Mode (Live Formulas)"
    ws4["A1"].font = _FONT_TITLE
    ws4["A2"] = "Dynamic Write-off responds to 00_README_Assumptions!$B$6. Note: Mean Days uses standard AVERAGEIFS (order-level medians are reported in Task 1 & Python)."
    ws4["A2"].font = _FONT_SUBTITLE

    sum_headers = [
        "Category",
        "BuyingMode",
        "Core Orders",
        "Total Units",
        "Expired Orders",
        "Expired %",
        "Mean Days in Storage",
        "Total Purchase (USD)",
        "Total Storage (USD)",
        "Total Cost Dynamic (USD)",
        "Net Savings Dynamic (USD)",
        "Net Savings Proportional (USD)",
        "Net Savings 100% Write-off (USD)",
    ]
    for c_idx, h in enumerate(sum_headers, start=1):
        ws4.cell(4, c_idx, h)
    _style_header_row(ws4, 4, len(sum_headers))

    last_r = n_rows + 1
    rng_cat = f"'03_Order_Economics'!$G$2:$G${last_r}"
    rng_mode = f"'03_Order_Economics'!$C$2:$C${last_r}"
    rng_core = f"'03_Order_Economics'!$S$2:$S${last_r}"
    rng_qty = f"'03_Order_Economics'!$H$2:$H${last_r}"
    rng_exp = f"'03_Order_Economics'!$AB$2:$AB${last_r}"
    rng_days = f"'03_Order_Economics'!$K$2:$K${last_r}"
    rng_purch = f"'03_Order_Economics'!$V$2:$V${last_r}"
    rng_stor = f"'03_Order_Economics'!$Y$2:$Y${last_r}"
    rng_tot_dyn = f"'03_Order_Economics'!$AD$2:$AD${last_r}"
    rng_net_dyn = f"'03_Order_Economics'!$AG$2:$AG${last_r}"
    rng_net_prop = f"'03_Order_Economics'!$AH$2:$AH${last_r}"
    rng_net_100 = f"'03_Order_Economics'!$AI$2:$AI${last_r}"

    combos = [
        ("Raw Materials", "Contract"),
        ("Raw Materials", "Spot"),
        ("Packaging", "Contract"),
        ("Packaging", "Spot"),
        ("MRO / Spare Parts", "Contract"),
        ("MRO / Spare Parts", "Spot"),
    ]
    for idx, (cat, mode) in enumerate(combos, start=5):
        ws4.cell(idx, 1, cat).font = _FONT_BOLD
        ws4.cell(idx, 2, mode).font = _FONT_BOLD
        ws4.cell(idx, 3, f"=COUNTIFS({rng_cat},A{idx},{rng_mode},B{idx},{rng_core},1)")
        ws4.cell(idx, 4, f"=SUMIFS({rng_qty},{rng_cat},A{idx},{rng_mode},B{idx},{rng_core},1)")
        ws4.cell(idx, 5, f"=COUNTIFS({rng_cat},A{idx},{rng_mode},B{idx},{rng_core},1,{rng_exp},1)")
        ws4.cell(idx, 6, f"=IF(C{idx}>0,E{idx}/C{idx},0)")
        ws4.cell(idx, 7, f"=AVERAGEIFS({rng_days},{rng_cat},A{idx},{rng_mode},B{idx},{rng_core},1)")
        ws4.cell(idx, 8, f"=SUMIFS({rng_purch},{rng_cat},A{idx},{rng_mode},B{idx},{rng_core},1)")
        ws4.cell(idx, 9, f"=SUMIFS({rng_stor},{rng_cat},A{idx},{rng_mode},B{idx},{rng_core},1)")
        ws4.cell(idx, 10, f"=SUMIFS({rng_tot_dyn},{rng_cat},A{idx},{rng_mode},B{idx},{rng_core},1)")
        ws4.cell(idx, 11, f"=SUMIFS({rng_net_dyn},{rng_cat},A{idx},{rng_mode},B{idx},{rng_core},1)")
        ws4.cell(idx, 12, f"=SUMIFS({rng_net_prop},{rng_cat},A{idx},{rng_mode},B{idx},{rng_core},1)")
        ws4.cell(idx, 13, f"=SUMIFS({rng_net_100},{rng_cat},A{idx},{rng_mode},B{idx},{rng_core},1)")

        for c_idx in range(1, len(sum_headers) + 1):
            c = ws4.cell(idx, c_idx)
            c.border = _BORDER_CELL
            if c_idx > 2:
                c.font = _FONT_BODY
            if cat == "Raw Materials" and mode == "Spot":
                c.fill = _FILL_ALERT
            elif idx % 2 == 0:
                c.fill = _FILL_SURFACE

        ws4.cell(idx, 3).number_format = "#,##0"
        ws4.cell(idx, 4).number_format = "#,##0"
        ws4.cell(idx, 5).number_format = "#,##0"
        ws4.cell(idx, 6).number_format = "0.0%"
        ws4.cell(idx, 7).number_format = "0.0"
        for col_usd in (8, 9, 10, 11, 12, 13):
            ws4.cell(idx, col_usd).number_format = "$#,##0.00"

    # Total Row (Row 11)
    ws4.cell(11, 1, "TOTAL CORE PHYSICAL").font = _FONT_BOLD
    ws4.cell(11, 2, "All Modes").font = _FONT_BOLD
    ws4.cell(11, 3, "=SUM(C5:C10)").number_format = "#,##0"
    ws4.cell(11, 4, "=SUM(D5:D10)").number_format = "#,##0"
    ws4.cell(11, 5, "=SUM(E5:E10)").number_format = "#,##0"
    ws4.cell(11, 6, "=E11/C11").number_format = "0.0%"
    ws4.cell(11, 7, f"=AVERAGEIFS({rng_days},{rng_core},1)").number_format = "0.0"
    for col_usd in (8, 9, 10, 11, 12, 13):
        col_l = get_column_letter(col_usd)
        ws4.cell(11, col_usd, f"=SUM({col_l}5:{col_l}10)").number_format = "$#,##0.00"
    for c_idx in range(1, len(sum_headers) + 1):
        c = ws4.cell(11, c_idx)
        c.font = _FONT_BOLD
        c.fill = _FILL_SURFACE
        c.border = _BORDER_INPUT

    # Capacity Breach Summary (Rows 14-18)
    ws4["A14"] = "Warehouse Single-Order Capacity Breaches (Live Formulas)"
    ws4["A14"].font = _FONT_BOLD
    for c_idx, h in enumerate(["Center", "Center Name", "Capacity (Units)", "Single-Order Breaches", "PO Lines (All)"], start=1):
        ws4.cell(15, c_idx, h)
    _style_header_row(ws4, 15, 5, fill=_FILL_NAVY)
    rng_ctr = f"'03_Order_Economics'!$D$2:$D${last_r}"
    rng_over = f"'03_Order_Economics'!$R$2:$R${last_r}"
    for r_i, (ctr, cname) in enumerate([("N", "North Plant"), ("S", "South Plant"), ("P", "Port Bonded Warehouse")], start=16):
        ws4.cell(r_i, 1, ctr).font = _FONT_BOLD
        ws4.cell(r_i, 2, cname).font = _FONT_BODY
        ws4.cell(r_i, 3, f"=INDEX('02_Ref_Tables'!$N$2:$N$4,MATCH(A{r_i},'02_Ref_Tables'!$L$2:$L$4,0))").number_format = "#,##0"
        ws4.cell(r_i, 4, f"=COUNTIFS({rng_ctr},A{r_i},{rng_over},1)").number_format = "#,##0"
        ws4.cell(r_i, 5, f"=COUNTIFS({rng_ctr},A{r_i})").number_format = "#,##0"
        for c_i in range(1, 6):
            ws4.cell(r_i, c_i).border = _BORDER_CELL

    # ------------------------------------------------------------------
    # TAB 6: 05_Walkthrough_Example (1-page live INDEX/MATCH breakdown)
    # ------------------------------------------------------------------
    ws5 = wb.create_sheet("05_Walkthrough_Example")
    ws5["A1"] = "Interview Walkthrough — Step-by-Step Unit Economics Verification"
    ws5["A1"].font = _FONT_TITLE
    ws5["A2"] = "Both orders are pulled live via INDEX/MATCH from 03_Order_Economics so every number is verifiable in < 60 seconds."
    ws5["A2"].font = _FONT_SUBTITLE

    ws5["A4"], ws5["B4"], ws5["C4"] = "Metric / Step", "PO10005-S (Raw Materials — Value Destroyed)", "PO10011-N (Packaging — Value Created)"
    _style_header_row(ws5, 4, 3)

    wt_rows = [
        ("PO Sample ID", "PO10005-S", "PO10011-N", "@"),
        ("Material Code (Normalized)", "F", "F", "@"),
        ("Category", "G", "G", "@"),
        ("Center", "D", "D", "@"),
        ("Order Quantity (Units)", "H", "H", "#,##0"),
        ("Reference Benchmark Price (USD/u)", "T", "T", "$#,##0.00"),
        ("Spot Quoted Unit Price (USD/u)", "I", "I", "$#,##0.00"),
        ("Headline Discount vs. Benchmark (%)", "U", "U", "0.0%"),
        ("+ Transport Cost / Unit (USD/u)", "W", "W", "$#,##0.00"),
        ("Days in Storage (Days)", "K", "K", "0"),
        ("Material Shelf Life (Days)", "L", "L", "0"),
        ("Daily Storage Rate (USD/u/day)", "M", "M", "$#,##0.0000"),
        ("+ Storage Cost / Unit (USD/u)", "X", "X", "$#,##0.00"),
        ("Effective Spot Unit Cost (0% Write-off)", "AA", "AA", "$#,##0.00"),
        ("Contract Reference Effective Unit Cost", "AE", "AE", "$#,##0.00"),
        ("Net Savings / (Loss) per Unit (0% Write-off)", "AF", "AF", "$#,##0.00"),
        ("Total Net Savings / (Loss) — Dynamic Write-off", "AG", "AG", "$#,##0.00"),
        ("Total Net Savings / (Loss) — Proportional Write-off", "AH", "AH", "$#,##0.00"),
        ("Total Net Savings / (Loss) — 100% Write-off", "AI", "AI", "$#,##0.00"),
        ("Expired? (1 = Yes, 0 = No)", "AB", "AB", "0"),
    ]
    po_id_rng = f"'03_Order_Economics'!$A$2:$A${last_r}"
    for r_i, (label, col_a, col_b, num_fmt) in enumerate(wt_rows, start=5):
        ws5.cell(r_i, 1, label).font = _FONT_BOLD if label.startswith(("Effective", "Net", "Total")) else _FONT_BODY
        ws5.cell(r_i, 1).border = _BORDER_CELL
        if r_i == 5:
            ws5.cell(r_i, 2, col_a).font = _FONT_BOLD
            ws5.cell(r_i, 3, col_b).font = _FONT_BOLD
        else:
            ws5.cell(r_i, 2, f"=INDEX('03_Order_Economics'!${col_a}$2:${col_a}${last_r},MATCH($B$5,{po_id_rng},0))")
            ws5.cell(r_i, 3, f"=INDEX('03_Order_Economics'!${col_b}$2:${col_b}${last_r},MATCH($C$5,{po_id_rng},0))")
            ws5.cell(r_i, 2).font = _FONT_BOLD if label.startswith(("Effective", "Net", "Total")) else _FONT_BODY
            ws5.cell(r_i, 3).font = _FONT_BOLD if label.startswith(("Effective", "Net", "Total")) else _FONT_BODY
        for c_i in (2, 3):
            ws5.cell(r_i, c_i).number_format = num_fmt
            ws5.cell(r_i, c_i).border = _BORDER_CELL
            ws5.cell(r_i, c_i).alignment = Alignment(horizontal="right" if num_fmt != "@" else "center")
        if label.startswith(("Effective", "Net")):
            for c_i in range(1, 4):
                ws5.cell(r_i, c_i).fill = _FILL_SURFACE

    for ws in wb.worksheets:
        _auto_fit_columns(ws)

    # Walkthrough labels and headers must be fully readable
    ws5.column_dimensions["A"].width = 52
    ws5.column_dimensions["B"].width = ws5.column_dimensions["C"].width = 46
    ws5.row_dimensions[4].height = 32

    # Guide descriptions are long: wrap them so nothing is cut off
    ws0.column_dimensions["B"].width = 48
    for r_idx in range(12, 17):
        ws0.row_dimensions[r_idx].height = 28
        for col in "ABC":
            ws0[f"{col}{r_idx}"].alignment = Alignment(vertical="center", wrap_text=True)

    wb.save(out)
    _store_computed_values(out)
    return out


def find_soffice() -> str | None:
    default = Path(r"C:\Program Files\LibreOffice\program\soffice.exe")
    return shutil.which("soffice") or (str(default) if default.exists() else None)


def _store_computed_values(xlsx: Path) -> None:
    """Round-trip through LibreOffice so viewers that do not recalculate still see numbers."""
    soffice = find_soffice()
    if soffice is None:
        print("LibreOffice not found: workbook saved without cached formula values")
        return
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            [soffice, "--headless", f"-env:UserInstallation={(Path(tmp) / 'profile').as_uri()}",
             "--convert-to", "xlsx", "--outdir", str(Path(tmp) / "out"), str(xlsx)],
            check=True, capture_output=True, timeout=120,
        )
        shutil.copyfile(Path(tmp) / "out" / xlsx.name, xlsx)


if __name__ == "__main__":
    p = build_working_workbook()
    print(f"Generated {p}")
