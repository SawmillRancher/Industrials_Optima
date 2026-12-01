"""Per-period extraction from the Hexcel EDGAR sources into data/<period>.json (scripted; parse_release.py reads the tables).

Periods: quarters Q1/13 - Q3/26 from that quarter's own earnings release (three-month column); annual FY2007-FY2025 from the
fourth-quarter release (twelve-month column); FY2006 from the prior-year column of the Q4-2007 release (continuing-operations
basis, current two-segment structure - the Q4-2006 release still included the businesses sold in 2007 and the old segments).
USD millions as published (one decimal); per share in dollars; shares in millions. Nothing is estimated.
"""
import json, os, re, datetime as dt
import parse_release as P

S = os.environ.get('HXL_SRC', '/tmp/hxl_src')
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data')
ARCH = 'https://www.sec.gov/Archives/edgar/data/717605/'

def fyq_of_release(date):
    d = dt.date.fromisoformat(date)
    if d.month <= 3: return d.year - 1, 4
    if d.month <= 6: return d.year, 1
    if d.month <= 9: return d.year, 2
    return d.year, 3

def releases():
    fl = json.load(open(os.path.join(S, 'filings.json')))
    rel = {}
    for o in fl:
        if o['form'] != '8-K' or '2.02' not in o['items']: continue
        main, mx = None, None
        for w in o['files']:
            if w == o['primary']: continue
            t = os.path.join(S, 'txt', f"{o['date']}_8-K_{o['acc']}_{w.rsplit('.', 1)[0]}.txt")
            if not os.path.exists(t): continue
            txt = open(t).read()
            u = ARCH + o['acc'].replace('-', '') + '/' + w
            if len(txt) < 3500 and re.search(r'Net\s+Sales\s+by\s+', txt): mx = (txt, u)
            elif 15000 < len(txt) < 100000 and main is None:
                r = P.parse(txt)
                if 'is' in r and 'bs' in r: main = (r, u, txt)
        if main:
            k = fyq_of_release(o['date'])
            if k not in rel: rel[k] = dict(date=o['date'], r=main[0], url=main[1], txt=main[2], mx=mx)
    return rel

# ------------------------------------------------------------------ statements
def ext_is(rows, ci):
    o, st, lines = {}, 'pre', []
    eps_mode = None
    for lab, vals in rows:
        L = lab.lower()
        if L.startswith('basic net income') or L.startswith('basic net (loss)') or L.startswith('basic net loss'): eps_mode = 'b'
        if L.startswith('diluted net income') or L.startswith('diluted net (loss)') or L.startswith('diluted net loss'): eps_mode = 'd'
        if L.startswith('weighted'): eps_mode = 'sh'
        if not vals or ci >= len(vals): continue
        v = vals[ci]
        lines.append([lab, v])
        if L.startswith('% '): continue
        if eps_mode in ('b', 'd') and 'per common share' in L or (eps_mode in ('b', 'd') and L.startswith(('basic net', 'diluted net'))):
            o['eps_' + eps_mode] = v; continue
        if eps_mode in ('b', 'd') and L.startswith('continuing'): o['eps_' + eps_mode + '_cont'] = v; continue
        if eps_mode in ('b', 'd') and L.startswith('discontinued'): continue
        if eps_mode == 'sh':
            if L.startswith('basic'): o['sh_b'] = v
            elif L.startswith('diluted'): o['sh_d'] = v
            continue
        if L.startswith('net sales'): o['rev'] = v
        elif L.startswith('cost of sales'): o['cogs'] = v
        elif L.startswith('gross margin'): o['gp'] = v
        elif L.startswith('selling, general'): o['sga'] = v
        elif L.startswith('research and'): o['rd'] = v
        elif L.startswith('business consolidation'): o['bcr'] = v
        elif L.startswith('operating income') or L.startswith('operating (loss)') or L.startswith('operating loss'): o['op'] = v; st = 'post'
        elif st == 'pre' and L.startswith('other operating'): o['othop'] = v
        elif L.startswith('interest expense'): o['int'] = v
        elif re.match(r'^(income|\(loss\) income|loss|income \(loss\))( from continuing operations)? before income taxes', L): o['ebt'] = v; st = 'tax'
        elif st == 'post': o['nonop'] = o.get('nonop', 0.0) + v; o.setdefault('nonop_lab', []).append(lab)
        elif st == 'tax' and re.match(r'^(provision|income tax|benefit|\(benefit|\(provision)', L): o['tax'] = v
        elif L.startswith('equity in'): o['eq'] = v
        elif 'discontinued operations' in L and not L.startswith('income from continuing') and not L.startswith('income (loss) from continuing'):
            if 'before' not in L: o['disc'] = o.get('disc', 0.0) + v
        elif re.match(r'^net (income|loss|\(loss\) income|income \(loss\))$', L): o['ni'] = v
        elif L.startswith('net income from continuing'): o['ni_cont'] = v
    o['lines_raw'] = lines
    return o

BS_MAP = [('cash', r'^cash and cash'), ('ar', r'^accounts receivable'), ('inv', r'^inventories'), ('contract', r'^contract assets'),
          ('prepaid', r'^prepaid expenses'), ('tca', r'^total current assets'), ('ppe', r'^(net property|property, plant and equipment, net)'),
          ('gwi', r'^goodwill and other intangible'), ('aff', r'^investments? in affiliated'), ('dta', r'^deferred tax assets'), ('oth_a', r'^other assets'),
          ('ta', r'^total assets'), ('std', r'^(notes payable|short-term borrowings|current (maturities|portion))'), ('ap', r'^accounts payable'),
          ('acc_comp', r'^accrued compensation'), ('acc', r'^(other )?accrued liabilities'), ('tcl', r'^total current liabilities'),
          ('ltd', r'^long-term (notes payable|debt)'), ('retire', r'^retirement obligations'), ('oncl', r'^other non-current liabilities'),
          ('dtl', r'^deferred (income )?tax(es| liabilit)'), ('tl', r'^total liabilities$'), ('eq', r"^total stockholders'? ?equity"),
          ('tle', r'^total liabilities and stockholders'), ('re', r'^(retained earnings|accumulated deficit)'), ('apic', r'^additional paid-in'),
          ('aoci', r'^accumulated other comprehensive'), ('treas', r'^less ?-? ?treasury stock')]

def ext_bs(rows, ci, ncol):
    o, lines = {}, []
    for lab, vals in rows:
        L = lab.lower()
        m = re.search(r'([\d.]+) shares\s+issued', L)
        if m and 'common stock' in L and 'sh_issued' not in o:
            nums = re.findall(r'([\d.]+) shares(?:\s+issued)? at', L)
            first = re.search(r'authorized,\s*([\d.]+) shares', L)
            cand = [first.group(1)] + nums if first else nums
            cand = list(dict.fromkeys(cand))
            if len(cand) > ci: o['sh_issued'] = float(cand[ci].rstrip('.'))
        m = re.search(r'treasury stock, at cost,?\s*(.*)', L)
        if m:
            nums = re.findall(r'([\d.]+)\s+shares', m.group(1))
            if len(nums) > ci: o['sh_treasury'] = float(nums[ci].rstrip('.'))
        if len(vals) < ncol or not vals: continue
        v = vals[ci]; lines.append([lab, v])
        for k, pat in BS_MAP:
            if re.search(pat, L):
                if k not in o: o[k] = v
                break
    o['lines_raw'] = lines
    return o

CF_MAP = [('ni', r'^net (income|loss|\(loss\) income|income \(loss\))$'), ('ni_cont', r'^net income from continuing'), ('dda', r'^depreciation and amortization'),
          ('def', r'^deferred income taxes'), ('sbc', r'^(stock|share)-based compensation'), ('cfo', r'^net cash [a-z() ]*operating activities(?!, discontinued)'),
          ('capex', r'^capital expenditures'), ('cfi', r'^net cash (provided by|used for|used in|\(used for\)|provided by \(used (for|in)\)|used for \(provided by\)|\(used for\) provided by).*investing activities(?!, discontinued)'),
          ('cff', r'^net cash (provided by|used for|used in|\(used for\)|provided by \(used (for|in)\)|used for \(provided by\)|\(used for\) provided by|\(used in\) provided by).*financing activities'),
          ('fx', r'^effect of exchange'), ('net', r'^net (increase|decrease|\(decrease\)|change|\(increase\))'), ('beg', r'^cash and cash equivalents at beginning'),
          ('end', r'^cash and cash equivalents at end'), ('fcf', r'^free cash flow'), ('div', r'^dividends? paid'), ('stock', r'^activity under stock plans'),
          ('bb', r'^(stock repurchases?|repurchases? of (common )?stock|purchases? of (treasury|common) stock|repurchase of stock)'),
          ('capex_accr', r'^accrual basis additions')]

def ext_cf(rows, ci):
    o, lines = {}, []
    sect = 'op'
    for lab, vals in rows:
        L = lab.lower()
        if L.startswith('cash flows from investing'): sect = 'inv'
        if L.startswith('cash flows from financing'): sect = 'fin'
        if not vals or ci >= len(vals): continue
        v = vals[ci]; lines.append([lab, v])
        hit = False
        for k, pat in CF_MAP:
            if re.search(pat, L):
                if k not in o: o[k] = v
                hit = True; break
        if hit: continue
        if 'discontinued operations' in L and L.startswith('net cash'): o['disc'] = o.get('disc', 0.0) + v
        elif sect == 'inv' and re.search(r'acquisition|investments? in affiliated|business,? net of cash', L) and 'proceeds' not in L: o['acq'] = o.get('acq', 0.0) + v
        elif sect == 'inv' and re.search(r'proceeds|divestiture', L): o['divest'] = o.get('divest', 0.0) + v
    o['lines_raw'] = lines
    return o

def ext_seg(blk):
    def g(pat):
        for k, v in blk.items():
            if re.search(pat, k): return v
    o = {}
    for key, pat in (('sales', r'^net sales to external'), ('inter', r'^intersegment'), ('op', r'^operating (income|\(loss\)|loss)'), ('dda', r'^depreciation'),
                     ('sbc', r'^stock-based'), ('othop', r'^other operating'), ('bcr', r'^business consolidation'), ('capex', r'^(accrual based|capital expenditures)')):
        v = g(pat)
        if v is None: continue
        if key in ('sales',) and len(v) == 3: v = [v[0], v[1], 0.0, v[2]]
        if len(v) == 4: o[key] = dict(cm=v[0], ep=v[1], corp=v[2], tot=v[3])
        elif len(v) == 3 and key in ('dda', 'capex', 'othop', 'bcr'): o[key] = dict(cm=v[0], ep=v[1], corp=0.0, tot=v[2])
    return o

def ext_mk(block, ci):
    """ci = 0 current / 1 prior-year (as reported). Current also carries the company's constant-currency growth and FX effect."""
    o = {}
    for lab, v in block['rows'].items():
        k = ('ca' if lab.startswith('commercial') else 'sd' if lab.startswith('space') else 'ind' if lab.startswith('industrial') else
             'dso' if lab.startswith('defense') else 'tot' if lab.startswith('consolidated') else None)
        if not k: continue
        o[k] = v[ci]
        if ci == 0 and len(v) >= 6: o[k + '_g'] = v[2]; o[k + '_fx'] = v[3]; o[k + '_cc'] = v[5]
    return o

def ext_mx(mx, kind, year):
    if not mx: return None
    order, blocks = P.mx_blocks(mx[0])
    for (k, y, lab), b in blocks.items():
        if k == kind and y == year and all(s in b for s in ('cm', 'ep')):
            o = {}
            for s in ('cm', 'ep'):
                for name, v in zip(order, b[s]): o[f'{s}_{name}'] = v
            return o
    return None

def ext_oi(rows, ci):
    """operating-income reconciliation: GAAP OI, items, adjusted OI; SBC / D&A / (adjusted) EBITDA where published."""
    o, items, st = {}, [], None
    for lab, vals in rows:
        L = lab.lower().lstrip('-+ ').strip()
        if not vals or ci >= len(vals): continue
        v = vals[ci]
        if st is None and re.match(r'^(gaap )?operating (income|\(loss\) income|loss)', L): o['gaap_op'] = v; st = 'items'; continue
        if st == 'items':
            if re.match(r'^(adjusted|non-gaap) operating', L): o['adj_op'] = v; st = 'after'; continue
            if L.startswith('% of') or L.startswith('as a %'): continue
            if re.match(r'^(stock|share)[- ](based )?compensation', L) or L.startswith('depreciation') or 'ebitda' in L: st = 'after'
            else: items.append([lab.lstrip('-+ ').strip(), v]); continue
        if st == 'after':
            if re.match(r'^(stock|share)[- ](based )?compensation', L): o['sbc'] = v
            elif L.startswith('depreciation'): o['dda'] = v
            elif L in ('adjusted ebitda', 'ebitda'): o['ebitda_pub'] = v; o['ebitda_label'] = lab; break
            elif L.startswith(('gaap', 'net cash', 'non-gaap')): break
    if 'adj_op' not in o and 'gaap_op' in o and not items: o['adj_op'] = o['gaap_op']
    o['items'] = items
    return o

def ext_ni(blocks, kind, ci):
    """ci = 0 current, 1 prior year. -> gaap ni / eps, items (after tax, as published), adjusted ni / eps."""
    for b in blocks:
        h = b['head'].lower()
        k = 'q' if h.startswith(('quarter', 'three months')) else 'ytd'
        if k != kind or not b['done']: continue
        rows = b['rows']
        if any(len(v) < 4 for _, v in rows): continue
        w = len(rows[0][1]) // 2 * ci                      # 2 columns per period (NI, EPS); 3 in 2018-19 (+ tax rate %)
        return dict(gaap_ni=rows[0][1][w], gaap_eps=rows[0][1][w + 1], adj_ni=rows[-1][1][w], adj_eps=rows[-1][1][w + 1],
                    items=[[l.lstrip('-+ ').strip(), v[w], v[w + 1]] for l, v in rows[1:-1] if len(v) > w + 1])
    return None

def summary(txt, ci_q, ci_y):
    """summary table at the top of the release: adjusted operating income / net income / EPS (quarter cur, prior, %, ytd cur, prior, %)."""
    o = {}
    for l in txt.split('\n')[:80]:
        lab, vals, junk = P.split_row(l)
        if not lab or len(vals) < 2: continue
        L = lab.lower()
        k = ('adj_op' if L.startswith('adjusted operating income') else 'adj_ni' if L.startswith('adjusted net income') else
             'adj_eps' if L.startswith('adjusted diluted net') else None)
        if k and k not in o: o[k] = vals
    return o

def footnotes(lines):
    return ' '.join(l for l in lines if re.match(r'^\(?[a-d]\)? ?\|? ?(The|Other|Non-operating|Includes|Included|Fourth|Tax|Represents|In|Primarily|During)', l))[:1500]

def build(rel, fy, q, annual=False, prior=False):
    """one record: quarter (annual=False) or fiscal year (Q4 release, twelve-month columns). prior=True takes the prior-year columns."""
    R = rel[(fy, 4 if annual else q)]
    r = R['r']
    ncol = max(len(v) for l, v in r['is'] if l.lower().startswith('net sales'))
    base = (2 if annual else 0) if ncol >= 4 else 0
    ci = base + (1 if prior else 0)
    y = fy - 1 if prior else fy
    kind = 'ytd' if annual else 'q'
    rec = dict(period=str(y) if annual else f'Q{q}-{str(y)[2:]}', fy=y, q=None if annual else q,
               sources=dict(release=R['url'], release_date=R['date'], sales_matrix=R['mx'][1] if R['mx'] else None), notes=[])
    if prior: rec['notes'].append(f'Prior-year comparative column of the FY{fy} fourth-quarter release (continuing operations; recast).')
    rec['is'] = ext_is(r['is'], ci)
    bs_cols = max(len(v) for l, v in r['bs'] if l.lower().startswith('total assets'))
    if not prior or True:
        bci = (bs_cols - 1 if prior else 0) if (annual or prior) else 0
        if not annual and q == 4: bci = 0
        rec['bs'] = ext_bs(r['bs'], bci, bs_cols)
    if 'cf' in r: rec['cf'] = dict(ytd_months=12 if annual else 3 * q, **ext_cf(r['cf'], 1 if prior else 0))
    sb = r.get('seg', {}).get((kind, y))
    if sb: rec['seg'] = ext_seg(sb)
    mk = r.get('mk', [])
    mk = [b for b in mk if b['rows']]
    bi = 1 if (annual and len(mk) > 1) else 0
    if mk and (not annual or len(mk) > 1 or ncol < 4): rec['mk'] = ext_mk(mk[bi], 1 if prior else 0)
    mxo = ext_mx(R['mx'], kind, y)
    if mxo: rec['mx'] = mxo
    n = {}
    if 'oi' in r:
        n.update(ext_oi(r['oi'], ci))
        a = ext_ni(r.get('ni', []), kind, 1 if prior else 0)
        if a: n['adj'] = a
        n['footnotes'] = footnotes(r['raw'].get('oi', []))
    sm = summary(R['txt'], 0, 0)
    for k, v in sm.items():
        idx = None
        if len(v) in (2, 3): idx = (1 if prior else 0) if not annual else None
        elif len(v) == 4: idx = ci
        elif len(v) >= 6: idx = (3 if annual else 0) + (1 if prior else 0)
        if idx is not None and idx < len(v): n['sum_' + k] = v[idx]
    i = rec['is']
    if 'adj_op' not in n:                                   # no operating-income reconciliation in the release: summary table, else adjusted = GAAP
        n['adj_op'] = n.get('sum_adj_op', i.get('op')); n['adj_op_src'] = 'summary table' if 'sum_adj_op' in n else 'no reconciliation published (adjusted = GAAP)'
    if 'adj' not in n:
        n['adj'] = dict(gaap_ni=i.get('ni'), gaap_eps=i.get('eps_d'), adj_ni=n.get('sum_adj_ni', i.get('ni')), adj_eps=n.get('sum_adj_eps', i.get('eps_d')), items=[],
                        src='summary table' if 'sum_adj_ni' in n else 'no reconciliation published (adjusted = GAAP)')
    if 'cf' in rec and 'ni' not in rec['cf'] and 'ni_cont' in rec['cf']: rec['cf']['ni'] = rec['cf']['ni_cont']
    rec['ngaap'] = n
    if 'debt' in r and not prior:
        rec['debt'] = [[l, v[0]] for l, v in r['debt'] if v]
    m = re.search(r'dividend\s+of\s+\$\s*([\d.]+)', R['txt'])
    if m and not prior: rec['div_declared'] = float(m.group(1).rstrip('.'))
    return rec

def main():
    os.makedirs(OUT, exist_ok=True)
    rel = releases()
    idx = {f'{k[0]}Q{k[1]}': dict(date=v['date'], url=v['url'], matrix=v['mx'][1] if v['mx'] else None) for k, v in sorted(rel.items())}
    json.dump(idx, open(os.path.join(OUT, '_releases.json'), 'w'), indent=1)
    recs = {}
    recs['2006'] = build(rel, 2007, 4, annual=True, prior=True)
    for y in range(2007, 2026): recs[str(y)] = build(rel, y, 4, annual=True)
    for y in range(2013, 2027):
        for q in (1, 2, 3, 4):
            if (y, q) in rel: recs[f'Q{q}-{str(y)[2:]}'] = build(rel, y, q)
    for k, v in recs.items():
        json.dump(v, open(os.path.join(OUT, k + '.json'), 'w'), indent=1, ensure_ascii=False)
    print(len(recs), 'records')
    import xbrl; xbrl.dump_subset()

if __name__ == '__main__':
    main()
