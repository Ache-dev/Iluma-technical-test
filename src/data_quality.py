"""Data ingestion and programmatic Data Quality (DQ-1 to DQ-9) audit."""

from __future__ import annotations

import re
from typing import Dict

import numpy as np
import pandas as pd

from src.config import (
    BENCHMARK_FILE,
    CAPACITY_FILE,
    MATERIAL_FILE,
    PHYSICAL_CATEGORIES,
    PO_FILE,
    WINDOW_END,
    WINDOW_START,
)

_MAT_CODE_RE = re.compile(r"^MAT-0*(\d+)$")


def normalize_material_code(code: str) -> str:
    """Strip superfluous leading zeros after 'MAT-' (e.g., MAT-01004 -> MAT-1004)."""
    if pd.isna(code):
        return code
    text = str(code).strip()
    match = _MAT_CODE_RE.match(text)
    return f"MAT-{match.group(1)}" if match else text


def load_raw_datasets() -> Dict[str, pd.DataFrame]:
    """Load all four read-only source files from docs/."""
    po_raw = pd.read_excel(PO_FILE)
    materials = pd.read_csv(MATERIAL_FILE)
    benchmarks = pd.read_csv(BENCHMARK_FILE)
    capacities = pd.read_csv(CAPACITY_FILE)
    return {
        "po_raw": po_raw,
        "materials": materials,
        "benchmarks": benchmarks,
        "capacities": capacities,
    }


def build_conformed_po(datasets: Dict[str, pd.DataFrame] | None = None) -> pd.DataFrame:
    """Build the 165-row conformed PO table with explicit DQ-1..DQ-9 flags."""
    data = datasets if datasets is not None else load_raw_datasets()
    po = data["po_raw"].copy()
    materials = data["materials"].copy()
    benchmarks = data["benchmarks"].copy()
    capacities = data["capacities"].copy()

    po["OrderDate"] = pd.to_datetime(po["OrderDate"])

    # DQ-1: Leading zeros in MaterialCode
    po["MaterialCode_raw"] = po["MaterialCode"].astype(str)
    po["MaterialCode"] = po["MaterialCode_raw"].map(normalize_material_code)
    po["dq_code_normalized"] = po["MaterialCode"] != po["MaterialCode_raw"]

    # Join material classification & center capacity (strict many-to-one)
    po = po.merge(materials, on="MaterialCode", how="left", validate="many_to_one")
    po = po.merge(capacities, on="Center", how="left", validate="many_to_one")

    # DQ-2: POSampleID suffix vs Center mismatch
    po["po_id_center_suffix"] = po["POSampleID"].astype(str).str.split("-").str[-1]
    po["dq_center_mismatch"] = po["po_id_center_suffix"] != po["Center"]

    # DQ-3: OrderDate outside Jan-Sep 2024 scope
    po["dq_outside_window"] = (po["OrderDate"] < pd.Timestamp(WINDOW_START)) | (
        po["OrderDate"] > pd.Timestamp(WINDOW_END)
    )

    # DQ-4: Missing cost/time/governance fields
    po["dq_missing_transport"] = po["TransportCostUSD"].isna()
    po["dq_missing_days_in_storage"] = po["DaysInStorage"].isna()
    po["dq_missing_negotiator"] = po["NegotiatorID"].isna()

    # DQ-5: Services or UNKNOWN materials carrying DaysInStorage
    po["is_physical_category"] = po["Category"].isin(PHYSICAL_CATEGORIES)
    po["dq_non_storable_with_days"] = (~po["is_physical_category"]) & po["DaysInStorage"].notna()

    # DQ-6: Single order exceeding 100% of center storage capacity
    po["order_capacity_pct"] = np.where(
        po["is_physical_category"],
        po["OrderQuantity"] / po["StorageCapacityUnits"],
        np.nan,
    )
    po["dq_single_order_over_capacity"] = (
        po["is_physical_category"] & (po["OrderQuantity"] > po["StorageCapacityUnits"])
    )

    # DQ-7: Missing direct (MaterialCode, Center) price benchmark pair
    bench_pairs = set(zip(benchmarks["MaterialCode"], benchmarks["Center"]))
    po["dq_missing_benchmark_pair"] = [
        (m, c) not in bench_pairs for m, c in zip(po["MaterialCode"], po["Center"])
    ]

    # DQ-8: Potential BuyingMode mislabeling (Contract order exceeding shelf life)
    po["is_expired"] = np.where(
        po["is_physical_category"] & po["DaysInStorage"].notna() & po["ShelfLifeDays"].notna(),
        po["DaysInStorage"] > po["ShelfLifeDays"],
        False,
    )
    po["dq_contract_expired_suspect"] = (po["BuyingMode"] == "Contract") & po["is_expired"]

    # DQ-9: Duplicate BatchNumber across distinct POs
    batch_counts = po["BatchNumber"].value_counts(dropna=True)
    dup_batches = set(batch_counts[batch_counts > 1].index)
    po["dq_duplicate_batch"] = po["BatchNumber"].isin(dup_batches)

    # Analytical universe flag: physical storable goods with complete cost & storage inputs
    po["in_core_physical_universe"] = (
        po["is_physical_category"]
        & (~po["dq_missing_transport"])
        & (~po["dq_missing_days_in_storage"])
    )

    return po


def summarize_data_quality(po_clean: pd.DataFrame) -> pd.DataFrame:
    """Return a structured summary table for DQ-1 through DQ-9."""
    rows = [
        ("DQ-1", "Leading zeros in MaterialCode (normalized)", int(po_clean["dq_code_normalized"].sum())),
        ("DQ-2", "POSampleID suffix vs. Center mismatch", int(po_clean["dq_center_mismatch"].sum())),
        ("DQ-3", "OrderDate outside Jan-Sep 2024 window", int(po_clean["dq_outside_window"].sum())),
        ("DQ-4a", "Missing TransportCostUSD", int(po_clean["dq_missing_transport"].sum())),
        ("DQ-4b", "Missing DaysInStorage", int(po_clean["dq_missing_days_in_storage"].sum())),
        ("DQ-4c", "Missing NegotiatorID", int(po_clean["dq_missing_negotiator"].sum())),
        ("DQ-5", "Services / UNKNOWN carrying DaysInStorage", int(po_clean["dq_non_storable_with_days"].sum())),
        ("DQ-6", "Single physical order > 100% center capacity", int(po_clean["dq_single_order_over_capacity"].sum())),
        ("DQ-7", "Missing direct (MaterialCode, Center) benchmark", int(po_clean["dq_missing_benchmark_pair"].sum())),
        ("DQ-8", "Contract order exceeding shelf life (label risk)", int(po_clean["dq_contract_expired_suspect"].sum())),
        ("DQ-9", "Rows sharing a duplicated BatchNumber", int(po_clean["dq_duplicate_batch"].sum())),
    ]
    return pd.DataFrame(rows, columns=["DQ_ID", "Check", "FlaggedRows"])


def summarize_coverage(po_clean: pd.DataFrame) -> pd.DataFrame:
    """Summarize row counts from total 165 POs to the complete physical universe."""
    total = len(po_clean)
    services = int((po_clean["Category"] == "Logistics Services").sum())
    unknown = int((po_clean["Category"] == "UNKNOWN").sum())
    phys_total = int(po_clean["is_physical_category"].sum())
    phys_incomplete = int(
        (
            po_clean["is_physical_category"]
            & (po_clean["dq_missing_transport"] | po_clean["dq_missing_days_in_storage"])
        ).sum()
    )
    core = int(po_clean["in_core_physical_universe"].sum())
    return pd.DataFrame(
        [
            ("Total PO lines loaded", total),
            ("Excluded: Logistics Services (non-storable)", services),
            ("Excluded: UNKNOWN materials (missing master attributes)", unknown),
            ("Physical goods subtotal", phys_total),
            ("Excluded: Physical goods with missing Transport or DaysInStorage", phys_incomplete),
            ("Core Physical Universe (complete cost & storage inputs)", core),
        ],
        columns=["Segment", "Orders"],
    )
