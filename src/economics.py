"""Apples-to-apples procurement economics, write-off sensitivity, and capacity modeling."""

from __future__ import annotations

import numpy as np
import pandas as pd


def match_price_benchmarks(po_clean: pd.DataFrame, benchmarks: pd.DataFrame) -> pd.DataFrame:
    """Match each PO to the latest reference price on/before OrderDate for its (MaterialCode, Center)."""
    df = po_clean.copy()
    bench = benchmarks.copy()

    # Reshape wide benchmark table (3 price/date pairs) to long format
    price_cols = [
        ("PreviousPriceUSD", "PreviousPriceDate", "Previous"),
        ("PlannedPrice2USD", "PlannedPriceDate2", "Planned2"),
        ("PlannedPrice3USD", "PlannedPriceDate3", "Planned3"),
    ]
    long_parts = []
    for p_col, d_col, label in price_cols:
        part = bench[["MaterialCode", "Center", p_col, d_col]].rename(
            columns={p_col: "ReferencePriceUSD", d_col: "BenchmarkDate"}
        )
        part["BenchmarkType"] = label
        long_parts.append(part)

    bench_long = pd.concat(long_parts, ignore_index=True)
    bench_long["BenchmarkDate"] = pd.to_datetime(bench_long["BenchmarkDate"])
    bench_long = bench_long.dropna(subset=["ReferencePriceUSD", "BenchmarkDate"])

    grouped = {
        key: grp.sort_values("BenchmarkDate").reset_index(drop=True)
        for key, grp in bench_long.groupby(["MaterialCode", "Center"])
    }

    ref_prices, ref_dates, ref_types, lag_days = [], [], [], []
    for mat, ctr, odate in zip(df["MaterialCode"], df["Center"], df["OrderDate"]):
        grp = grouped.get((mat, ctr))
        if grp is None or grp.empty:
            ref_prices.append(np.nan)
            ref_dates.append(pd.NaT)
            ref_types.append(None)
            lag_days.append(np.nan)
            continue

        prior = grp[grp["BenchmarkDate"] <= odate]
        chosen = prior.iloc[-1] if not prior.empty else grp.iloc[0]
        ref_prices.append(float(chosen["ReferencePriceUSD"]))
        ref_dates.append(chosen["BenchmarkDate"])
        ref_types.append(
            chosen["BenchmarkType"] if not prior.empty else f"{chosen['BenchmarkType']}_earliest_after"
        )
        lag_days.append(int((odate - chosen["BenchmarkDate"]).days))

    df["ReferencePriceUSD"] = ref_prices
    df["BenchmarkDate"] = ref_dates
    df["BenchmarkType"] = ref_types
    df["BenchmarkLagDays"] = lag_days
    # Median of the material's reference prices across all centers, for pairs with no own benchmark
    df["MaterialBenchmarkUSD"] = df["MaterialCode"].map(
        bench_long.groupby("MaterialCode")["ReferencePriceUSD"].median()
    )
    df["DiscountPct_vs_Bench"] = np.where(
        df["ReferencePriceUSD"].notna(),
        (df["ReferencePriceUSD"] - df["UnitPriceUSD"]) / df["ReferencePriceUSD"],
        np.nan,
    )
    return df


def compute_order_economics(po_with_bench: pd.DataFrame) -> pd.DataFrame:
    """Compute landed + holding costs, apples-to-apples Contract baseline, and write-off scenarios."""
    df = po_with_bench.copy()
    core = df["in_core_physical_universe"]

    # Base landed + holding costs (explicitly NaN outside the complete physical universe)
    df["PurchaseCostUSD"] = np.where(core, df["OrderQuantity"] * df["UnitPriceUSD"], np.nan)
    df["TransportCostPerUnit"] = np.where(core, df["TransportCostUSD"] / df["OrderQuantity"], np.nan)
    df["StorageCostPerUnit"] = np.where(
        core, df["DaysInStorage"] * df["StorageCostPerUnitPerDay"], np.nan
    )
    df["StorageCostUSD"] = np.where(core, df["OrderQuantity"] * df["StorageCostPerUnit"], np.nan)
    df["TotalCost_NoWriteOff"] = np.where(
        core, df["PurchaseCostUSD"] + df["TransportCostUSD"] + df["StorageCostUSD"], np.nan
    )
    df["EffectiveUnitCost_NoWriteOff"] = np.where(
        core, df["TotalCost_NoWriteOff"] / df["OrderQuantity"], np.nan
    )

    # Apples-to-apples Contract reference cost per category & material
    contract_core = df[core & (df["BuyingMode"] == "Contract")]
    cat_contract_transport = contract_core.groupby("Category")["TransportCostPerUnit"].median()
    cat_contract_days = contract_core.groupby("Category")["DaysInStorage"].median()
    mat_contract_price = contract_core.groupby("MaterialCode")["UnitPriceUSD"].median()
    cat_contract_price = contract_core.groupby("Category")["UnitPriceUSD"].median()

    # Reference price uses the direct benchmark where available
    # Fallback order: same-material Contract median, same material's benchmarks at
    # other centers, and only then the category Contract median.
    contract_price_fallback = df["MaterialCode"].map(mat_contract_price)
    contract_price_fallback = contract_price_fallback.fillna(df["MaterialBenchmarkUSD"])
    contract_price_fallback = contract_price_fallback.fillna(df["Category"].map(cat_contract_price))
    df["ContractRef_UnitPrice"] = np.where(
        core, df["ReferencePriceUSD"].fillna(contract_price_fallback), np.nan
    )
    df["ContractRef_TransportPerUnit"] = np.where(
        core, df["Category"].map(cat_contract_transport), np.nan
    )
    df["ContractRef_StorageDays"] = np.where(core, df["Category"].map(cat_contract_days), np.nan)
    df["ContractRef_StoragePerUnit"] = np.where(
        core, df["ContractRef_StorageDays"] * df["StorageCostPerUnitPerDay"], np.nan
    )
    df["ContractRef_EffectiveUnitCost"] = np.where(
        core,
        df["ContractRef_UnitPrice"]
        + df["ContractRef_TransportPerUnit"]
        + df["ContractRef_StoragePerUnit"],
        np.nan,
    )

    # Positive = savings vs Contract baseline; Negative = value destroyed
    df["NetSavingsPerUnit_NoWriteOff"] = np.where(
        core, df["ContractRef_EffectiveUnitCost"] - df["EffectiveUnitCost_NoWriteOff"], np.nan
    )
    df["NetSavingsUSD_NoWriteOff"] = np.where(
        core, df["NetSavingsPerUnit_NoWriteOff"] * df["OrderQuantity"], np.nan
    )

    # Gap 1: Expiry / Write-off sensitivity scenarios
    df["ExcessDays"] = np.where(
        core, np.maximum(0.0, df["DaysInStorage"] - df["ShelfLifeDays"]), np.nan
    )
    df["ExcessFraction"] = np.where(
        core & (df["DaysInStorage"] > 0), df["ExcessDays"] / df["DaysInStorage"], 0.0
    )
    df.loc[~core, "ExcessFraction"] = np.nan

    for label, rate in [("0pct", 0.0), ("25pct", 0.25), ("50pct", 0.50), ("100pct", 1.00)]:
        wo = np.where(core & df["is_expired"], df["PurchaseCostUSD"] * rate, np.where(core, 0.0, np.nan))
        df[f"WriteOffUSD_{label}"] = wo
        df[f"TotalCost_{label}"] = df["TotalCost_NoWriteOff"] + wo
        df[f"EffectiveUnitCost_{label}"] = df[f"TotalCost_{label}"] / df["OrderQuantity"]
        df[f"NetSavingsUSD_{label}"] = (
            df["ContractRef_EffectiveUnitCost"] * df["OrderQuantity"] - df[f"TotalCost_{label}"]
        )

    wo_prop = np.where(
        core & df["is_expired"], df["PurchaseCostUSD"] * df["ExcessFraction"], np.where(core, 0.0, np.nan)
    )
    df["WriteOffUSD_Proportional"] = wo_prop
    df["TotalCost_Proportional"] = df["TotalCost_NoWriteOff"] + wo_prop
    df["EffectiveUnitCost_Proportional"] = df["TotalCost_Proportional"] / df["OrderQuantity"]
    df["NetSavingsUSD_Proportional"] = (
        df["ContractRef_EffectiveUnitCost"] * df["OrderQuantity"] - df["TotalCost_Proportional"]
    )

    return df


def summarize_by_category_mode(
    econ_df: pd.DataFrame, exclude_capacity_outliers: bool = False
) -> pd.DataFrame:
    """Aggregate order-level and volume-weighted economics by Category and BuyingMode."""
    sub = econ_df[econ_df["in_core_physical_universe"]].copy()
    if exclude_capacity_outliers:
        sub = sub[~sub["dq_single_order_over_capacity"]]

    rows = []
    for (cat, mode), grp in sub.groupby(["Category", "BuyingMode"]):
        qty_sum = grp["OrderQuantity"].sum()
        rows.append(
            {
                "Category": cat,
                "BuyingMode": mode,
                "Orders": len(grp),
                "TotalUnits": qty_sum,
                "MedianQty": grp["OrderQuantity"].median(),
                "MedianDaysInStorage": grp["DaysInStorage"].median(),
                "MedianShelfLife": grp["ShelfLifeDays"].median(),
                "ExpiredOrders": int(grp["is_expired"].sum()),
                "ExpiredPct": grp["is_expired"].mean(),
                "MedianDiscountPct_vs_Bench": grp["DiscountPct_vs_Bench"].median(),
                "MedianUnitPrice": grp["UnitPriceUSD"].median(),
                "MedianTransportPerUnit": grp["TransportCostPerUnit"].median(),
                "MedianStoragePerUnit": grp["StorageCostPerUnit"].median(),
                "MedianEffectiveUnitCost_0pct": grp["EffectiveUnitCost_NoWriteOff"].median(),
                "WtdEffectiveUnitCost_0pct": grp["TotalCost_NoWriteOff"].sum() / qty_sum,
                "MedianNetSavingsPerUnit_0pct": grp["NetSavingsPerUnit_NoWriteOff"].median(),
                "TotalNetSavingsUSD_0pct": grp["NetSavingsUSD_0pct"].sum(),
                "TotalNetSavingsUSD_Proportional": grp["NetSavingsUSD_Proportional"].sum(),
                "TotalNetSavingsUSD_25pct": grp["NetSavingsUSD_25pct"].sum(),
                "TotalNetSavingsUSD_50pct": grp["NetSavingsUSD_50pct"].sum(),
                "TotalNetSavingsUSD_100pct": grp["NetSavingsUSD_100pct"].sum(),
            }
        )
    return pd.DataFrame(rows).sort_values(["Category", "BuyingMode"]).reset_index(drop=True)


def model_shared_capacity(econ_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Estimate daily concurrent warehouse occupancy across active physical orders per center.

    Limitations explicitly noted in deliverables: assumes zero opening inventory on Jan 1,
    OrderDate as receipt date (lead time unknown), and fungible center capacity.
    """
    phys = econ_df[econ_df["is_physical_category"] & econ_df["DaysInStorage"].notna()].copy()
    start_date = phys["OrderDate"].min()
    end_date = (phys["OrderDate"] + pd.to_timedelta(phys["DaysInStorage"], unit="D")).max()
    all_dates = pd.date_range(start_date, end_date, freq="D")

    daily_records = []
    summary_records = []

    for center, grp in phys.groupby("Center"):
        cap = float(grp["StorageCapacityUnits"].iloc[0])
        cname = grp["CenterName"].iloc[0]
        block_occ = np.zeros(len(all_dates), dtype=float)
        linear_occ = np.zeros(len(all_dates), dtype=float)

        for _, row in grp.iterrows():
            s_idx = (row["OrderDate"] - start_date).days
            days = max(1, int(round(row["DaysInStorage"])))
            e_idx = min(len(all_dates), s_idx + days)
            qty = float(row["OrderQuantity"])
            block_occ[s_idx:e_idx] += qty
            # Linear drawdown from 100% on arrival to ~0% at exit (50% average occupancy)
            span = e_idx - s_idx
            if span > 0:
                linear_occ[s_idx:e_idx] += qty * np.linspace(1.0, 0.0, span, endpoint=False)

        daily_df = pd.DataFrame(
            {
                "Date": all_dates,
                "Center": center,
                "CenterName": cname,
                "CapacityUnits": cap,
                "BlockOccupancyUnits": block_occ,
                "BlockOccupancyPct": block_occ / cap,
                "LinearOccupancyUnits": linear_occ,
                "LinearOccupancyPct": linear_occ / cap,
            }
        )
        daily_records.append(daily_df)

        peak_block_idx = int(np.argmax(block_occ))
        peak_lin_idx = int(np.argmax(linear_occ))
        max_order_row = grp.loc[grp["OrderQuantity"].idxmax()]
        summary_records.append(
            {
                "Center": center,
                "CenterName": cname,
                "CapacityUnits": cap,
                "SingleOrderBreaches": int(grp["dq_single_order_over_capacity"].sum()),
                "MaxSingleOrderPO": str(max_order_row["POSampleID"]),
                "MaxSingleOrderUnits": float(max_order_row["OrderQuantity"]),
                "MaxSingleOrderPct": float(max_order_row["OrderQuantity"] / cap),
                "PeakBlockUnits": float(block_occ[peak_block_idx]),
                "PeakBlockPct": float(block_occ[peak_block_idx] / cap),
                "PeakBlockDate": all_dates[peak_block_idx].strftime("%Y-%m-%d"),
                "DaysOverCap_Block": int((block_occ > cap).sum()),
                "PeakLinearUnits": float(linear_occ[peak_lin_idx]),
                "PeakLinearPct": float(linear_occ[peak_lin_idx] / cap),
                "DaysOverCap_Linear": int((linear_occ > cap).sum()),
            }
        )

    return pd.concat(daily_records, ignore_index=True), pd.DataFrame(summary_records)


def run_robustness_checks(econ_df: pd.DataFrame) -> pd.DataFrame:
    """Check sensitivity of Spot net savings (0% write-off) to DQ edge cases."""
    core_spot = econ_df[econ_df["in_core_physical_universe"] & (econ_df["BuyingMode"] == "Spot")]

    checks = []
    # 1. Base (all core physical Spot)
    for cat in ["Raw Materials", "Packaging", "MRO / Spare Parts"]:
        g = core_spot[core_spot["Category"] == cat]
        g_no_out = g[~g["dq_single_order_over_capacity"]]
        checks.append(
            {
                "Category": cat,
                "SpotOrders_All": len(g),
                "SpotOrders_ExclCapOutliers": len(g_no_out),
                "MedianNetSavingsPerUnit_All": g["NetSavingsPerUnit_NoWriteOff"].median(),
                "MedianNetSavingsPerUnit_ExclOutliers": g_no_out["NetSavingsPerUnit_NoWriteOff"].median(),
                "TotalNetSavingsUSD_All_0pct": g["NetSavingsUSD_0pct"].sum(),
                "TotalNetSavingsUSD_ExclOutliers_0pct": g_no_out["NetSavingsUSD_0pct"].sum(),
                "TotalNetSavingsUSD_ExclOutliers_Prop": g_no_out["NetSavingsUSD_Proportional"].sum(),
                "TotalNetSavingsUSD_ExclOutliers_100pct": g_no_out["NetSavingsUSD_100pct"].sum(),
            }
        )
    return pd.DataFrame(checks)


def summarize_q3_benchmark_lag(econ_df: pd.DataFrame) -> dict[str, float | int]:
    """Quantify Q3 (Jul-Sep 2024) Spot exposure to Q2 benchmark cutoff staleness."""
    core_spot = econ_df[econ_df["in_core_physical_universe"] & (econ_df["BuyingMode"] == "Spot")]
    q3_spot = core_spot[core_spot["OrderDate"] >= pd.Timestamp("2024-07-01")]
    lags = q3_spot["BenchmarkLagDays"].dropna()
    return {
        "total_core_spot": int(len(core_spot)),
        "q3_core_spot": int(len(q3_spot)),
        "q3_spot_with_bench": int(lags.count()),
        "median_lag_days": float(lags.median()),
        "min_lag_days": int(lags.min()),
        "max_lag_days": int(lags.max()),
    }
