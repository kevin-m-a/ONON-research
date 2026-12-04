"""Which On dealer pages did Common Crawl capture in each crawl since late 2021? (URL index only; no page downloads.)
On's locator has a page per dealer at customer-service.on-running.com/<locale>/dealers/<slug>. The slugs captured in a crawl are a
sample of the dealers that existed on that date, so the newest dealer seen by each date dates the dealer ids, and slugs that were
captured once but are not on the locator today are dealers that have closed or been delisted.
Writes work/w3_dealer_captures.csv (crawl, timestamp, locale, slug). Resumable: crawls already in the csv are skipped.
Usage: python index_dealer_pages.py [first crawl id, default CC-MAIN-2021-43]
"""
import sys, os, re, json, csv, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from cc_direct import index_direct
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, 'work'); os.makedirs(WORK, exist_ok=True)
OUT = os.path.join(WORK, 'w3_dealer_captures.csv')
first = sys.argv[1] if len(sys.argv) > 1 else 'CC-MAIN-2021-43'
ids = sorted(x['id'] for x in json.load(open(os.path.join(HERE, '..', 'common', 'collinfo.json'))) if x['id'].startswith('CC-MAIN-20'))
ids = [i for i in ids if i >= first]
done = set()
if os.path.exists(OUT):
    done = {r['crawl'] for r in csv.DictReader(open(OUT, encoding='utf-8'))}
else:
    csv.writer(open(OUT, 'w', newline='', encoding='utf-8')).writerow(['crawl', 'timestamp', 'locale', 'slug', 'status'])
pat = re.compile(r'customer-service\.on-running\.com/([a-z]{2}-[a-z]{2})/dealers/([^/?#]+)', re.I)
for coll in reversed(ids):                                    # newest first
    if coll in done: continue
    t = time.time()
    try:
        recs = index_direct(coll, 'customer-service.on-running.com/')
    except Exception as e:
        print(coll, 'failed', repr(e)[:80], flush=True); continue
    rows = []
    for r in recs:
        m = pat.search(r.get('url', ''))
        if m: rows.append([coll, r['timestamp'], m.group(1).lower(), m.group(2), r.get('status', '')])
    with open(OUT, 'a', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerows(rows if rows else [[coll, '', '', '', 'none']])
    print(f'{coll}: {len(recs)} records on the host, {len(rows)} dealer pages, {len({x[3] for x in rows})} distinct slugs, {time.time()-t:.0f}s', flush=True)
