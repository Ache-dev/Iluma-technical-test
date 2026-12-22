"""Executive charts styled with Iluma Alliance brand tokens."""

from __future__ import annotations

import os
from pathlib import Path
from typing import List

import matplotlib.dates as mdates
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.config import BRAND_COLORS, FIGURES_DIR, ROOT_DIR


def _font_search_dirs() -> list[Path]:
    dirs: list[Path] = []
    env_dir = os.environ.get("ILUMA_FONTS_DIR")
    if env_dir:
        dirs.append(Path(env_dir))
    dirs.append(ROOT_DIR / "assets" / "brand" / "fonts")
    return dirs


def _configure_style() -> str:
    """Register corporate Larsseit font when available locally, falling back cleanly to Arial."""
    chosen_family = "Arial"
    for fdir in _font_search_dirs():
        if fdir.exists():
            for fp in list(fdir.glob("*.otf")) + list(fdir.glob("*.ttf")):
                try:
                    fm.fontManager.addfont(str(fp))
                except Exception:
                    pass
            if any("Larsseit" in f.name for f in fm.fontManager.ttflist):
                chosen_family = "Larsseit"
                break

    plt.rcParams.update(
        {
            "font.family": chosen_family,
            "axes.edgecolor": BRAND_COLORS["cool_gray"],
            "axes.linewidth": 0.8,
            "axes.titlesize": 12,
            "axes.titleweight": "bold",
            "axes.labelsize": 10,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "figure.facecolor": BRAND_COLORS["white"],
            "axes.facecolor": BRAND_COLORS["white"],
            "savefig.dpi": 220,
            "savefig.bbox": "tight",
        }
    )
    return chosen_family


def build_walkthrough_table(
    econ_df: pd.DataFrame, po_ids: tuple[str, ...] = ("PO10005-S", "PO10011-N")
) -> pd.DataFrame:
    """Return a step-by-step arithmetic table for interview walkthrough orders."""
    sub = econ_df[econ_df["POSampleID"].isin(po_ids)].copy()
    sub["sort_key"] = sub["POSampleID"].map({pid: i for i, pid in enumerate(po_ids)})
    sub = sub.sort_values("sort_key")
    cols = [
        "POSampleID",
        "MaterialCode",
        "MaterialName",
        "Category",
        "Center",
        "OrderQuantity",
        "ReferencePriceUSD",
        "UnitPriceUSD",
        "DiscountPct_vs_Bench",
        "TransportCostUSD",
        "TransportCostPerUnit",
        "DaysInStorage",
        "ShelfLifeDays",
        "StorageCostPerUnitPerDay",
        "StorageCostPerUnit",
        "EffectiveUnitCost_NoWriteOff",
        "ContractRef_EffectiveUnitCost",
        "NetSavingsPerUnit_NoWriteOff",
        "NetSavingsUSD_0pct",
        "is_expired",
        "WriteOffUSD_Proportional",
        "WriteOffUSD_100pct",
    ]
    return sub[cols].reset_index(drop=True)


def plot_unit_cost_decomposition(cat_summary: pd.DataFrame, output_path: Path | None = None) -> Path:
    """Chart 1: Median effective unit cost breakdown (Price + Transport + Storage) by Category & Mode."""
    _configure_style()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    out = output_path or (FIGURES_DIR / "01_unit_cost_decomposition.png")

    cats = ["Raw Materials", "Packaging", "MRO / Spare Parts"]
    total_core_orders = int(cat_summary["Orders"].sum())
    fig, axes = plt.subplots(1, 3, figsize=(12.6, 4.6), sharey=False)
    fig.subplots_adjust(wspace=0.34, top=0.80, bottom=0.18)

    for ax, cat in zip(axes, cats):
        sub = cat_summary[cat_summary["Category"] == cat].set_index("BuyingMode").loc[["Contract", "Spot"]]
        x = np.arange(2)
        p = sub["MedianUnitPrice"].values
        t = sub["MedianTransportPerUnit"].values
        s = sub["MedianStoragePerUnit"].values

        ax.bar(x, p, width=0.52, color=BRAND_COLORS["forest"], label="Quoted Unit Price")
        ax.bar(x, t, width=0.52, bottom=p, color=BRAND_COLORS["navy"], label="Transport / Unit")
        ax.bar(
            x,
            s,
            width=0.52,
            bottom=p + t,
            color=BRAND_COLORS["risk_red"] if cat == "Raw Materials" else BRAND_COLORS["cool_gray"],
            label="Storage / Unit" if cat != "Raw Materials" else "Storage / Unit (High Perishability)",
        )

        totals = p + t + s
        for i, (tot, st) in enumerate(zip(totals, s)):
            ax.text(
                i,
                tot + max(totals) * 0.03,
                f"${tot:.2f}",
                ha="center",
                va="bottom",
                fontsize=9.5,
                fontweight="bold",
                color=BRAND_COLORS["forest"],
            )
            if st >= 1.1:
                txt_col = BRAND_COLORS["white"] if cat == "Raw Materials" else BRAND_COLORS["forest"]
                ax.text(
                    i,
                    p[i] + t[i] + st / 2,
                    f"+${st:.2f}",
                    ha="center",
                    va="center",
                    fontsize=8,
                    fontweight="bold",
                    color=txt_col,
                )

        spot_net = float(sub.loc["Spot", "MedianNetSavingsPerUnit_0pct"])
        badge_bg = "#FBE9E7" if spot_net < 0 else "#E8F0EE"
        badge_fg = BRAND_COLORS["risk_red"] if spot_net < 0 else BRAND_COLORS["forest"]
        net_str = f"-${abs(spot_net):.2f}" if spot_net < 0 else f"+${spot_net:.2f}"
        ax.set_title(cat, color=BRAND_COLORS["forest"], pad=12)
        ax.text(
            0.5,
            0.94,
            f"Spot net vs. Contract: {net_str}/u (0% write-off)",
            transform=ax.transAxes,
            ha="center",
            va="top",
            fontsize=8.2,
            fontweight="bold",
            color=badge_fg,
            bbox=dict(boxstyle="round,pad=0.3", facecolor=badge_bg, edgecolor="none"),
        )
        ax.set_xticks(x)
        ax.set_xticklabels(["Contract", "Spot"], color=BRAND_COLORS["forest"], fontweight="bold")
        ax.set_ylim(0, max(totals) * 1.28)
        ax.grid(axis="y", color=BRAND_COLORS["cool_gray"], linestyle="--", linewidth=0.5, alpha=0.5)
        ax.set_axisbelow(True)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        if ax is axes[0]:
            ax.set_ylabel("Median Cost Components (USD / Unit)", color=BRAND_COLORS["slate"])

    handles = [
        plt.Rectangle((0, 0), 1, 1, color=BRAND_COLORS["forest"]),
        plt.Rectangle((0, 0), 1, 1, color=BRAND_COLORS["navy"]),
        plt.Rectangle((0, 0), 1, 1, color=BRAND_COLORS["cool_gray"]),
        plt.Rectangle((0, 0), 1, 1, color=BRAND_COLORS["risk_red"]),
    ]
    fig.legend(
        handles,
        ["Quoted Unit Price", "Transport / Unit", "Storage / Unit (Low-Rate)", "Storage / Unit (Raw Materials)"],
        loc="lower center",
        ncol=4,
        frameon=False,
        fontsize=9,
        bbox_to_anchor=(0.5, 0.01),
    )
    fig.suptitle(
        "Storage Costs Wipe Out Raw Material Spot Discounts — While Packaging & MRO Deliver Net Savings",
        fontsize=12.5,
        fontweight="bold",
        color=BRAND_COLORS["forest"],
        y=0.96,
    )
    fig.text(
        0.5,
        0.005,
        "Bar heights mix different materials: compare the net badges (vs. a same-material Contract baseline), not the bars.",
        ha="center",
        fontsize=8.5,
        color=BRAND_COLORS["slate"],
    )
    fig.text(
        0.5,
        0.90,
        f"Median order-level cost components (USD/unit) across {total_core_orders} complete physical POs before write-off",
        ha="center",
        fontsize=9.5,
        color=BRAND_COLORS["slate"],
    )
    fig.savefig(out)
    plt.close(fig)
    return out


def plot_storage_vs_shelflife(econ_df: pd.DataFrame, output_path: Path | None = None) -> Path:
    """Chart 2: DaysInStorage vs ShelfLifeDays highlighting systematic Raw Materials Spot expiry."""
    _configure_style()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    out = output_path or (FIGURES_DIR / "02_storage_vs_shelflife.png")

    core = econ_df[econ_df["in_core_physical_universe"]].copy()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.8))
    fig.subplots_adjust(wspace=0.28, top=0.80, bottom=0.16)

    # Left panel: Raw Materials (perishable) — all counts/labels computed dynamically
    rm = core[core["Category"] == "Raw Materials"]
    rm_spot = rm[rm["BuyingMode"] == "Spot"]
    rm_exp_n = int(rm_spot["is_expired"].sum())
    rm_spot_n = len(rm_spot)
    rm_exp_pct = round(100.0 * rm_exp_n / rm_spot_n) if rm_spot_n else 0

    lim = max(185, int(rm["DaysInStorage"].max() + 20))
    ax1.fill_between(
        [0, lim], [0, lim], [lim, lim], color="#FBE9E7", alpha=0.55, label="Expired Zone (Days > Shelf Life)"
    )
    ax1.plot([0, lim], [0, lim], linestyle="--", color=BRAND_COLORS["risk_red"], linewidth=1.2)

    for mode, col, mk, sz in [
        ("Contract", BRAND_COLORS["forest"], "o", 48),
        ("Spot", BRAND_COLORS["risk_red"], "D", 56),
    ]:
        sub = rm[rm["BuyingMode"] == mode]
        ax1.scatter(
            sub["ShelfLifeDays"],
            sub["DaysInStorage"],
            c=col,
            marker=mk,
            s=sz,
            alpha=0.88,
            edgecolors="white",
            linewidth=0.6,
            label=f"{mode} (n={len(sub)})",
        )

    wt_rm = core[core["POSampleID"] == "PO10005-S"]
    if not wt_rm.empty:
        r0 = wt_rm.iloc[0]
        ax1.annotate(
            f"{r0['POSampleID']} (Walkthrough)\n{int(r0['DaysInStorage'])}d stored vs. {int(r0['ShelfLifeDays'])}d shelf life",
            xy=(float(r0["ShelfLifeDays"]), float(r0["DaysInStorage"])),
            xytext=(68, 162),
            fontsize=8,
            fontweight="bold",
            color=BRAND_COLORS["risk_red"],
            arrowprops=dict(arrowstyle="->", color=BRAND_COLORS["risk_red"], lw=1.0),
        )

    dq8 = rm[rm["dq_contract_expired_suspect"]]
    if not dq8.empty:
        d0 = dq8.iloc[0]
        ax1.annotate(
            f"{d0['POSampleID']} (DQ-8)\nContract > shelf life",
            xy=(float(d0["ShelfLifeDays"]), float(d0["DaysInStorage"])),
            xytext=(68, 122),
            fontsize=7.8,
            color=BRAND_COLORS["forest"],
            arrowprops=dict(arrowstyle="->", color=BRAND_COLORS["forest"], lw=0.9),
        )

    ax1.set_xlim(30, 105)
    ax1.set_ylim(0, lim)
    ax1.set_title(
        f"Raw Materials: {rm_exp_pct}% of Spot Orders Exceed Shelf Life ({rm_exp_n}/{rm_spot_n})",
        color=BRAND_COLORS["forest"],
        pad=10,
    )
    ax1.set_xlabel("Shelf Life (Days)", color=BRAND_COLORS["slate"])
    ax1.set_ylabel("Days in Storage", color=BRAND_COLORS["slate"])
    ax1.grid(color=BRAND_COLORS["cool_gray"], linestyle="--", linewidth=0.5, alpha=0.5)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=BRAND_COLORS["cool_gray"], fontsize=8.2)

    # Right panel: Packaging & MRO (durable) — dynamic counts & annotations
    dur = core[core["Category"].isin(["Packaging", "MRO / Spare Parts"])]
    dur_exp_n = int(dur["is_expired"].sum())
    dur_n = len(dur)
    dur_exp_pct = round(100.0 * dur_exp_n / dur_n) if dur_n else 0

    for mode, col, mk in [("Contract", BRAND_COLORS["forest"], "o"), ("Spot", BRAND_COLORS["navy"], "D")]:
        sub = dur[dur["BuyingMode"] == mode]
        ax2.scatter(
            sub["ShelfLifeDays"],
            sub["DaysInStorage"],
            c=col,
            marker=mk,
            s=50,
            alpha=0.88,
            edgecolors="white",
            linewidth=0.6,
            label=f"{mode} (n={len(sub)})",
        )

    wt_pkg = core[core["POSampleID"] == "PO10011-N"]
    if not wt_pkg.empty:
        p0 = wt_pkg.iloc[0]
        ax2.annotate(
            f"{p0['POSampleID']} (Walkthrough)\n{int(p0['DaysInStorage'])}d stored vs. {int(p0['ShelfLifeDays']):,}d shelf life",
            xy=(float(p0["ShelfLifeDays"]), float(p0["DaysInStorage"])),
            xytext=(1280, 185),
            fontsize=8,
            fontweight="bold",
            color=BRAND_COLORS["navy"],
            arrowprops=dict(arrowstyle="->", color=BRAND_COLORS["navy"], lw=1.0),
        )

    ax2.set_xlim(700, 2500)
    ax2.set_ylim(0, 220)
    ax2.set_title(
        f"Packaging & MRO: {dur_exp_pct}% Expired ({dur_exp_n}/{dur_n}) — Massive Shelf-Life Buffer",
        color=BRAND_COLORS["forest"],
        pad=10,
    )
    ax2.set_xlabel("Shelf Life (Days)", color=BRAND_COLORS["slate"])
    ax2.set_ylabel("Days in Storage", color=BRAND_COLORS["slate"])
    ax2.grid(color=BRAND_COLORS["cool_gray"], linestyle="--", linewidth=0.5, alpha=0.5)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(loc="lower right", frameon=True, facecolor="white", edgecolor=BRAND_COLORS["cool_gray"], fontsize=8.2)

    fig.suptitle(
        "Shelf-Life Exposure Separates High-Risk Raw Material Spot Buys from Safe Packaging & MRO Buys",
        fontsize=12.2,
        fontweight="bold",
        color=BRAND_COLORS["forest"],
        y=0.96,
    )
    fig.text(
        0.5,
        0.90,
        f"Days in storage vs. material shelf life across {len(core)} complete physical POs",
        ha="center",
        fontsize=9.5,
        color=BRAND_COLORS["slate"],
    )
    fig.savefig(out)
    plt.close(fig)
    return out


def plot_capacity_utilization(
    daily_cap: pd.DataFrame, cap_summary: pd.DataFrame, output_path: Path | None = None
) -> Path:
    """Chart 3: Daily estimated shared warehouse utilization per center vs. 100% capacity."""
    _configure_style()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    out = output_path or (FIGURES_DIR / "03_warehouse_capacity_utilization.png")

    fig, axes = plt.subplots(1, 3, figsize=(13.0, 4.4), sharey=True)
    fig.subplots_adjust(wspace=0.14, top=0.78, bottom=0.22)

    for ax, code in zip(axes, ["N", "S", "P"]):
        sub = daily_cap[daily_cap["Center"] == code].copy()
        row = cap_summary[cap_summary["Center"] == code].iloc[0]
        title = f"{row['CenterName']} (Cap: {int(row['CapacityUnits']):,} u)"
        breach_txt = (
            f"{row['MaxSingleOrderPO']}: {int(row['MaxSingleOrderUnits']):,} u "
            f"({row['MaxSingleOrderPct']*100:.1f}%)"
        )

        ax.fill_between(sub["Date"], 0, sub["BlockOccupancyPct"] * 100, color=BRAND_COLORS["forest"], alpha=0.14)
        ax.plot(
            sub["Date"],
            sub["BlockOccupancyPct"] * 100,
            color=BRAND_COLORS["forest"],
            linewidth=1.6,
            label="Block Occupancy (Upper Bound)",
        )
        ax.plot(
            sub["Date"],
            sub["LinearOccupancyPct"] * 100,
            color=BRAND_COLORS["navy"],
            linewidth=1.4,
            linestyle="-.",
            label="Linear 50% Drawdown Proxy",
        )
        ax.axhline(100, color=BRAND_COLORS["risk_red"], linestyle="--", linewidth=1.3, label="100% Center Capacity")

        ax.set_title(title, color=BRAND_COLORS["forest"], fontsize=10.5, pad=8)
        ax.text(
            0.04,
            0.93,
            f"Single-order breach:\n{breach_txt}\nPeak Block: {row['PeakBlockPct']*100:.0f}% ({row['DaysOverCap_Block']}d >100%)",
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=7.8,
            color=BRAND_COLORS["risk_red"],
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#FBE9E7", edgecolor="none"),
        )
        ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
        ax.set_ylim(0, 248)
        ax.grid(color=BRAND_COLORS["cool_gray"], linestyle="--", linewidth=0.5, alpha=0.5)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        if ax is axes[0]:
            ax.set_ylabel("Estimated Capacity Utilization (%)", color=BRAND_COLORS["slate"])

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False, fontsize=9, bbox_to_anchor=(0.5, 0.02))
    fig.suptitle(
        "All Three Centers Exceed 100% Capacity in H1 2024 — Driven by Oversized Spot Orders",
        fontsize=12.5,
        fontweight="bold",
        color=BRAND_COLORS["forest"],
        y=0.95,
    )
    fig.text(
        0.5,
        0.88,
        "Estimated concurrent occupancy across physical POs (assumes zero Jan-1 opening stock and OrderDate as receipt date)",
        ha="center",
        fontsize=9.2,
        color=BRAND_COLORS["slate"],
    )
    fig.savefig(out)
    plt.close(fig)
    return out


def generate_all_charts(
    econ_df: pd.DataFrame, cat_summary: pd.DataFrame, daily_cap: pd.DataFrame, cap_summary: pd.DataFrame
) -> List[Path]:
    """Generate and export all three Iluma-branded executive figures."""
    return [
        plot_unit_cost_decomposition(cat_summary),
        plot_storage_vs_shelflife(econ_df),
        plot_capacity_utilization(daily_cap, cap_summary),
    ]
