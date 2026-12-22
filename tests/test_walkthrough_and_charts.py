"""Independent arithmetic walkthrough verification and chart generation tests (TASK-2.3)."""

from src.data_quality import build_conformed_po, load_raw_datasets
from src.economics import (
    compute_order_economics,
    match_price_benchmarks,
    model_shared_capacity,
    summarize_by_category_mode,
)
from src.visualization import build_walkthrough_table, generate_all_charts


def test_walkthrough_manual_arithmetic_and_charts():
    ds = load_raw_datasets()
    econ = compute_order_economics(match_price_benchmarks(build_conformed_po(ds), ds["benchmarks"]))
    wt = build_walkthrough_table(econ, ("PO10005-S", "PO10011-N")).set_index("POSampleID")

    # Independent hand-calculated verification for PO10005-S (Raw Materials Spot)
    r1 = wt.loc["PO10005-S"]
    qty1, price1, transp1, days1, rate1 = 1572, 6.54, 754.74, 150.0, 0.0614
    expected_eff1 = price1 + (transp1 / qty1) + (days1 * rate1)
    assert abs(r1["EffectiveUnitCost_NoWriteOff"] - expected_eff1) < 1e-9
    assert abs(r1["StorageCostPerUnit"] - 9.21) < 1e-9
    assert bool(r1["is_expired"]) is True
    assert abs(r1["WriteOffUSD_100pct"] - (qty1 * price1)) < 1e-6

    # Independent hand-calculated verification for PO10011-N (Packaging Spot)
    r2 = wt.loc["PO10011-N"]
    qty2, price2, transp2, days2, rate2 = 1203, 17.59, 1432.91, 172.0, 0.0034
    expected_eff2 = price2 + (transp2 / qty2) + (days2 * rate2)
    assert abs(r2["EffectiveUnitCost_NoWriteOff"] - expected_eff2) < 1e-9
    assert abs(r2["StorageCostPerUnit"] - 0.5848) < 1e-9
    assert bool(r2["is_expired"]) is False
    assert r2["NetSavingsPerUnit_NoWriteOff"] > 0

    # Generate and confirm all 3 executive charts exist and are non-empty PNGs
    cat_sum = summarize_by_category_mode(econ)
    daily_cap, cap_sum = model_shared_capacity(econ)
    paths = generate_all_charts(econ, cat_sum, daily_cap, cap_sum)
    assert len(paths) == 3
    for p in paths:
        assert p.exists() and p.stat().st_size > 15_000
