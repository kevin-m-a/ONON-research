# 05 US imports

**Question.** Did On really ship less into the US?

**Data.** US customs records (bills of lading, sea freight) for On Inc., from ImportYeti's public company page: monthly weight for all shipments from January 2015, and quarterly weight for the 50 largest suppliers with each supplier's split by product code. Americas net sales from On's releases, converted at the quarterly average USD/CHF rate.

**Method.** Compare each quarter's import weight with Americas sales. To take apparel out, use each supplier's footwear share of weight (HS chapter 64) and compare shoe imports with Americas footwear sales (Americas sales × footwear share of company sales).

**Result.** Tonnes imported per USD 1m of sales:

| | 2023Q1-2025Q3 | Last four quarters | Change |
|---|---:|---:|---:|
| All imports, per Americas sales | 9.33 | 7.70 | -17.5% |
| Shoe imports, per Americas footwear sales | 8.35 | 7.22 | -13.5% |

For four quarters On imported fewer shoes per dollar of footwear sales than in 2023-25 while its sales kept growing. Apparel rose only from 12.4% to 13.9% of supplier weight, so the mix explains little of the drop.

**Limits.** Weight, not pairs. Each supplier's footwear share is its share over all years. The supplier table covers 97% of import weight.

**Files.**
- `parse_importyeti.py`: reads the payload saved from the ImportYeti page (`work/`, not tracked) and writes `data/imports_monthly.csv`.
- `imports_vs_sales.py`: the comparison; writes `output/imports_vs_sales.csv` and `output/shoe_imports_per_sales.png`.
- `data/supplier_quarterly.csv`, `data/usd_chf_quarterly.csv`.

**To check.** From the top folder, run `python 05_imports/imports_vs_sales.py`. It reads this folder's `data/` and prints the figures above.
