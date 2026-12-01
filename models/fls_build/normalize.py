"""Normalise the per-period extraction (data/*.json) to flat model keys: DATA[period]['x'][key].

Basis rules (documented in README.md):
- as originally reported (earliest-filed XBRL fact / the period's own filing), except 2016 and Q1-2017, which are on the revised
  basis of the Forms 10-K/A and 10-Q/A of 11-Aug-2017 (Flowserve's first published adjusted measures for 2016 start from it);
- 3-for-1 stock split (21-Jun-2013): shares x3 and per-share data /3 for every document filed before the split;
- cash flow: discrete quarters from year-to-date statements (Q2 = H1 - Q1, Q3 = 9M - H1, Q4 = FY - 9M);
- pump segments: Flowserve Pumps Division (2019+) = EPD + IPD (2010-18) = FPD + FSD (2006-09), summed as reported (inter-segment
  sales included; eliminations sit in "Eliminations and All Other");
- derived lines (other current assets, other liabilities, working capital & other operating items, other investing / financing)
  are computed so that the reported subtotals tie."""
import json, os, glob
HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, 'data')
MAN = json.load(open(os.path.join(HERE, 'manual_items.json'))) if os.path.exists(os.path.join(HERE, 'manual_items.json')) else {}
SPLIT_DATE, SPLIT = '2013-06-21', 3.0
PUMPS = ('FPD', 'EPD', 'IPD', 'FSD')

def r3(x): return None if x is None else round(x, 3)
def g(d, k, default=None):
    v = d.get(k)
    return default if v is None else v

def load():
    raw = {}
    for p in glob.glob(os.path.join(DATA_DIR, '*.json')):
        b = os.path.basename(p)[:-5]
        if b.startswith('_'): continue
        raw[b] = json.load(open(p))
    return raw

def flat(rec):
    x = {}
    I, B, C = rec.get('is', {}), rec.get('bs', {}), rec.get('cf', {})
    pre = rec.get('filed', '9999') < SPLIT_DATE
    # ---- income statement
    for k in ('rev', 'cogs', 'gp', 'sga', 'aff', 'oi', 'int_exp', 'int_inc', 'oth', 'tax', 'ni'):
        if k in I: x[k] = I[k]
    x['disc'] = g(I, 'disc', 0.0)
    x['nci'] = g(I, 'nci', 0.0)
    # gain / (loss) on sale of businesses and other separately presented operating items = operating income - (gross profit - SG&A + affiliates)
    x['gain'] = r3(x['oi'] - (x['gp'] - x['sga'] + x['aff']))
    if abs(x['gain']) < 0.0015: x['gain'] = 0.0
    # loss on extinguishment of debt (separate line in 2006-07 and 2021) = residual of the lines below operating income
    x['debt_ext'] = r3(x['ni'] + x['nci'] + x['tax'] - x['disc'] - (x['oi'] - x['int_exp'] + x['int_inc'] + x['oth']))
    if abs(x['debt_ext']) < 0.0015: x['debt_ext'] = 0.0
    for k in ('sh_b', 'sh_d'):
        if k in I: x[k] = r3(I[k] * (SPLIT if pre else 1))
    for k in ('eps_b', 'eps_d', 'dps'):
        if k in I: x[k] = round(I[k] / (SPLIT if pre else 1), 4)
    if 'sh_d' not in x and 'eps_d' in x and x.get('ni') and x['eps_d']:
        x['sh_d'] = r3(x['ni'] / x['eps_d']); x['sh_b'] = r3(x['ni'] / x['eps_b']); x['sh_derived'] = True
    # ---- segments
    seg = rec.get('seg', {})
    for key in ('book', 'sales', 'gp', 'oi', 'backlog', 'sga'):
        ps = [seg[s][key] for s in PUMPS if s in seg and key in seg[s]]
        if ps and len(ps) == len([s for s in PUMPS if s in seg]): x[f'p_{key}'] = r3(sum(ps))
        if 'FCD' in seg and key in seg['FCD']: x[f'c_{key}'] = seg['FCD'][key]
    for s in ('EPD', 'IPD', 'FSD'):
        if s in seg:
            for key in ('sales', 'oi', 'book'):
                if key in seg[s]: x[f'l_{s.lower()}_{key}'] = seg[s][key]
    if 'FPD' in seg and ('FSD' in seg):
        for key in ('sales', 'oi', 'book'):
            if key in seg['FPD']: x[f'l_fpd_{key}'] = seg['FPD'][key]
    cons = rec.get('cons', {})
    for a, b in (('book', 'book'), ('backlog', 'backlog'), ('book_oe', 'book_oe'), ('book_am', 'book_am')):
        if a in cons: x[b] = cons[a]
    if 'organic_sales_pct' in cons: x['organic_pct'] = cons['organic_sales_pct'] / 100.0
    oe = rec.get('oeam')
    if oe:
        x['p_oe'], x['p_am'], x['c_oe'], x['c_am'] = oe['FPD_oe'], oe['FPD_am'], oe['FCD_oe'], oe['FCD_am']
    # ---- non-GAAP
    n = rec.get('ngaap')
    if n:
        x['adj_oi_pub'] = n['adj_oi']; x['ng_rep_oi'] = n['rep_oi']
        x['oa_basis'] = r3(n['rep_oi'] - x['oi']) if abs(n['rep_oi'] - x['oi']) > 0.05 else 0.0
        for k in ('realign', 'acq', 'amort', 'disc'): x[f'oa_{k}'] = g(n['items'], k, 0.0)
        x['oa_below'] = g(n, 'below', 0.0)
        if n.get('adj_ni') is not None: x['adj_ni_pub'] = n['adj_ni']
        if n.get('adj_eps') is not None: x['adj_eps_pub'] = n['adj_eps']
        if n.get('adj_tax') is not None: x['adj_tax_pub'] = n['adj_tax']
        if n.get('adj_gp') is not None: x['adj_gp_pub'] = n['adj_gp']
        x['oa_labels'] = '; '.join(n.get('labels', []))[:1400] + f" (release of {n.get('source_release')})"
        sa = n.get('seg_adj')
        if sa:
            ps = [sa[s] for s in PUMPS if s in sa]
            if ps: x['p_adj_pub'] = r3(sum(ps))
            if 'FCD' in sa: x['c_adj_pub'] = sa['FCD']
            if n.get('seg_adj_rounded'): x['seg_adj_rounded'] = True
    # ---- balance sheet
    if 'bs_ta' in B:
        for k in ('bs_cash', 'bs_ar', 'bs_inv', 'bs_ppe', 'bs_gw', 'bs_int', 'bs_ta', 'bs_ap', 'bs_std', 'bs_ltd', 'bs_tca', 'bs_tcl'):
            if k in B: x[k] = B[k]
        x['bs_ca'] = g(B, 'bs_ca', 0.0)
        x['bs_std'] = g(B, 'bs_std', 0.0)
        x['bs_cl'] = g(B, 'bs_cl', 0.0)
        x['bs_oca'] = r3(B['bs_tca'] - B['bs_cash'] - B['bs_ar'] - x['bs_ca'] - B['bs_inv'])
        x['bs_onca'] = r3(B['bs_ta'] - B['bs_tca'] - B['bs_ppe'] - B['bs_gw'] - B['bs_int'])
        x['bs_ocl'] = r3(B['bs_tcl'] - B['bs_ap'] - x['bs_std'] - x['bs_cl'])
        teq = B.get('bs_teq', B.get('bs_eq'))
        x['bs_nci'] = g(B, 'bs_nci', 0.0)
        x['bs_eq'] = B.get('bs_eq', r3(teq - x['bs_nci']))
        x['bs_teq'] = teq
        x['bs_ol'] = r3(g(B, 'bs_tle', B['bs_ta']) - B['bs_tcl'] - B['bs_ltd'] - teq)
        if 'shares_out' in B: x['bs_shares'] = r3(B['shares_out'] * (SPLIT if pre else 1))
    return x, C

CFK = ('cf_ni', 'cf_dep', 'cf_amort', 'cf_sbc', 'cf_def', 'cf_cfo', 'cf_capex', 'cf_acq', 'cf_cfi', 'cf_bb', 'cf_div', 'cf_cff', 'cf_fx', 'cf_net')
def cf_lines(c):
    """derived cash-flow lines from a (discrete or annual) set of tagged lines."""
    o = {k: g(c, k, 0.0) for k in CFK}
    if 'cf_cfo' not in c: return {}
    o['cf_wc'] = r3(o['cf_cfo'] - o['cf_ni'] - o['cf_dep'] - o['cf_amort'] - o['cf_sbc'] - o['cf_def'])
    o['cf_oinv'] = r3(o['cf_cfi'] - o['cf_capex'] - o['cf_acq'])
    o['cf_ofin'] = r3(o['cf_cff'] - o['cf_bb'] - o['cf_div'])
    o['cf_net'] = r3(o['cf_cfo'] + o['cf_cfi'] + o['cf_cff'] + o['cf_fx'])
    if 'cf_net' in c: o['cf_net_pub'] = c['cf_net']
    return o

def run():
    raw = load()
    DATA = {}
    cfy = {}
    for per, rec in raw.items():
        x, C = flat(rec)
        DATA[per] = {'x': x, 'notes': rec.get('notes', []), 'sources': rec.get('sources', []), 'filed': rec.get('filed')}
        cfy[per] = C
    for per, rec in raw.items():
        x = DATA[per]['x']; C = cfy[per]
        if 'quarter' not in rec:
            x.update(cf_lines(C))
        else:
            y, q = rec['year'], rec['quarter']
            if q == 1: d = dict(C)
            else:
                prev = cfy.get(f'Q{q - 1}-{str(y)[2:]}')
                d = {k: r3(C.get(k, 0.0) - prev.get(k, 0.0)) for k in set(C) | set(prev)} if prev else {}      # a line absent in a period = nil
            x.update(cf_lines(d))
    # cash: end = balance-sheet cash; beginning = previous period end
    order = sorted(DATA, key=lambda p: (int(p) if p.isdigit() else 2000 + int(p[3:]), 0 if p.isdigit() else int(p[1])))
    for per in DATA:
        x = DATA[per]['x']
        if 'bs_cash' in x: x['cf_end'] = x['bs_cash']
        if per.isdigit(): prev = str(int(per) - 1)
        else:
            q, y = int(per[1]), 2000 + int(per[3:])
            prev = f'Q{q - 1}-{str(y)[2:]}' if q > 1 else (f'Q4-{str(y - 1)[2:]}' if f'Q4-{str(y - 1)[2:]}' in DATA else str(y - 1))
        if prev in DATA and 'bs_cash' in DATA[prev]['x']: x['cf_beg'] = DATA[prev]['x']['bs_cash']
    # Q1 / Q2 2016: cash per the revised cash-flow comparatives of the 2017 Forms 10-Q ($2.9m below the balance first reported);
    # the difference stays in the derived other-current-assets line so that total assets as first reported tie.
    for per in ('Q1-16', 'Q2-16'):
        x = DATA[per]['x']
        if 'cf_beg' in x and 'cf_net' in x:
            new = round(x['cf_beg'] + x['cf_net'], 3); d = round(x['bs_cash'] - new, 3)
            if 0 < abs(d) < 5:
                x['bs_cash'] = new; x['cf_end'] = new; x['bs_oca'] = round(x['bs_oca'] + d, 3); x['cash_adj'] = d
                nxt = {'Q1-16': 'Q2-16', 'Q2-16': 'Q3-16'}[per]; DATA[nxt]['x']['cf_beg'] = new
    DATA['2009']['x']['cf_beg'] = 472.056      # FY2009 10-K: beginning cash includes $0.264m of restricted cash reclassified into cash
    for per, rec in raw.items():
        if per.isdigit() and int(per) <= 2008 and 'cf_beg' in rec.get('cf', {}): DATA[per]['x']['cf_beg'] = rec['cf']['cf_beg']
        for k in ('original', 'restated'):
            if k in rec: DATA[per]['x'][k] = rec[k]
    return DATA

if __name__ == '__main__':
    D = run()
    for p in ('2006', '2012', 'Q2-13', 'Q4-16', 'Q3-26'):
        print(p, {k: v for k, v in D[p]['x'].items() if k != 'oa_labels'})
