# AI Usage Note — Iluma Alliance Technical Case Study

## Where I used AI
Data profiling, Python and Excel formula scaffolding, drafting options for the two gaps (write-off and capacity), English editing and chart/PDF layout.

## Where I chose not to
I did not let AI fill missing data: no imputed freight or storage days and no invented disposal cost. Write-off is shown as scenarios, and conclusions are framed as hypotheses for category buyers, because that judgment needs someone accountable for it.

## What AI got wrong or left incomplete
- **Unfair comparison:** An early AI calculation compared full `Spot` cost with the bare benchmark price, ignoring that `Contract` orders also pay freight and ~24–28 days of storage. I replaced it with a `Contract` total-cost baseline.
- **Wrong Excel model:** The AI-built workbook stored order dates as text, so it always picked the latest benchmark: Raw Materials Spot showed -$64K instead of -$194K. Its test passed because recalculation was silently skipped. Recalculating the file and comparing with Python exposed it; the test now does that.
- **Inflated saving:** An AI-written fallback priced a $5.50 carton order against the $15.25 median of all Packaging, inflating Packaging Spot savings from about $40K to $58K. A second, independent recalculation caught it.
