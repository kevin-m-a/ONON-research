"""On's US imports against its Americas sales, all imports and shoes only, by quarter.

Imports: US customs records (bills of lading, sea freight) for On Inc., from ImportYeti: monthly weight for all shipments
(data/imports_monthly.csv) and quarterly weight by supplier with each supplier's footwear share of weight, HS chapter 64
(data/supplier_quarterly.csv). Sales: On's reported Americas net sales, converted at the quarterly average USD/CHF rate.
Footwear sales = Americas sales x footwear share of company sales.
Run: python imports_vs_sales.py
"""
import os
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
D = lambda f: os.path.join(HERE, "data", f)

monthly = pd.read_csv(D("imports_monthly.csv"))
monthly["q"] = pd.PeriodIndex(monthly.month, freq="M").asfreq("Q")
total_t = monthly.groupby("q").weight_kg.sum() / 1e3

sup = pd.read_csv(D("supplier_quarterly.csv"))
sup["q"] = pd.PeriodIndex(sup.quarter, freq="Q")
sup["footwear_kg"] = sup.weight_kg * sup.footwear_share
top = sup.groupby("q")[["weight_kg", "footwear_kg"]].sum() / 1e3

fx = pd.read_csv(D("usd_chf_quarterly.csv")); fx.index = pd.PeriodIndex(fx.quarter, freq="Q")
americas_chf = {"2023Q1": 270.2, "2023Q2": 296.6, "2023Q3": 294.9, "2023Q4": 300.5, "2024Q1": 329.6, "2024Q2": 370.0, "2024Q3": 395.5,
                "2024Q4": 385.2, "2025Q1": 437.4, "2025Q2": 432.3, "2025Q3": 436.2, "2025Q4": 434.2, "2026Q1": 450.7, "2026Q2": 451.6,
                "2026Q3": 490.1}                                                       # CHF m, company releases
apparel_share = {2023: 0.045, 2024: 0.051, 2025: 0.070, 2026: 0.086}                   # apparel and accessories share of net sales
A = pd.Series(americas_chf); A.index = pd.PeriodIndex(A.index, freq="Q")

df = pd.DataFrame({"all_t": total_t, "top50_t": top.weight_kg, "footwear_t": top.footwear_kg, "americas_chf_m": A,
                   "chf_per_usd": fx.chf_per_usd}).loc["2023Q1":"2026Q3"]
df["americas_usd_m"] = df.americas_chf_m / df.chf_per_usd
df["footwear_sales_usd_m"] = df.americas_usd_m * (1 - df.index.year.map(apparel_share))
df["all_t_per_usd_m"] = df.all_t / df.americas_usd_m
df["footwear_t_per_usd_m"] = df.footwear_t / df.footwear_sales_usd_m

base, last = df.loc["2023Q1":"2025Q3"], df.loc["2025Q4":"2026Q3"]
pd.set_option("display.width", 200)
print(df.round(2).to_string())
for label, num, den in (("All imports per USD 1m of Americas sales", "all_t", "americas_usd_m"),
                        ("Shoe imports per USD 1m of Americas footwear sales", "footwear_t", "footwear_sales_usd_m")):
    b, l = base[num].sum() / base[den].sum(), last[num].sum() / last[den].sum()
    print(f"{label}: 2023Q1-2025Q3 {b:.2f} t, last four quarters {l:.2f} t ({l / b - 1:+.1%})")
other = lambda x: 1 - x.footwear_t.sum() / x.top50_t.sum()
print(f"Non-footwear share of supplier weight: {other(base):.1%} (2023Q1-2025Q3), {other(last):.1%} (last four quarters)")
print(f"Suppliers in the table cover {df.top50_t.sum() / df.all_t.sum():.0%} of total import weight")

os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
df.round(3).to_csv(os.path.join(HERE, "output", "imports_vs_sales.csv"))
try:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 3.4))
    x = [str(q) for q in df.index]
    ax.plot(x, df.footwear_t_per_usd_m, color="#2F6DB5", lw=2, marker="o", label="Shoe imports per USD 1m of Americas footwear sales")
    ax.axhline(base.footwear_t.sum() / base.footwear_sales_usd_m.sum(), color="#A6A6A6", ls="--", lw=1, label="2023Q1-2025Q3 average")
    ax.set_ylabel("Tonnes"); ax.tick_params(axis="x", rotation=60, labelsize=8); ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False); fig.tight_layout()
    fig.savefig(os.path.join(HERE, "output", "shoe_imports_per_sales.png"), dpi=150)
except ImportError:
    pass
