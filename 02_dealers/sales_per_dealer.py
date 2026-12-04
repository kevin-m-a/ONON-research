"""Net sales per listed dealer by region, 2022-2026E.

Dealers: average of the year-start and year-end counts from our rebuilt store locator (data/dealers_by_region.csv, made by
count_dealers.py). Sales: On's reported net sales by region, all channels (wholesale by region is not disclosed). 2026E is
nine months reported plus our Q4 estimate. Run: python sales_per_dealer.py
"""
import os
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
dealers = pd.read_csv(os.path.join(HERE, "data", "dealers_by_region.csv"), index_col=0)     # rows: 2021H2 ... 2025H2, live (Nov 2026)
sales = pd.DataFrame({                                                                      # CHF m, company releases
    "Americas":     {2022: 763.8, 2023: 1162.2, 2024: 1480.3, 2025: 1740.1, 2026: 1890.1},
    "EMEA":         {2022: 378.1, 2023: 488.7,  2024: 577.8,  2025: 762.7,  2026: 906.9},
    "Asia-Pacific": {2022: 80.2,  2023: 141.1,  2024: 260.2,  2025: 511.1,  2026: 703.5},
})
end = {2021: "2021H2", 2022: "2022H2", 2023: "2023H2", 2024: "2024H2", 2025: "2025H2", 2026: "live"}

rows = []
for region in sales:
    for y in range(2022, 2027):
        avg = (dealers.loc[end[y - 1], region] + dealers.loc[end[y], region]) / 2
        rows.append(dict(region=region, year=y, avg_dealers=round(avg), net_sales=sales.loc[y, region],
                         sales_per_dealer_k=sales.loc[y, region] * 1000 / avg))
out = pd.DataFrame(rows)
out["growth"] = out.groupby("region").sales_per_dealer_k.pct_change()
show = out.pivot(index="year", columns="region", values="sales_per_dealer_k").round(0)
print("Net sales per listed dealer (CHF k)\n", show.to_string())
print("\nGrowth\n", (out.pivot(index="year", columns="region", values="growth") * 100).round(0).to_string())

os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
out.round(3).to_csv(os.path.join(HERE, "output", "sales_per_dealer.csv"), index=False)
