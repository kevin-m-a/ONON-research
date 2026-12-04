"""Common Crawl helpers: index lookup and record fetch, with an on-disk cache.
Common Crawl (commoncrawl.org) is a public archive of web pages built for bulk research use. Pages are fetched by byte range
from its public bucket, so no retailer or brand site is contacted. One request at a time, with a pause between requests.
"""
import urllib.request, urllib.parse, json, time, gzip, io, os, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache'); os.makedirs(CACHE, exist_ok=True)
UA = {'User-Agent': 'student-research-script/1.0 (Common Crawl lookup)'}

def collections(first='2024-46'):
    """Crawl ids from `first` (YYYY-WW) to the latest, oldest first."""
    c = json.load(open(os.path.join(HERE, 'collinfo.json')))
    ids = [x['id'] for x in c if x['id'].startswith('CC-MAIN-20')]
    return sorted(i for i in ids if i[8:] >= first)

def index(coll, url, pause=3, tries=6):
    """All index records for a URL pattern in one crawl (cached). None if the index server kept failing."""
    key = os.path.join(CACHE, 'idx_' + coll + '_' + hashlib.md5(url.encode()).hexdigest()[:12] + '.json')
    if os.path.exists(key):
        return json.load(open(key))
    u = f'https://index.commoncrawl.org/{coll}-index?url={urllib.parse.quote(url, safe="*")}&output=json&limit=6000'
    for a in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120) as r:
                recs = [json.loads(l) for l in r.read().decode('utf-8', 'ignore').splitlines() if l.strip()]
            json.dump(recs, open(key, 'w')); time.sleep(pause); return recs
        except urllib.error.HTTPError as e:
            if e.code == 404:
                json.dump([], open(key, 'w')); return []
            time.sleep(20 + 10 * a)
        except Exception:
            time.sleep(20 + 10 * a)
    return None

def fetch(rec, pause=1.0):
    """HTML body of one index record (cached, gzip on disk). Empty string on failure."""
    key = os.path.join(CACHE, 'rec_' + hashlib.md5((rec['filename'] + str(rec['offset'])).encode()).hexdigest()[:16] + '.html.gz')
    if os.path.exists(key):
        return gzip.open(key, 'rt', encoding='utf-8', errors='ignore').read()
    a = int(rec['offset']); b = a + int(rec['length']) - 1
    for t in range(4):
        try:
            req = urllib.request.Request('https://data.commoncrawl.org/' + rec['filename'], headers={**UA, 'Range': f'bytes={a}-{b}'})
            with urllib.request.urlopen(req, timeout=120) as r:
                raw = gzip.GzipFile(fileobj=io.BytesIO(r.read())).read()
            body = raw.split(b'\r\n\r\n', 2)[-1].decode('utf-8', 'ignore')
            with gzip.open(key, 'wt', encoding='utf-8') as f:
                f.write(body)
            time.sleep(pause); return body
        except Exception:
            time.sleep(10 + 10 * t)
    return ''
