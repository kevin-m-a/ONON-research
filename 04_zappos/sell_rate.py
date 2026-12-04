"""Regression on the Zappos units-on-hand panel: does On sell through faster than Hoka and Nike once price, discount and
product age are held constant? Unit = the same product seen in two archived captures 5-45 days apart (starting stock >= 20).
Outcome = share of starting units sold per week (falls only; restocks are censored at zero, so every brand is a lower bound).
Also: sell rate by On model, to see which franchises turn and which sit.
"""
import os, re
import pandas as pd, numpy as np, warnings
import statsmodels.formula.api as smf
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
d = pd.read_csv(os.path.join(HERE, 'data', 'zappos_history_rows.csv'), parse_dates=['ts'])
d = d.sort_values(['styleId', 'ts'])
d['first_seen'] = d.groupby('styleId').ts.transform('min')
d['prev_ts'] = d.groupby('styleId').ts.shift(1)
d['prev_on_hand'] = d.groupby('styleId').on_hand.shift(1)
d['prev_price'] = d.groupby('styleId').price.shift(1)
m = d.dropna(subset=['prev_ts']).copy()
m['days'] = (m.ts - m.prev_ts).dt.total_seconds() / 86400
m = m[(m.days >= 5) & (m.days <= 45) & (m.prev_on_hand >= 20)].copy()
m['sell_pct_wk'] = ((m.prev_on_hand - m.on_hand).clip(lower=0) / m.prev_on_hand) / m.days * 7 * 100
m['fell'] = (m.on_hand < m.prev_on_hand).astype(int)
m['disc'] = (1 - m.prev_price / m.list_price).clip(lower=0).fillna(0) * 100           # discount at the start of the window, points
m['age_m'] = (m.prev_ts - m.first_seen).dt.days / 30.4                                # months since the product first appears in the archive
m['ln_list'] = np.log(m.list_price)
m['ln_stock'] = np.log(m.prev_on_hand)
m['yq'] = m.ts.dt.to_period('Q').astype(str); m['year'] = m.ts.dt.year
m['brand'] = pd.Categorical(m.brand, categories=['Hoka', 'On', 'Nike'])
print('matched product windows:', len(m), m.brand.value_counts().to_dict(), '| products', m.styleId.nunique())

def run(f, x, label):
    r = smf.ols(f, x).fit(cov_type='cluster', cov_kwds={'groups': x.styleId})
    keep = [k for k in r.params.index if k.startswith('C(brand)') or k in ('disc', 'ln_list', 'age_m', 'ln_stock')]
    print(f'\n{label}  (n={int(r.nobs)}, R2={r.rsquared:.2f}; base brand = Hoka)')
    for k in keep:
        print(f'   {k:26s} {r.params[k]:+7.2f}  (t {r.tvalues[k]:+.1f})')
    return r

run('sell_pct_wk ~ C(brand)', m, 'A. raw brand gaps, share of stock sold per week (points)')
run('sell_pct_wk ~ C(brand) + disc + ln_list + age_m + ln_stock + C(yq)', m, 'B. holding discount, list price, product age, starting stock and quarter constant')
x26 = m[m.ts >= '2025-07-01']
run('sell_pct_wk ~ C(brand) + disc + ln_list + age_m + ln_stock + C(yq)', x26, 'C. same, last 15 months only (when all three brands are observed)')
fp = m[m.disc < 1]
run('sell_pct_wk ~ C(brand) + ln_list + age_m + ln_stock + C(yq)', fp, 'D. full-price products only')
lg = smf.logit('fell ~ C(brand) + disc + ln_list + age_m + ln_stock', m).fit(disp=0)
print('\nE. Logit, probability that stock fell over the window: On vs Hoka %+.2f (z %+.1f), Nike vs Hoka %+.2f (z %+.1f)' % (
    lg.params['C(brand)[T.On]'], lg.tvalues['C(brand)[T.On]'], lg.params['C(brand)[T.Nike]'], lg.tvalues['C(brand)[T.Nike]']))

# before and after the August 2026 wholesale hold-back
m['post'] = (m.ts >= '2026-08-01').astype(int)
print('\nMedian share of stock sold per week, by brand, 2026 before and after 1 Aug:')
print(m[m.year == 2026].groupby(['brand', 'post'], observed=True).sell_pct_wk.agg(['size', 'median', 'mean']).round(2).to_string())

# On by franchise, last 15 months
on = x26[x26.brand == 'On'].copy()
on['model'] = on['product'].str.replace(r'\s+(Waterproof|Wide|Versa|AD|Push|Coast|Shift|Pro|Mid|Low)\b.*', '', regex=True).str.strip()
g = on.groupby('model').agg(windows=('styleId', 'size'), median_sell_pct_wk=('sell_pct_wk', 'median'), mean_sell_pct_wk=('sell_pct_wk', 'mean'),
                            median_stock=('prev_on_hand', 'median'), avg_disc=('disc', 'mean'))
print('\nOn by model, Jul 2025 onward (at least 6 windows), fastest first:')
print(g[g.windows >= 6].sort_values('median_sell_pct_wk', ascending=False).round(1).to_string())
os.makedirs(os.path.join(HERE, 'output'), exist_ok=True); m.to_csv(os.path.join(HERE, 'output', 'zappos_matched_windows.csv'), index=False)
