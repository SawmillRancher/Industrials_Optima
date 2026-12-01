"""Harmonise the extracted Hexcel data (data/<period>.json) into flat model keys: DATA[period]['x'][key] (USD m).

Basis: every period as originally reported in its own earnings release, except FY2006, which is the prior-year column of the
Q4-2007 release (continuing operations after the 2007 divestitures; two-segment structure). Sales by market: Commercial
Aerospace / Space & Defense / Industrial to Q4-24; from Q1-25 Hexcel reports Commercial Aerospace / Defense, Space & Other.
"Defense, Space & Other" = Space & Defense + Industrial for the earlier periods (a sum of published figures; Commercial
Aerospace is unchanged by the re-presentation), with the old split kept as legacy memo keys.
Cash flow: releases give year-to-date statements; discrete quarters derived (Q2 = H1 - Q1, Q3 = 9M - H1, Q4 = FY - 9M).
Dividends per share = cash dividends paid / weighted basic shares (computed; the releases do not tabulate it).
"""
import json, glob, os

BASE = os.path.dirname(os.path.abspath(__file__))
DATA, LOG, REC = {}, [], {}
MAN = json.load(open(os.path.join(BASE, 'manual_items.json')))
Y0, YQ0, YC, QL = 2006, 2013, 2026, 3          # first annual year, first quarterly year, current year, last actual quarter

def N(x): return x or 0.0
def qk(y, q): return f'Q{q}-{str(y)[2:]}'
def periods():
    out = [str(y) for y in range(Y0, YC)]
    for y in range(YQ0, YC + 1):
        out += [qk(y, q) for q in (1, 2, 3, 4) if not (y == YC and q > QL)]
    return out
def put(p, k, v):
    if v is None: return
    DATA.setdefault(p, {}).setdefault('x', {})[k] = round(v, 6) if isinstance(v, float) else v
def x_(p, k): return DATA.get(p, {}).get('x', {}).get(k)
def load():
    for f in glob.glob(os.path.join(BASE, 'data', '*.json')):
        k = os.path.basename(f)[:-5]
        if not k.startswith('_'): REC[k] = json.load(open(f))

def do_pl(p):
    r = REC[p]; i, s, n = r['is'], r.get('seg', {}), r['ngaap']
    for k in ('rev', 'cogs', 'gp', 'sga', 'rd', 'op', 'ebt', 'tax', 'ni', 'eps_d', 'eps_b', 'sh_b', 'sh_d'): put(p, k, i.get(k))
    put(p, 'othop', N(i.get('othop')) + N(i.get('bcr')))
    put(p, 'int_exp', i['int']); put(p, 'nonop', N(i.get('nonop'))); put(p, 'eq', N(i.get('eq'))); put(p, 'disc', N(i.get('disc')))
    if i.get('nonop_lab'): put(p, 'nonop_lab', '; '.join(i['nonop_lab']))
    # segments (external sales; GAAP operating income; other operating expense incl. business consolidation & restructuring)
    for g in ('cm', 'ep'):
        put(p, f'sr_{g}', s['sales'][g]); put(p, f'so_{g}', s['op'][g])
        sx = N((s.get('othop') or {}).get(g)) + N((s.get('bcr') or {}).get(g))
        put(p, f'sx_{g}', sx); put(p, f'sa_{g}', s['op'][g] + sx)
        put(p, f'sd_{g}', (s.get('dda') or {}).get(g)); put(p, f'sc_{g}', (s.get('capex') or {}).get(g))
    put(p, 'so_corp', s['op']['corp'])
    adj_op = n['adj_op']
    put(p, 'adj_op_pub', adj_op); put(p, 'oa_op', adj_op - i['op'])
    put(p, 'sa_corp', adj_op - x_(p, 'sa_cm') - x_(p, 'sa_ep'))
    lab = '; '.join(f'{l} {v:,.1f}' for l, v in n.get('items', []) if abs(v) > 1e-9)
    if n.get('footnotes'): lab = (lab + ' — ' if lab else '') + n['footnotes']
    put(p, 'oa_op_lab', lab[:900])
    a = n['adj']
    put(p, 'adj_ni_pub', a['adj_ni']); put(p, 'e_pub', a['adj_eps'])
    put(p, 'oa_ni_lab', ('; '.join(f'{l} {v:,.1f} (${e:.2f}/sh)' for l, v, e in a.get('items', []) if abs(v) > 1e-9) or a.get('src', 'no adjusting items'))[:700])
    put(p, 'adj_src', a.get('src') or n.get('adj_op_src') or 'reconciliation table')
    put(p, 'ebitda_pub', n.get('ebitda_pub')); put(p, 'ebitda_lab', n.get('ebitda_label'))
    # sales by segment x market
    m = r.get('mx') or {}; mk = r.get('mk') or {}
    for g in ('cm', 'ep'):
        if f'{g}_ca' not in m: continue
        put(p, f'{g}_ca', m[f'{g}_ca'])
        if f'{g}_dso' in m: put(p, f'{g}_dso', m[f'{g}_dso'])
        else:
            put(p, f'{g}_dso', m[f'{g}_sd'] + m[f'{g}_ind']); put(p, f'{g}_sd', m[f'{g}_sd']); put(p, f'{g}_ind', m[f'{g}_ind'])
    for k in ('ca', 'sd', 'ind', 'dso', 'tot'):
        put(p, f'mk_{k}', mk.get(k))
        if mk.get(k + '_cc') is not None: put(p, f'mk_{k}_cc', mk[k + '_cc'] / 100.0)
        if mk.get(k + '_fx') is not None: put(p, f'mk_{k}_fx', mk[k + '_fx'])
    if 'dso' not in mk and 'sd' in mk: put(p, 'mk_dso', mk['sd'] + mk['ind'])

def cf_lines(c, ni):
    o = {'cf_ni': ni, 'cf_dda': N(c.get('dda')), 'cf_sbc': N(c.get('sbc')), 'cf_def': N(c.get('def'))}
    o['cf_wc'] = c['cfo'] - ni - o['cf_dda'] - o['cf_sbc'] - o['cf_def']
    o['cf_cfo'] = c['cfo']; o['cf_capex'] = c['capex']; o['cf_acq'] = N(c.get('acq')); o['cf_divest'] = N(c.get('divest'))
    o['cf_oinv'] = c['cfi'] - c['capex'] - o['cf_acq'] - o['cf_divest']; o['cf_cfi'] = c['cfi']
    o['cf_bb'] = N(c.get('bb')); o['cf_div'] = N(c.get('div')); o['cf_stock'] = N(c.get('stock'))
    o['cf_ofin'] = c['cff'] - o['cf_bb'] - o['cf_div'] - o['cf_stock']; o['cf_cff'] = c['cff']
    o['cf_fx'] = N(c.get('fx')) + N(c.get('disc'))
    o['cf_net'] = c['cfo'] + c['cfi'] + c['cff'] + o['cf_fx']
    o['fcf_pub'] = c.get('fcf')
    return o

def do_cf():
    for y in range(Y0, YC):
        p = str(y); c = REC[p]['cf']
        for k, v in cf_lines(c, c['ni']).items(): put(p, k, v)
        put(p, 'cf_beg', c['beg']); put(p, 'cf_end', c['end'])
    for y in range(YQ0, YC + 1):
        prev = None
        for q in (1, 2, 3, 4):
            p = qk(y, q)
            if p not in REC: break
            c = REC[p]['cf']; lc = cf_lines(c, c['ni'])
            d = lc if q == 1 else {k: (lc[k] - prev[0][k] if lc[k] is not None and prev[0][k] is not None else None) for k in lc}
            for k, v in d.items(): put(p, k, v)
            put(p, 'cf_beg', c['beg'] if q == 1 else prev[1]); put(p, 'cf_end', c['end'])
            prev = (lc, c['end'])
    for p in periods():
        put(p, 'd_dda', x_(p, 'cf_dda'))
        if x_(p, 'sh_b'): put(p, 'dps', round(-N(x_(p, 'cf_div')) / x_(p, 'sh_b'), 3))

def do_bs(p):
    b = REC[p]['bs']; ta, tca = b['ta'], b['tca']
    put(p, 'bs_cash', b['cash']); put(p, 'bs_ar', b['ar']); put(p, 'bs_inv', b['inv']); put(p, 'bs_oca', tca - b['cash'] - b['ar'] - b['inv'])
    put(p, 'bs_tca', tca); put(p, 'bs_ppe', b['ppe']); put(p, 'bs_gw', b['gwi']); put(p, 'bs_onca', ta - tca - b['ppe'] - b['gwi']); put(p, 'bs_ta', ta)
    std = N(b.get('std'))
    put(p, 'bs_ap', b['ap']); put(p, 'bs_std', std); put(p, 'bs_ocl', b['tcl'] - b['ap'] - std); put(p, 'bs_tcl', b['tcl'])
    put(p, 'bs_ltd', N(b.get('ltd'))); put(p, 'bs_ol', b['tl'] - b['tcl'] - N(b.get('ltd'))); put(p, 'bs_tl', b['tl'])
    put(p, 'bs_eq', b['eq']); put(p, 'bs_nci', 0.0); put(p, 'bs_tle', b['tle'])
    if b.get('sh_issued') is not None and b.get('sh_treasury') is not None: put(p, 'bs_shares', b['sh_issued'] - b['sh_treasury'])
    fac = sum(v for l, v in (REC[p].get('debt') or []) if 'credit facility' in l.lower() or 'revolv' in l.lower())
    put(p, 'debt_st', fac); put(p, 'debt_lt', std + N(b.get('ltd')) - fac)

def run():
    if DATA: return DATA
    load()
    for p in periods():
        do_pl(p); do_bs(p)
    do_cf()
    return DATA

if __name__ == '__main__':
    run()
    for p in periods():
        x = DATA[p]['x']
        print(p, {k: x.get(k) for k in ('rev', 'adj_op_pub', 'sa_cm', 'sa_ep', 'sa_corp', 'cm_ca', 'cm_dso', 'cf_cfo', 'cf_wc', 'dps', 'bs_shares', 'debt_st', 'debt_lt')})
