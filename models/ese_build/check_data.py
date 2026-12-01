"""Consistency checks on the normalised ESCO data: statement arithmetic, segment sums, EBIT / EBITDA / adjusted bridges vs the
published figures, EPS, cash-flow and balance-sheet tie-outs, quarters vs fiscal years, and XBRL cross-checks."""
import normalize, xbrl
D = normalize.run()
def x(p): return D.get(p, {}).get('x', {})
def n(v): return v or 0.0
bad, ok, exc = [], [0], []
EXC = {      # known, documented exceptions: (period, check) -> reason
    ('FY2017', 'oa_tot sum-q'): 'Q1 FY17 adjusted EPS was not published (Mayday step-up not adjusted at the time); FY2017 adjusted figures include Q1 items',
    ('FY2013', 'ord_tot sum-q'): 'orders as originally reported: Q1-Q2 FY13 include Aclara (discontinued from Q3 FY13); the FY total excludes it',
    ('FY2025', 'ord_tot sum-q'): 'orders as originally reported: Q1-Q2 FY25 include VACCO (discontinued from Q3 FY25); the FY total excludes it',
}
def chk(name, a, b, tol=0.11):
    if a is None or b is None: return
    ok[0] += 1
    if abs(a - b) > tol:
        key = tuple(name.split(' ', 1))
        (exc if key in EXC else bad).append(f'{name}: {a:.3f} vs {b:.3f} ({a - b:+.3f})' + (f'  [{EXC[key]}]' if key in EXC else ''))
SEGS = normalize.SEGS
for p in normalize.periods():
    v = x(p)
    if not v.get('rev'): bad.append(f'{p}: no P&L'); continue
    seg10k = v.get('pl_basis', '').endswith('10-K comparative')
    stol = 0.25 if seg10k else 0.11
    ebt = v['rev'] - n(v.get('cogs')) - n(v.get('sga')) - n(v.get('amort')) - n(v.get('oth')) - n(v.get('oth_op')) - n(v.get('int_exp'))
    chk(f'{p} ebt', ebt, v['ebt'])
    chk(f'{p} cont', v['ebt'] - v['tax'], v['cont'])
    chk(f'{p} ni', v['cont'] + n(v.get('disc')), v['ni'])
    if v.get('sr_ad') is not None:
        chk(f'{p} seg sales', sum(n(v.get(f'sr_{s}')) for s in SEGS), v['rev'], stol)
        chk(f'{p} seg ebit', sum(n(v.get(f'se_{s}')) for s in SEGS) + n(v.get('corp')), v.get('ebit_pub'), stol)
    chk(f'{p} ebit pub', v['ebit'], v.get('ebit_pub'), stol)
    chk(f'{p} eps cont', v['cont'] / v['sh_d'], v.get('eps_cont'), 0.0101)
    if v.get('adj_ebit_pub') is not None:
        chk(f'{p} adj seg ebit', sum(n(v.get(f'sa_{s}')) for s in SEGS) + n(v.get('corp_adj')), v['adj_ebit_pub'])
    if v.get('adj_ni_pub') is not None:
        bridge = v['cont'] + v['oa_tot'] + v['oa_int'] - (n(v.get('tax_adj')) - v['tax'])
        chk(f'{p} adj ni bridge', bridge, v['adj_ni_pub'], 0.15)
    if v.get('adj_eps') is not None:
        chk(f'{p} adj eps', v['adj_ni'] / v['sh_d'], v['adj_eps'], 0.0151 if v.get('adj_basis') == 'table' else 0.0051)
    if v.get('ebitda_pub') is not None and v.get('dda_pl') is not None:
        chk(f'{p} ebitda', v['ebit'] + v['dda_pl'], v['ebitda_pub'])
    if v.get('ebitda_adj_pub') is not None and v.get('dda_adj_pub') is not None:
        chk(f'{p} adj ebitda', v['adj_ebit_pub'] + v['dda_adj_pub'], v['ebitda_adj_pub'])
    if v.get('cf_cfo') is not None:
        chk(f'{p} cf net', v['cf_cfo'] + v['cf_cfi'] + v['cf_cff'] + n(v.get('cf_fx')), v['cf_net'])
        chk(f'{p} cash', n(v.get('cf_beg')) + v['cf_net'], v.get('cf_end'))
        chk(f'{p} cash vs bs', v.get('cf_end'), v.get('bs_cash'))
    if v.get('bs_ta') is not None:
        chk(f'{p} bs', v['bs_ta'], v['bs_tle'])
    if v.get('ord_tot') is not None and v.get('bkb_tot') is not None:
        chk(f'{p} backlog roll', v['bkb_tot'] + v['ord_tot'] - v['bks_tot'], v.get('bkl_tot'))
# quarters vs years
for y in range(2013, 2027):
    yy = str(y)[2:]
    for k in ('rev', 'cogs', 'sga', 'amort', 'ebt', 'tax', 'cont', 'ni', 'sr_ad', 'sr_usg', 'sr_test', 'sr_tp', 'se_ad', 'se_usg', 'se_test', 'corp',
              'adj_ebit_pub', 'adj_ni_pub', 'oa_tot', 'cf_cfo', 'cf_capex', 'cf_div', 'cf_bb', 'cf_dda', 'cf_sbc', 'ord_tot', 'dps'):
        qs = [x(f'Q{q}-{yy}').get(k) for q in (1, 2, 3, 4)]
        if all(q is not None for q in qs): chk(f'FY{y} {k} sum-q', sum(qs), x(str(y)).get(k), 0.35 if k != 'dps' else 0.001)
# XBRL cross-checks (first-filed annual facts vs the model's annual basis; differences are recasts)
for y in range(2010, 2027):
    v = x(str(y))
    rv = xbrl.first_of(['SalesRevenueNet', 'Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax'], y, 'FY', pick='last')
    def near(m, c):      # model value vs XBRL as first filed or as latest filed (recast years take the following-year comparative)
        f, l = xbrl.value(c, y, 'FY', pick='first'), xbrl.value(c, y, 'FY', pick='last')
        if m is None or f is None: return
        return chk(f'{y} xbrl {c}', m, f if abs(m - f) <= abs(m - (l if l is not None else f)) else l, 0.6)
    near(v.get('ni'), 'NetIncomeLoss'); near(v.get('cf_cfo'), 'NetCashProvidedByUsedInOperatingActivities')
    chk(f'{y} xbrl ta', v.get('bs_ta'), xbrl.value('Assets', y, 'I', 4, pick='first'), 0.6)
    if rv is not None and v.get('rev') is not None and abs(rv - v['rev']) > 0.6: exc.append(f'{y} xbrl rev (latest-filed {rv:.1f} vs model {v["rev"]:.1f}; recast basis)')
print('\n'.join(bad) or 'all checks pass')
print('-- documented exceptions --'); print('\n'.join(exc))
print(f'{ok[0]} checks, {len(bad)} issues, {len(exc)} documented')
