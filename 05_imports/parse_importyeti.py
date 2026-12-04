"""Monthly US import totals for On Inc. from ImportYeti's public company page.

Reads the page payload saved as work/flight.txt (not tracked) and writes data/imports_monthly.csv:
month, shipments, weight in kg and containers (TEU). Run: python parse_importyeti.py
"""
import csv, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(HERE, 'work', 'flight.txt'), encoding='utf-8').read()

# The payload holds one entry per month, keyed "01/MM/YYYY".
m = re.findall(r'"(01/\d\d/\d{4})":\{"shipments":(\d+),"weight":(\d+),"teu":(\d+)(?:,"china_shipments":(\d+),"china_weight":(\d+),"china_teu":(\d+))?\}', s)
seen = {}
for d, sh, w, t, cs, cw, ct in m:
    seen.setdefault(d, (int(sh), int(w), int(t)))
rows = sorted(seen.items(), key=lambda x: (x[0][6:], x[0][3:5]))
print('months:', len(rows), '| first', rows[0][0][3:], '| last', rows[-1][0][3:])
with open(os.path.join(HERE, 'data', 'imports_monthly.csv'), 'w', newline='') as f:
    wr = csv.writer(f); wr.writerow(['month', 'shipments', 'weight_kg', 'teu'])
    for d, (a, b, c) in rows: wr.writerow([f'{d[6:]}-{d[3:5]}', a, b, c])
