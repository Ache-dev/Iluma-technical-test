"""Render deliverables/html/*.html to deliverables/*.pdf with headless Edge or Chrome.

Brand fonts are read from assets/brand/fonts/ (not committed); Arial is used when absent.
"""

import shutil
import subprocess
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
PAGES = {"case_study_reasoning": 2, "ai_usage_note": 1}
BROWSERS = [
    "msedge",
    "google-chrome",
    "chromium",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
]


def main() -> None:
    browser = next((b for b in BROWSERS if shutil.which(b)), None)
    if browser is None:
        raise SystemExit("No Edge/Chrome found to render the PDFs.")
    for name, expected in PAGES.items():
        out = ROOT / "deliverables" / f"{name}.pdf"
        source = ROOT / "deliverables" / "html" / f"{name}.html"
        tmp = out.with_suffix(".tmp.pdf")
        tmp.unlink(missing_ok=True)
        subprocess.run(
            [shutil.which(browser), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
             f"--print-to-pdf={tmp}", source.as_uri()],
            check=True, capture_output=True, timeout=90,
        )
        assert tmp.exists(), f"Browser did not write {name}.pdf"
        pages = len(PdfReader(tmp).pages)
        assert pages == expected, f"{name}.pdf has {pages} pages, expected {expected}"
        tmp.replace(out)  # raises if the target is locked by a viewer
        print(f"{out.name}: {pages} page(s)")


if __name__ == "__main__":
    main()
