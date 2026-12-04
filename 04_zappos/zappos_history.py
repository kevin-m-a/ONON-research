"""Units on hand at Zappos through time, from saved copies of Zappos's On, Hoka and Nike listing pages (Wayback Machine,
fetched with common/wb.py into ./pages). Each product row on a page carries units on hand, price and list price.
Writes data/zappos_history_rows.csv (one row per product per capture).
"""
import sys, os, glob, gzip, re, html
import pandas as pd, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE
sys.path.insert(0, os.path.join(HERE, '..', 'common'))
from zparse import parse_z, pnum

rows = []
for cache in ['pages']:
    for f in sorted(glob.glob(os.path.join(ROOT, cache, '*'))):
        name = os.path.basename(f)
        m = re.search(r'(20\d{12})', name)
        if not m or 'zappos' not in name.lower():
            continue
        try:
            raw = open(f, 'rb').read()
            h = (gzip.decompress(raw) if raw[:2] == b'\x1f\x8b' else raw).decode('utf-8', 'ignore')
        except Exception:
            continue
        items, _ = parse_z(h)
        for it in items:
            if it.get('onHand') is None:
                continue
            p, lp = pnum(it.get('price')), pnum(it.get('originalPrice'))
            rows.append(dict(capture=name, ts=pd.to_datetime(m.group(1), format='%Y%m%d%H%M%S'), brand=(it.get('brandName') or '').strip(),
                             product=html.unescape(it.get('productName') or ''), productId=it.get('productId'), styleId=it.get('styleId'),
                             on_hand=it.get('onHand'), price=p, list_price=lp or p))
d = pd.DataFrame(rows)
d['brand'] = d.brand.replace({'HOKA': 'Hoka', 'Hoka One One': 'Hoka', 'HOKA ONE ONE': 'Hoka'})
d = d[d.brand.isin(['On', 'Hoka', 'Nike'])]
d = d[~d['product'].str.contains('Kid|Toddler|Infant|Grade School|Pre School', case=False, na=False)]
d = d.drop_duplicates(['capture', 'styleId'])
d['full'] = d.price >= d.list_price * 0.99
d['q'] = d.ts.dt.to_period('Q')
print('rows', len(d), '| captures', d.capture.nunique(), '| span', d.ts.min().date(), 'to', d.ts.max().date())
cap = d.groupby(['brand', 'capture', 'ts', 'q']).agg(n=('styleId', 'size'), median_on_hand=('on_hand', 'median'), units=('on_hand', 'sum'),
                                                       full_units=('on_hand', lambda s: s[d.loc[s.index, 'full']].sum()), on_sale_share=('full', lambda s: 1 - s.mean())).reset_index()
cap = cap[(cap.n >= 15) & (cap.on_sale_share < 0.6)]          # drop captures with fewer than 15 products or with 60% or more of them on sale (filtered sale pages)
cap['full_unit_share'] = cap.full_units / cap.units
qt = cap.groupby(['q', 'brand']).agg(captures=('capture', 'size'), median_on_hand=('median_on_hand', 'median'), full_unit_share=('full_unit_share', 'median')).unstack('brand')
pd.set_option('display.width', 220)
print('\nMedian units on hand per product (median across usable captures in the quarter), and captures behind it:')
print(qt['median_on_hand'].round(0).join(qt['captures'], rsuffix=' n').to_string())
print('\nShare of units on hand at full price:')
print(qt['full_unit_share'].round(2).to_string())

# matched products: same style in two captures 5-45 days apart -> daily change in units on hand
d = d.sort_values(['styleId', 'ts'])
d['prev_ts'] = d.groupby('styleId').ts.shift(1); d['prev_on_hand'] = d.groupby('styleId').on_hand.shift(1)
m = d.dropna(subset=['prev_ts']).copy()
m['days'] = (m.ts - m.prev_ts).dt.total_seconds() / 86400
m = m[(m.days >= 5) & (m.days <= 45) & (m.prev_on_hand >= 20)]
m['chg_per_day'] = (m.on_hand - m.prev_on_hand) / m.days
m['sold_per_day'] = (-m.chg_per_day).clip(lower=0)                       # falls only: a lower bound on sales (restocks hide sales)
m['sell_rate_pct_per_week'] = m.sold_per_day * 7 / m.prev_on_hand * 100
m['year'] = m.ts.dt.year
print('\nMatched products (same style, captures 5-45 days apart, at least 20 units at the start):')
print(m.groupby(['year', 'brand']).agg(pairs=('styleId', 'size'), share_falling=('chg_per_day', lambda s: (s < 0).mean()),
                                       median_weekly_sell_pct=('sell_rate_pct_per_week', 'median'), mean_weekly_sell_pct=('sell_rate_pct_per_week', 'mean'),
                                       median_start_units=('prev_on_hand', 'median')).round(2).to_string())
d.to_csv(os.path.join(HERE, 'data', 'zappos_history_rows.csv'), index=False); cap.to_csv(os.path.join(HERE, 'data', 'zappos_history_captures.csv'), index=False)
