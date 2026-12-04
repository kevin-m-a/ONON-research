"""Split On's wholesale footwear sales into doors, wholesale price per pair and pairs sold per door, 2022-2025.

Wholesale footwear sales (USD) = average doors x wholesale price per pair x pairs per door.
Pairs per door is the residual. Run: python pairs_per_door.py
"""
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))

# Reported (On F-1, 20-F, 6-K)
wholesale_chf = {2022: 777.0, 2023: 1120.3, 2024: 1375.5, 2025: 1753.4}      # wholesale net sales, CHF m
doors_ye = {2021: 8700, 2022: 9232, 2023: 10000, 2024: 10500}                 # wholesale doors at year end ("approximately")
footwear_share = {2022: 0.955, 2023: 0.955, 2024: 0.949, 2025: 0.938}         # footwear share of net sales
usd_per_chf = {2022: 1.049, 2023: 1.114, 2024: 1.133, 2025: 1.206}            # annual average of month-end rates

# Assumptions
DOORS_2025 = 10800        # 2025 year-end doors are not disclosed
RETAILER_MARGIN = 0.50    # share of the retail price the retailer keeps
# Average retail price per pair: about USD 145 at the 2021 IPO and over USD 170 in Q1 2026 (management); straight line between
retail_price = {y: 145 + (170 - 145) * (y + 0.5 - 2021.7) / (2026.25 - 2021.7) for y in range(2022, 2026)}


def build(doors_2025=DOORS_2025, margin=RETAILER_MARGIN):
    ye = {**doors_ye, 2025: doors_2025}
    rows = []
    for y in range(2022, 2026):
        avg_doors = (ye[y] + ye[y - 1]) / 2
        sales_usd = wholesale_chf[y] * usd_per_chf[y] * footwear_share[y]
        price = retail_price[y] * (1 - margin)
        pairs_m = sales_usd / price
        rows.append(dict(year=y, footwear_sales_usd_m=sales_usd, avg_doors=avg_doors, retail_price=retail_price[y],
                         wholesale_price=price, pairs_m=pairs_m, pairs_per_door=pairs_m * 1e6 / avg_doors))
    return pd.DataFrame(rows).set_index("year")


d = build()
a, b = d.loc[2022], d.loc[2025]
pd.set_option("display.width", 200)
print(d.round({"footwear_sales_usd_m": 0, "avg_doors": 0, "retail_price": 0, "wholesale_price": 1, "pairs_m": 1, "pairs_per_door": 0}).to_string())
print(f"\n2022-2025: footwear sales x{b.footwear_sales_usd_m / a.footwear_sales_usd_m:.2f} = doors x{b.avg_doors / a.avg_doors:.2f}"
      f" x price x{b.wholesale_price / a.wholesale_price:.2f} x pairs per door x{b.pairs_per_door / a.pairs_per_door:.2f}")

print("\nSensitivity, growth in pairs per door 2022-2025:")
for m in (0.45, 0.50, 0.55):
    for dr in (10500, 10800, 11500):
        x = build(dr, m)
        print(f"  retailer margin {m:.0%}, 2025 doors {dr:,}: x{x.loc[2025].pairs_per_door / x.loc[2022].pairs_per_door:.2f}")
print("The margin assumption changes the level of pairs per door, not its growth.")

os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
d.to_csv(os.path.join(HERE, "output", "pairs_per_door.csv"))
