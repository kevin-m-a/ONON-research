# 04 Zappos sell-through by model

**Question.** Are the three running updates that missed (Cloudrunner 3, Cloudmonster 3, Cloudsurfer 2) selling worse than On's other shoes?

**Data.** Zappos listing pages for On, Hoka and Nike, as saved by the Wayback Machine. Each product on a page shows units in stock, price and list price. `data/zappos_history_rows.csv` has one row per product per saved page.

**Method.** Take the same product on two saved pages 5 to 45 days apart, with at least 20 units in stock at the start. Share sold per week = fall in stock ÷ starting stock ÷ weeks. A fall in stock is assumed to be a sale; a restock counts as zero. The table is the median by model from July 2025, for models with at least six such windows.

**Result.** Share of stock sold per week, median:

| Model | Windows | % a week |
|---|---:|---:|
| Cloudnova Form 2 | 12 | 12.7 |
| The Roger | 12 | 11.1 |
| Cloudnova 2 | 6 | 10.0 |
| The ROGER Spin 2 | 9 | 8.6 |
| Cloudrunner 2 | 15 | 6.1 |
| Cloudmonster 2 | 8 | 4.2 |
| Cloudrunner 3 | 8 | 1.1 |
| Cloudmonster 3 | 7 | 1.0 |
| Cloudsurfer 2 | 8 | 0.8 |

The three updates sell about 1% of their stock a week. Cloudrunner 2 and Cloudmonster 2, the models two of them replaced, sold 6.1% and 4.2%. Across brands, holding discount, list price, product age and starting stock constant, On sells 2.4 points of its stock a week faster than Hoka (t 3.8, 1,315 windows).

**Files.**
- `zappos_history.py`: builds `data/zappos_history_rows.csv` from saved pages in `pages/`, downloaded with `common/wb.py`. Not tracked.
- `sell_rate.py`: the brand comparison and the table by model; writes `output/zappos_matched_windows.csv`.
- `chart_sell_through.png`: Exhibit 6 in the memo.

**To check.** From the top folder, run `python 04_zappos/sell_rate.py`. It reads this folder's `data/` and prints the figures above.
