"""Per-period extraction for the Flowserve model -> data/<period>.json (FY2006-FY2025 annual, Q1-13 ... Q3-26 quarterly).

Sources (SEC EDGAR, CIK 30625): XBRL company facts (face statements, as first filed), Forms 10-K / 10-Q (MD&A segment tables,
revenue disaggregation note), Form 8-K Ex. 99.1 earnings releases (non-GAAP reconciliations, backlog, organic growth).
Run: FLS_SRC=<downloads> python3 extract.py   (see README.md)."""
import os, json, glob, re
import xbrl, statements, mdna, parse_release
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'data')
EDGAR = 'https://www.sec.gov/Archives/edgar/data/30625/'
FIL = {}
for o in json.load(open(os.path.join(xbrl.S, 'filings.json'))): FIL[o['acc']] = o

def url_of(path):
    b = os.path.basename(path); acc = b.split('_')[2]; o = FIL.get(acc)
    doc = b.split('_', 3)[3].rsplit('.', 1)[0] + '.htm'
    return f"{EDGAR}{acc.replace('-', '')}/{doc}"
def url_acc(acc):
    o = FIL.get(acc)
    return f"{EDGAR}{acc.replace('-', '')}/{o['primary']}" if o else f"{EDGAR}{acc.replace('-', '')}/"

def r3(x): return None if x is None else round(x, 3)
def sub(a, b):
    """a - b per key (flows): used for Q4 = FY - nine months."""
    return {k: r3(a[k] - b[k]) for k in a if k in b and a[k] is not None and b[k] is not None}

# ---------------------------------------------------------------- non-GAAP tables from all releases (first publication wins)
NG, NGSRC, KEY = {}, {}, {}
for f in parse_release.releases():
    r = parse_release.parse(f)
    date = os.path.basename(f)[:10]
    KEY[date] = (r.pop('_key'), f)
    for per, t in r.items():
        if per not in NG:
            NG[per] = t; NGSRC[per] = f
        else:
            for k in ('seg_adj', 'seg_rep', 'seg_items'):
                if k in t and k not in NG[per]: NG[per][k] = t[k]

for f in parse_release.releases():
    if os.path.basename(f)[:10] in ('2021-05-03', '2021-08-05', '2021-10-27', '2022-02-23'):
        r = parse_release.parse(f)
        for per in ((3, 2020, 1), (3, 2020, 2), (3, 2020, 3), (3, 2020, 4), (12, 2020, 4)):
            if per in r: NG[per] = r[per]; NGSRC[per] = f

def release_for(year, q):
    """the release that first reported quarter q of year (None if not furnished on Form 8-K)."""
    lo = {1: f'{year}-04-15', 2: f'{year}-07-15', 3: f'{year}-10-15', 4: f'{year + 1}-01-25'}[q]
    hi = {1: f'{year}-05-20', 2: f'{year}-08-20', 3: f'{year}-11-20', 4: f'{year + 1}-03-10'}[q]
    c = [d for d in KEY if lo <= d <= hi and KEY[d][0].get('backlog_rows')]
    return c[0] if c else None

def ngaap(months, year, q):
    t = NG.get((months, year, q))
    if not t or 'adj_oi' not in t: return None, None
    d = {'layout': t['layout'], 'adj_oi': r3(t['adj_oi']), 'rep_oi': r3(t['rep_oi']), 'adj_ni': r3(t.get('adj_ni')), 'adj_eps': t.get('adj_eps'),
         'rep_eps': t.get('rep_eps'), 'adj_gp': r3(t.get('adj_gp')), 'adj_tax': r3(t.get('adj_tax')), 'items': {k: r3(v) for k, v in t['items'].items()},
         'labels': t.get('labels', [])}
    if t['layout'] == 'A':
        d['below'] = r3(t.get('adj_below', 0.0) - t.get('rep_below', 0.0))      # adjustment to interest & other expense, net (below operating income)
        if 'adj_sh' in t: d['adj_sh'] = r3(t['adj_sh'])
    else:
        d['below'] = r3(t.get('btl', 0.0))
    for k in ('seg_adj', 'seg_rep'):
        if k in t: d[k] = {s: r3(v) for s, v in t[k].items()}
    src = NGSRC[(months, year, q)]
    d['source_release'] = os.path.basename(src)[:10]
    return d, url_of(src)

def key_figs(year, q, rec, notes, srcs):
    """backlog (segment and consolidated), OE / aftermarket bookings and organic growth from the quarter's own release."""
    d = release_for(year, q)
    if not d: return
    k, f = KEY[d]; srcs.append(url_of(f))
    order = mdna.seg_order(year)
    for row in k.get('backlog_rows', []):
        if len(row) == len(order) and all(v > 100 for v in row):
            for s, v in zip(order, row): rec['seg'].setdefault(s, {})['backlog'] = v
        elif len(row) in (3, 6) and row[0] > 1500: rec['cons']['backlog'] = row[0]
    sa = k.get('seg_adj_row')
    if sa and 'seg_adj' not in (rec.get('ngaap') or {}) and rec.get('ngaap'):
        n = len(order)
        if len(sa) == 2 * n: rec['ngaap']['seg_adj'] = {s: sa[2 * i] for i, s in enumerate(order)}; rec['ngaap']['seg_adj_ytd'] = {s: sa[2 * i + 1] for i, s in enumerate(order)}
        elif len(sa) == n: rec['ngaap']['seg_adj'] = {s: sa[i] for i, s in enumerate(order)}
        rec['ngaap']['seg_adj_rounded'] = True
    for lab, key in (('Original Equipment Bookings', 'book_oe'), ('Aftermarket Bookings', 'book_am')):
        if lab in k and k[lab]: rec['cons'][key] = k[lab][0]
    for lab, key in (('Organic Sales', 'organic_sales_pct'), ('Organic Bookings', 'organic_book_pct')):
        v = k.get(lab) or k.get(lab + ' 5')
        if v: rec['cons'][key] = v[0]

def build_quarter(year, q):
    per = f'Q{q}-{str(year)[2:]}'
    notes, srcs = [], []
    rec = {'period': per, 'year': year, 'quarter': q, 'seg': {}, 'cons': {}}
    if q < 4:
        st = statements.xbrl_period(year, q)
        rec['is'], rec['cf'], rec['bs'] = st['is'], st['cf'], st['bs']; rec['ytd_months'] = 3 * q
        srcs += [url_acc(a) for _, _, a in sorted(st['src']) if a]
        rec['filed'] = min(d for _, d, _ in st['src'])
        if year == 2020:
            p = mdna.filing(2021, q); m = mdna.parse(p, year, q, col=1)
            notes.append('2020 on the revised basis (prior-period revisions recorded in Q3-2020 and in 2021): statements and segment data from the 2021 Form 10-Q comparatives, non-GAAP measures from the 2021 release comparatives; quarter-end balance sheet as originally reported.')
        elif year == 2016:
            p = sorted(glob.glob(os.path.join(xbrl.S, 'txt', '2017-08-11_10-QA_*.txt')))[0] if q == 1 else mdna.filing(2017, q)
            m = mdna.parse(p, year, q, col=1)
            notes.append('2016 on the revised basis: statements from the 2017 Form 10-Q comparatives (Q1: Form 10-Q/A of 11-Aug-2017); quarter-end balance sheet as originally reported.')
        else:
            p = mdna.filing(year, q); m = mdna.parse(p, year, q)
        srcs.append(url_of(p))
        rec['seg'] = m['seg']; rec['cons'].update(m['cons'])
        if 'oeam' in m: rec['oeam'] = {k: r3(v) for k, v in m['oeam'].items()}
        rec['_ytd'] = {'seg': m['ytd']['seg'], 'cons': m['ytd']['cons'], 'oeam': m.get('oeam_ytd')}
        if 'backlog_txt' in m and m['backlog_txt'][1] == 'million': rec['cons']['backlog'] = m['backlog_txt'][0]
        if (year, q) == (2017, 1): notes.append('Q1-2017 statements from the Form 10-Q/A of 11-Aug-2017 (revised quarter; base of the 2017 year-to-date figures).')
    else:
        fy = statements.xbrl_period(year); m9 = statements.xbrl_period(year, 3)
        y9 = {}
        win = statements.revised_window(year, 3)
        win4 = statements.revised_window(year, None)
        for k, tags in list(statements.IS_TAGS.items()) + list(statements.SH_TAGS.items()):
            v = xbrl.first_of(tags, year, 'YTD', 3, skip0=(k == 'rev'), window=win)
            if v is not None: y9[k] = round(v[0] / 1e6, 3)
        isq = sub({k: v for k, v in fy['is'].items() if k not in ('eps_b', 'eps_d', 'sh_b', 'sh_d')}, y9)
        for k in ('sh_b', 'sh_d'):
            if k in fy['is'] and k in y9: isq[k] = r3(4 * fy['is'][k] - 3 * y9[k])
        for k, tag in (('eps_b', 'EarningsPerShareBasic'), ('eps_d', 'EarningsPerShareDiluted')):
            v = xbrl.value(tag, year, 'Q', 4, exact=False, window=win4)
            if v: isq[k] = v[0]
        rec['is'] = isq; rec['bs'] = fy['bs']; rec['cf'] = fy['cf']; rec['ytd_months'] = 12
        srcs += [url_acc(a) for _, _, a in sorted(fy['src'] | m9['src']) if a]
        rec['filed'] = min(d for f_, d, _ in fy['src'] if f_.startswith('10-K'))
        if year == 2020: p = mdna.filing(2021, None); mk = mdna.parse(p, year, None, col=1)
        else: p = mdna.filing(year, None); mk = mdna.parse(p, year, None)
        srcs.append(url_of(p))
        p3 = mdna.filing(year + 1 if year in (2016, 2020) else year, 3); m3 = mdna.parse(p3, year, 3, col=1 if year in (2016, 2020) else 0)
        for s, v in mk['seg'].items():
            if s in m3['ytd']['seg']:
                rec['seg'][s] = sub({k: x for k, x in v.items() if k != 'backlog'}, m3['ytd']['seg'][s])
                if 'backlog' in v: rec['seg'][s]['backlog'] = v['backlog']
        if 'book' in mk['cons'] and 'book' in m3['ytd']['cons']: rec['cons']['book'] = r3(mk['cons']['book'] - m3['ytd']['cons']['book'])
        if 'backlog' in mk['cons']: rec['cons']['backlog'] = mk['cons']['backlog']
        if 'oeam' in mk and m3.get('oeam_ytd'): rec['oeam'] = sub(mk['oeam'], m3['oeam_ytd'])
        notes.append('Q4 income statement, segment data and bookings = fiscal year (Form 10-K) less nine months (Q3 Form 10-Q, as first filed); weighted shares = 4 x FY - 3 x nine-month average; EPS from the 10-K quarterly data where tagged.')
    ng, u = ngaap(3, year, q)
    if ng: rec['ngaap'] = ng; srcs.append(u)
    key_figs(year, q, rec, notes, srcs)
    rec['sources'] = sorted(set(srcs)); rec['notes'] = notes
    return per, rec

def build_year(year):
    notes, srcs = [], []
    rec = {'period': str(year), 'year': year, 'seg': {}, 'cons': {}, 'ytd_months': 12}
    if year <= 2008:
        st = statements.text_year(year)
        notes.append('Statements from the FY2008 Form 10-K three-year statements (balance sheet at 31-Dec-2006 from the FY2007 Form 10-K); costs shown as negatives in the filing are stored positive.')
        for k in ('cogs', 'sga', 'int_exp', 'tax'):
            if k in st['is']: st['is'][k] = abs(st['is'][k])
        srcs += [url_acc(a) for _, _, a in st['src']]
        rec['filed'] = f'{year + 1}-02-28'
    else:
        st = statements.xbrl_period(year)
        srcs += [url_acc(a) for _, _, a in sorted(st['src']) if a]
        rec['filed'] = min(d for f_, d, _ in st['src'] if f_.startswith('10-K'))
    rec['is'], rec['cf'], rec['bs'] = st['is'], st['cf'], st['bs']
    if year == 2020: p = mdna.filing(2021, None); m = mdna.parse(p, year, None, col=1)
    else: p = mdna.filing(year, None); m = mdna.parse(p, year, None, col=(2008 - year if year in (2006, 2007) else 0))
    srcs.append(url_of(p))
    rec['seg'] = m['seg']; rec['cons'].update(m['cons'])
    if 'oeam' in m: rec['oeam'] = {k: r3(v) for k, v in m['oeam'].items()}
    ng, u = ngaap(12, year, 4)
    if ng: rec['ngaap'] = ng; srcs.append(u)
    d = release_for(year, 4)
    if d:
        k, f = KEY[d]; order = mdna.seg_order(year); sa = k.get('seg_adj_row')
        if ng and sa and 'seg_adj' not in ng and len(sa) == 2 * len(order):
            ng['seg_adj'] = {s: sa[2 * i + 1] for i, s in enumerate(order)}; ng['seg_adj_rounded'] = True
        for lab, key in (('Original Equipment Bookings', 'book_oe'), ('Aftermarket Bookings', 'book_am')):
            if lab in k and len(k[lab]) >= 4: rec['cons'][key] = k[lab][3]
    # values as re-presented in filings of the following 18 months (10-K/A, next 10-K): memo only
    rs = {}
    for key, tags in (('rev', statements.REV), ('oi', ['OperatingIncomeLoss']), ('ni', ['NetIncomeLoss']), ('eps_d', ['EarningsPerShareDiluted'])):
        if year < 2009: break
        a = xbrl.first_of(tags, year, 'FY', None, pick='first', skip0=True)
        b = xbrl.first_of(tags, year, 'FY', None, pick='last', skip0=True, window=(f'{year + 1}-06-01', f'{year + 2}-12-31'))
        if a and b and abs(a[0] - b[0]) > 1e-9: rs[key] = b[0] if key == 'eps_d' else r3(b[0] / 1e6)
    if rs and year not in (2016, 2020): rec['restated'] = rs; notes.append('Re-presented in a later filing (memo; the model keeps the originally reported figures for this year).')
    if year in (2016, 2020):
        notes.append('FY2016 on the revised basis of the Form 10-K/A of 11-Aug-2017 (the first published adjusted measures for 2016 are reconciled from the revised figures).' if year == 2016 else 'FY2020 on the revised basis presented in the FY2021 Form 10-K (prior-period revisions of Q3-2020 and 2021).')
        o = {}
        for key, tags in (('rev', statements.REV), ('oi', ['OperatingIncomeLoss']), ('ni', ['NetIncomeLoss']), ('eps_d', ['EarningsPerShareDiluted'])):
            a = xbrl.first_of(tags, year, 'FY', None, skip0=True)
            if a: o[key] = a[0] if key == 'eps_d' else r3(a[0] / 1e6)
        rec['original'] = o
    rec['sources'] = sorted(set(srcs)); rec['notes'] = notes
    return str(year), rec

def main():
    os.makedirs(OUT, exist_ok=True)
    n = 0
    for y in range(2006, 2026):
        per, rec = build_year(y); json.dump(rec, open(os.path.join(OUT, per + '.json'), 'w'), indent=1); n += 1
    for y in range(2013, 2027):
        for q in (1, 2, 3, 4):
            if y == 2026 and q == 4: continue
            per, rec = build_quarter(y, q); rec.pop('_ytd', None)
            json.dump(rec, open(os.path.join(OUT, per + '.json'), 'w'), indent=1); n += 1
    xbrl.dump_subset(xbrl.USED)
    print(n, 'periods written')

if __name__ == '__main__':
    main()
