"""Harmonise the extracted ESCO data (data/_releases.json, data/_10k.json, data/_xbrl.json) into flat model keys:
DATA[period]['x'][key] (USD m), with per-period source URLs and notes. `python3 normalize.py --write` also writes data/<period>.json.

Basis policy (hybrid recast, as in the DHR / STE builds):
  * Income statement, segments and adjusted measures: a fiscal year takes the prior-year comparatives printed in the following
    year's releases (three-month columns for the quarters, twelve-month column for the year) when all four quarters and the year
    are presented there on one basis (Σ quarters = year). Otherwise the year stays as originally reported in its own releases.
    This recasts FY2013 (Aclara discontinued), FY2015 (Technical Packaging segment formed), FY2019 (Technical Packaging
    discontinued), FY2021 / FY2022 / FY2023 adjusted-EPS re-presentations and FY2025 (VACCO discontinued); FY2024 stays as
    originally reported (only its Q3 / Q4 comparatives were re-presented ex-VACCO, so no consistent recast exists). Recast cells
    carry the original figures in a comment.
  * Annual-only years FY2006-FY2012: the income statement and segment note of the following year's 10-K (Exhibit 13).
  * Balance sheet, cash flow, backlog and entered orders: as originally reported (quarter-end / year-to-date statements of each
    period's own release; FY2006-FY2013 year ends from the 10-K). Discrete quarterly cash flow = YTD differences.
Units: USD millions; per-share USD; shares in millions."""
import json, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(BASE, 'data')
DATA, LOG = {}, []
MAN = json.load(open(os.path.join(BASE, 'manual_items.json'))) if os.path.exists(os.path.join(BASE, 'manual_items.json')) else {}
SEGS = ('ad', 'usg', 'test', 'tp')
FY0, FYQ0, FYL = 2006, 2013, 2026

def N(x): return x or 0.0
def qk(y, q): return f'Q{q}-{str(y)[2:]}'
def put(p, k, v):
    if v is None: return
    DATA.setdefault(p, {'x': {}, 'src': {}, 'cmt': {}, 'notes': []})['x'][k] = round(v, 6) if isinstance(v, float) else v
def note(p, t): DATA.setdefault(p, {'x': {}, 'src': {}, 'cmt': {}, 'notes': []})['notes'].append(t)
def cmt(p, k, t): DATA.setdefault(p, {'x': {}, 'src': {}, 'cmt': {}, 'notes': []})['cmt'][k] = t
def src(p, k, u): DATA.setdefault(p, {'x': {}, 'src': {}, 'cmt': {}, 'notes': []})['src'][k] = u

REL = {}
K10 = {}
def load():
    for r in json.load(open(os.path.join(D, '_releases.json'))):
        REL[(r['fy'], r['q'])] = r
    for fy, r in json.load(open(os.path.join(D, '_10k.json'))).items():
        K10[int(fy)] = r

# ------------------------------------------------------------------ P&L view from a release column
def pl_rel(r, kind, side):
    if not r or kind not in r['IS']: return None
    I = r['IS'][kind][side]
    if not I.get('rev'): return None
    G = (r['SEG'].get(kind) or {}).get(side) or {}
    E = (r['EBITDA'].get(kind) or {}).get(side) or {}
    o = {k: I.get(k) for k in ('rev', 'cogs', 'sga', 'amort', 'oth', 'int_exp', 'ebt', 'tax', 'ni', 'sh_d', 'tot_costs')}
    o['oth_op'] = round(I['tot_costs'] - N(I.get('cogs')) - N(I.get('sga')) - N(I.get('amort')) - N(I.get('int_exp')) - N(I.get('oth')), 6) if I.get('tot_costs') else 0.0
    o['oth_op_lab'] = '; '.join(l for l, v in I.get('other_lines', []) if v and 'discontinued' not in l and 'tax' not in l and 'per share' not in l and 'eps' not in l)
    o['cont'] = I.get('cont') if I.get('cont') is not None else (I.get('ebt') - I.get('tax') if I.get('ebt') is not None and I.get('tax') is not None else None)
    o['disc'] = round(I['ni'] - o['cont'], 6) if I.get('ni') is not None and o['cont'] is not None else None
    o['eps_cont'] = I.get('eps_d_cont') or I.get('eps_d_gaap') or (I.get('eps_d') if abs(N(o['disc'])) < 0.0005 else None)
    o['eps_ni'] = I.get('eps_d') if I.get('eps_d') is not None else (I.get('eps_d_gaap') if abs(N(o['disc'])) < 0.0005 else None)
    o['adj_eps'] = I.get('adj_eps')
    if o['adj_eps'] is None:            # reconciliation-table fallback ('EPS - As Adjusted Basis - Q2 2021 | 0.56')
        fy = r['fy'] - (1 if side == 'py' else 0)
        key = f'FY|FY|{fy}' if kind == '12M' else f'Q|Q{r["q"]}|{fy}'
        o['adj_eps'] = r.get('EPSREC', {}).get(key)
    for sk in SEGS:
        o[f'sr_{sk}'] = (G.get('sales') or {}).get(sk)
        o[f'se_{sk}'] = (G.get('ebit') or {}).get(sk)
        o[f'sa_{sk}'] = (G.get('ebit_adj') or {}).get(sk)
    o['corp'], o['corp_adj'] = G.get('corp'), G.get('corp_adj')
    o['ebit_pub'] = G.get('ebit_tot') if G.get('ebit_tot') is not None else E.get('ebit')
    o['adj_ebit_pub'] = G.get('ebit_tot_adj') if G.get('ebit_tot_adj') is not None else E.get('ebit_adj')
    o['int_adj'] = -G['int_adj'] if G.get('int_adj') is not None else (-E['int_adj'] if E.get('int_adj') is not None else None)
    o['tax_adj'] = -G['tax_adj'] if G.get('tax_adj') is not None else (-E['tax_adj'] if E.get('tax_adj') is not None else None)
    o['adj_ni_pub'] = G.get('ni_adj') if G.get('ni_adj') is not None else E.get('ni_adj')
    o['ebitda_pub'], o['ebitda_adj_pub'] = E.get('ebitda'), E.get('ebitda_adj')
    o['dda_pub'] = -E['dda'] if E.get('dda') is not None else None
    o['dda_adj_pub'] = -E['dda_adj'] if E.get('dda_adj') is not None else None
    return o

def pl_10k(fy):
    """annual-only years: the following year's 10-K (income statement thousands; segment note USD millions, 0.1)."""
    r = K10.get(fy + 1)
    if not r or str(fy) not in r['IS']: return None, None
    I = r['IS'][str(fy)]
    o = {k: I.get(k) for k in ('rev', 'cogs', 'sga', 'amort', 'oth', 'int_exp', 'ebt', 'tax', 'ni', 'sh_d', 'tot_costs')}
    o['oth_op'] = round(I['tot_costs'] - N(I.get('cogs')) - N(I.get('sga')) - N(I.get('amort')) - N(I.get('int_exp')) - N(I.get('oth')), 6)
    o['oth_op_lab'] = '; '.join(l for l, v in I.get('other_lines', []) if v and 'before income' not in l and 'discontinued' not in l and 'annual report' not in l and l)
    o['cont'] = I.get('cont') if I.get('cont') is not None else I['ebt'] - I['tax']
    o['disc'] = round(I['ni'] - o['cont'], 6)
    o['eps_cont'] = I.get('eps_d_cont') if I.get('eps_d_cont') is not None else I.get('eps_d')
    o['eps_ni'] = I.get('eps_d')
    S = r['SEG']
    for sk in SEGS:
        o[f'sr_{sk}'] = S.get('sales', {}).get(str(fy), {}).get(sk)
        o[f'se_{sk}'] = S.get('ebit', {}).get(str(fy), {}).get(sk)
    o['corp'] = S.get('ebit', {}).get(str(fy), {}).get('corp')
    o['ebit_pub'] = S.get('ebit', {}).get(str(fy), {}).get('tot')
    o['seg_tot_pub'] = S.get('sales', {}).get(str(fy), {}).get('tot')
    o['dda_note'] = S.get('dda', {}).get(str(fy), {}).get('tot')
    return o, r['url']

def da_note(r, side, q):
    """release note 'Depreciation and amortization expense was $x million and $y million for the quarters ended ...' (cont. ops, $0.1m)."""
    if not r: return None
    for a, b, per in r.get('DA_NOTE', []):
        if (q and per.startswith(('quarter', 'three'))) or (not q and per.startswith(('year', 'fiscal', 'twelve'))):
            return a if side == 'cur' else b
    return None

# ------------------------------------------------------------------ P&L basis selection
DIFFK = ('rev', 'ni', 'ebt', 'adj_eps', 'sr_ad', 'sr_usg', 'sr_test', 'sr_tp', 'se_ad', 'se_usg', 'se_test', 'corp', 'adj_ebit_pub', 'adj_ni_pub')
def differs(a, b):
    out = []
    for k in DIFFK:
        x, y = a.get(k), b.get(k)
        if x is None and y is None: continue
        if x is None or y is None or abs(x - y) > (0.006 if k == 'adj_eps' else 0.05): out.append(k)
    return out

def write_pl(p, o, url, basis, orig=None):
    if orig:
        for k in ('adj_eps',):
            if o.get(k) is None and orig.get(k) is not None:
                o = dict(o); o[k] = orig[k]; cmt(p, k, f'{k}: not printed in the following-year comparative; as originally published.')
    for k, v in o.items():
        if k in ('oth_op_lab',): put(p, k, v); continue
        if isinstance(v, (int, float)) or v is None: put(p, k, v)
    put(p, 'pl_basis', basis)
    src(p, 'pl', url)
    if orig:
        dk = differs(o, orig)
        if dk:
            put(p, 'recast', 1)
            txt = '; '.join(f'{k} {orig.get(k)}' for k in dk)
            cmt(p, 'recast', f'Recast: following-year comparative used. As originally reported: {txt}.')

def do_pl():
    # annual-only years
    for fy in range(FY0, FYQ0):
        o, u = pl_10k(fy)
        if not o: LOG.append(f'{fy}: no 10-K comparative'); continue
        own = K10.get(fy)
        orig = None
        if own and str(fy) in own['IS']:
            I = own['IS'][str(fy)]; orig = {'rev': I.get('rev'), 'ni': I.get('ni'), 'ebt': I.get('ebt')}
        write_pl(str(fy), o, u, f'FY{fy + 1} 10-K comparative', orig)
        put(str(fy), 'dda_pl', o.get('dda_note'))
        derive(str(fy))
    # years with quarterly columns
    for fy in range(FYQ0, FYL + 1):
        own = {q: pl_rel(REL.get((fy, q)), '3M', 'cur') for q in (1, 2, 3, 4)}
        nxt = {q: pl_rel(REL.get((fy + 1, q)), '3M', 'py') for q in (1, 2, 3, 4)}
        own_a = pl_rel(REL.get((fy, 4)), '12M', 'cur')
        nxt_a = pl_rel(REL.get((fy + 1, 4)), '12M', 'py')
        if own_a is None and fy in K10:                # FY2013: the Q4 release has no twelve-month income statement -> 10-K
            r = K10[fy]; I = r['IS'][str(fy)]
            own_a = {k: I.get(k) for k in ('rev', 'ni', 'ebt')}
        use_nxt = all(nxt[q] for q in (1, 2, 3, 4)) and nxt_a and all(
            abs(sum(N(nxt[q].get(k)) for q in (1, 2, 3, 4)) - N(nxt_a.get(k))) < 0.5 for k in ('rev', 'sr_ad', 'sr_usg', 'sr_test', 'sr_tp'))
        if use_nxt:
            for q in (1, 2, 3, 4):
                r = REL[(fy + 1, q)]
                write_pl(qk(fy, q), nxt[q], r['url'], f'Q{q} FY{fy + 1} release comparative', own[q])
                put(qk(fy, q), 'dda_pl', nxt[q].get('dda_pub') if nxt[q].get('dda_pub') is not None else da_note(r, 'py', True))
            r = REL[(fy + 1, 4)]
            write_pl(str(fy), nxt_a, r['url'], f'Q4 FY{fy + 1} release comparative (twelve months)', own_a)
            put(str(fy), 'dda_pl', nxt_a.get('dda_pub') if nxt_a.get('dda_pub') is not None else da_note(r, 'py', False))
        else:
            if fy < FYL and any(nxt[q] for q in (1, 2, 3, 4)): note(str(fy), 'Following-year comparatives are not on one basis for all four quarters (or not published): kept as originally reported.')
            for q in (1, 2, 3, 4):
                p = qk(fy, q)
                if own[q]:
                    write_pl(p, own[q], REL[(fy, q)]['url'], 'as originally reported')
                    put(p, 'dda_pl', own[q].get('dda_pub') if own[q].get('dda_pub') is not None else da_note(REL[(fy, q)], 'cur', True))
                elif q == 4 and own_a and 'cogs' in own_a and all(own[i] for i in (1, 2, 3)):     # Q4 not published as a quarter: FY - 9M
                    d = {}
                    for kk, v in own_a.items():
                        if kk in ('eps_cont', 'eps_ni', 'adj_eps', 'oth_op_lab'): continue
                        if isinstance(v, (int, float)) and all(isinstance(own[i].get(kk), (int, float)) for i in (1, 2, 3)):
                            d[kk] = round(v - sum(own[i][kk] for i in (1, 2, 3)), 6)
                    d['sh_d'] = round(4 * own_a['sh_d'] - sum(own[i]['sh_d'] for i in (1, 2, 3)), 6)      # Q4 WASO = 4 x FY - sum(Q1-Q3)
                    write_pl(p, d, REL[(fy, 4)]['url'], 'FY - 9M (no three-month column in the Q4 release)')
                    note(p, 'Q4 derived as the fiscal year (Q4 release, twelve months) less Q1-Q3 as reported; diluted shares = 4 x FY - sum(Q1-Q3); per-share figures not published.')
                elif nxt[q]:
                    write_pl(p, nxt[q], REL[(fy + 1, q)]['url'], f'Q{q} FY{fy + 1} release comparative (not published as a quarter)')
            for q in (1, 2, 3, 4):
                if nxt[q] and nxt[q].get('adj_eps') is not None and own[q] and abs(N(own[q].get('adj_eps')) - nxt[q]['adj_eps']) > 0.006:
                    put(qk(fy, q), 'adj_eps_nxt', nxt[q]['adj_eps'])
            if nxt_a and nxt_a.get('adj_eps') is not None and own_a and abs(N(own_a.get('adj_eps')) - nxt_a['adj_eps']) > 0.006:
                put(str(fy), 'adj_eps_nxt', nxt_a['adj_eps'])
            if own_a and 'cogs' in own_a:
                write_pl(str(fy), own_a, REL[(fy, 4)]['url'], 'as originally reported')
                put(str(fy), 'dda_pl', own_a.get('dda_pub') if own_a.get('dda_pub') is not None else da_note(REL[(fy, 4)], 'cur', False))
        # D&A (continuing operations) gaps: annual from the following year's note; one missing quarter = FY - other quarters
        xa = DATA.get(str(fy), {}).get('x', {})
        if xa.get('dda_pl') is None and REL.get((fy + 1, 4)):
            put(str(fy), 'dda_pl', da_note(REL[(fy + 1, 4)], 'py', False))
            if REL.get((fy + 1, 4)) and da_note(REL[(fy + 1, 4)], 'py', False) is not None: note(str(fy), 'D&A (continuing operations) from the following year\'s release note.')
        for q in (1, 2, 3, 4):
            p = qk(fy, q)
            if DATA.get(p, {}).get('x', {}).get('dda_pl') is None and REL.get((fy + 1, q)):
                v = da_note(REL[(fy + 1, q)], 'py', True)
                if v is not None: put(p, 'dda_pl', v); note(p, 'D&A (continuing operations) from the following year\'s release note.')
        if xa.get('dda_pl') is None and fy in K10 and K10[fy]['SEG'].get('dda', {}).get(str(fy), {}).get('tot') is not None:
            put(str(fy), 'dda_pl', K10[fy]['SEG']['dda'][str(fy)]['tot']); note(str(fy), 'D&A (continuing operations) from the 10-K segment note.')
        for q in (1, 2, 3, 4):      # recast quarters whose comparative carries no D&A note: the period's own note (consolidated D&A is unaffected by segment recasts)
            p = qk(fy, q)
            if DATA.get(p, {}).get('x', {}).get('dda_pl') is None and REL.get((fy, q)) and DATA[p]['x'].get('pl_basis', '').startswith(f'Q{q} FY'):
                v = da_note(REL[(fy, q)], 'cur', True)
                if v is not None and not (fy == 2013 and q < 3): put(p, 'dda_pl', v); note(p, 'D&A (continuing operations) from the quarter\'s own release note.')
        miss = [q for q in (1, 2, 3, 4) if DATA.get(qk(fy, q), {}).get('x', {}).get('dda_pl') is None]
        if len(miss) == 1 and DATA.get(str(fy), {}).get('x', {}).get('dda_pl') is not None:
            q = miss[0]; p = qk(fy, q)
            put(p, 'dda_pl', round(DATA[str(fy)]['x']['dda_pl'] - sum(DATA[qk(fy, i)]['x']['dda_pl'] for i in (1, 2, 3, 4) if i != q), 6))
            note(p, 'D&A (continuing operations) = fiscal year less the other three quarters (release notes, $0.1m).')
        # derived per-period quantities
        for p in [qk(fy, q) for q in (1, 2, 3, 4)] + [str(fy)]:
            derive(p)

def derive(p):
    x = DATA.get(p, {}).get('x', {})
    if not x.get('rev'): return
    x['ebit'] = round(x['ebt'] + N(x.get('int_exp')), 6)                          # company EBIT = EBT (continuing) + interest
    if x.get('adj_ebit_pub') is not None and x.get('ebit_pub') is not None:
        x['oa_tot'] = round(x['adj_ebit_pub'] - x['ebit_pub'], 6)
        am = x['dda_pub'] - x['dda_adj_pub'] if x.get('dda_pub') is not None and x.get('dda_adj_pub') is not None else 0.0
        x['oa_amort'] = round(am, 6); x['oa_other'] = round(x['oa_tot'] - am, 6)
        x['oa_seg'] = round(sum(N(x.get(f'sa_{s}')) - N(x.get(f'se_{s}')) for s in SEGS if x.get(f'sa_{s}') is not None), 6)
        x['oa_corp'] = round(N(x.get('corp_adj')) - N(x.get('corp')), 6) if x.get('corp_adj') is not None else 0.0
        x['oa_int'] = round(x['int_exp'] - x['int_adj'], 6) if x.get('int_adj') is not None else 0.0
    else:
        for k in ('oa_tot', 'oa_amort', 'oa_other', 'oa_seg', 'oa_corp', 'oa_int'): x[k] = 0.0
    # adjusted net earnings: published table, else adjusted EPS x diluted shares (per-share-only periods), else GAAP
    if x.get('adj_ni_pub') is not None: x['adj_ni'] = x['adj_ni_pub']; x['adj_basis'] = 'table'
    elif x.get('adj_eps') is not None: x['adj_ni'] = round(x['adj_eps'] * x['sh_d'], 6); x['adj_basis'] = 'eps_x_shares'
    else: x['adj_ni'] = x['cont']; x['adj_basis'] = 'none'
    # segment adjusted EBIT: = GAAP where no adjusted figure is published
    for s in SEGS:
        if x.get(f'sr_{s}') is not None and x.get(f'sa_{s}') is None and x.get(f'se_{s}') is not None: x[f'sa_{s}'] = x[f'se_{s}']
    if x.get('corp') is not None and x.get('corp_adj') is None: x['corp_adj'] = round(x['corp'] + x['oa_tot'] - sum(N(x.get(f'sa_{s}')) - N(x.get(f'se_{s}')) for s in SEGS), 6) if x['oa_tot'] else x['corp']

# ------------------------------------------------------------------ balance sheet (as originally reported)
def bs_put(p, b, url):
    if not b: return
    put(p, 'bs_cash', b.get('cash')); put(p, 'bs_ar', b.get('ar')); put(p, 'bs_ltc', N(b.get('ltc'))); put(p, 'bs_inv', b.get('inv'))
    put(p, 'bs_tca', b['tca'])
    put(p, 'bs_oca', round(b['tca'] - N(b.get('cash')) - N(b.get('ar')) - N(b.get('ltc')) - N(b.get('inv')), 6))
    put(p, 'bs_ppe', b.get('ppe')); put(p, 'bs_gw', b.get('gw')); put(p, 'bs_int', b.get('intang')); put(p, 'bs_rou', N(b.get('rou')))
    put(p, 'bs_ta', b['ta'])
    put(p, 'bs_onca', round(b['ta'] - b['tca'] - N(b.get('ppe')) - N(b.get('gw')) - N(b.get('intang')) - N(b.get('rou')), 6))
    put(p, 'bs_std', N(b.get('std'))); put(p, 'bs_ap', b.get('ap')); put(p, 'bs_defrev', N(b.get('defrev'))); put(p, 'bs_tcl', b['tcl'])
    put(p, 'bs_ocl', round(b['tcl'] - N(b.get('std')) - N(b.get('ap')) - N(b.get('defrev')), 6))
    put(p, 'bs_ltd', N(b.get('ltd'))); put(p, 'bs_eq', b['eq']); put(p, 'bs_tle', b.get('tle') or b['ta'])
    put(p, 'bs_ol', round((b.get('tle') or b['ta']) - b['eq'] - b['tcl'] - N(b.get('ltd')), 6))
    put(p, 'bs_lease_ltl', N(b.get('lease_ltl')))
    src(p, 'bs', url)

def do_bs():
    for fy in range(FY0, FYL + 1):
        if fy <= 2013:
            if fy in K10: bs_put(str(fy), K10[fy]['BS']['cur'], K10[fy]['url'])
            elif fy + 1 in K10: bs_put(str(fy), K10[fy + 1]['BS']['pfy'], K10[fy + 1]['url']); note(str(fy), 'Balance sheet at 30-Sep as presented in the following year\'s 10-K (comparative column).')
        else:
            r = REL.get((fy, 4))
            if r and r['BS']: bs_put(str(fy), r['BS']['cur'], r['url'])
        if fy >= FYQ0:
            for q in (1, 2, 3, 4):
                r = REL.get((fy, q))
                if q == 4: DATA.setdefault(qk(fy, 4), {'x': {}, 'src': {}, 'cmt': {}, 'notes': []}); [put(qk(fy, 4), k, v) for k, v in DATA[str(fy)]['x'].items() if k.startswith('bs_')]; src(qk(fy, 4), 'bs', DATA[str(fy)]['src'].get('bs')); continue
                if r and r['BS']: bs_put(qk(fy, q), r['BS']['cur'], r['url'])

# ------------------------------------------------------------------ cash flow (as originally reported; YTD -> discrete)
CFK = ('ni', 'dda', 'sbc', 'deftax', 'cfo', 'capex', 'capsw', 'acq', 'cfi', 'debt_in', 'debt_out', 'div', 'bb', 'cff', 'fx', 'net')
def cf_norm(c):
    if not c: return None
    o = {}
    o['ni'] = c.get('ni'); o['dda'] = c.get('dda'); o['sbc'] = c.get('sbc'); o['deftax'] = c.get('deftax')
    o['cfo'] = c.get('cfo') if c.get('cfo') is not None else (N(c.get('cfo_cont')) + N(c.get('cfo_disc')) if c.get('cfo_cont') is not None else None)
    o['cfo_disc'] = N(c.get('cfo_disc'))
    o['capex'] = N(c.get('capex')) + N(c.get('capex_disc')); o['capsw'] = N(c.get('capsw')); o['acq'] = N(c.get('acq'))
    o['cfi'] = c.get('cfi') if c.get('cfi') is not None else (N(c.get('cfi_cont')) + N(c.get('cfi_disc')) if c.get('cfi_cont') is not None else None)
    o['debt_in'] = N(c.get('debt_in')) + N(c.get('debt_in_2')); o['debt_out'] = N(c.get('debt_out')) + N(c.get('debt_out_2'))
    o['div'] = N(c.get('div')); o['bb'] = N(c.get('bb'))
    o['cff'] = c.get('cff') if c.get('cff') is not None else (N(c.get('cff_cont')) + N(c.get('cff_disc')) if c.get('cff_cont') is not None else None)
    o['fx'] = N(c.get('fx'))
    o['net'] = c.get('net') if c.get('net') is not None else N(o['cfo']) + N(o['cfi']) + N(o['cff']) + o['fx']
    o['beg'], o['end'] = c.get('beg'), c.get('end')
    return o

def cf_put(p, o, url):
    for k in CFK: put(p, f'cf_{k}', o.get(k))
    if o.get('cfo') is not None and o.get('ni') is not None:
        put(p, 'cf_wc', round(o['cfo'] - o['ni'] - N(o.get('dda')) - N(o.get('sbc')) - N(o.get('deftax')), 6))
        put(p, 'cf_oinv', round(N(o.get('cfi')) - N(o.get('capex')) - N(o.get('capsw')) - N(o.get('acq')), 6))
        put(p, 'cf_debt', round(N(o.get('debt_in')) + N(o.get('debt_out')), 6))
        put(p, 'cf_ofin', round(N(o.get('cff')) - N(o.get('bb')) - N(o.get('div')) - N(o.get('debt_in')) - N(o.get('debt_out')), 6))
    put(p, 'cf_cfo_disc', o.get('cfo_disc'))
    put(p, 'cf_beg', o.get('beg')); put(p, 'cf_end', o.get('end'))
    src(p, 'cf', url)

def do_cf():
    ytd = {}
    for fy in range(FY0, FYL + 1):
        if fy <= 2013 and (fy in K10 or fy + 1 in K10):
            r = K10.get(fy) or K10.get(fy + 1)
            c = r['CF'].get(str(fy))
            if c: cf_put(str(fy), cf_norm(c), r['url'])
            if fy not in K10: note(str(fy), 'Cash flow as presented in the following year\'s 10-K (comparative column).')
        elif REL.get((fy, 4)) and REL[(fy, 4)]['CF']:
            cf_put(str(fy), cf_norm(REL[(fy, 4)]['CF']['cur']), REL[(fy, 4)]['url'])
        if fy < FYQ0: continue
        for q in (1, 2, 3):
            r = REL.get((fy, q))
            if r and r['CF']: ytd[(fy, q)] = (cf_norm(r['CF']['cur']), r['url'])
        if str(fy) in DATA and DATA[str(fy)]['x'].get('cf_cfo') is not None:
            ytd[(fy, 4)] = ({k: DATA[str(fy)]['x'].get(f'cf_{k}') for k in CFK} | {'beg': DATA[str(fy)]['x'].get('cf_beg'), 'end': DATA[str(fy)]['x'].get('cf_end'),
                             'cfo_disc': DATA[str(fy)]['x'].get('cf_cfo_disc')}, DATA[str(fy)]['src'].get('cf'))
        prev = None
        for q in (1, 2, 3, 4):
            cur = ytd.get((fy, q))
            p = qk(fy, q)
            if not cur: LOG.append(f'{p}: no YTD cash flow'); prev = None; continue
            o, u = cur
            if q == 1: d = dict(o)
            else:
                if prev is None: continue
                d = {k: (None if o.get(k) is None or prev.get(k) is None else round(o[k] - prev[k], 6)) for k in CFK + ('cfo_disc',)}
                d['beg'], d['end'] = prev['end'], o['end']
            cf_put(p, d, u)
            prev = o

# ------------------------------------------------------------------ backlog / orders (own release)
def do_bkl():
    for fy in range(2010, FYL + 1):
        for q in (1, 2, 3, 4):
            if fy < FYQ0: continue
            r = REL.get((fy, q))
            if not r: continue
            b = r['BKL'].get('3M') or {}
            p = qk(fy, q)
            for s in SEGS + ('tot',):
                put(p, f'ord_{s}', (b.get('orders') or {}).get(s)); put(p, f'bkl_{s}', (b.get('end') or {}).get(s))
                put(p, f'bks_{s}', -(b.get('sales') or {}).get(s) if (b.get('sales') or {}).get(s) is not None else None)
                put(p, f'bkb_{s}', (b.get('beg') or {}).get(s))
            src(p, 'bkl', r['url'])
        r = REL.get((fy, 4))
        b = (r or {}).get('BKL', {}).get('12M') or {}
        for s in SEGS + ('tot',):
            put(str(fy), f'ord_{s}', (b.get('orders') or {}).get(s)); put(str(fy), f'bkl_{s}', (b.get('end') or {}).get(s))
            put(str(fy), f'bks_{s}', -(b.get('sales') or {}).get(s) if (b.get('sales') or {}).get(s) is not None else None)
            put(str(fy), f'bkb_{s}', (b.get('beg') or {}).get(s))
        xa = DATA.get(str(fy), {}).get('x', {})
        if fy >= FYQ0 and xa.get('ord_tot') is None and all(DATA.get(qk(fy, q), {}).get('x', {}).get('ord_tot') is not None for q in (1, 2, 3, 4)):
            for s in SEGS + ('tot',):
                v = [DATA[qk(fy, q)]['x'].get(f'ord_{s}') for q in (1, 2, 3, 4)]
                if all(i is not None for i in v): put(str(fy), f'ord_{s}', round(sum(v), 6))
                put(str(fy), f'bkl_{s}', DATA[qk(fy, 4)]['x'].get(f'bkl_{s}'))
            note(str(fy), 'Annual entered orders = sum of the quarters (the Q4 release gives the quarter only); year-end backlog = Q4 ending backlog.')

# ------------------------------------------------------------------ XBRL extras (shares outstanding, DPS)
def do_xbrl():
    import xbrl
    for fy in range(2010, FYL + 1):
        for q in (1, 2, 3, 4):
            p = qk(fy, q) if fy >= FYQ0 else None
            iss = xbrl.value('CommonStockSharesIssued', fy, 'I', q, pick='first')
            tr = xbrl.first_of(['TreasuryStockShares', 'TreasuryStockCommonShares'], fy, 'I', q, pick='first')
            so = round(iss - tr, 6) if iss is not None and tr is not None else None
            dps = xbrl.value('CommonStockDividendsPerShareDeclared', fy, 'Q', q)
            if dps is None and q > 1:
                a, b = xbrl.value('CommonStockDividendsPerShareDeclared', fy, 'YTD', q), xbrl.value('CommonStockDividendsPerShareDeclared', fy, 'YTD', q - 1)
                if a is not None and b is not None: dps = round(a - b, 4)
            if q == 4:
                put(str(fy), 'bs_shares', so)
                fyd = xbrl.value('CommonStockDividendsPerShareDeclared', fy, 'FY')
                put(str(fy), 'dps', fyd)
            if p:
                put(p, 'bs_shares', so)
                if dps is None and q == 4:
                    fyd = xbrl.value('CommonStockDividendsPerShareDeclared', fy, 'FY'); n9 = xbrl.value('CommonStockDividendsPerShareDeclared', fy, 'YTD', 3)
                    if fyd is not None and n9 is not None: dps = round(fyd - n9, 4)
                if dps is None and REL.get((fy, q)) and REL[(fy, q)].get('div_ps') is not None:
                    dps = REL[(fy, q)]['div_ps']; cmt(p, 'dps', 'Quarterly cash dividend per share announced in the release (8-K Ex. 99.1); XBRL tags the fiscal-year total only.')
                put(p, 'dps', dps)
            sbc = xbrl.value('ShareBasedCompensation', fy, 'YTD', q)
            if q == 4: put(str(fy), 'x_sbc', sbc)
    for fy in range(FY0, 2010):
        if N(DATA.get(str(fy), {}).get('x', {}).get('cf_div')) == 0: put(str(fy), 'dps', 0.0)

def periods():
    out = [str(y) for y in range(FY0, FYL + 1)]
    for y in range(FYQ0, FYL + 1): out += [qk(y, q) for q in (1, 2, 3, 4)]
    return out

def run():
    load(); do_pl(); do_bs(); do_cf(); do_bkl()
    try: do_xbrl()
    except Exception as e: LOG.append(f'xbrl: {e}')
    return DATA

def write():
    for p in periods():
        if p not in DATA: continue
        d = DATA[p]
        json.dump({'period': p, 'sources': d['src'], 'notes': d['notes'], 'comments': d['cmt'], 'x': d['x']},
                  open(os.path.join(D, f'{p}.json'), 'w'), indent=1, sort_keys=True)

if __name__ == '__main__':
    run()
    if '--write' in sys.argv: write()
    for p in periods():
        x = DATA.get(p, {}).get('x', {})
        print(p, x.get('pl_basis', '')[:28].ljust(28), {k: round(x[k], 2) if isinstance(x.get(k), float) else x.get(k) for k in
                  ('rev', 'ebit', 'ni', 'eps_cont', 'adj_eps', 'adj_ni', 'oa_tot', 'cf_cfo', 'bs_ta', 'bs_shares', 'dps', 'recast')})
    print('\n'.join(LOG))
