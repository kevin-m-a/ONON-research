"""How many Dick's, Foot Locker, Champs and JD stores On needs to add to reach management's 75% target.

Store lists: All The Places (US stores of each chain). Management: On is in about 50% of its key-account partners' doors today
and targets about 75% by 2029 (Investor Day, 22 Sep 2026). Run: python key_account_doors.py
"""
import os
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
stores = pd.read_csv(os.path.join(HERE, "data", "key_account_stores.csv"))

count = stores.groupby("banner").size()
total = int(count.sum())
today, target = 0.50, 0.75
print(count.to_string())
print(f"\nKey-account stores: {total:,}")
print(f"On today (50%): {total * today:,.0f}   at 75%: {total * target:,.0f}   to add: {total * (target - today):,.0f}")
