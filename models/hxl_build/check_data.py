"""Consistency checks on the normalised Hexcel data: statement arithmetic, segment and market sums, adjusted bridges vs the
published figures, EPS, cash-flow and balance-sheet tie-outs, quarters vs years, and a cross-check to XBRL company facts."""
import normalize, xbrl
D = normalize.run()
def x(p): return D.get(p, {}).get('x', {})
bad, ok = [], [0]
def chk(name, a, b, tol=0.11):
    if a is None or b is None: return
    ok[0] += 1
    if abs(a - b) > tol: bad.append(f'{name}: {a:.3f} vs {b:.3f} ({a - b:+.3f})')
for p in normalize.periods():
    v = x(p)
    chk(f'{p} operating income', v['gp'] - v['sga'] - v['rd'] - v['othop'], v['op'])
    chk(f'{p} gross margin', v['rev'] - v['cogs'], v['gp'])
    chk(f'{p} net income', v['op'] - v['int_exp'] - v['nonop'] - v['tax'] + v['eq'] + v['disc'], v['ni'])
    chk(f'{p} segment sales', v['sr_cm'] + v['sr_ep'], v['rev'])
    chk(f'{p} segment operating income', v['so_cm'] + v['so_ep'] + v['so_corp'], v['op'])
    chk(f'{p} segment x market (CM)', v['cm_ca'] + v['cm_dso'], v['sr_cm'])
    chk(f'{p} segment x market (EP)', v['ep_ca'] + v['ep_dso'], v['sr_ep'])
    chk(f'{p} market CA', v['cm_ca'] + v['ep_ca'], v.get('mk_ca'), 0.25)
    chk(f'{p} market DSO', v['cm_dso'] + v['ep_dso'], v.get('mk_dso'), 0.25)
    chk(f'{p} gaap eps', v['ni'] / v['sh_d'], v['eps_d'], 0.0101)
    chk(f'{p} adjusted eps', v['adj_ni_pub'] / v['sh_d'], v['e_pub'], 0.0101)
    if v.get('ebitda_pub') is not None: chk(f'{p} company adjusted EBITDA', v['adj_op_pub'] + v['cf_dda'] + v['cf_sbc'], v['ebitda_pub'], 0.25)
    chk(f'{p} cash', v['cf_beg'] + v['cf_net'], v['cf_end']); chk(f'{p} cash vs bs', v['cf_end'], v['bs_cash'])
    if v.get('fcf_pub') is not None: chk(f'{p} free cash flow', v['cf_cfo'] + v['cf_capex'], v['fcf_pub'], 0.15)
    chk(f'{p} balance sheet', v['bs_ta'], v['bs_tle'])
    chk(f'{p} debt', v['debt_st'] + v['debt_lt'], v['bs_std'] + v['bs_ltd'])
for y in range(normalize.YQ0, normalize.YC):
    yy = str(y)[2:]
    for k in ('rev', 'cogs', 'sga', 'rd', 'othop', 'op', 'tax', 'ni', 'sr_cm', 'sr_ep', 'so_cm', 'so_ep', 'cm_ca', 'cm_dso', 'ep_ca', 'ep_dso', 'adj_op_pub', 'adj_ni_pub',
              'cf_cfo', 'cf_capex', 'cf_dda', 'cf_sbc', 'cf_bb', 'cf_div'):
        qs = [x(f'Q{q}-{yy}').get(k) for q in (1, 2, 3, 4)]
        if all(q is not None for q in qs): chk(f'FY{y} {k} sum of quarters', sum(qs), x(str(y)).get(k), 0.35)
        else: bad.append(f'FY{y} {k}: quarters missing')
# XBRL company facts (as first filed in the 10-K / 10-Q) vs the releases
nx = 0
for p in normalize.periods():
    y, q = (int(p), 4) if p.isdigit() else (int('20' + p[-2:]), int(p[1]))
    kind = 'YTD' if p.isdigit() else 'Q'
    for k, tags in (('rev', ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'SalesRevenueNet']), ('op', ['OperatingIncomeLoss']), ('ni', ['NetIncomeLoss'])):
        for t in tags:
            f = xbrl.value(t, y, q, kind)
            if f is not None: nx += 1; chk(f'{p} XBRL {k}', x(p)[k], f, 0.11); break
    f = xbrl.value('Assets', y, q, 'I')
    if f is not None: nx += 1; chk(f'{p} XBRL total assets', x(p)['bs_ta'], f, 0.11)
print('\n'.join(bad) or 'all checks pass')
print(f'{ok[0]} checks ({nx} against XBRL), {len(bad)} issues')
