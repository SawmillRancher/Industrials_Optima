"""Extract every Equifax earnings release (8-K Item 2.02, Ex. 99.1) into data/<period>.json.

One record per quarter (Q1-13 ... Q3-26) from the release's three-month tables and one per fiscal year (2006 ... 2025) from the
fourth-quarter release's twelve-month tables. Every value is stored with the label as printed, the table and the column, so the
source ledger (audit/make_ledger.py) is generated, not reconstructed. Nothing is mapped or derived here: normalize.py does that.

Record: {period, form, acc, url, doc, filed, tables: {kind: {col, title, rows: [[label, current, prior-year, rest...]]}}}
kinds: is, bs, cf (with 'months'), segrev (with 'npct' = number of % columns), segoi, segda, recA (adjusted EPS), recB (adjusted
EBITDA), recC (segment adjusted EBITDA: 'cur' and 'py' tables with 'cols'), recast (re-presented segment history), guid.
Run: EFX_SRC=<dir with filings.json and txt/> python3 extract.py
"""
import json, os, re, sys
from parse_release import parse

S = os.environ.get('EFX_SRC', '/tmp/efx_src')
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data')
MONTHS = {'march': 1, 'june': 2, 'september': 3, 'december': 4}


def classify(t):
    labs = [r[0].lower() for r in t['rows']]
    j = ' || '.join(labs)
    n = max((len(r[1]) for r in t['rows']), default=0)
    if any('(revised)' in l for l in labs): return 'recast'
    if 'total assets' in j or 'total current assets' in j or 'retained earnings' in j or 'total current liabilities' in j: return 'bs'
    if 'cash provided by operating activities' in j or 'operating activities' in j and 'capital expenditures' in j: return 'cf'
    if any(l.startswith('operating revenue') for l in labs) and 'for income taxes' in j and 'total operating expenses' in j: return 'is'
    if 'total operating revenue' in j or ('total international' in j and ('total workforce solutions' in j or 'talx' in j)): return 'segrev'
    if 'total operating income' in j and 'general corporate expense' in j: return 'segoi'
    if 'total depreciation and amortization' in j: return 'segda'
    if any(re.match(r'adjusted ebitda$', l) for l in labs) and any(l.startswith('operating income') for l in labs) and n >= 4: return 'recC'
    if any(l.startswith('adjusted ebitda') for l in labs) and any(l.startswith('income taxes') or l.startswith('provision for income taxes') for l in labs): return 'recB'
    if labs and labs[0].startswith('net income') and (any(('diluted eps' in l and 'adjusted' in l) or l.startswith('adjusted eps') for l in labs)
                                                      or (any(l.startswith('tax impact of adjustments') for l in labs) and '' in labs)): return 'recA'
    if any(l.startswith('adjusted earnings per share') for l in labs) or 'reported revenue growth' in j: return 'guid'
    return None


def qend(head):
    h = ' '.join(head).lower()
    for m, q in MONTHS.items():
        if m in h:
            yrs = re.findall(r'\b(?:19|20)\d\d\b', h)
            return q, (max(int(y) for y in yrs) if yrs else None)
    return None, None


def rows(t, npy=1):
    out = []
    for lab, v in t['rows']:
        out.append([lab] + v)                 # heading rows (no values) are kept: they delimit the per-share blocks
    return out


def colname(t):
    return re.sub(r'\s+', ' ', ' '.join(x for x in t['head'][-4:] if x and len(x) < 160)).strip()


def build(o, doc, text):
    tabs = parse(text)
    for t in tabs:
        t['k'] = classify(t)
    ist = [t for t in tabs if t['k'] == 'is']
    if not ist:
        return {}
    q = yr = None
    for t in ist:
        if t['period'] == 'Q':
            q, yr = qend(t['head'])
    if q is None:
        q, yr = qend(ist[0]['head'])
    if yr is None:
        yr = int(o['date'][:4]) - (1 if q == 4 else 0)
    n = o['acc'].replace('-', '')
    src = dict(form='8-K', acc=o['acc'], filed=o['date'], doc=doc, url=f"https://www.sec.gov/Archives/edgar/data/33185/{n}/{doc}")
    recs = {}

    def rec(p):
        return recs.setdefault(p, dict(period=p, **src, tables={}))

    def put(p, k, t, **extra):
        d = dict(col=colname(t), title=t['title'][:600], rows=rows(t), **extra)
        tb = rec(p)['tables']
        if k in tb and k not in ('recast',):
            if k == 'bs':                       # the equity part of a balance sheet split by a wrapped label
                tb[k]['rows'] += d['rows']
            elif k in ('segrev',) and not any(r[0].lower().startswith('total operating revenue') for r in tb[k]['rows']):
                tb[k]['rows'] += d['rows']
            return
        if k == 'recast':
            tb.setdefault(k, []).append(d)
        else:
            tb[k] = d

    PQ, PY = f'Q{q}-{str(yr)[2:]}', str(yr)
    for t in tabs:
        k, per = t['k'], t['period']
        if k is None:
            continue
        if k == 'bs':
            put(PQ, 'bs', t)
            if q == 4: put(PY, 'bs', t)
            continue
        if k == 'cf':
            months = {'Q': 3, 'YTD6': 6, 'YTD9': 9, 'FY': 12}.get(per, 3 * q)
            put(PQ, 'cf', t, months=months)
            if q == 4 and months == 12: put(PY, 'cf', t, months=12)
            continue
        if k == 'recast':
            put(PQ, 'recast', t)
            continue
        if k == 'guid':
            put(PQ, 'guid', t)
            continue
        target = PY if per == 'FY' else PQ if per == 'Q' else None
        if target is None:
            if k == 'recC':
                target = PQ
            else:
                continue
        if per == 'FY' and q != 4:
            continue
        if k == 'segrev':
            hd = ' '.join(t['head'])
            # basis: 'gaap' (operating revenue in the first column), 'gaap+adj' (reconciliation table: GAAP first, then the
            # adjustment and adjusted revenue) or 'adjusted' (only adjusted revenue shown; normalize.py restores GAAP)
            basis = 'gaap+adj' if 'Adjustments' in hd else 'adjusted' if re.search(r'Adjusted (operating )?revenue', hd) else 'gaap'
            tb = rec(target)['tables']
            if 'segrev' in tb and tb['segrev']['basis'] == 'adjusted' and basis != 'adjusted':
                del tb['segrev']
            put(target, k, t, npct=len(re.findall(r'%\s*Change', hd)), basis=basis)
        elif k == 'recC':
            hd = ' '.join(t['head'])
            y = re.findall(r'\b(?:19|20)\d\d\b', hd)
            which = 'py' if (y and int(y[-1]) == yr - 1) else 'cur'
            cols = [c.strip() for c in t['head'][-1].split(' | ')] if t['head'] else []
            tb = rec(target)['tables'].setdefault('recC', {})
            if which not in tb:
                tb[which] = dict(col=colname(t), title=t['title'][:600], cols=cols, rows=rows(t))
        else:
            put(target, k, t)
    return recs


def main():
    os.makedirs(OUT, exist_ok=True)
    fl = json.load(open(os.path.join(S, 'filings.json')))
    done = {}
    for o in fl:
        if o['form'] != '8-K' or '2.02' not in o['items']:
            continue
        for doc in o['files']:
            if doc == o['primary']:
                continue
            p = os.path.join(S, 'txt', f"{o['date']}_8-K_{o['acc']}_{doc.rsplit('.', 1)[0]}.txt")
            if not os.path.exists(p):
                continue
            for per, r in build(o, doc, open(p).read()).items():
                if 'is' not in r['tables'] or (per.startswith('Q') and int(per[-2:]) < 13):
                    continue
                if per in done:
                    print('duplicate', per, o['date'], 'kept', done[per]); continue
                done[per] = o['date']
                json.dump(r, open(os.path.join(OUT, per + '.json'), 'w'), indent=0, ensure_ascii=False)
    want = [str(y) for y in range(2006, 2026)] + [f'Q{q}-{str(y)[2:]}' for y in range(2013, 2027) for q in (1, 2, 3, 4) if (y, q) != (2026, 4)]
    print(len(done), 'records; missing:', [p for p in want if p not in done], '; extra:', sorted(p for p in done if p not in want))
    for p in want:
        if p in done:
            t = json.load(open(os.path.join(OUT, p + '.json')))['tables']
            miss = [k for k in ('is', 'bs', 'cf', 'segrev') if k not in t]
            if miss: print(p, 'no', miss, '| has', sorted(t))


if __name__ == '__main__':
    main()
