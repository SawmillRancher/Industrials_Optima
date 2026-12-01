"""Flowserve MD&A segment tables (Forms 10-Q / 10-K): bookings, sales, gross profit, SG&A, segment operating income and backlog,
consolidated and by segment, as presented in each filing (current-period column); original equipment / aftermarket sales by
segment from the revenue note (2018+); consolidated backlog from the MD&A text of the 10-Qs."""
import re, os, glob
from statements import num
import xbrl
S = xbrl.S
ROWS = [('book', r'^Bookings$'), ('sales', r'^Sales$'), ('gp', r'^Gross profit$'), ('sga', r'^SG&A$'), ('gain', r'^(Gain|Loss|\(Gain\) loss|Gain \(loss\)|\(Loss\) gain) on sale of business'),
        ('oi', r'^Segment operating (income|loss|\(loss\) income|income \(loss\))$'), ('oi2', r'^Operating (income|loss|\(loss\) income|income \(loss\))$'),
        ('backlog', r'^Backlog \(at period end\)$')]

def blocks(path):
    L = [l.strip() for l in open(path, encoding='utf-8', errors='ignore').read().split('\n') if l.strip()]
    out = []
    for i, l in enumerate(L):
        if not re.match(r'^Bookings( — continuing operations)? \|', l): continue
        hdr = ''
        for j in range(i - 1, max(0, i - 5), -1):
            if 'Months Ended' in L[j]: hdr = L[j]; break
        b = {'hdr': hdr, 'line': i}
        for k in range(i, min(len(L), i + 14)):
            if '|' not in L[k]:
                if k > i: break
                continue
            cells = [c.strip() for c in L[k].split('|')]
            lab = cells[0].replace(' — continuing operations', '')
            for key, pat in ROWS:
                if re.match(pat, lab) and key not in b:
                    vals = [num(c) for c in cells[1:]]; vals = [v for v in vals if v is not None]
                    if vals: b[key] = vals
        if 'oi2' in b and 'oi' not in b: b['oi'] = b.pop('oi2')
        out.append(b)
    return out, L

def seg_order(year):
    return ['FPD', 'FCD', 'FSD'] if year <= 2009 else ['EPD', 'IPD', 'FCD'] if year <= 2018 else ['FPD', 'FCD']

def parse(path, year, q, col=0):
    """q None -> 10-K. Returns {'cons': {...}, 'seg': {name: {...}}, 'ytd': {...same for year-to-date...}, 'backlog': float|None, 'oeam': {...}}"""
    bl, L = blocks(path)
    res = {'cons': {}, 'seg': {}, 'ytd': {'cons': {}, 'seg': {}}}
    order = seg_order(year)
    segb = [b for b in bl if 'gp' in b]
    conb = [b for b in bl if 'gp' not in b and 'oi' not in b]
    def take(b, col=col): return {k: v[col] for k, v in b.items() if isinstance(v, list) and len(v) > col}
    if q is None:
        if conb: res['cons'] = take(conb[0])
        for name, b in zip(order, segb[:len(order)]): res['seg'][name] = take(b)
    else:
        three = [b for b in segb if 'Three' in b['hdr']]; ytd = [b for b in segb if 'Three' not in b['hdr'] and b['hdr']]
        for name, b in zip(order, three[:len(order)]): res['seg'][name] = take(b)
        for name, b in zip(order, ytd[:len(order)]): res['ytd']['seg'][name] = take(b)
        c3 = [b for b in conb if 'Three' in b['hdr']]; cy = [b for b in conb if 'Three' not in b['hdr'] and b['hdr']]
        if c3: res['cons'] = take(c3[0])
        if cy: res['ytd']['cons'] = take(cy[0])
        if q == 1:
            res['ytd'] = {'cons': dict(res['cons']), 'seg': {k: dict(v) for k, v in res['seg'].items()}}
        txt = ' '.join(L)
        m = re.search(r'Backlog of \$\s*([\d,\.]+)\s*(million|billion)\s*at\s*(March 31|June 30|September 30)', txt)
        if m: res['backlog_txt'] = (float(m.group(1).replace(',', '')) * (1000 if m.group(2) == 'billion' else 1), m.group(2))
    # OE / aftermarket by segment (revenue note, 2018+): rows 'Original Equipment | FPD | FCD | Total'
    oe = [l for l in L if re.match(r'^Original Equipment \|', l)]; am = [l for l in L if re.match(r'^Aftermarket \|', l)]
    def three(l):
        v = [num(c) for c in l.split('|')[1:]]; v = [x for x in v if x is not None]
        return v if len(v) == 3 else None
    oe = [three(l) for l in oe if three(l)]; am = [three(l) for l in am if three(l)]
    if oe and am and len(oe) > col:
        res['oeam'] = {'FPD_oe': oe[col][0] / 1000, 'FCD_oe': oe[col][1] / 1000, 'FPD_am': am[col][0] / 1000, 'FCD_am': am[col][1] / 1000}
        if q and q > 1 and len(oe) >= 3 + col:
            res['oeam_ytd'] = {'FPD_oe': oe[2 + col][0] / 1000, 'FCD_oe': oe[2 + col][1] / 1000, 'FPD_am': am[2 + col][0] / 1000, 'FCD_am': am[2 + col][1] / 1000}
        elif q == 1: res['oeam_ytd'] = dict(res['oeam'])
    return res

def filing(year, q):
    """path of the 10-Q (q=1..3) or 10-K (q=None) for the period."""
    if year == 2016 and q is None: pat = '2017-08-11_10-KA_*.txt'
    elif year in (2006, 2007) and q is None: pat = '2009-02-*_10-K_*.txt'
    elif q is None: pat = f'{year + 1}-0[23]-*_10-K_*.txt'
    else: pat = f'{year}-{ {1: "0[45]", 2: "0[78]", 3: "1[01]"}[q]}-*_10-Q_*.txt'
    c = sorted(glob.glob(os.path.join(S, 'txt', pat)))
    c = [p for p in c if os.path.getsize(p) > 100000]
    return c[0] if c else None

if __name__ == '__main__':
    import json
    for y, q in [(2008, None), (2010, None), (2013, 1), (2016, 3), (2018, 2), (2019, 2), (2022, None), (2026, 3), (2025, None)]:
        p = filing(y, q); r = parse(p, y, q)
        print(y, q, os.path.basename(p)[:18], json.dumps(r)[:900])
