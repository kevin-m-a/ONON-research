# On Holding (ONON): research data and code

Data work behind our long recommendation on On Holding (November 2026). Each folder answers one question with data we collected or rebuilt ourselves.

| # | Folder | Question | Result |
|---|---|---|---|
| 1 | [01_wholesale](01_wholesale) | Did wholesale grow by adding doors or by selling more through each door? | Pairs sold per door almost doubled from 2022 to 2025; doors rose about 20%. |
| 2 | [02_dealers](02_dealers) | Is On growing abroad by adding stores or by selling more through the ones it has? | Sales per listed EMEA dealer rose 39% in 2025 and 37% in 2026. |
| 3 | [03_us_doors](03_us_doors) | How many Dick's, Foot Locker and JD stores does On need to reach its 75% target? | 544 more, out of 2,175. |
| 4 | [04_zappos](04_zappos) | Are the three running updates that missed selling worse than On's other shoes? | About 1% of their stock a week, against over 10% for On's lifestyle and tennis shoes. |
| 5 | [05_imports](05_imports) | Did On really ship less into the US? | Shoe imports per dollar of Americas footwear sales ran 13% below the 2023-25 average in the last four quarters. |
| 6 | [06_markdowns](06_markdowns) | Did On start discounting after it cut US shipments? | 16% of shoe colorways were marked down in 2026, against 22% in 2025. |

## How to use this repository

**To read the work.** Start with the table above. Each folder's README gives the question, the data, the method and the result on one page, with the chart that went into the memo. Nothing needs to be run.

**To check a number.** Every figure in the Result column comes from one script that reads only files in this repository. Clone it, install the packages and run the script from the top folder. The script prints the table shown in that folder's README and rewrites the file in `output/`.

```
git clone https://github.com/kevin-m-a/ONON-research.git
cd ONON-research
pip install pandas numpy statsmodels matplotlib
python 01_wholesale/pairs_per_door.py
```

| Folder | Script | What it prints |
|---|---|---|
| 01_wholesale | `pairs_per_door.py` | Wholesale footwear sales split into doors, price per pair and pairs per door, 2022 to 2025 |
| 02_dealers | `sales_per_dealer.py` | Net sales per listed dealer by region and year |
| 03_us_doors | `key_account_doors.py` | Stores by banner, and the stores On must add to reach 75% |
| 04_zappos | `sell_rate.py` | Share of stock sold per week by brand, then by On model |
| 05_imports | `imports_vs_sales.py` | Shoe imports per dollar of Americas footwear sales, by quarter |
| 06_markdowns | `markdown_share.py` | Share of shoe colorways marked down in each crawl |

Python 3.11 or later. Each run takes a few seconds.

**To test an assumption.** Each README states its assumptions under Method. The values are in the script, so you can change one and run it again to see how far the result moves.

**To rebuild the data from the sources.** The fetch scripts are listed under Files in each folder's README. They rebuild the files in `data/` from public sources. They are slow (the dealer rebuild takes several hours), wait between requests, and write to `work/`, `pages/` or `cache/` folders that are not tracked. One of them, `02_dealers/fetch_live_locator.py`, needs Playwright. `common/` holds the Common Crawl and Wayback Machine helpers they share. None of this is needed to check the results.

**What is not here.** Raw web pages, licensed data, the financial model and the memo itself.

## Sources

- On Holding filings (F-1, 20-F, 6-K) and its September 2026 Investor Day.
- On's US product pages and store locator, as saved by Common Crawl.
- Zappos listing pages, as saved by the Wayback Machine.
- US customs records for On Inc., from ImportYeti.
- US store lists for Dick's, Foot Locker, Champs and JD, from All The Places.

Raw pages are not stored here.

Kevin Ma, Columbia Business School, November 2026. For discussion only; not investment advice.
