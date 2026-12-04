# 01 Wholesale: doors vs. pairs per door

**Question.** Did On's wholesale sales grow by adding doors or by selling more through each door?

**Data.** Wholesale net sales, year-end door counts and the footwear share of sales from On's F-1, 20-F and 6-K filings. Average retail price per pair from management: about USD 145 at the 2021 IPO and over USD 170 in Q1 2026. USD/CHF at annual averages.

**Method.** Wholesale footwear sales in USD = average doors × wholesale price per pair × pairs per door. The wholesale price is the retail price less the retailer's margin, taken as 50%. Pairs per door is what is left. On did not disclose its 2025 year-end door count; we use 10,800.

**Result.**

| | 2022 | 2025 | Change |
|---|---:|---:|---:|
| Wholesale footwear sales (USD m) | 778 | 1,983 | 2.55x |
| Average doors | 8,966 | 10,650 | 1.19x |
| Wholesale price per pair (USD) | 74.7 | 82.9 | 1.11x |
| Pairs per door | 1,162 | 2,246 | 1.93x |

Most of the growth came from selling more through each door. The margin assumption changes the level of pairs per door, not its growth. A 2025 door count between 10,500 and 11,500 puts the growth between 1.87x and 1.96x.

**Files.**
- `pairs_per_door.py`: the split; all inputs are in the script.
- `output/pairs_per_door.csv`
- `chart_pairs_per_door.png`: Exhibit 10 in the memo. 2023-25 is this split; 2026E onward is the Americas only.

**To check.** From the top folder, run `python 01_wholesale/pairs_per_door.py`. The inputs are in the script, and it prints the figures above.
