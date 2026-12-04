# 02 Dealers by region, 2021-2026

**Question.** Is On growing abroad by adding stores or by selling more through the ones it has?

**Data.** On's online store locator lists its retail partners. Common Crawl has saved copies of the locator's dealer pages since 2021, and each page lists every dealer within 100 km on the day it was saved. Regional net sales are from On's releases; 2026 is nine months reported plus our Q4 estimate.

**Method.**
1. `index_dealer_pages.py` lists every saved dealer page in each crawl.
2. `rebuild_locator.py` downloads pages for one half-year window. At each step it takes the page expected to show the most dealers not yet seen, and stops when new pages add few.
3. `count_dealers.py` counts dealers by region, using coordinates. Dealers outside the downloaded areas are counted from their own saved pages and scaled up by the capture rate measured inside them. Counts are chain-linked to the live locator of 16 Nov 2026 (`fetch_live_locator.py`).
4. `sales_per_dealer.py` divides each region's net sales by its average number of listed dealers.

Check: the rebuilt totals are within 3% of the door counts On reported for 2022-2024 (`data/dealer_count_check.csv`).

**Result.** Net sales per listed dealer, CHF k:

| | 2022 | 2023 | 2024 | 2025 | 2026E |
|---|---:|---:|---:|---:|---:|
| Americas | 254 | 345 | 409 | 470 | 522 |
| EMEA | 85 | 106 | 124 | 173 | 236 |
| Asia-Pacific | 70 | 97 | 147 | 282 | 394 |

Sales per EMEA dealer rose 39% in 2025 and 37% in 2026. Listed EMEA dealers fell over the same years, mostly small shoe and fashion shops, so the growth came from the stores On kept.

**Files.**
- Fetch: `index_dealer_pages.py`, `rebuild_locator.py`, `fetch_live_locator.py` (needs Playwright). They write to `work/`, which is not tracked; a full rebuild takes several hours.
- Analysis: `count_dealers.py` (from `work/`), `sales_per_dealer.py` (from `data/`).
- `data/dealers_by_region.csv`: dealers by region at each year-end, output of steps 1-3.
- `data/dealer_count_check.csv`, `output/sales_per_dealer.csv`, `chart_sales_per_dealer.png` (Exhibit 13 in the memo).

**To check.** From the top folder, run `python 02_dealers/sales_per_dealer.py`. It reads this folder's `data/` and prints the figures above.
