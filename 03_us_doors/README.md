# 03 US key-account doors

**Question.** How many Dick's, Foot Locker and JD stores does On still need to reach management's target?

**Data.** US store lists for Dick's Sporting Goods, Foot Locker, Champs Sports and JD Sports from All The Places (build of 7 Nov 2026). Kids Foot Locker is excluded. Management at the 22 Sep 2026 Investor Day: On was in about 20% of its key-account partners' doors in 2023 and is in about 50% today, with a target of about 75% by 2029.

**Method.** Count the stores and apply management's 50% and 75%.

**Result.**

| Chain | US stores |
|---|---:|
| Dick's Sporting Goods | 782 |
| Foot Locker | 625 |
| Champs Sports | 324 |
| JD Sports | 444 |
| Total | 2,175 |

At 50%, On is in about 1,088 of these stores. Reaching 75% means about 1,631, or 544 more. Our Base Case adds 266 by 2029, about half.

**Files.**
- `key_account_doors.py`
- `data/key_account_stores.csv`: one row per store (banner, name, city, state, ZIP, coordinates).
- `chart_key_account_share.png`: Exhibit 10 in the memo.

**To check.** From the top folder, run `python 03_us_doors/key_account_doors.py`. It reads this folder's `data/` and prints the figures above.
