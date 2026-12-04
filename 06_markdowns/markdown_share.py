"""Share of On's US shoe colorways marked down at least 10%, by monthly crawl and by generation.
Marked down = at least 10% below the highest most-common price the model has shown in any crawl to date. Outgoing = a model whose
successor is on the site. 2026 crawls were sampled: rows from a random draw are weighted by models in the pool / models drawn.
Run: python markdown_share.py
"""
import os, re
import pandas as pd, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
pd.set_option('display.width', 230); pd.set_option('display.max_rows', 120)

def fam_gen(slug):
    t = slug.lower().split('-')
    while t and (re.fullmatch(r'\d[a-z]{1,2}\d{3,5}[a-z]*', t[-1]) or re.fullmatch(r'\d{2,3}[a-z]{0,2}', t[-1]) or re.fullmatch(r'[a-z]{0,2}\d{4,}', t[-1])):
        t = t[:-1]
    if t and t[-1] in ('m', 'w', 'u', 'k', 'y'):
        t = t[:-1]
    nums = [x for x in t if x.isdigit() and int(x) <= 20]
    return ' '.join(x for x in t if not (x.isdigit() and int(x) <= 20)), (int(nums[0]) if nums else 1)

d = pd.read_csv(os.path.join(HERE, 'data', 'on_variants.csv'), dtype={'timestamp': str})
d['price'] = pd.to_numeric(d.price, errors='coerce')
d = d[(d.currency == 'USD') & d.price.notna() & (d.price > 20)].drop_duplicates(['crawl', 'sku'])
d['date'] = pd.to_datetime(d.timestamp.str[:8], format='%Y%m%d')
crawls = sorted(d.crawl.unique())
# every shoe model in each crawl's Common Crawl index, fetched or not (data/models_by_crawl.csv), for the generation tags
mi = pd.read_csv(os.path.join(HERE, 'data', 'models_by_crawl.csv'))
idx_groups = {c: set(d[d.crawl == c].url_group) | set(mi[mi.crawl == c].model) for c in crawls}
gm, run = {}, {}
for c in crawls:
    for s in idx_groups[c]:
        f, n = fam_gen(s); run[f] = max(run.get(f, 0), n)
    gm[c] = dict(run)
fg = {s: fam_gen(s) for s in d.url_group.unique()}
d['family'] = d.url_group.map(lambda s: fg[s][0]); d['gen'] = d.url_group.map(lambda s: fg[s][1])
d['current'] = [g >= gm[c].get(f, g) for c, f, g in zip(d.crawl, d.family, d.gen)]
ml = d.groupby(['url_group', 'crawl']).price.agg(lambda x: x.mode().max()).rename('mode_price').reset_index().sort_values(['url_group', 'crawl'])
ml['list_run'] = ml.groupby('url_group').mode_price.cummax()
d = d.merge(ml, on=['url_group', 'crawl'])
d['marked'] = d.price < 0.9 * d.list_run; d['disc'] = 1 - d.price / d.list_run
# sampling weights
d['w'] = 1.0; d['draw'] = 'all indexed models'
sp = os.path.join(HERE, 'data', 'on_sampling.csv')
if os.path.exists(sp):
    for _, s in pd.read_csv(sp).iterrows():
        drawn = set(str(s.drawn_groups).split('|'))
        k = (d.crawl == s.crawl) & d.url_group.isin(drawn)
        d.loc[k, 'w'] = s.pool_for_random_draw / max(s.drawn, 1); d.loc[k, 'draw'] = 'random draw'
        d.loc[(d.crawl == s.crawl) & ~d.url_group.isin(drawn), 'draw'] = 'most-seen models (fetched first)'
def wm(x, col):
    return np.average(x[col], weights=x.w) if len(x) else np.nan
rows = []
for c, x in d.groupby('crawl'):
    cur, out = x[x.current], x[~x.current]
    rows.append(dict(crawl=c, month=x.date.median().strftime('%Y-%m'), models_in_index=len(idx_groups[c]), models_fetched=x.url_group.nunique(), colourways=len(x), marked_all=wm(x, 'marked'),
                     marked_current=wm(cur, 'marked'), marked_outgoing=wm(out, 'marked'), share_outgoing=out.w.sum() / x.w.sum(), median_cut=x.loc[x.marked, 'disc'].median(),
                     random_draw_only=wm(x[x.draw == 'random draw'], 'marked') if (x.draw == 'random draw').any() else np.nan))
r = pd.DataFrame(rows).sort_values('crawl')
show = r.copy()
for c in ['marked_all', 'marked_current', 'marked_outgoing', 'share_outgoing', 'median_cut', 'random_draw_only']: show[c] = (show[c] * 100).round(1)
print(f'{len(crawls)} crawls, {d.url_group.nunique()} models, {len(d):,} colourway observations')
print(show.to_string(index=False))
r2 = r.iloc[1:]; y25 = r2[r2.month < '2026-01']; y26 = r2[r2.month >= '2026-01']
print(f'\n2025 (Feb-Oct, {len(y25)} crawls): all {y25.marked_all.mean():.0%}; current generation {y25.marked_current.mean():.0%}; outgoing {y25.marked_outgoing.mean():.0%}')
if len(y26):
    print(f'2026 ({len(y26)} crawls: {", ".join(y26.month)}): all {y26.marked_all.mean():.0%}; current generation {y26.marked_current.mean():.0%}; outgoing {y26.marked_outgoing.mean():.0%}')
    same = y25[y25.month.str[5:].isin(y26.month.str[5:])]
    if len(same): print(f'same months of 2025 ({", ".join(same.month)}): all {same.marked_all.mean():.0%}; current generation {same.marked_current.mean():.0%}')
last = d[d.crawl == crawls[-1]]
print(f'\nlatest crawl ({crawls[-1]}), current-generation models with marked-down colourways (random draw and most-seen group together):')
print(last[last.marked & last.current].groupby('model').agg(colourways=('sku', 'size'), of=('n_tot', 'first') if 'n_tot' in last else ('sku', 'size'), list=('list_run', 'first'), price=('price', 'median')).sort_values('colourways', ascending=False).head(12).to_string())
os.makedirs(os.path.join(HERE, 'output'), exist_ok=True); r.to_csv(os.path.join(HERE, 'output', 'markdowns_by_crawl.csv'), index=False)
