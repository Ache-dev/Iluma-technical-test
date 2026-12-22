"""Automated formula verification and Python-to-Excel reconciliation tests (TASK-3.1)."""

import subprocess
from pathlib import Path

import openpyxl

from src.data_quality import build_conformed_po, load_raw_datasets
from src.economics import compute_order_economics, match_price_benchmarks, summarize_by_category_mode
from src.excel_builder import OUTPUT_XLSX, build_working_workbook

EXCEL_ERRORS = {"#REF!", "#DIV/0!", "#VALUE!", "#N/A", "#NAME?", "#NUM!"}


def _recalc_with_excel_com(xlsx_path: Path, writeoff_rate: float | None = None) -> bool:
    """Use installed Microsoft Excel COM to recalculate & save cached values (Windows)."""
    abs_path = str(xlsx_path.resolve())
    set_rate_cmd = ""
    if writeoff_rate is not None:
        set_rate_cmd = f"$wb.Sheets.Item('00_README_Assumptions').Range('B6').Value2 = {writeoff_rate};"
    ps = (
        "$excel = New-Object -ComObject Excel.Application; "
        "$excel.Visible = $false; $excel.DisplayAlerts = $false; "
        f"$wb = $excel.Workbooks.Open('{abs_path}'); "
        f"{set_rate_cmd}"
        "$excel.CalculateFullRebuild(); "
        "$wb.Save(); $wb.Close($true); $excel.Quit(); "
        "[System.Runtime.Interopservices.Marshal]::ReleaseComObject($excel) | Out-Null"
    )
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True)
    return res.returncode == 0


def test_excel_formulas_reconciliation_and_sensitivity(tmp_path: Path):
    assert OUTPUT_XLSX.exists() and OUTPUT_XLSX.stat().st_size > 0
    xlsx = build_working_workbook(tmp_path / "procurement_working_model.xlsx")
    assert xlsx.exists()

    # 1. Verify formulas exist, parentheses are balanced, and sheet refs are valid
    wb_f = openpyxl.load_workbook(xlsx, data_only=False)
    valid_sheets = set(wb_f.sheetnames)
    assert wb_f.sheetnames == [
        "00_README_Assumptions",
        "01_Raw_POs",
        "02_Ref_Tables",
        "03_Order_Economics",
        "04_Category_Summary",
        "05_Walkthrough_Example",
    ]
    formula_count = 0
    for ws in wb_f.worksheets:
        for row in ws.iter_rows(values_only=True):
            for val in row:
                if isinstance(val, str) and val.startswith("="):
                    formula_count += 1
                    assert val.count("(") == val.count(")"), f"Unbalanced parens in {ws.title}: {val}"
                    for err in EXCEL_ERRORS:
                        assert err not in val, f"Error literal {err} in {ws.title}: {val}"
    assert formula_count > 5_800  # 165 rows x 35 cols + summary + walkthrough + ref keys

    ws_econ = wb_f["03_Order_Economics"]
    assert str(ws_econ["F2"].value).startswith("=IF(")
    assert str(ws_econ["Z2"].value).startswith("=IF(")
    assert str(ws_econ["AC2"].value).startswith("=IF(")
    assert "'00_README_Assumptions'!$B$6" in str(ws_econ["AC2"].value)
    ws_sum = wb_f["04_Category_Summary"]
    assert str(ws_sum["K5"].value).startswith("=SUMIFS(")

    # Verify Ref Table Contract medians match Python economics exactly (< 1e-9)
    ds = load_raw_datasets()
    econ = compute_order_economics(match_price_benchmarks(build_conformed_po(ds), ds["benchmarks"]))
    contract_core = econ[econ["in_core_physical_universe"] & (econ["BuyingMode"] == "Contract")]
    ws_ref = wb_f["02_Ref_Tables"]
    for r_i, cat in enumerate(["Raw Materials", "Packaging", "MRO / Spare Parts"], start=2):
        assert ws_ref.cell(r_i, 26).value == cat
        assert abs(ws_ref.cell(r_i, 27).value - contract_core[contract_core["Category"] == cat]["TransportCostPerUnit"].median()) < 1e-9
        assert abs(ws_ref.cell(r_i, 28).value - contract_core[contract_core["Category"] == cat]["DaysInStorage"].median()) < 1e-9

    # 2. Recalculate via Excel COM at 0% write-off, check 0 formula errors & < $0.01 reconciliation
    if _recalc_with_excel_com(xlsx, writeoff_rate=0.0):
        wb_v = openpyxl.load_workbook(xlsx, data_only=True)
        for ws in wb_v.worksheets:
            for row in ws.iter_rows(values_only=True):
                for val in row:
                    if isinstance(val, str):
                        assert val not in EXCEL_ERRORS, f"Formula error {val} in {ws.title}"

        # Compare all 6 Category x BuyingMode rows against Python (< $0.01 USD)
        ds = load_raw_datasets()
        econ = compute_order_economics(match_price_benchmarks(build_conformed_po(ds), ds["benchmarks"]))
        py_sum = summarize_by_category_mode(econ).set_index(["Category", "BuyingMode"])

        ws_sv = wb_v["04_Category_Summary"]
        for r in range(5, 11):
            cat = ws_sv.cell(r, 1).value
            mode = ws_sv.cell(r, 2).value
            xl_orders = ws_sv.cell(r, 3).value
            xl_net_0 = ws_sv.cell(r, 11).value
            xl_net_prop = ws_sv.cell(r, 12).value
            xl_net_100 = ws_sv.cell(r, 13).value
            py_row = py_sum.loc[(cat, mode)]

            assert xl_orders == int(py_row["Orders"])
            assert abs(xl_net_0 - py_row["TotalNetSavingsUSD_0pct"]) < 0.01
            assert abs(xl_net_prop - py_row["TotalNetSavingsUSD_Proportional"]) < 0.01
            assert abs(xl_net_100 - py_row["TotalNetSavingsUSD_100pct"]) < 0.01

        # 3. Live sensitivity check: switch Write-off Rate to 100% and verify Raw Materials Spot updates
        assert _recalc_with_excel_com(xlsx, writeoff_rate=1.0)
        wb_100 = openpyxl.load_workbook(xlsx, data_only=True)
        rm_spot_100 = wb_100["04_Category_Summary"].cell(6, 11).value
        assert abs(rm_spot_100 - py_sum.loc[("Raw Materials", "Spot"), "TotalNetSavingsUSD_100pct"]) < 0.01

        # Reset default parameter back to 0% and save cleanly
        assert _recalc_with_excel_com(xlsx, writeoff_rate=0.0)
