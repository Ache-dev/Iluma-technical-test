"""Automated formula verification and Python-to-Excel reconciliation tests."""

import subprocess
from pathlib import Path

import openpyxl
import pytest

from src.data_quality import build_conformed_po, load_raw_datasets
from src.economics import compute_order_economics, match_price_benchmarks, summarize_by_category_mode
from src.excel_builder import OUTPUT_XLSX, build_working_workbook, find_soffice

EXCEL_ERRORS = {"#REF!", "#DIV/0!", "#VALUE!", "#N/A", "#NAME?", "#NUM!"}


def _recalc(soffice: str, xlsx: Path, out_dir: Path) -> openpyxl.Workbook:
    """Headless LibreOffice round-trip; returns the workbook with computed values."""
    profile = (out_dir / "lo_profile").as_uri()
    subprocess.run(
        [soffice, "--headless", f"-env:UserInstallation={profile}", "--convert-to", "xlsx",
         "--outdir", str(out_dir), str(xlsx)],
        check=True, capture_output=True, timeout=120,
    )
    return openpyxl.load_workbook(out_dir / xlsx.name, data_only=True)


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

    # The file as delivered must already show values to viewers that do not recalculate
    if find_soffice() is not None:
        cached = openpyxl.load_workbook(xlsx, data_only=True)["04_Category_Summary"]
        assert all(isinstance(cached.cell(r, 11).value, (int, float)) for r in range(5, 12))

    # Recalculate and reconcile against Python (< $0.01 USD)
    soffice = find_soffice()
    if soffice is None:
        pytest.skip("LibreOffice not installed: Excel values were NOT reconciled")

    ds = load_raw_datasets()
    econ = compute_order_economics(match_price_benchmarks(build_conformed_po(ds), ds["benchmarks"]))
    py_sum = summarize_by_category_mode(econ).set_index(["Category", "BuyingMode"])

    for rate, dynamic_col in ((0.0, "TotalNetSavingsUSD_0pct"), (1.0, "TotalNetSavingsUSD_100pct")):
        work = tmp_path / f"rate_{int(rate * 100)}"
        work.mkdir()
        wb_in = openpyxl.load_workbook(xlsx)
        wb_in["00_README_Assumptions"]["B6"] = rate
        wb_in.save(work / "model.xlsx")
        wb_v = _recalc(soffice, work / "model.xlsx", work / "out")

        for ws in wb_v.worksheets:
            for row in ws.iter_rows(values_only=True):
                for val in row:
                    assert val not in EXCEL_ERRORS, f"Formula error {val} in {ws.title}"

        ws_sum_v = wb_v["04_Category_Summary"]
        for r in range(5, 11):
            key = (ws_sum_v.cell(r, 1).value, ws_sum_v.cell(r, 2).value)
            expected = py_sum.loc[key]
            assert ws_sum_v.cell(r, 3).value == int(expected["Orders"])
            assert abs(ws_sum_v.cell(r, 11).value - expected[dynamic_col]) < 0.01
            assert abs(ws_sum_v.cell(r, 12).value - expected["TotalNetSavingsUSD_Proportional"]) < 0.01
            assert abs(ws_sum_v.cell(r, 13).value - expected["TotalNetSavingsUSD_100pct"]) < 0.01

        assert sum(r[0] for r in wb_v["03_Order_Economics"].iter_rows(min_row=2, min_col=17, max_col=17, values_only=True)) == 1
        ref_prices = dict(zip(econ["POSampleID"], econ["ReferencePriceUSD"]))
        assert abs(wb_v["05_Walkthrough_Example"]["B10"].value - ref_prices["PO10005-S"]) < 1e-9
