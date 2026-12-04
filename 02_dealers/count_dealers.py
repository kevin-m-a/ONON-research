"""On's dealer base through time, from locator snapshots rebuilt out of archived dealer pages (work/w3b_<window>.csv, built by
rebuild_locator.py) and the live locator of 16 Nov 2026 (work/on_dealers_all.json, saved by fetch_live_locator.py).

How a window's count is put together
  inside the downloaded circles : every dealer in the neighbour lists (a census of those areas on the capture dates)
  outside the circles           : dealers whose own page was captured in the window; divided by the capture rate measured inside the
                                  circles (share of listed dealers whose own page was captured), because a dealer outside the circles is
                                  seen only if its own page was captured
Region comes from coordinates (Americas west of 30W, Asia-Pacific east of 60E, EMEA between); a dealer known only from its captured page
and no longer listed takes the region of the page's locale (right for 99.6%+ of 2021-25 captures where both are known).
Country comes from the nearest dealer on the live locator (country names in archived pages are localised and misspelt).

Outputs (csv next to this file) and printed tables:
  1 dealers by region and window, with the capture rate and the check against management's door counts
  2 validation of the 2026H2 rebuild against the live locator
  3 dealers added and dropped between windows, measured only in areas covered by both windows
  4 share of dealers flagged as carrying apparel, by region and window; and dealers that gained the flag between windows
  5 doors listed by chain and window
  6 net sales per dealer by region and year
"""
import os, re, json, glob, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, 'work'); os.makedirs(WORK, exist_ok=True)
pd.set_option('display.width', 260); pd.set_option('display.max_rows', 300); pd.set_option('display.max_columns', 40)
MID = {'2021H2': '2021-12-01', '2022H2': '2022-11-01', '2023H2': '2023-12-15', '2024H2': '2024-11-01', '2025H2': '2025-11-01', '2026H2': '2026-09-01', 'live': '2026-11-16'}
CRAWLS = {'2021H2': ['CC-MAIN-2021-43', 'CC-MAIN-2021-49', 'CC-MAIN-2022-05'], '2022H2': ['CC-MAIN-2022-33', 'CC-MAIN-2022-40', 'CC-MAIN-2022-49', 'CC-MAIN-2023-06'],
          '2023H2': ['CC-MAIN-2023-40', 'CC-MAIN-2023-50', 'CC-MAIN-2024-10', 'CC-MAIN-2024-18'], '2024H2': ['CC-MAIN-2024-38', 'CC-MAIN-2024-42', 'CC-MAIN-2024-46', 'CC-MAIN-2024-51'],
          '2025H2': ['CC-MAIN-2025-38', 'CC-MAIN-2025-43', 'CC-MAIN-2025-47', 'CC-MAIN-2025-51'], '2026H2': ['CC-MAIN-2026-30', 'CC-MAIN-2026-34', 'CC-MAIN-2026-39', 'CC-MAIN-2026-43']}
REGS = ['Americas', 'EMEA', 'Asia-Pacific']; RKM = 97.0
AM = {'us', 'ca', 'mx', 'br', 'ar', 'cl', 'co', 'pe', 'cr', 'pa', 'py', 'uy', 'ec', 'gt', 've', 'do', 'hn', 'pr'}
AP = {'jp', 'au', 'nz', 'cn', 'kr', 'hk', 'sg', 'tw', 'my', 'th', 'ph', 'id', 'in', 'vn', 'mo'}
CANON = {'united states': 'USA', 'usa': 'USA', 'germany': 'Germany', 'deutschland': 'Germany', 'australia': 'Australia', 'japan': 'Japan', '日本': 'Japan', 'italy': 'Italy', 'italia': 'Italy',
         'canada': 'Canada', 'france': 'France', 'mexico': 'Mexico', 'spain': 'Spain', 'españa': 'Spain', 'austria': 'Austria', 'österreich': 'Austria', 'taiwan region': 'Taiwan, China', 'brazil': 'Brazil',
         'brasil': 'Brazil', 'norway': 'Norway', 'switzerland': 'Switzerland', 'schweiz': 'Switzerland', 'suisse': 'Switzerland', 'netherlands': 'Netherlands', 'nederland': 'Netherlands',
         'the netherlands': 'Netherlands', 'united kingdom': 'United Kingdom', 'uk': 'United Kingdom', 'scotland': 'United Kingdom', 'england': 'United Kingdom', 'northern ireland': 'United Kingdom',
         'colombia': 'Colombia', 'south africa': 'South Africa', 'sweden': 'Sweden', 'belgium': 'Belgium', 'portugal': 'Portugal', 'new zealand': 'New Zealand', 'thailand': 'Thailand', 'greece': 'Greece',
         'israel': 'Israel', 'poland': 'Poland', 'costa rica': 'Costa Rica', 'finland': 'Finland', 'slovakia': 'Slovakia', 'paraguay': 'Paraguay', 'hongkong sar': 'Hong Kong, China', 'panama': 'Panama',
         'denmark': 'Denmark', 'venezuela, bolivarian republic of': 'Venezuela', 'korea, republic of': 'South Korea', 'korea': 'South Korea', 'ireland': 'Ireland', 'czech republic': 'Czech Republic',
         'guatemala': 'Guatemala', 'turkey': 'Turkey', 'philippines': 'Philippines', 'united arab emirates': 'United Arab Emirates', 'chile': 'Chile', 'puerto rico': 'Puerto Rico', 'cyprus': 'Cyprus',
         'ecuador': 'Ecuador', 'singapore': 'Singapore', 'dominican republic': 'Dominican Republic', 'honduras': 'Honduras', 'romania': 'Romania', 'iceland': 'Iceland', 'slovenia': 'Slovenia',
         'malaysia': 'Malaysia', 'nicaragua': 'Nicaragua', 'perú': 'Peru', 'el salvador': 'El Salvador', 'luxembourg': 'Luxembourg', 'andorra': 'Andorra', 'kuwait': 'Kuwait', 'uruguay': 'Uruguay',
         'estonia': 'Estonia', 'bolivia': 'Bolivia', 'china': 'China', 'qatar': 'Qatar', 'latvia': 'Latvia', 'namibia': 'Namibia', 'macao sar': 'Macao', 'bulgaria': 'Bulgaria', 'hungary': 'Hungary',
         'lithuania': 'Lithuania', 'saudi arabia': 'Saudi Arabia', 'argentina': 'Argentina'}
def num(s): return pd.to_numeric(s, errors='coerce')
def region_xy(lon): return np.where(np.isnan(lon), None, np.where(lon < -30, 'Americas', np.where(lon > 60, 'Asia-Pacific', 'EMEA')))
def dist_min(lat, lon, clat, clon):                            # distance from each point to the nearest centre, km
    out = np.full(len(lat), np.inf); la, lo = np.radians(lat), np.radians(lon)
    for i in range(0, len(clat), 200):
        a = np.radians(clat[i:i + 200])[None, :]; b = np.radians(clon[i:i + 200])[None, :]
        h = np.sin((la[:, None] - a) / 2) ** 2 + np.cos(a) * np.cos(la[:, None]) * np.sin((lo[:, None] - b) / 2) ** 2
        out = np.minimum(out, np.nan_to_num(2 * 6371 * np.arcsin(np.sqrt(h)), nan=np.inf).min(axis=1))
    return out
def nearest(lat, lon, clat, clon):                             # index of the nearest centre
    la, lo = np.radians(lat), np.radians(lon); best = np.full(len(lat), np.inf); arg = np.zeros(len(lat), int)
    for i in range(0, len(clat), 400):
        a = np.radians(clat[i:i + 400])[None, :]; b = np.radians(clon[i:i + 400])[None, :]
        h = np.sin((la[:, None] - a) / 2) ** 2 + np.cos(a) * np.cos(la[:, None]) * np.sin((lo[:, None] - b) / 2) ** 2
        d = np.nan_to_num(h, nan=np.inf); m = d.min(axis=1); j = d.argmin(axis=1); upd = m < best; best[upd] = m[upd]; arg[upd] = j[upd] + i
    return arg
# ---- live locator
j = json.load(open(os.path.join(WORK, 'on_dealers_all.json'), encoding='utf-8'))
L = pd.DataFrame(j if isinstance(j, list) else next(v for v in j.values() if isinstance(v, list))).drop_duplicates('slug').reset_index(drop=True)
L['lat'] = num(L.latitude); L['lon'] = num(L.longitude); L['region'] = region_xy(L.lon.values); L['ctry'] = L.country.astype(str).str.strip().str.lower().map(CANON)
ref = L[L.ctry.notna() & L.lat.notna()].reset_index(drop=True)
def country_of(lat, lon):
    out = np.array([None] * len(lat), dtype=object); ok = ~np.isnan(lat) & ~np.isnan(lon)
    if ok.any(): out[ok] = ref.ctry.values[nearest(lat[ok], lon[ok], ref.lat.values, ref.lon.values)]
    return out
L.loc[L.ctry.isna(), 'ctry'] = country_of(L.lat.values, L.lon.values)[L.ctry.isna().values]
L['has_apparel'] = L.has_apparel.astype(str).str.lower(); L['via'] = 'live'; L['window'] = 'live'; L['inside'] = True; L['salesforce_id'] = L.salesforce_id.astype(str); L['w'] = 1.0
LOC = {'us': 'USA', 'de': 'Germany', 'it': 'Italy', 'jp': 'Japan', 'au': 'Australia', 'ca': 'Canada', 'fr': 'France', 'at': 'Austria', 'es': 'Spain', 'no': 'Norway', 'ch': 'Switzerland', 'nl': 'Netherlands',
       'gb': 'United Kingdom', 'br': 'Brazil', 'se': 'Sweden', 'be': 'Belgium', 'pt': 'Portugal', 'tw': 'Taiwan, China', 'il': 'Israel', 'nz': 'New Zealand', 'dk': 'Denmark', 'th': 'Thailand', 'pl': 'Poland',
       'gr': 'Greece', 'fi': 'Finland', 'sk': 'Slovakia', 'hk': 'Hong Kong, China', 'mx': 'Mexico', 'ie': 'Ireland', 'ph': 'Philippines', 'sg': 'Singapore', 'kr': 'South Korea', 'co': 'Colombia', 'cl': 'Chile'}
cap = pd.read_csv(os.path.join(WORK, 'w3_dealer_captures.csv'), dtype=str).dropna(subset=['slug']); cap = cap[cap.status == '200']
S, CEN, RATE = {}, {}, {}
for f in sorted(glob.glob(os.path.join(WORK, 'w3b_20*H2.csv'))):
    k = os.path.basename(f)[4:-4]
    if k.endswith('_pages'): continue
    x = pd.read_csv(f, dtype=str)
    if 'locale' not in x: x['locale'] = np.nan
    x['lat'] = num(x.lat); x['lon'] = num(x.lon); x['listed'] = ~x.via.astype(str).str.startswith('capture only')
    x = pd.concat([x[x.salesforce_id.notna()].drop_duplicates('salesforce_id'), x[x.salesforce_id.isna()]], ignore_index=True)        # a renamed dealer appears under two slugs
    x['region'] = region_xy(x.lon.values); cc = x.locale.astype(str).str[-2:]
    noxy = x.region.isna(); x.loc[noxy, 'region'] = np.where(cc[noxy].isin(AM), 'Americas', np.where(cc[noxy].isin(AP), 'Asia-Pacific', 'EMEA'))
    x['ctry'] = country_of(x.lat.values, x.lon.values); x.loc[x.ctry.isna(), 'ctry'] = cc[x.ctry.isna()].map(LOC)
    pg = pd.read_csv(os.path.join(WORK, f'w3b_{k}_pages.csv'), dtype=str); pg = pg[pg.status == 'ok']
    c = x.set_index('slug').reindex(pg.slug)[['lat', 'lon']].dropna(); CEN[k] = (c.lat.values, c.lon.values)
    x['inside'] = False; xy = x.lat.notna()
    x.loc[xy, 'inside'] = dist_min(x.lat[xy].values, x.lon[xy].values, *CEN[k]) <= RKM
    x.loc[x.listed, 'inside'] = True
    got = set(cap[cap.crawl.isin(CRAWLS[k])].slug)
    r = x[x.listed].assign(c=lambda d: d.slug.isin(got)).groupby('region').c.mean(); RATE[k] = r.to_dict(); RATE[k]['all'] = x[x.listed].slug.isin(got).mean()
    x['w'] = 1.0; out_known = ~x.inside & xy                              # captured page, outside every circle: stands for 1 / capture rate dealers
    x.loc[out_known, 'w'] = 1 / x.loc[out_known, 'region'].map(r).fillna(RATE[k]['all'])
    x['has_apparel'] = x.has_apparel.astype(str).str.lower(); S[k] = x
S['live'] = L; W = sorted(S, key=lambda k: MID[k])
# ---- 1 dealers by region
rows = []
for k in W:
    x = S[k]; rec = dict(window=k, mid=MID[k], pages=len(CEN.get(k, [[]])[0]), rows=len(x), in_lists=int(x.get('listed', pd.Series(True, index=x.index)).sum()),
                         capture_only_listed_today=int((x.via == 'capture only').sum()), capture_only_delisted=int((x.via == 'capture only, delisted').sum()), capture_rate=RATE.get(k, {}).get('all', np.nan), est_total=x.w.sum())
    for r in REGS: rec[r] = x.w[x.region == r].sum(); rec['raw_' + r] = int((x.region == r).sum())
    rows.append(rec)
t = pd.DataFrame(rows).set_index('window')
print('1. DEALERS ON THE LOCATOR BY WINDOW (est_total and the region columns are grossed up for the capture rate outside the circles)'); print(t.round(3).to_string())
MG = {'2021H2': 8700, '2022H2': 9232, '2023H2': 10000, '2024H2': 10700, '2025H2': 11300}
print('\n   against management door counts (year-end; direct markets; includes Foot Locker and other doors the locator does not list):')
for k in W:
    if k in MG: print(f'   {k}: management {MG[k]:,}  locator {t.est_total[k]:,.0f}  ratio {t.est_total[k] / MG[k]:.1%}')
g = t[REGS + ['est_total']].copy(); yrs = pd.to_datetime(t.mid).diff().dt.days / 365.25
print('\n   growth a year between windows:'); print(((g / g.shift(1)).pow(1 / yrs, axis=0) - 1).round(3).to_string())
t.to_csv(os.path.join(WORK, 'w3b_dealers_by_window.csv'))
# ---- 1b constant scope: countries on the locator in every window (the live locator has since added distributor markets such as Mexico, Colombia, South Africa)
cty0 = pd.DataFrame({k: S[k].groupby('ctry').w.sum() for k in W}).fillna(0)
scope = cty0.index[(cty0 >= 15).all(axis=1)]; regmap = pd.concat([S[k][['ctry', 'region']] for k in W]).dropna().groupby('ctry').region.agg(lambda v: v.value_counts().index[0])
cs = cty0.loc[scope].groupby(regmap.reindex(scope)).sum().T.reindex(W); cs['all'] = cs.sum(axis=1)
print(f'\n1b. SAME COUNTRIES IN EVERY WINDOW ({len(scope)} countries with 15+ dealers in each window; {cty0.loc[scope, "live"].sum() / cty0.live.sum():.0%} of dealers today)'); print(cs.round(0).to_string())
print('   growth a year between windows:'); print(((cs / cs.shift(1)).pow(1 / yrs.values, axis=0) - 1).round(3).to_string())
print('   out of scope today, largest:', cty0.live.drop(scope).sort_values(ascending=False).head(12).round(0).to_dict())
cs.to_csv(os.path.join(WORK, 'w3b_dealers_same_scope.csv'))
# ---- 2 validation
if '2026H2' in S:
    x = S['2026H2']; clat, clon = CEN['2026H2']; Lx = L[L.lat.notna()]
    ins = dist_min(Lx.lat.values, Lx.lon.values, clat, clon) <= RKM; Li = Lx[ins]
    keys = set(x.slug) | set(x.salesforce_id.dropna())
    hit = Li.slug.isin(keys) | Li.salesforce_id.isin(keys)
    print(f'\n2. VALIDATION, 2026H2 rebuild against the live locator: {len(clat)} circles hold {len(Li):,} live dealers; {hit.sum():,} of them are in the rebuild ({hit.mean():.1%}).')
    xi = x[x.listed]; back = xi.slug.isin(set(L.slug)) | xi.salesforce_id.isin(set(L.salesforce_id))
    print(f'   Rebuilt dealers in the lists: {len(xi):,}; on the live locator {back.sum():,} ({back.mean():.1%}); the rest were delisted between the capture date and 16 Nov 2026.')
    print('   live dealers in the circles but not in the rebuild, by region:', Li[~hit].region.value_counts().to_dict(), '(added after the capture date, or list cut short)')
# ---- 3 adds and drops in areas covered by both windows
def fw(n): return re.sub(r'[^a-z0-9]', '', str(n).lower())[:6]
def keys_of(x):
    k = set(x.slug) | set(x.salesforce_id.dropna().astype(str)); xy = x.lat.notna()
    return k | set(x.lat[xy].round(3).astype(str) + ',' + x.lon[xy].round(3).astype(str) + ',' + x.name[xy].map(fw))
def in_keys(x, ks):
    geo = (x.lat.round(3).astype(str) + ',' + x.lon.round(3).astype(str) + ',' + x.name.map(fw))
    return (x.slug.isin(ks) | x.salesforce_id.astype(str).isin(ks) | geo.isin(ks)).values
tr, ADD, DROP = [], {}, {}
for a, b in zip(W[:-1], W[1:]):
    xa, xb = S[a], S[b]; yrs = (pd.Timestamp(MID[b]) - pd.Timestamp(MID[a])).days / 365.25
    xa, xb = xa[xa.lat.notna()].copy(), xb[xb.lat.notna()].copy()
    ca = dist_min(xa.lat.values, xa.lon.values, *CEN[a]) <= RKM if a in CEN else np.ones(len(xa), bool)
    cb_a = dist_min(xa.lat.values, xa.lon.values, *CEN[b]) <= RKM if b in CEN else np.ones(len(xa), bool)
    ca_b = dist_min(xb.lat.values, xb.lon.values, *CEN[a]) <= RKM if a in CEN else np.ones(len(xb), bool)
    cb = dist_min(xb.lat.values, xb.lon.values, *CEN[b]) <= RKM if b in CEN else np.ones(len(xb), bool)
    A2, B2 = xa[ca & cb_a], xb[ca_b & cb]                               # dealers of each window that sit where both windows have a census
    ka, kb = keys_of(xa), keys_of(xb)
    A2 = A2.assign(gone=~in_keys(A2, kb)); B2 = B2.assign(new=~in_keys(B2, ka)); ADD[(a, b)] = B2[B2.new]; DROP[(a, b)] = A2[A2.gone]
    for r in REGS + ['all']:
        m = (A2.region == r) if r != 'all' else np.ones(len(A2), bool); mb = (B2.region == r) if r != 'all' else np.ones(len(B2), bool)
        n0, n1 = m.sum(), mb.sum()
        if n0 < 30: continue
        tr.append(dict(period=f'{a} to {b}', years=round(yrs, 2), region=r, start=n0, added=int(B2.new[mb].sum()), dropped=int(A2.gone[m].sum()), end=n1,
                       added_pct_yr=B2.new[mb].sum() / n0 / yrs, dropped_pct_yr=A2.gone[m].sum() / n0 / yrs, net_pct_yr=(n1 / n0) ** (1 / yrs) - 1, share_of_start_window=n0 / max(1, (S[a].region == r).sum() if r != 'all' else len(S[a]))))
tr = pd.DataFrame(tr); print('\n3. DEALERS ADDED AND DROPPED BETWEEN WINDOWS, areas with a census in both windows only'); print(tr.round(3).to_string(index=False)); tr.to_csv(os.path.join(WORK, 'w3b_adds_drops.csv'), index=False)
# ---- 3b chain-linked dealer counts by country and region. The capture rate measured inside the circles overstates the capture rate outside them
# where a locale was thinly crawled (Germany in the 2022 window: 33% of listed dealers had their own page captured, against about 90% elsewhere),
# so country levels built from captures can be off. Here the change between two dates is measured only where both dates have a census, and
# levels are chained back from the live locator.
W2 = [k for k in W if k != '2026H2']; ratio_c, ratio_r, nobs = {}, {}, {}
for a, b in zip(W2[:-1], W2[1:]):
    xa, xb = S[a][S[a].lat.notna()], S[b][S[b].lat.notna()]
    def both(x):
        m = np.ones(len(x), bool)
        for k in (a, b):
            if k in CEN: m &= dist_min(x.lat.values, x.lon.values, *CEN[k]) <= RKM
        return x[m]
    A2, B2 = both(xa), both(xb)
    na, nb = A2.groupby('ctry').size(), B2.groupby('ctry').size(); ratio_c[(a, b)] = (nb / na).where(na >= 30); nobs[(a, b)] = na
    ra, rb = A2.groupby('region').size(), B2.groupby('region').size(); ratio_r[(a, b)] = rb / ra
lev_c = {W2[-1]: S['live'].groupby('ctry').size().astype(float)}; lev_r = {W2[-1]: cs.loc['live', REGS].astype(float)}
for a, b in reversed(list(zip(W2[:-1], W2[1:]))):
    lev_c[a] = lev_c[b] / ratio_c[(a, b)].reindex(lev_c[b].index); lev_r[a] = lev_r[b] / ratio_r[(a, b)].reindex(REGS)
CL = pd.DataFrame(lev_c)[W2]; CLR = pd.DataFrame(lev_r)[W2].T
print('\n3b. CHAIN-LINKED DEALERS BY REGION (levels chained back from the live same-country count; change measured only where both dates have a census)'); print(CLR.round(0).to_string())
print('   against the capture-based series (1b), ratio:'); print((CLR / cs.loc[W2, REGS]).round(3).to_string())
print('\n   chain-linked dealers by country (countries with 30+ dealers in the common census at every step):'); print(CL.dropna().sort_values('live', ascending=False).round(0).head(30).to_string())
CL.to_csv(os.path.join(WORK, 'w3b_dealers_chain_linked_country.csv')); CLR.to_csv(os.path.join(WORK, 'w3b_dealers_chain_linked_region.csv'))
# ---- chains
CH = [("Dick's", r'dick.?s sporting|^dicks |dicks-sporting'), ('JD Sports', r'^jd |jd sports|^jd-'), ('Fleet Feet', r'fleet feet|flet-fet'), ('REI', r'^rei |^rei$|^rei-'), ('Nordstrom', r'nordstrom'),
      ('Foot Locker', r'foot ?locker|fot-locker'), ('Shoe Palace', r'shoe palace|shoe-palace'), ('Finish Line', r'finish line|finish-line'), ('Road Runner Sports', r'road runner|road-runer'),
      ('Tradehome', r'tradehome'), ('Scheels', r'scheels'), ('Von Maur', r'von maur|von-maur'), ('Sport Chek', r'sport ?chek|sport-chek'), ('Running Room', r'running room|runing-rom'), ('Intersport', r'intersport'),
      ('Sport 2000', r'sport ?2000|sport-20'), ('SportScheck', r'sportscheck|sport-scheck|sportcheck'), ('Snipes', r'snipes'), ('Decathlon', r'decathlon'), ('Globetrotter', r'globetrotter'),
      ('Runners Point', r'runners ?point|runers-point'), ('Görtz', r'g[oö]rtz'), ('Ochsner Sport', r'ochsner'), ('Super Sports Xebio', r'xebio|ゼビオ'), ('Alpen / Sports Depo', r'alpen|sports depo|スポーツデポ|アルペン'),
      ('ABC-Mart', r'abc.?mart|abc-mart|ABCマート'), ('Rebel', r'^rebel'), ("The Athlete's Foot", r"athlete.?s fo|athlete-s-fot"), ('Stadium', r'^stadium'), ('XXL', r'^xxl'), ('El Corte Inglés', r'corte ingl'),
      ('Cisalfa / Sportland', r'cisalfa|sportland'), ('Bever / A.S.Adventure', r'bever|a\.?s\.? ?adventure'), ('Runners Need', r'runners need|runers-ned'), ('Sports Direct', r'sports direct|sportsdirect')]
def chain(name, slug):
    s = (str(name) if isinstance(name, str) and name else str(slug)).lower()
    for lab, p in CH:
        if re.search(p, s) or re.search(p, str(slug).lower()): return lab
    return 'other'
for k in W: S[k]['chain'] = [chain(n, s) for n, s in zip(S[k].name, S[k].slug)]
ch = pd.DataFrame({k: S[k].groupby('chain').w.sum() for k in W}).fillna(0).round(0).astype(int)
print('\n5. DOORS LISTED BY CHAIN AND WINDOW (grossed up; a chain missing from a window may sit in a circle that was not downloaded)')
print(ch.drop('other', errors='ignore').sort_values('live', ascending=False).to_string()); ch.to_csv(os.path.join(WORK, 'w3b_chains_by_window.csv'))
us = pd.DataFrame({k: S[k][S[k].ctry == 'USA'].groupby('chain').w.sum() for k in W}).fillna(0).round(0).astype(int)
keyacc = ["Dick's", 'JD Sports', 'Foot Locker', 'Shoe Palace', 'Finish Line', 'Nordstrom', 'REI', 'Scheels', 'Tradehome', 'Von Maur']; spec = ['Fleet Feet', 'Road Runner Sports']
u = pd.DataFrame({'key accounts and chains': us.reindex(keyacc).fillna(0).sum(), 'run specialty chains': us.reindex(spec).fillna(0).sum(), 'independents and other': us.loc['other'] if 'other' in us.index else 0, 'US total': us.sum()})
print('\n   United States, dealers by type:'); print(u.T.to_string()); u.to_csv(os.path.join(WORK, 'w3b_us_by_type.csv'))
if ADD:
    for (a, b) in list(ADD)[-3:]:
        print(f'\n   {a} to {b}: dropped, by chain {DROP[(a, b)].assign(c=lambda d: [chain(n, s) for n, s in zip(d.name, d.slug)]).c.value_counts().head(9).to_dict()}')
        print(f'      dropped, by country {DROP[(a, b)].ctry.value_counts().head(9).to_dict()}')
        print(f'      added, by chain {ADD[(a, b)].assign(c=lambda d: [chain(n, s) for n, s in zip(d.name, d.slug)]).c.value_counts().head(9).to_dict()}')
        print(f'      added, by country {ADD[(a, b)].ctry.value_counts().head(9).to_dict()}')
# ---- 4 apparel flag
ap = []
for k in W:
    x = S[k]; x = x[x.has_apparel.isin(['true', 'false'])]
    rec = dict(window=k, with_flag=len(x), all=(x.has_apparel == 'true').mean(), premium=int((S[k].dealer_type.astype(str) == 'premium').sum()), premium_share=(x.dealer_type.astype(str) == 'premium').mean())
    for r in REGS: rec[r] = (x.has_apparel[x.region == r] == 'true').mean(); rec['n_' + r] = int((x.region == r).sum())
    rec['USA'] = (x.has_apparel[x.ctry == 'USA'] == 'true').mean(); ap.append(rec)
ap = pd.DataFrame(ap).set_index('window'); print('\n4. SHARE OF DEALERS FLAGGED AS CARRYING APPAREL (dealers with a record), and dealers typed premium'); print(ap.round(3).to_string()); ap.to_csv(os.path.join(WORK, 'w3b_apparel_flag.csv'))
sw = []
for a, b in zip(W[:-1], W[1:]):
    xa = S[a][S[a].has_apparel.isin(['true', 'false']) & S[a].salesforce_id.notna()].set_index('salesforce_id'); xb = S[b][S[b].has_apparel.isin(['true', 'false'])].drop_duplicates('salesforce_id').set_index('salesforce_id')
    m = xa[['has_apparel', 'region']].join(xb[['has_apparel']], rsuffix='_b', how='inner')
    for r in REGS + ['all']:
        mm = m if r == 'all' else m[m.region == r]
        if len(mm) < 30: continue
        f = mm[mm.has_apparel == 'false']; tt = mm[mm.has_apparel == 'true']
        sw.append(dict(period=f'{a} to {b}', region=r, same_dealers=len(mm), flag_start=(mm.has_apparel == 'true').mean(), flag_end=(mm.has_apparel_b == 'true').mean(), gained=int((f.has_apparel_b == 'true').sum()), lost=int((tt.has_apparel_b == 'false').sum())))
pm = []
for a, b in zip(W[:-1], W[1:]):
    xa = S[a][S[a].has_apparel.isin(['true', 'false']) & S[a].salesforce_id.notna()].drop_duplicates('salesforce_id').set_index('salesforce_id'); xb = S[b][S[b].has_apparel.isin(['true', 'false'])].drop_duplicates('salesforce_id').set_index('salesforce_id')
    m = xa.assign(p0=xa.dealer_type.astype(str) == 'premium')[['p0', 'region']].join(xb.assign(p1=xb.dealer_type.astype(str) == 'premium')[['p1']], how='inner')
    for r in REGS + ['all']:
        mm = m if r == 'all' else m[m.region == r]
        if len(mm) < 30: continue
        pm.append(dict(period=f'{a} to {b}', region=r, same_dealers=len(mm), premium_start=mm.p0.mean(), premium_end=mm.p1.mean(), gained=int((~mm.p0 & mm.p1).sum()), lost=int((mm.p0 & ~mm.p1).sum())))
pm = pd.DataFrame(pm); print('\n   same dealers in both windows: typed premium at the start and at the end'); print(pm.round(3).to_string(index=False)); pm.to_csv(os.path.join(WORK, 'w3b_premium_same_dealers.csv'), index=False)
pr = pd.DataFrame({k: S[k][S[k].dealer_type.astype(str) == 'premium'].groupby('region').size() for k in W}).fillna(0).astype(int); print('\n   dealers typed premium, by region (raw counts inside the circles):'); print(pr.to_string())
print('   premium dealers today, by chain:', S['live'][S['live'].dealer_type.astype(str) == 'premium'].chain.value_counts().head(15).to_dict())
sw = pd.DataFrame(sw); print('\n   same dealers in both windows: apparel flag at the start and at the end'); print(sw.round(3).to_string(index=False)); sw.to_csv(os.path.join(WORK, 'w3b_apparel_same_dealers.csv'), index=False)
# ---- 6 net sales per dealer by region and year (CHF M, all channels; 2026 is nine months reported plus our Q4 estimate). Dealers for year Y = average of the windows at the end of Y-1 and Y
REG = {'Americas': {2022: 763.8, 2023: 1162.2, 2024: 1480.3, 2025: 1740.1, 2026: 1890.1}, 'EMEA': {2022: 378.1, 2023: 488.7, 2024: 577.8, 2025: 762.7, 2026: 906.9}, 'Asia-Pacific': {2022: 80.2, 2023: 141.1, 2024: 260.2, 2025: 511.1, 2026: 703.5}}
END = {2021: '2021H2', 2022: '2022H2', 2023: '2023H2', 2024: '2024H2', 2025: '2025H2', 2026: 'live'}
out = []
for r in REG:
    for y in range(2022, 2027):
        if END[y - 1] in S and END[y] in S:
            n0, n1 = CLR.at[END[y - 1], r], CLR.at[END[y], r]; out.append(dict(region=r, year=y, dealers_start=n0, dealers_end=n1, avg_dealers=(n0 + n1) / 2, net_sales=REG[r][y], sales_per_dealer_k=REG[r][y] / ((n0 + n1) / 2) * 1000))
o = pd.DataFrame(out)
if len(o):
    o['dealers_g'] = o.groupby('region').avg_dealers.pct_change(); o['sales_g'] = o.groupby('region').net_sales.pct_change(); o['per_dealer_g'] = o.groupby('region').sales_per_dealer_k.pct_change()
    print('\n6. NET SALES PER DEALER BY REGION (CHF K, reported currency, all channels: wholesale by region is not disclosed; dealers = same countries, chain-linked, section 3b)'); print(o.round(3).to_string(index=False)); o.to_csv(os.path.join(WORK, 'w3b_sales_per_dealer.csv'), index=False)
# country table for the panel
cty = pd.DataFrame({k: S[k].groupby('ctry').w.sum() for k in W}).fillna(0).round(0).astype(int); cty.to_csv(os.path.join(WORK, 'w3b_dealers_by_country.csv'))
print('\n   dealers by country and window (top 30 today):'); print(cty.sort_values('live', ascending=False).head(30).to_string())
