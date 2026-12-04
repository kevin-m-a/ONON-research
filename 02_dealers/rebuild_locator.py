"""Rebuild On's dealer locator as it stood in a past window, from archived dealer pages (Common Crawl page records).

Every archived dealer page carries DEALER_DATA: the full record of that dealer and of every other dealer within 100 km on the
capture date. The script works in three steps:
  1. Greedy cover. Each step downloads the captured page expected to reveal the most dealers not yet seen
     (expected from today's coordinates of the dealers whose pages were captured).
  2. Stop rule. It stops when the best remaining page is expected to reveal fewer than MIN_GAIN new dealers. A captured page that
     was never downloaded still proves that dealer was listed on its capture date, so it is added from the index record alone
     (via = 'capture only'; region and name from today's locator when the dealer is still listed, unknown otherwise).
  3. Delisted dealers. Captured pages of dealers that are not on today's locator and did not appear in any neighbour list are
     downloaded at the end (up to TAIL pages), because nothing else gives their country.
A dealer known only from its own captured page carries the locale of that page (en-us, de-de, ...). For 2021-25 captures the
locale's region matches the dealer's region in 99.6% or more of cases, checked on dealers still listed.

Requests go to Common Crawl's public bucket one at a time, about a second apart; after a 503 the script waits 12 seconds or more
and slows down. Page bodies are cached under the same keys as cc_lib.fetch, so a rerun downloads nothing twice.
Usage: python rebuild_locator.py <window name> <max cover pages> <max delisted-tail pages> <crawl id> [<crawl id> ...]
Writes work/w3b_<window>.csv (one row per dealer), work/w3b_<window>_pages.csv (pages downloaded) and progress lines to stdout.
"""
import sys, os, re, json, csv, time, gzip, io, hashlib, urllib.request, urllib.error
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); MC = os.path.join(HERE, '..', 'common')
WORK = os.path.join(HERE, 'work'); os.makedirs(WORK, exist_ok=True)
sys.path.insert(0, MC)
import cc_lib
from cc_direct import index_direct
name, MAXP, TAIL, crawls = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
PAUSE, MIN_GAIN, RKM = 1.0, 4, 97.0
pace = [PAUSE]; stats = dict(ok=0, cached=0, e503=0, other=0)
def fetch(rec):
    key = os.path.join(cc_lib.CACHE, 'rec_' + hashlib.md5((rec['filename'] + str(rec['offset'])).encode()).hexdigest()[:16] + '.html.gz')
    if os.path.exists(key):
        stats['cached'] += 1; return gzip.open(key, 'rt', encoding='utf-8', errors='ignore').read()
    a = int(rec['offset']); b = a + int(rec['length']) - 1
    for t in range(5):
        try:
            req = urllib.request.Request('https://data.commoncrawl.org/' + rec['filename'], headers={**cc_lib.UA, 'Range': f'bytes={a}-{b}'})
            with urllib.request.urlopen(req, timeout=120) as r:
                raw = gzip.GzipFile(fileobj=io.BytesIO(r.read())).read()
            body = raw.split(b'\r\n\r\n', 2)[-1].decode('utf-8', 'ignore')
            with gzip.open(key, 'wt', encoding='utf-8') as f: f.write(body)
            stats['ok'] += 1; pace[0] = max(PAUSE, pace[0] - 0.02); time.sleep(pace[0]); return body
        except urllib.error.HTTPError as e:
            if e.code in (503, 429):
                stats['e503'] += 1; pace[0] = min(3.0, pace[0] + 0.25); time.sleep(12 + 12 * t)     # asked to slow down: wait, then go a little slower
            else:
                stats['other'] += 1; time.sleep(10)
        except Exception:
            stats['other'] += 1; time.sleep(10)
    return ''
def parse(h):
    i = h.find('DEALER_DATA = ')
    if i < 0: return None
    try:
        obj, _ = json.JSONDecoder().raw_decode(h[i + len('DEALER_DATA = '):]); return obj.get('dealers', [])
    except Exception:
        return None
pat = re.compile(r'customer-service\.on-running\.com/([a-z]{2}-[a-z]{2})/dealers/([^/?#]+)', re.I)
cand = {}
for coll in crawls:
    for r in index_direct(coll, 'customer-service.on-running.com/'):
        m = pat.search(r.get('url', ''))
        if m and r.get('status') == '200' and r.get('mime', 'text/html').startswith('text/html'):
            cand.setdefault(m.group(2), dict(r, locale=m.group(1).lower()))
j = json.load(open(os.path.join(WORK, 'on_dealers_all.json'), encoding='utf-8'))
live = pd.DataFrame(j if isinstance(j, list) else next(v for v in j.values() if isinstance(v, list)))
live['lat'] = pd.to_numeric(live.latitude, errors='coerce'); live['lon'] = pd.to_numeric(live.longitude, errors='coerce')
LV = live.dropna(subset=['lat', 'lon']).drop_duplicates('slug').set_index('slug')
slugs = list(cand); idx = {s: i for i, s in enumerate(slugs)}; n = len(slugs)
xy = np.full((n, 2), np.nan)
for s, i in idx.items():
    if s in LV.index: xy[i] = (LV.at[s, 'lat'], LV.at[s, 'lon'])
print(f'{name}: {len(crawls)} crawls, {n:,} dealer pages captured ({int(np.isfinite(xy[:, 0]).sum()):,} still listed today)', flush=True)
def near(i):                                                   # captured pages within the radius of page i, by the best coordinates known
    if not np.isfinite(xy[i, 0]): return np.zeros(n, bool)
    la, lo = np.radians(xy[:, 0]), np.radians(xy[:, 1]); a, b = np.radians(xy[i, 0]), np.radians(xy[i, 1])
    h = np.sin((la - a) / 2) ** 2 + np.cos(a) * np.cos(la) * np.sin((lo - b) / 2) ** 2
    with np.errstate(invalid='ignore'): return np.nan_to_num(2 * 6371 * np.arcsin(np.sqrt(h)), nan=1e9) <= RKM
known = np.isfinite(xy[:, 0]); K = np.where(known)[0]
A = np.zeros((len(K), n), dtype=bool)
for q, i in enumerate(K): A[q] = near(i)
covered = np.zeros(n, bool); fetched = np.zeros(n, bool); rows, pages, t0, nf, bad = {}, [], time.time(), 0, 0
def take(s, r, why):
    global nf, bad
    h = fetch(r); nf += 1; fetched[idx[s]] = True; ds = parse(h) if h else None
    if ds is None:
        bad += 1; pages.append([s, r['timestamp'], r['url'], 0, 'no dealer data', why]); covered[idx[s]] = True; return 0
    new = 0
    for o in ds:
        sl = o.get('slug')
        if not sl: continue
        if sl not in rows:
            new += 1
            rows[sl] = dict(window=name, slug=sl, id=o.get('id'), salesforce_id=o.get('salesforce_id'), name=o.get('name'), city=o.get('city'), country=o.get('country'),
                            lat=o.get('latitude'), lon=o.get('longitude'), dealer_type=o.get('dealer_type'), has_apparel=o.get('has_apparel'), seen_ts=r['timestamp'], via=s)
        if sl in idx: covered[idx[sl]] = True
    covered[idx[s]] = True; pages.append([s, r['timestamp'], r['url'], len(ds), 'ok', why]); return new
def save():
    out = pd.DataFrame(rows.values()); out.to_csv(os.path.join(WORK, f'w3b_{name}.csv'), index=False)
    with open(os.path.join(WORK, f'w3b_{name}_pages.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['slug', 'timestamp', 'url', 'dealers_listed', 'status', 'why']); w.writerows(pages)
    return out
# 1. greedy cover over pages with known coordinates
while nf < MAXP:
    gain = (A & ~covered[None, :]).sum(1); gain[fetched[K]] = 0          # captured pages not yet seen in any list, within the radius of each candidate page
    q = int(gain.argmax())
    if gain[q] < MIN_GAIN: break
    s = slugs[K[q]]; new = take(s, cand[s], 'cover')
    if nf % 25 == 0:
        print(f'   {nf} pages, {len(rows):,} dealers, {int(covered.sum()):,} of {n:,} captured pages covered, best gain {int(gain[q])}, pace {pace[0]:.1f}s, {stats}, {time.time()-t0:.0f}s', flush=True); save()
n_cover = nf
# 2. captured pages of dealers not on today's locator and not seen in any list: download for their record (country, coordinates)
tail = [s for s in slugs if not covered[idx[s]] and s not in LV.index]
print(f'   cover phase done: {n_cover} pages; delisted dealers not yet seen: {len(tail)} (downloading up to {TAIL})', flush=True)
for s in tail[:TAIL]:
    if covered[idx[s]]: continue
    take(s, cand[s], 'delisted')
    if nf % 25 == 0: print(f'   {nf} pages, {len(rows):,} dealers, {stats}, {time.time()-t0:.0f}s', flush=True); save()
# 3. captured, never downloaded, not in any list: the capture itself proves the dealer was listed
add = 0
for s in slugs:
    if s in rows: continue
    r = cand[s]; add += 1
    if s in LV.index:
        v = LV.loc[s]; rows[s] = dict(window=name, slug=s, id=v.get('id'), salesforce_id=v.get('salesforce_id'), name=v.get('name'), city=v.get('city'), country=v.get('country'), lat=v.lat, lon=v.lon,
                                      dealer_type='', has_apparel='', seen_ts=r['timestamp'], via='capture only', locale=r['locale'])
    else:
        rows[s] = dict(window=name, slug=s, id='', salesforce_id='', name='', city='', country='', lat='', lon='', dealer_type='', has_apparel='', seen_ts=r['timestamp'], via='capture only, delisted', locale=r['locale'])
out = save()
print(f'{name} DONE: {nf} pages downloaded ({n_cover} cover, {nf - n_cover} delisted tail, {bad} without data), {len(out):,} dealers ({add} from capture alone, '
      f'{(out.via == "capture only, delisted").sum()} of them with no record), {stats}, {time.time()-t0:.0f}s', flush=True)
