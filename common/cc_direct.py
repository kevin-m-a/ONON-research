"""Common Crawl index lookup without the index server (which answers 502/504 much of the time).
Each crawl's URL index is a set of sorted, block-compressed files in the public bucket, plus a small sorted table
(cluster.idx) that says which block holds which key range. This module binary-searches cluster.idx with byte-range
requests and then reads only the blocks that cover the wanted URL prefix. Same public bucket as the page records;
a handful of small requests per lookup. Results are cached in cache/ like cc_lib.index.

    recs = index_direct('CC-MAIN-2026-34', 'on.com/en-us/products/')     # prefix match on host + path
Each record has the same fields as the index server returns: url, timestamp, status, mime, filename, offset, length.
"""
import urllib.request, json, gzip, io, os, time, hashlib
import cc_lib
BASE = 'https://data.commoncrawl.org/cc-index/collections/{coll}/indexes/'

def surt_prefix(url_prefix):
    """'www.on.com/en-us/products/' or 'on.com/en-us/products/' -> 'com,on)/en-us/products/' (www is dropped in the index key)."""
    u = url_prefix.split('://')[-1]
    host, _, path = u.partition('/')
    host = host.lower()
    if host.startswith('www.'):
        host = host[4:]
    return ','.join(reversed(host.split('.'))) + ')/' + path.lower()

def _get(url, a=None, b=None, tries=5):
    hdr = dict(cc_lib.UA)
    if a is not None:
        hdr['Range'] = f'bytes={a}-{b}'
    for t in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=120) as r:
                data = r.read()
            time.sleep(0.4)                                  # stay well under the bucket's rate limit
            return data
        except Exception:
            time.sleep(10 + 10 * t)
    raise RuntimeError('fetch failed: ' + url)

def _size(url):
    for t in range(8):                                       # the bucket answers 503 "slow down" when asked too fast: wait and retry
        try:
            req = urllib.request.Request(url, headers=cc_lib.UA, method='HEAD')
            with urllib.request.urlopen(req, timeout=120) as r:
                return int(r.headers['Content-Length'])
        except Exception:
            time.sleep(10 + 10 * t)
    raise RuntimeError('size lookup failed: ' + url)

def index_direct(coll, url_prefix):
    key = os.path.join(cc_lib.CACHE, 'idxd_' + coll + '_' + hashlib.md5(url_prefix.encode()).hexdigest()[:12] + '.json')
    if os.path.exists(key):
        return json.load(open(key))
    pre = surt_prefix(url_prefix)
    cl = BASE.format(coll=coll) + 'cluster.idx'
    n = _size(cl)
    lo, hi = 0, n
    while hi - lo > 16384:                                   # find the byte position of the last line whose key is below the prefix
        mid = (lo + hi) // 2
        chunk = _get(cl, mid, min(mid + 8191, n - 1)).decode('utf-8', 'ignore')
        lines = chunk.split('\n')
        if len(lines) < 3:
            hi = mid; continue
        if lines[1].split(' ')[0] < pre:
            lo = mid
        else:
            hi = mid
    start = max(0, lo - 16384)
    blocks, pos = [], start
    while True:                                              # read forward from just before the boundary until keys pass the prefix
        chunk = _get(cl, pos, min(pos + 262143, n - 1)).decode('utf-8', 'ignore')
        lines = chunk.split('\n')[1:-1] if pos else chunk.split('\n')[:-1]
        done = False
        for i, ln in enumerate(lines):
            parts = ln.split('\t')
            if len(parts) < 4:
                continue
            k = parts[0].split(' ')[0]
            nxt = lines[i + 1].split(' ')[0] if i + 1 < len(lines) else None
            if k.startswith(pre) or (k < pre and (nxt is None or nxt >= pre)):
                blocks.append((parts[1], int(parts[2]), int(parts[3])))
            if k > pre and not k.startswith(pre):
                done = True; break
        if done or pos + 262144 >= n:
            break
        pos += 262144 - 4096
    recs, seen = [], set()
    for f, off, ln in dict.fromkeys(blocks):
        raw = gzip.GzipFile(fileobj=io.BytesIO(_get(BASE.format(coll=coll) + f, off, off + ln - 1))).read().decode('utf-8', 'ignore')
        for line in raw.split('\n'):
            if not line.startswith(pre):
                continue
            j = line.find('{')
            if j < 0:
                continue
            try:
                d = json.loads(line[j:])
            except Exception:
                continue
            d['timestamp'] = line[:j].split(' ')[1]
            k2 = (d.get('url'), d['timestamp'])
            if k2 not in seen:
                seen.add(k2); recs.append(d)
    json.dump(recs, open(key, 'w'))
    return recs

if __name__ == '__main__':
    import sys
    t = time.time(); r = index_direct(sys.argv[1], sys.argv[2])
    ok = [x for x in r if x.get('status') == '200']
    print(f'{sys.argv[1]} {sys.argv[2]}: {len(r)} records, {len(ok)} ok, {time.time()-t:.0f}s'); print([x['url'][-60:] for x in ok[:3]])
