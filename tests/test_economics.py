"""Automated verification tests for TASK-2.2 (economics, write-off, capacity)."""

import numpy as np

from src.data_quality import build_conformed_po, load_raw_datasets
from src.economics import (
    compute_order_economics,
    match_price_benchmarks,
    model_shared_capacity,
    run_robustness_checks,
    summarize_by_category_mode,
)


def _build_econ():
    datasets = load_raw_datasets()
    po_clean = build_conformed_po(datasets)
    po_bench = match_price_benchmarks(po_clean, datasets["benchmarks"])
    return compute_order_economics(po_bench)


def test_cost_identity_and_non_storable_exclusion():
    econ = _build_econ()
    core = econ[econ["in_core_physical_universe"]]
    non_phys = econ[~econ["is_physical_category"]]

    # Exact cost identity across all 117 complete physical orders
    diff = (
        core["PurchaseCostUSD"]
        + core["TransportCostUSD"]
        + core["StorageCostUSD"]
        - core["TotalCost_NoWriteOff"]
    ).abs()
    assert (diff < 1e-6).all()

    # Non-storable goods (Logistics Services & UNKNOWN) must stay NaN (never silently $0)
    assert non_phys["StorageCostUSD"].isna().all()
    assert non_phys["TotalCost_NoWriteOff"].isna().all()


def test_writeoff_monotonicity():
    econ = _build_econ()
    core = econ[econ["in_core_physical_universe"]]
    assert (core["TotalCost_0pct"] <= core["TotalCost_25pct"] + 1e-9).all()
    assert (core["TotalCost_25pct"] <= core["TotalCost_50pct"] + 1e-9).all()
    assert (core["TotalCost_50pct"] <= core["TotalCost_100pct"] + 1e-9).all()
    assert (core["TotalCost_0pct"] <= core["TotalCost_Proportional"] + 1e-9).all()
    assert (core["TotalCost_Proportional"] <= core["TotalCost_100pct"] + 1e-9).all()


def test_capacity_and_robustness_consistency():
    econ = _build_econ()
    _, cap_summary = model_shared_capacity(econ)
    assert len(cap_summary) == 3
    assert int(cap_summary["SingleOrderBreaches"].sum()) == 3
    assert (cap_summary["PeakBlockPct"] >= cap_summary["PeakLinearPct"]).all()

    # Core business finding holds both with and without the 3 massive capacity outliers
    rob = run_robustness_checks(econ)
    raw = rob[rob["Category"] == "Raw Materials"].iloc[0]
    assert raw["MedianNetSavingsPerUnit_All"] < 0
    assert raw["MedianNetSavingsPerUnit_ExclOutliers"] < 0

    cat_summary = summarize_by_category_mode(econ)
    assert len(cat_summary) == 6  # 3 physical categories x 2 buying modes
