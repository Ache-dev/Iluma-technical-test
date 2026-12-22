"""Project paths, analytical constants, and visual identity tokens."""

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT_DIR / "docs"
ANALYSIS_DIR = ROOT_DIR / "analysis"
FIGURES_DIR = ANALYSIS_DIR / "figures"
DELIVERABLES_DIR = ROOT_DIR / "deliverables"

PO_FILE = DOCS_DIR / "purchase_metadata_SAMPLE.xlsx"
MATERIAL_FILE = DOCS_DIR / "material_classification_SAMPLE.csv"
BENCHMARK_FILE = DOCS_DIR / "material_price_benchmark_SAMPLE.csv"
CAPACITY_FILE = DOCS_DIR / "center_storage_capacity_SAMPLE.csv"

WINDOW_START = "2024-01-01"
WINDOW_END = "2024-09-30"

PHYSICAL_CATEGORIES = ("Raw Materials", "Packaging", "MRO / Spare Parts")
NON_STORABLE_CATEGORIES = ("Logistics Services", "UNKNOWN")

# Official Iluma Alliance brand tokens
BRAND_COLORS = {
    "forest": "#1A322F",       # Pantone 5467 (Main Color)
    "yellow": "#FAF36F",       # Pantone 903 (Main Accent)
    "navy": "#0D2535",         # Pantone 539 (Secondary Accent)
    "cool_gray": "#C8C9C7",    # Pantone Cool Gray 3C
    "slate": "#606060",        # Secondary neutral text
    "surface": "#F4F5F5",      # Soft neutral card/row fill
    "white": "#FFFFFF",
    "risk_red": "#B83A2D",     # Expiry / capacity breach alert
    "risk_amber": "#C97A16",   # Caution / moderate sensitivity
}
