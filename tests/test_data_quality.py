"""Automated verification tests for TASK-2.1 (DQ-1 to DQ-9)."""

from src.data_quality import (
    build_conformed_po,
    load_raw_datasets,
    summarize_coverage,
    summarize_data_quality,
)


def test_dq_audit_exact_counts():
    datasets = load_raw_datasets()
    po_raw = datasets["po_raw"]
    po_clean = build_conformed_po(datasets)

    # Join integrity: no row loss or Cartesian explosion
    assert len(po_raw) == 165
    assert len(po_clean) == 165

    # DQ-1: 100% classification match after normalizing 16 leading-zero codes
    assert po_clean["Category"].isna().sum() == 0
    assert int(po_clean["dq_code_normalized"].sum()) == 16

    # DQ-2: 2 POSampleID vs Center mismatches
    assert int(po_clean["dq_center_mismatch"].sum()) == 2
    assert set(po_clean.loc[po_clean["dq_center_mismatch"], "POSampleID"]) == {
        "PO10045-S",
        "PO10121-N",
    }

    # DQ-3: 1 order outside Jan-Sep 2024 window
    assert int(po_clean["dq_outside_window"].sum()) == 1
    assert set(po_clean.loc[po_clean["dq_outside_window"], "POSampleID"]) == {"PO10088-S"}

    # DQ-4: Missing cost/time/governance fields
    assert int(po_clean["dq_missing_transport"].sum()) == 4
    assert int(po_clean["dq_missing_days_in_storage"].sum()) == 5
    assert int(po_clean["dq_missing_negotiator"].sum()) == 12

    # DQ-6: 3 single Spot orders exceeding 100% of center storage capacity
    assert int(po_clean["dq_single_order_over_capacity"].sum()) == 3
    assert set(po_clean.loc[po_clean["dq_single_order_over_capacity"], "POSampleID"]) == {
        "PO10072-P",
        "PO10139-S",
        "PO10156-N",
    }

    # Summary helpers return expected shapes
    dq_df = summarize_data_quality(po_clean)
    cov_df = summarize_coverage(po_clean)
    assert len(dq_df) == 11
    assert cov_df.loc[cov_df["Segment"] == "Total PO lines loaded", "Orders"].iloc[0] == 165
