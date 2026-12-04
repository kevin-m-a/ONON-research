"""Parse a saved Zappos listing page into its product records (units on hand, price, list price)."""
import re, json
def parse_z(h):
    """Return (items, totalProductCount). Falls back to item-by-item decode when the capture is
    truncated (Wayback replay cuts some Zappos pages at 1 MiB)."""
    i = h.find('"list":[')
    if i < 0:
        i = h.find('{"sizing"')
        if i < 0:
            return [], None
    tot = re.search(r'"totalProductCount":(\d+)', h)
    tot = int(tot.group(1)) if tot else None
    dec = json.JSONDecoder()
    if h[i:i + 8] == '"list":[':
        try:
            lst, _ = dec.raw_decode(h[i + 7:])
            return lst, tot
        except Exception:
            pass
    items = []
    for m in re.finditer(r'\{"sizing"', h):
        try:
            obj, _ = dec.raw_decode(h[m.start():])
            if 'price' in obj:
                items.append(obj)
        except Exception:
            continue
    return items, tot
def pnum(s):
    if s is None: return None
    s=str(s).replace('$','').replace(',','').strip()
    try: return float(s)
    except: return None
