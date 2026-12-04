"""Harmonise the extracted Melrose data (data/<period>.json) into flat model keys: DATA[period]['x'][key] (GBP m; per-share in pence).

Periods: H1-22 ... H1-26 (six months to 30 June) and 2022 ... 2025 (years to 31 December). Second halves are not stored: the
workbook derives them as formulas (H2 = FY - H1; balance sheet = year end).
Basis: every period as originally reported in its own results announcement (FCA National Storage Mechanism), except 2022 and
H1-22, which are the restated comparatives (continuing operations after the Dowlais demerger of 20-Apr-2023) of the FY2023
Final Results and the 2023 Half-year report. Balance sheets before 30-Jun-2023 include Dowlais and are not used.
FY2019-FY2021 carry only the pre-demerger group's Aerospace segment (memo rows).
"""
import json, glob, os

BASE = os.path.dirname(os.path.abspath(__file__))
DATA, LOG, REC = {}, [], {}
MAN = json.load(open(os.path.join(BASE, 'manual_items.json')))

def N(x): return x if isinstance(x, (int, float)) and not isinstance(x, bool) else 0.0
def num(x): return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None

def periods():
    out = []
    for y in range(2022, 2027):
        out.append(f'H1-{str(y)[2:]}')
        if y <= 2025: out.append(str(y))
    return out

def put(p, k, v):
    if v is None: return
    DATA.setdefault(p, {}).setdefault('x', {})[k] = round(v, 6) if isinstance(v, float) else v

def load():
    for f in glob.glob(os.path.join(BASE, 'data', '*.json')):
        k = os.path.basename(f)[:-5]
        if not k.startswith('_'): REC[k] = json.load(open(f))

def lines(lst):
    return [(str(l), v) for l, v in (lst or []) if num(v) is not None]

# adjusting items (note 4a) -> model lines, by label keyword (first match wins)
ACAT = [('amort', ('amortisation of intangible',)), ('restr', ('restructuring',)), ('deriv', ('derivative',)),
        ('acqd', ('acquisition and disposal',)), ('impair', ('impairment',)), ('eqs', ('equity-settled', 'equity settled')),
        ('gg', ('garden grove',))]
OCATS = ['amort', 'restr', 'deriv', 'acqd', 'impair', 'eqs', 'gg', 'oth']
def acat(label):
    l = label.lower()
    for c, keys in ACAT:
        if any(k in l for k in keys): return c
    return 'oth'

# glossary free-cash-flow reconciliation lines -> debt / equity / acquisition-disposal-other buckets
def fcat(label):
    l = label.lower()
    if 'borrowing' in l or 'debt finance' in l or 'raising debt' in l: return 'debt'
    if 'dividend' in l or 'own shares' in l or 'compensation scheme' in l or 'shareholders' in l: return 'eq'
    return 'ad'

def do_pl(p):
    r = REC.get(p)
    if not r: LOG.append(f'{p}: no record'); return
    i, s, a, n = r['is'], r['seg'], r.get('adj') or {}, r.get('ngaap') or {}
    for k in ('rev', 'cos', 'gp', 'opex', 'op', 'fin_cost', 'fin_inc', 'pbt', 'tax'): put(p, k, num(i.get(k)))
    put(p, 'pat', num(i.get('pat_cont')))
    put(p, 'disc', N(i.get('disc'))); put(p, 'nci', N(i.get('nci')))
    for k in ('eps_b', 'eps_d', 'sh_b', 'sh_d'): put(p, k, num(i.get(k)))
    put(p, 'sh_da', num(i.get('sh_d_adj')) or num(i.get('sh_d')))
    put(p, 'adj_op_pub', num(i.get('adj_op'))); put(p, 'adj_pbt_pub', num(i.get('adj_pbt'))); put(p, 'adj_pat_pub', num(i.get('adj_pat')))
    put(p, 'e_pub', num(i.get('adj_eps_d'))); put(p, 'e_pub_b', num(i.get('adj_eps_b')))
    di, df = num(i.get('dps_interim')), num(i.get('dps_final'))
    put(p, 'dps_int', di); put(p, 'dps_fin', df)
    if p.isdigit() and di is not None and df is not None: put(p, 'dps', round(di + df, 4))
    elif not p.isdigit(): put(p, 'dps', di)
    put(p, 'ps_basis', i.get('per_share_basis'))
    # segments
    e, f, c = s.get('engines') or {}, s.get('airframes') or {}, s.get('corporate') or {}
    put(p, 'eng_rev', num(e.get('rev'))); put(p, 'eng_oi', num(e.get('adj_op'))); put(p, 'eng_op', num(e.get('op')))
    put(p, 'air_rev', num(f.get('rev'))); put(p, 'air_oi', num(f.get('adj_op'))); put(p, 'air_op', num(f.get('op')))
    put(p, 'corp', num(c.get('adj_op'))); put(p, 'corp_op', num(c.get('op')))
    for seg, d in (('eng', e), ('air', f)):
        put(p, f'{seg}_capex', num(d.get('capex'))); put(p, f'{seg}_dep', num(d.get('dep_owned'))); put(p, f'{seg}_depl', num(d.get('dep_leased')))
    put(p, 'air_name', f.get('name'))
    g = s.get('geo_rev') or {}
    for k, kk in (('uk', 'geo_uk'), ('rest_of_europe', 'geo_eu'), ('north_america', 'geo_na'), ('other', 'geo_oth')): put(p, kk, num(g.get(k)))
    put(p, 'rev_pit', num(s.get('rev_point_in_time'))); put(p, 'rev_ot', num(s.get('rev_over_time')))
    # adjusting items
    tot = {c_: 0.0 for c_ in OCATS}; labs = {c_: [] for c_ in OCATS}
    for lab, v in lines(a.get('items')):
        c_ = acat(lab); tot[c_] += v
        if v: labs[c_].append(f'{lab} {v:,.0f}')
    for c_ in OCATS:
        put(p, f'oa_{c_}', tot[c_]); put(p, f'oa_{c_}_lab', '; '.join(labs[c_]))
    fin = lines(a.get('fin_items'))
    put(p, 'oa_fin', sum(v for _, v in fin)); put(p, 'oa_fin_lab', '; '.join(f'{l} {v:,.0f}' for l, v in fin if v))
    tax = lines(a.get('tax_items'))
    put(p, 'oa_tax', sum(v for _, v in tax)); put(p, 'oa_tax_lab', '; '.join(f'{l} {v:,.0f}' for l, v in tax if v))
    put(p, 'oa_total_op', num(a.get('total_op'))); put(p, 'oa_total_pbt', num(a.get('total_pbt'))); put(p, 'oa_total_pat', num(a.get('total_pat')))
    # APMs
    if p.isdigit(): put(p, 'ebitda_pub', num(n.get('adj_ebitda')))
    put(p, 'ebitda_cov', num(n.get('adj_ebitda_covenant')))
    put(p, 'fcf_pub', num(n.get('fcf'))); put(p, 'fcf_pre_pub', num(n.get('fcf_pre_int_tax')))
    put(p, 'nd_pub', num(n.get('net_debt'))); put(p, 'lev_pub', num(n.get('leverage'))); put(p, 'icov_pub', num(n.get('interest_cover')))
    fr = {'debt': 0.0, 'eq': 0.0, 'ad': 0.0}; frl = {'debt': [], 'eq': [], 'ad': []}
    rec = lines(n.get('fcf_recon'))
    if rec:
        for lab, v in rec:
            ll = lab.lower()
            if ll.startswith('free cash flow') or 'net increase' in ll or 'net decrease' in ll or 'net (decrease)' in ll or 'net increase/(decrease)' in ll: continue
            b = fcat(lab); fr[b] += v
            if v: frl[b].append(f'{lab} {v:,.0f}')
        for b in fr:
            put(p, f'fr_{b}', fr[b]); put(p, f'fr_{b}_lab', '; '.join(frl[b]))
    for lab, v in lines(n.get('fcf_table')):
        ll = lab.lower()
        if 'unbilled' in ll or 'variable consideration' in ll: put(p, 'ft_unbilled', v)
        elif 'gtf' in ll or 'powder' in ll: put(p, 'ft_gtf', v)
        elif ll.startswith('restructuring'): put(p, 'ft_restr', v)
        elif 'capital expenditure' in ll: put(p, 'ft_capex', v)
        elif 'factoring' in ll and 'pre' not in ll: put(p, 'ft_fact', v)
    x = r.get('x') or {}
    put(p, 'vc', num((s.get('kpis') or {}).get('variable_consideration'))); put(p, 'restr_cash', num(x.get('restructuring_cash')))
    for k, kk in (('overdraft', 'overdraft'), ('unbilled', 'unbilled'), ('unbilled_increase', 'unbilled_inc'), ('factoring', 'factoring'),
                  ('treasury', 'treasury'), ('buyback_shares', 'bb_sh_pub'), ('buyback_cost', 'bb_cost_pub'),
                  ('buyback_avg_px', 'bb_px_pub'), ('fx_usd_avg', 'fx_usd'), ('fx_eur_avg', 'fx_eur'), ('gtf_pmi', 'gtf_pmi')):
        put(p, kk, num(x.get(k)))

def do_cf(p):
    r = REC.get(p)
    c = (r or {}).get('cf')
    if not c or num(c.get('cfo_cont')) is None: LOG.append(f'{p}: no cash flow'); return
    put(p, 'cf_adjop', num(c.get('adj_op'))); put(p, 'cf_dep', N(c.get('dep_ppe'))); put(p, 'cf_sw', N(c.get('amort_sw')))
    put(p, 'cf_restr', N(c.get('restr_prov'))); put(p, 'cf_pens', N(c.get('pension')))
    put(p, 'cf_inv', N(c.get('inv'))); put(p, 'cf_rec', N(c.get('rec'))); put(p, 'cf_pay', N(c.get('pay')))
    put(p, 'cf_tax', N(c.get('tax_paid'))); put(p, 'cf_intl', N(c.get('int_loans'))); put(p, 'cf_intlease', N(c.get('int_lease')))
    oop = lines(c.get('other_op_lines'))
    put(p, 'cf_oop', sum(v for _, v in oop)); put(p, 'cf_oop_lab', '; '.join(f'{l} {v:,.0f}' for l, v in oop if v))
    put(p, 'cf_cfo', c['cfo_cont']); put(p, 'cf_disc_o', N(c.get('cfo_disc')))
    put(p, 'cf_capex', N(c.get('capex_ppe'))); put(p, 'cf_ppeproc', N(c.get('ppe_proceeds'))); put(p, 'cf_swdev', N(c.get('sw_dev')))
    put(p, 'cf_acq', N(c.get('acq'))); put(p, 'cf_disp', N(c.get('disp_bus')))
    cfi = num(c.get('cfi_cont')) if num(c.get('cfi_cont')) is not None else num(c.get('cfi'))
    oinv = [(l, v) for l, v in lines(c.get('other_inv_lines'))]
    if num(c.get('interest_received')): oinv.append(('Interest received', c['interest_received']))
    put(p, 'cf_oinv', cfi - N(c.get('capex_ppe')) - N(c.get('ppe_proceeds')) - N(c.get('sw_dev')) - N(c.get('acq')) - N(c.get('disp_bus')))
    put(p, 'cf_oinv_lab', '; '.join(f'{l} {v:,.0f}' for l, v in oinv if v))
    put(p, 'cf_cfi', cfi); put(p, 'cf_disc_i', N(c.get('cfi_disc')))
    cff = num(c.get('cff_cont')) if num(c.get('cff_cont')) is not None else num(c.get('cff'))
    put(p, 'cf_debt', N(c.get('repay')) + N(c.get('draw'))); put(p, 'cf_dcost', N(c.get('debt_costs'))); put(p, 'cf_lease', N(c.get('lease_principal')))
    put(p, 'cf_bb', N(c.get('own_shares'))); put(p, 'cf_div', N(c.get('dividends')))
    ofin = lines(c.get('other_fin_lines'))
    put(p, 'cf_ofin', cff - N(c.get('repay')) - N(c.get('draw')) - N(c.get('debt_costs')) - N(c.get('lease_principal')) - N(c.get('own_shares')) - N(c.get('dividends')))
    put(p, 'cf_ofin_lab', '; '.join(f'{l} {v:,.0f}' for l, v in ofin if v))
    put(p, 'cf_cff', cff); put(p, 'cf_disc_f', N(c.get('cff_disc')))
    put(p, 'cf_disc', N(c.get('cfo_disc')) + N(c.get('cfi_disc')) + N(c.get('cff_disc')))
    put(p, 'cf_fx', N(c.get('fx'))); put(p, 'cf_net', num(c.get('net_change')))
    put(p, 'cf_beg', num(c.get('beg'))); put(p, 'cf_end', num(c.get('end')))

BSMAP = [('bs_gwint', ('gw_int',)), ('bs_ppe', ('ppe',)), ('bs_invt', ('investments', 'eai')), ('bs_dta', ('dta',)), ('bs_deriv_anc', ('deriv_a_nc',)),
         ('bs_orec', ('other_rec_nc',)), ('bs_pens_a', ('pension_surplus',)), ('bs_inv', ('inv',)), ('bs_rec', ('rec',)), ('bs_deriv_ac', ('deriv_a_c',)),
         ('bs_oca', ('tax_a', 'hfs_a')), ('bs_cash', ('cash',)), ('bs_ta', ('ta',)),
         ('bs_pay', ('pay',)), ('bs_debt_c', ('debt_c',)), ('bs_lease_c', ('lease_c',)), ('bs_deriv_lc', ('deriv_l_c',)), ('bs_tax_l', ('tax_l', 'hfs_l')),
         ('bs_prov_c', ('prov_c',)), ('bs_opay', ('other_pay_nc',)), ('bs_debt_nc', ('debt_nc',)), ('bs_lease_nc', ('lease_nc',)),
         ('bs_deriv_lnc', ('deriv_l_nc',)), ('bs_dtl', ('dtl',)), ('bs_pens_l', ('pension_l',)), ('bs_prov_nc', ('prov_nc',)),
         ('bs_tl', ('tl',)), ('bs_eq', ('eq_parent',)), ('bs_nci', ('nci',)), ('bs_teq', ('teq',))]
def do_bs(p):
    r = REC.get(p)
    b = (r or {}).get('bs')
    if not b or num(b.get('ta')) is None: return
    if 'dowlais' in str(b.get('scope', '')).lower() or 'pre-demerger' in str(b.get('scope', '')).lower() or p in ('2022', 'H1-22'):
        LOG.append(f'{p}: balance sheet includes Dowlais (pre-demerger) - not used'); return
    for k, src in BSMAP:
        put(p, k, sum(N(b.get(s)) for s in src))
    put(p, 'debt_tot', N(b.get('debt_c')) + N(b.get('debt_nc')))
    put(p, 'lease_tot', N(b.get('lease_c')) + N(b.get('lease_nc')))
    x = r.get('x') or {}
    put(p, 'bs_shares', num(x.get('shares_out'))); put(p, 'overdraft', N(x.get('overdraft')))
    # manual period facts (company-stated; manual_items.json)
def do_man():
    for p, d in (MAN.get('period_facts') or {}).items():
        for k, v in d.items():
            if k != 'src': put(p, k, v)

def do_memo():
    f = os.path.join(BASE, 'data', '_aero_memo.json')
    if not os.path.exists(f): return
    m = json.load(open(f))
    for y in ('2019', '2020', '2021'):
        d = m.get(y) or {}
        put(y, 'aero_rev_memo', num(d.get('aero_rev'))); put(y, 'aero_oi_memo', num(d.get('aero_adj_op')))

def run():
    load()
    for p in periods():
        do_pl(p); do_cf(p); do_bs(p)
    do_memo(); do_man()
    return DATA

if __name__ == '__main__':
    run()
    for p in ['2019', '2020', '2021'] + periods():
        x = DATA.get(p, {}).get('x', {})
        print(p, {k: x.get(k) for k in ('rev', 'op', 'adj_op_pub', 'adj_pat_pub', 'e_pub', 'sh_d', 'cf_cfo', 'fcf_pub', 'bs_ta', 'bs_shares', 'debt_tot', 'aero_rev_memo')})
    print('\n'.join(LOG))
