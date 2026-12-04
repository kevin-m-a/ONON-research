"""Prices of On's US shoe colorways in a Common Crawl crawl, for a random sample of models.

For each crawl named, draws N models at random (fixed seed) from the models in the crawl's index that have not been fetched yet,
downloads their saved product pages and reads each colorway's price. Drawing at random matters: picking the models seen most
often would favour older models, which are the ones being cleared, and would overstate markdowns.
Usage: python census.py N CC-MAIN-2026-43 CC-MAIN-2026-39 ...     (N = models to draw per crawl)
Adds rows to data/on_variants.csv and one line per crawl to data/on_sampling.csv (crawl, draw, models in the index, models fetched),
so that markdown_share.py can weight each draw correctly.
"""
import sys, os, re, json, time, gzip, io, hashlib, urllib.request, random
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
import cc_lib
from cc_direct import index_direct
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'data', 'on_variants.csv'); SAMP = os.path.join(HERE, 'data', 'on_sampling.csv')
N = int(sys.argv[1])
prev = pd.read_csv(OUT)
cols = list(prev.columns)

def group_of(url):
    m = re.search(r'/products/([^/?#]+)', url)
    return m.group(1) if m else None

def parse(h):
    out = []
    for m in re.finditer(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', h, re.S):
        try:
            j = json.loads(m.group(1))
        except Exception:
            continue
        nodes = j.get('@graph', [j]) if isinstance(j, dict) else j
        for g in nodes:
            if isinstance(g, dict) and g.get('@type') == 'ProductGroup':
                for v in g.get('hasVariant', []):
                    o = v.get('offers') or {}
                    o = o[0] if isinstance(o, list) and o else o
                    out.append(dict(kind='group', group_id=g.get('productGroupID'), model=g.get('name'), sku=v.get('sku'), color=v.get('color'),
                                    price=o.get('price'), currency=o.get('priceCurrency'), availability=str(o.get('availability', '')).split('/')[-1]))
    return out

def fetch(rec):
    key = os.path.join(cc_lib.CACHE, 'rec_' + hashlib.md5((rec['filename'] + str(rec['offset'])).encode()).hexdigest()[:16] + '.html.gz')
    if os.path.exists(key):
        return gzip.open(key, 'rt', encoding='utf-8', errors='ignore').read()
    a = int(rec['offset']); b = a + int(rec['length']) - 1
    for t in range(7):
        try:
            req = urllib.request.Request('https://data.commoncrawl.org/' + rec['filename'], headers={**cc_lib.UA, 'Range': f'bytes={a}-{b}'})
            with urllib.request.urlopen(req, timeout=90) as r:
                raw = gzip.GzipFile(fileobj=io.BytesIO(r.read())).read()
            body = raw.split(b'\r\n\r\n', 2)[-1].decode('utf-8', 'ignore')
            with gzip.open(key, 'wt', encoding='utf-8') as f:
                f.write(body)
            time.sleep(0.6); return body
        except Exception:
            time.sleep(2 * 2 ** min(t, 4))
    return ''

for coll in sys.argv[2:]:
    t0 = time.time()
    try:
        recs = index_direct(coll, 'on.com/en-us/products/')
    except Exception as exc:
        print(coll, 'index failed, skipped:', str(exc)[:80], flush=True); continue
    ok = [r for r in recs if r.get('status') == '200' and 'shoes' in r['url'].lower()]
    by_group = {}
    for r in sorted(ok, key=lambda r: r['timestamp']):
        by_group.setdefault(group_of(r['url']), r)
    have = set(prev[prev.crawl == coll].url_group)
    rest = sorted(set(by_group) - have)
    rng = random.Random(20261117 + int(coll[-2:]))
    pick = rng.sample(rest, min(N, len(rest)))
    rows, empty = [], 0
    for gid in pick:
        r = by_group[gid]; v = parse(fetch(r)); empty += (len(v) == 0)
        for x in v:
            rows.append(dict(crawl=coll, timestamp=r['timestamp'], url_group=gid, url=r['url'], truncated=r.get('truncated', ''), **x))
    d = pd.DataFrame(rows)
    if len(d):
        d.to_csv(OUT, mode='a', header=False, index=False, columns=cols)
    with open(SAMP, 'a', encoding='utf-8') as f:
        if f.tell() == 0:
            f.write('crawl,models_in_index,already_fetched,pool_for_random_draw,drawn,drawn_groups\n')
        f.write(f'{coll},{len(by_group)},{len(have)},{len(rest)},{len(pick)},"{"|".join(pick)}"\n')
    print(f'{coll}: {len(by_group)} models in the index, {len(have)} already fetched, {len(pick)} drawn at random from the other {len(rest)} ({empty} without prices), {len(d)} colourway rows, {time.time()-t0:.0f}s', flush=True)
