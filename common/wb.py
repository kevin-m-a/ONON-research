"""Wayback Machine helpers: a polite GET with retries and a capture-index (CDX) lookup.
One request at a time with a pause after each; waits and backs off when the archive answers 429 or 5xx.
Keeps a running count of requests in reqcount.txt (not tracked).
"""
import urllib.request, urllib.parse, time, json, sys, os, gzip
UA = "student-research-script/1.0 (Wayback Machine lookup)"
COUNT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reqcount.txt")

def bump():
    n = 0
    if os.path.exists(COUNT_FILE):
        try:
            n = int(open(COUNT_FILE).read() or 0)
        except Exception:
            n = 0
    open(COUNT_FILE, "w").write(str(n + 1))
    return n + 1

def get(url, tries=5, timeout=60, sleep=1.5, headers=None):
    h = {"User-Agent": UA, "Accept": "*/*"}
    if headers: h.update(headers)
    delay = 5
    for i in range(tries):
        bump()
        try:
            req = urllib.request.Request(url, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
                if data[:2] == bytes([0x1f, 0x8b]):
                    data = gzip.decompress(data)
                time.sleep(sleep)
                return r.status, data, dict(r.headers)
        except urllib.error.HTTPError as e:
            if e.code in (429, 503, 502, 504):
                time.sleep(delay); delay *= 2; continue
            return e.code, b"", dict(e.headers or {})
        except Exception as e:
            time.sleep(delay); delay *= 2
    return 0, b"", {"err": "failed"}

def cdx(url, extra="", **kw):
    q = "http://web.archive.org/cdx/search/cdx?url=" + urllib.parse.quote(url, safe="*/:") + "&output=json&from=2024&filter=statuscode:200&collapse=timestamp:6" + extra
    st, data, h = get(q, **kw)
    if st != 200 or not data.strip():
        return st, None
    try:
        rows = json.loads(data)
    except Exception:
        return st, None
    return st, rows[1:] if rows else []
