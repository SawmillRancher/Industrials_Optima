"""Per-release extraction of the ESCO earnings releases (8-K Item 2.02, Ex. 99.1; HTML from FY2010) into period records.

For every release: income statement (three-month and, in Q4 releases, twelve-month columns), segment net sales and EBIT (GAAP
and "as adjusted"), EBITDA reconciliation (GAAP and as adjusted D&A), adjusted EPS, balance sheet, year-to-date cash flow and
backlog / entered orders by segment. Both the current and the prior-year column are kept, so normalize.py can apply the basis
policy (prior-year comparatives restated in the following year's release replace the original figures - discontinued operations
and segment recasts). Values in USD millions (thousands / 1,000), per-share in dollars, shares in millions.

Usage: python3 extract.py  -> data/_releases.json (raw per-release records) ; data/<period>.json written by normalize.py --write.
"""
import json, os, re, glob, datetime as dt
from parse_release import parse

S = os.environ.get('ESE_SRC', '/tmp/ese_src')
HERE = os.path.dirname(os.path.abspath(__file__))
CIK = '866706'

def url(acc, doc): return f'https://www.sec.gov/Archives/edgar/data/{CIK}/{acc.replace("-", "")}/{doc}'

SEGN = [('ad', r'^(aerospace ?& ?defense|aerospace and defense|a&d|filtration)'), ('usg', r'^(utility solutions|usg|communications)'),
        ('test', r'^test'), ('tp', r'^technical packaging')]
def segkey(lab):
    l = lab.lower().strip()
    for k, p in SEGN:
        if re.search(p, l): return k
    return None

def k(v): return None if v is None else round(v / 1000.0, 6)

# ------------------------------------------------------------------ income statement
def is_table(rows):
    """rows -> {'cur': {...}, 'py': {...}} (values as printed; thousands / per share)."""
    out = {'cur': {}, 'py': {}}
    ctx, pend, other = None, [], []
    for lab, vals in rows:
        l = lab.lower().strip()
        if 'comprehensive' in l: break
        if not vals:
            if l: pend.append(l)
            if re.search(r'as adjusted|adjusted basis', l): ctx = 'adj'
            elif re.search(r'diluted', l) and 'average' not in l: ctx = 'dil'
            elif re.search(r'^basic', l): ctx = 'basic'
            elif re.search(r'average common shares', l): ctx = 'shares'
            continue
        if pend and (lab.strip()[:1].islower() or l.startswith(('and ', '(', 'net of', 'tax ', 'benefit', 'expense', 'of tax'))) and not re.match(r'^(net|cost|selling|amort|interest|other|total|earn|income|diluted|basic|continuing|discontinued)', l):
            l = (' '.join(pend) + ' ' + l).strip()
        full = l
        pend = []
        c, p = vals[0], (vals[1] if len(vals) > 1 else None)
        def put(key):
            out['cur'][key] = c; out['py'][key] = p
        if re.match(r'^net sales', l): put('rev')
        elif re.match(r'^cost of sales', l): put('cogs')
        elif re.match(r'^(selling, general|sg&a)', l): put('sga')
        elif re.match(r'^amortization of intangible', l): put('amort')
        elif re.match(r'^interest (expense|\(income\)|income)', l): put('int_exp')
        elif re.match(r'^other .*(expense|income)', l): put('oth')
        elif re.match(r'^total costs and expenses', l): put('tot_costs')
        elif re.search(r'before income tax', l): put('ebt')
        elif re.match(r'^income tax', l) or re.match(r'^income taxes', l): put('tax')
        elif re.search(r'^(net )?(\(loss\) )?earnings (\(loss\) )?from continuing operations', l) or re.match(r'^\(loss\) earnings from continuing', l): put('cont')
        elif re.search(r'(net|total).*from discontinued operations', l) and not re.search(r'net of tax', l): put('disc')
        elif re.search(r'discontinued operations', l) and ctx not in ('dil', 'basic', 'adj'):
            other.append((full, c, p))
        elif re.match(r'^net (\(loss\) )?(earnings|loss)( \(loss\))?$', l) or re.match(r'^net (\(loss\) )?earnings', l) and ctx not in ('dil', 'basic', 'adj') and 'per share' not in l:
            if ctx == 'dil': put('eps_d')
            elif ctx == 'basic': put('eps_b')
            elif ctx == 'adj': put('adj_eps')
            elif 'ni' not in out['cur']: put('ni')
        elif re.match(r'^continuing operations', l):
            if ctx == 'adj': put('adj_eps')
            elif ctx == 'dil': put('eps_d_cont')
            elif ctx == 'basic': put('eps_b_cont')
        elif re.match(r'^discontinued operations', l):
            if ctx == 'dil': put('eps_d_disc')
        elif re.match(r'^(diluted eps|diluted|eps) ?[-–] ?gaap', l) or re.match(r'^gaap eps', l): put('eps_d_gaap')
        elif re.match(r'^(diluted eps|diluted|eps) ?[-–] ?as adjusted', l) or re.match(r'^adjusted eps', l): put('adj_eps')
        elif re.match(r'^diluted average common shares', l) or (ctx == 'shares' and re.match(r'^diluted', l)): put('sh_d')
        elif ctx == 'shares' and re.match(r'^basic', l): put('sh_b')
        elif re.match(r'^diluted$', l) and ctx == 'shares': put('sh_d')
        else:
            other.append((full, c, p))
    for side in ('cur', 'py'):
        o = out[side]
        for x in ('rev', 'cogs', 'sga', 'amort', 'int_exp', 'oth', 'tot_costs', 'ebt', 'tax', 'cont', 'disc', 'ni', 'sh_d', 'sh_b'):
            if o.get(x) is not None: o[x] = k(o[x])
        o['other_lines'] = [[lab, k(c if side == 'cur' else p)] for lab, c, p in other if (c if side == 'cur' else p) is not None]
    return out

# ------------------------------------------------------------------ segment table
def seg_table(tab):
    hdr = tab['header'].lower()
    adjfmt = 'adjust' in hdr
    out = {'cur': {'sales': {}, 'ebit': {}, 'ebit_adj': {}}, 'py': {'sales': {}, 'ebit': {}, 'ebit_adj': {}}}
    sec = None
    for lab, vals in tab['rows']:
        l = lab.lower().strip()
        if not vals:
            if re.match(r'^net\s+sales', l): sec = 'sales'
            elif re.match(r'^ebit', l): sec = 'ebit'
            continue
        if re.match(r'^net\s+sales', l) and vals: sec = 'sales'
        n = len(vals)
        if adjfmt:
            if n >= 6: g, a = vals[0:2], vals[4:6]
            elif n == 5: g, a = vals[0:2], vals[3:5]
            elif n == 4: g, a = vals[0:2], vals[2:4]
            elif n == 3: g, a = vals[0:2], [vals[2], None]
            elif n == 2: g, a = vals[0:2], [None, None]
            else: g, a = [vals[0], None], [None, None]
        else:
            g, a = (vals + [None])[0:2], [None, None]
        sk = segkey(l)
        def put(key, sub=None):
            for side, i in (('cur', 0), ('py', 1)):
                gv, av = k(g[i]), k(a[i])
                if sub:
                    if key in out[side][sub]: continue
                    out[side][sub][key] = gv
                    if adjfmt and sub == 'ebit' and av is not None: out[side]['ebit_adj'][key] = av
                else:
                    if key in out[side]: continue
                    out[side][key] = gv
                    if adjfmt and av is not None: out[side][key + '_adj'] = av
        if sk and sec in ('sales', 'ebit'): put(sk, sec)
        elif re.match(r'^totals?$', l): put('sales_tot')
        elif re.match(r'^corporate', l): put('corp')
        elif re.match(r'^consolidated ebit$', l): put('ebit_tot')
        elif re.match(r'^consolidated ebitda', l): put('ebitda_tot')
        elif re.match(r'^less: ?depr', l): put('dda')
        elif re.match(r'^less: ?interest', l): put('int')
        elif re.match(r'^(less|plus).*income tax', l): put('tax')
        elif re.search(r'before income tax', l): put('ebt')
        elif re.match(r'^net (\(loss\) )?earnings', l) or re.match(r'^continuing operations$', l): put('ni')
    return out

def ebitda_table(tab):
    """Column layouts: A = [GAAP cur, GAAP py, adj cur, adj py]; B (FY2017-18, Q1 FY19-22) = [GAAP cur, adj cur, GAAP py, adj py];
    3 values = one side without adjustments (the header's third period says which)."""
    hl = [h for h in tab.get('hlines', []) if re.search(r'\b(Q[1-4]|FY)\b', h)]
    last = hl[-1] if hl else ''
    cells = [c.strip() for c in last.split(' | ')]
    lay = 'B' if len(cells) > 1 and re.search(r'adj', cells[1], re.I) else 'A'
    pers = re.findall(r'(?:Q[1-4]|FY) ?\d{2,4}', ' '.join(hl))
    out = {'cur': {}, 'py': {}, 'layout': lay}
    for lab, vals in tab['rows']:
        l = lab.lower().strip()
        key = 'ebitda' if re.match(r'^consolidated ebitda', l) else 'dda' if re.match(r'^less: ?depr', l) else 'ebit' if re.match(r'^consolidated ebit$', l) \
            else 'int' if re.match(r'^less: ?interest', l) else 'tax' if re.search(r'income tax', l) else 'ni' if re.match(r'^net (\(loss\) )?earnings', l) else None
        if not key or not vals: continue
        n = len(vals)
        if n >= 4:
            gc, gp, ac, ap = (vals[0], vals[2], vals[1], vals[3]) if lay == 'B' else vals[:4]
        elif n == 3:
            p3 = pers[-1] if pers else ''
            if pers and p3.replace(' ', '') == pers[-3].replace(' ', ''): gc, gp, ac, ap = vals[0], vals[1], vals[2], None
            else: gc, gp, ac, ap = vals[0], vals[1], None, vals[2]
        elif n == 2 and re.search(r'as adjusted', ' '.join(tab.get('hlines', [])), re.I):     # Q2 FY17: [Q2 2017, Q2 2016 - As Adjusted]
            gc, gp, ac, ap = vals[0], None, None, vals[1]
        else:
            gc, gp, ac, ap = (vals + [None])[0], (vals + [None, None])[1], None, None
        out['cur'][key], out['cur'][key + '_adj'] = k(gc), k(ac)
        out['py'][key], out['py'][key + '_adj'] = k(gp), k(ap)
    return out

# ------------------------------------------------------------------ balance sheet
BSMAP = [('cash', r'^cash and cash equivalents'), ('ar', r'^accounts receivable'), ('ltc', r'^(costs and estimated earnings|long-term contracts|contract assets)'),
         ('inv', r'^inventories'), ('dta', r'^current portion of deferred tax assets'), ('oca', r'^other current assets'),
         ('hfs_ca', r'^(assets held for sale ?- ?current|assets of discontinued operations ?- ?current|current assets from discontinued|assets from discontinued operations - current)'),
         ('tca', r'^total current assets'), ('ppe', r'^property, plant'), ('intang', r'^intangible assets'), ('gw', r'^goodwill'), ('rou', r'^operating lease assets'),
         ('onca', r'^other assets$'), ('hfs_nca', r'^(assets held for sale ?- ?other|assets of discontinued operations ?- ?other|other assets from discontinued|assets from discontinued operations - other)'),
         ('std', r'^(short-term borrowings|current maturities)'), ('ap', r'^accounts payable'), ('defrev', r'^(current portion of deferred revenue|contract liabilities)'),
         ('taxpay', r'^current income tax payable'), ('ocl', r'^other current liabilities'),
         ('hfs_cl', r'^(liabilities held for sale ?- ?current|liabilities of discontinued operations ?- ?current|current liabilities from discontinued|liabilities from discontinued operations - current)'),
         ('tcl', r'^total current liabilities'), ('dtl', r'^deferred tax liabilities'), ('lease_ltl', r'^non-current operating lease'),
         ('oncl', r'^other liabilities'), ('ltd', r'^long-term debt'),
         ('hfs_ncl', r'^(liabilities held for sale ?- ?other|liabilities of discontinued operations ?- ?other|liabilities from discontinued operations - other)'),
         ('eq', r'^(total )?shareholders'), ('ta', r'^total assets'), ('tle', r'^total liabilities and'), ('ppe', r'^net property, plant')]
def bs_table(tab):
    out = {'cur': {}, 'pfy': {}}
    unl, pend, liab = [], '', False
    for lab, vals in tab['rows']:
        l = lab.lower().strip()
        if l.startswith('liabilities and'): liab = True
        if not vals:
            pend = l; continue
        if liab and re.match(r'^assets held for sale', l): l = 'liabilities' + l[6:]     # Q3 FY13 release labels the liabilities 'Assets held for sale'
        if pend and (l.startswith(('long-term contracts', 'of long-term debt', 'maturities'))): l = pend + ' ' + l
        pend = ''
        if not l:
            unl.append(vals); continue
        if re.match(r'^(land|buildings|machinery|construction in progress|less accumulated|years ended|\(dollars|common stock|additional paid|retained|accumulated other|less cost of|treasury)', l): continue
        for key, p in BSMAP:
            if re.search(p, l):
                out['cur'][key] = k(vals[0]); out['pfy'][key] = k(vals[1]) if len(vals) > 1 else None
                break
        else:
            out['cur'].setdefault('_other', []).append([l, k(vals[0])])
    if len(unl) >= 2 and out['cur'].get('ta') is None:
        out['cur']['ta'], out['pfy']['ta'] = k(unl[0][0]), k(unl[0][1]) if len(unl[0]) > 1 else None
        out['cur']['tle'], out['pfy']['tle'] = k(unl[1][0]), k(unl[1][1]) if len(unl[1]) > 1 else None
    return out

# ------------------------------------------------------------------ cash flow
CFMAP = [('ni', r'^net (\(loss\) )?(earnings|loss)'), ('disc_adj', r'^\(?(net )?(earnings|loss)\)?.*discontinued operations|^net (earnings|loss) from discontinued'),
         ('dda', r'^depreciation and amortization'), ('sbc', r'^stock compensation'), ('deftax', r'^effect of deferred taxes'),
         ('cfo_cont', r'^net cash .*operating activities ?[-–] ?continuing|^net cash provided by continuing operations'),
         ('cfo_disc', r'^net cash .*operating activities ?[-–]? ?(discontinued|disc ops)|^net cash provided by discontinued operations|^net cash used by discontinued operations'),
         ('cfo', r'^net cash .*operating activities$'),
         ('acq', r'^acquisition'), ('capex', r'^capital expenditures( ?[-—–] ?continuing operations)?$'), ('capex_disc', r'^capital expenditures ?[-—–] ?discontinued'), ('capsw', r'^additions to capitalized software'),
         ('cfi_cont', r'^net cash .*investing activities ?[-–] ?continuing'), ('cfi_disc', r'^net cash .*investing activities ?[-–] ?(discontinued|disc ops)'),
         ('cfi', r'^net cash .*investing activities$'),
         ('debt_in', r'^proceeds from (long-term debt|debt revolver)'), ('debt_out', r'^principal payments'), ('div', r'^dividends paid'),
         ('bb', r'^purchases of (common stock|shares) into treasury'), ('opt', r'^proceeds from exercise of stock options'),
         ('cff_cont', r'^net cash .*financing activities ?[-–] ?continuing'), ('cff_disc', r'^net cash .*financing activities ?[-–] ?(discontinued|disc ops)'),
         ('cff', r'^net cash .*financing activities$'), ('fx', r'^effect of exchange rate'),
         ('net', r'^net (increase|decrease|\(decrease\)|\(increase\)).*cash'), ('beg', r'beginning of'), ('end', r'end of (period|year)')]
def cf_table(tab):
    out = {'cur': {}, 'py': {}, 'lines': []}
    pend = ''
    for lab, vals in tab['rows']:
        l = lab.lower().strip()
        if not vals:
            pend = l; continue
        if pend and l and lab.strip()[:1].islower() and not re.match(r'^(net|cash|depreciation|stock|changes|effect|other|acquisition|capital|additions|proceeds|principal|dividends|purchases)', l): l = pend + ' ' + l
        pend = ''
        out['lines'].append([l, k(vals[0])])
        for key, p in CFMAP:
            if re.search(p, l):
                if key in out['cur'] and key not in ('ni',): key = key + '_2'
                if key == 'ni' and 'ni' in out['cur']: break
                out['cur'][key] = k(vals[0]); out['py'][key] = k(vals[1]) if len(vals) > 1 else None
                break
    return out

# ------------------------------------------------------------------ backlog
def bkl_table(tab):
    cols = [segkey(c) or ('tot' if c.lower().startswith('total') else None) for c in tab['title'].split(' | ')[1:]]
    out = {}
    for lab, vals in tab['rows']:
        l = lab.lower()
        key = 'beg' if l.startswith('beginning backlog') else 'orders' if l.startswith('entered orders') else 'sales' if l.startswith('sales') \
            else 'end' if l.startswith('ending backlog') else None
        if not key or len(vals) != len(cols): continue
        out[key] = {c: k(v) for c, v in zip(cols, vals) if c}
    return out

# ------------------------------------------------------------------ adjusted EPS (reconciliation tables)
def epsrec(text):
    """'EPS ... As Adjusted Basis – Q2 2014 | 0.36' -> {('Q', 2, 2014) | ('FY', None, 2014) | ('YTD', 2, 2014): value}"""
    out = {}
    for m in re.finditer(r'EPS[^|\n]*?As Adjusted Basis\s*[–-]\s*(YTD )?(Q[1-4]|FY)\s*(\d{4})\s*\|\s*\(?(\d+\.\d+)', text):
        ytd, per, yr, v = m.groups()
        kind = 'FY' if per == 'FY' else ('YTD' if ytd else 'Q')
        out[f'{kind}|{per}|{yr}'] = float(v) * (-1 if '(' in m.group(0).split('|')[-1] else 1)
    return out

def fyq_of_release(date, tabs):
    d = dt.date.fromisoformat(date)
    m = d.month
    q = {1: 1, 2: 1, 3: 2, 4: 2, 5: 2, 6: 3, 7: 3, 8: 3, 9: 4, 10: 4, 11: 4, 12: 4}[m]
    fy = d.year if m <= 12 and q != 4 else d.year
    return fy, q

def release_list():
    fl = json.load(open(os.path.join(S, 'filings.json')))
    out = []
    for x in fl:
        if '2.02' not in x['items'] or x['date'] < '2009-10-01': continue
        best = None
        for f in x['files']:
            if f == x['primary'] or re.search(r'transcript|ex-?(10|2|3|4)', f.lower()): continue
            t = glob.glob(f"{S}/txt/{x['date']}_8-K_{x['acc']}_{f.rsplit('.', 1)[0]}.txt")
            if not t: continue
            txt = open(t[0]).read()
            if re.search(r'Net Sales', txt, re.I) and any(tb['key'] == 'IS' and any(v for _, v in tb['rows']) for tb in parse(txt)):
                best = (f, t[0], txt)
        if best: out.append((x, best))
    return out

def extract_release(x, f, path, txt):
    tabs = parse(txt)
    fy, q = fyq_of_release(x['date'], tabs)
    rec = dict(date=x['date'], acc=x['acc'], doc=f, url=url(x['acc'], f), fy=fy, q=q, IS={}, SEG={}, EBITDA={}, CF=None, BS=None, BKL={})
    for tb in tabs:
        kind = tb['kind']
        if tb['key'] == 'IS' and kind and any(v for _, v in tb['rows']):
            if kind not in rec['IS']: rec['IS'][kind] = is_table(tb['rows'])
        elif tb['key'] == 'SEG' and kind:
            h = tb['header'].lower()
            ytd = re.search(r'(six|nine) months|year ended', h)
            if re.search(r'three months', h) and ytd and 'adjust' not in h:      # FY2010-13: 3M and YTD columns in one table
                kk = {'six': '6M', 'nine': '9M', 'year': '12M'}[ytd.group(1) if ytd.group(1) else 'year']
                t3 = dict(tb, rows=[(l, v[:2]) for l, v in tb['rows']]); ty = dict(tb, rows=[(l, v[2:4]) for l, v in tb['rows']])
                rec['SEG'].setdefault('3M', seg_table(t3)); rec['SEG'].setdefault(kk, seg_table(ty))
            elif kind not in rec['SEG'] and any(v for _, v in tb['rows']): rec['SEG'][kind] = seg_table(tb)
        elif tb['key'] == 'EBITDA' and kind:
            if kind not in rec['EBITDA']: rec['EBITDA'][kind] = ebitda_table(tb)
        elif tb['key'] == 'BS':
            b = bs_table(tb)
            if b['cur'].get('tca') is not None and rec['BS'] is None: rec['BS'] = b
        elif tb['key'] == 'CF':
            c = cf_table(tb)
            if c['cur'].get('end') is not None and rec['CF'] is None: c['kind'] = kind; rec['CF'] = c
        elif tb['key'] == 'BKL':
            kk = '12M' if re.search(r'\bFY\b|fiscal', tb['title']) and not re.search(r'Q[1-4]', tb['title']) else '3M'
            if kk not in rec['BKL']: rec['BKL'][kk] = bkl_table(tb)
    rec['EPSREC'] = epsrec(txt)
    m = re.search(r'cash\s+dividend\s+of\s+\$\s?(\d?\.\d+)\s+per\s+share', txt, re.I)
    rec['div_ps'] = float(m.group(1)) if m else None
    rec['DA_NOTE'] = [[float(a), float(b), per.lower()] for a, b, per in
                      re.findall(r'[Dd]epreciation and amortization expense was \$\s?([\d.]+) million and \$\s?([\d.]+) million for the (quarters?|three[- ]month|six[- ]month|nine[- ]month|years?|fiscal years?|twelve[- ]month)', txt)]
    rec['notes_text'] = ' '.join(re.findall(r'(?:Adjusted (?:EPS|net earnings|basis)[^.]{0,40}(?:excludes?|includes?)[^\n]{0,600})', txt))[:3000]
    rec['guidance'] = ' '.join(m for m in re.findall(r'(?:Business Outlook|Outlook)[^\n]*\n((?:.*\n){0,25})', txt))[:4000]
    return rec

def main():
    out = []
    for x, (f, path, txt) in release_list():
        out.append(extract_release(x, f, path, txt))
    json.dump(out, open(os.path.join(HERE, 'data', '_releases.json'), 'w'), indent=0)
    print(len(out), 'releases')
    return out


# ====================================================================== 10-K Exhibit 13 (FY2007-FY2013 annual reports)
def _col(rows, j):
    return [(l, v[j:j + 1]) for l, v in rows]

def seg_note(text):
    """10-K segment note: NET SALES / EBIT tables in USD millions (three fiscal years)."""
    out = {}
    lines = [l.strip() for l in text.split('\n')]
    for i, l in enumerate(lines):
        L2 = (l + ' ' + lines[i + 1]).upper() if l.upper() == 'DEPRECIATION AND' else l.upper()
        if L2 == 'DEPRECIATION AND AMORTIZATION' and l.upper() == 'DEPRECIATION AND': i += 1; l = 'DEPRECIATION AND AMORTIZATION'
        if L2 in ('NET SALES', 'EBIT', 'DEPRECIATION AND AMORTIZATION') and i + 2 < len(lines) and re.search(r'dollars in millions', lines[i + 1], re.I):
            key = {'NET SALES': 'sales', 'EBIT': 'ebit'}.get(L2, 'dda')
            if key in out: continue
            hdr = lines[i + 2]
            yrs = [int(y) for y in re.findall(r'\b(20\d\d)\b', hdr)]
            tab = {y: {} for y in yrs}
            for m in lines[i + 3:i + 16]:
                if '|' not in m: break
                lab, vals = __import__('parse_release').split_row(m)
                if len(vals) != len(yrs): continue
                sk = segkey(lab)
                kk = sk or ('corp' if re.search(r'corporate', lab, re.I) else 'tot' if re.search(r'consolidated (totals|ebit)', lab, re.I) else None)
                if kk:
                    for y, v in zip(yrs, vals): tab[y][kk] = v
            out[key] = tab
    return out

def extract_10k(path, fy):
    from parse_release import parse
    txt = open(path).read()
    tabs = parse(txt)
    rec = {'fy': fy, 'IS': {}, 'BS': None, 'CF': {}, 'SEG': seg_note(txt)}
    ist = [tb for tb in tabs if tb['key'] == 'IS' and sum(1 for _, v in tb['rows'] if v) > 10]
    if ist:
        rows = [(l, v) for l, v in ist[0]['rows'] if not re.match(r'^(years ended|\(dollars)', l.lower())]
        for j, y in enumerate((fy, fy - 1, fy - 2)):
            rec['IS'][y] = is_table(_col(rows, j) + [('', [])])['cur']
    rec['BS'] = bs_10k(tabs)
    for tb in tabs:
        if tb['key'] == 'CF' and not rec['CF']:
            rows = [(l, v) for l, v in tb['rows'] if not re.match(r'^(years ended|\(dollars)', l.lower())]
            if not any(re.match(r'^depreciation', l.lower()) for l, v in rows): continue
            for j, y in enumerate((fy, fy - 1, fy - 2)):
                c = cf_table(dict(tb, rows=_col(rows, j)))
                rec['CF'][y] = c['cur']
    return rec

def bs_10k(tabs):
    """10-K balance sheet: assets and liabilities on separate pages; detailed lines condensed to the release layout."""
    A = next((tb for tb in tabs if tb['key'] == 'BS' and any(re.match(r'^total current assets', l.lower()) for l, v in tb['rows'] if v)), None)
    Lb = next((tb for tb in tabs if tb['key'] == 'BS' and any(re.match(r'^total current liabilities', l.lower()) for l, v in tb['rows'] if v)), None)
    if not A or not Lb: return None
    out = {'cur': {}, 'pfy': {}}
    def put(key, vals, add=False):
        for side, i in (('cur', 0), ('pfy', 1)):
            v = k(vals[i]) if len(vals) > i else None
            if v is None: continue
            out[side][key] = (out[side].get(key) or 0.0) + v if add else v
    sec = 'ca'
    for lab, vals in A['rows']:
        l = lab.lower().strip()
        if len(vals) < 2 or re.search(r'years ended', l): continue
        if re.match(r'^cash and cash', l): put('cash', vals)
        elif re.match(r'^accounts receivable', l): put('ar', vals)
        elif re.match(r'^costs and estimated earnings|^contract assets', l): put('ltc', vals)
        elif re.match(r'^inventories', l): put('inv', vals)
        elif re.match(r'^total current assets', l): put('tca', vals); sec = 'nca'
        elif re.match(r'^net property', l): put('ppe', vals)
        elif re.match(r'^goodwill', l): put('gw', vals)
        elif re.match(r'^intangible assets', l): put('intang', vals)
        elif re.match(r'^total assets', l) or (l == '' and sec == 'nca' and out['cur'].get('gw') is not None): put('ta', vals)
        elif re.match(r'^(land|buildings|machinery|construction|less accumulated)', l) or l == '': continue
        elif sec == 'ca': put('oca', vals, True)
        else: put('onca', vals, True)
    sec = 'cl'
    for lab, vals in Lb['rows']:
        l = lab.lower().strip()
        if len(vals) < 2 or re.search(r'years ended', l): continue
        if re.match(r'^(short-term borrowings|current maturities)', l): put('std', vals)
        elif re.match(r'^accounts payable', l): put('ap', vals)
        elif re.match(r'^current portion of deferred revenue', l): put('defrev', vals)
        elif re.match(r'^total current liabilities', l): put('tcl', vals); sec = 'ncl'
        elif re.match(r'^long-term debt', l): put('ltd', vals)
        elif re.match(r'^deferred tax liabilities', l): put('dtl', vals)
        elif re.match(r'^total liabilities and', l) or (l == '' and sec == 'eq'): put('tle', vals)
        elif re.match(r'^total liabilities', l): put('tl', vals); sec = 'eqd'
        elif re.match(r'^total shareholders', l): put('eq', vals); sec = 'eq'
        elif sec == 'cl': put('ocl', vals, True)
        elif sec == 'ncl': put('oncl', vals, True)
    return out

def main_10k():
    fl = json.load(open(os.path.join(S, 'filings.json')))
    out = {}
    for x in fl:
        if not x['form'].startswith('10-K'): continue
        fy = int(x['date'][:4]) if x['date'][5:7] >= '10' else int(x['date'][:4]) - 1
        ex = [f for f in x['files'] if re.search(r'ex-?v?13|dex13', f.lower())]
        if not ex or fy < 2007 or fy > 2013: continue
        p = glob.glob(f"{S}/txt/{x['date']}_10-K_{x['acc']}_{ex[0].rsplit('.', 1)[0]}.txt")[0]
        r = extract_10k(p, fy)
        r.update(date=x['date'], acc=x['acc'], doc=ex[0], url=url(x['acc'], ex[0]))
        out[str(fy)] = r
    json.dump(out, open(os.path.join(HERE, 'data', '_10k.json'), 'w'), indent=0)
    print(len(out), '10-K annual reports')
    return out

if __name__ == '__main__':
    main()
    main_10k()
