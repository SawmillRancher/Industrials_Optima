"""Data consistency checks on the normalised Flowserve data (run after extract.py). Prints every failure; exit code 0 always."""
import normalize, sys
D = normalize.run()
n = fails = 0
def chk(per, name, a, b, tol=0.06):
    global n, fails
    if a is None or b is None: return
    n += 1
    if abs(a - b) > tol:
        fails += 1; print(f'FAIL {per:6s} {name:42s} {a:12.3f} vs {b:12.3f}  diff {a - b:+.3f}')
def q_of(p): return None if p.isdigit() else (2000 + int(p[3:]), int(p[1]))
for per in sorted(D, key=lambda p: (int(p) if p.isdigit() else 2000 + int(p[3:]) + int(p[1]) / 10)):
    x = D[per]['x']; G = x.get
    if 'rev' not in x: print('MISSING income statement', per); continue
    chk(per, 'rev - cogs = gp', x['rev'] - x['cogs'], x['gp'])
    chk(per, 'gp - sga + gain + affiliates = oi', x['gp'] - x['sga'] + x['gain'] + x['aff'], x['oi'])
    ebt = x['oi'] - x['int_exp'] + x['int_inc'] + x['oth'] + x['debt_ext']
    chk(per, 'ebt - tax + disc - nci = ni', ebt - x['tax'] + x['disc'] - x['nci'], x['ni'])
    if G('sh_d') and G('eps_d') is not None: chk(per, 'ni / diluted shares = EPS', x['ni'] / x['sh_d'], x['eps_d'], 0.0151)
    if G('p_sales') is not None and G('c_sales') is not None:
        chk(per, 'segment sales vs consolidated (elims < 3%)', (x['p_sales'] + x['c_sales']) / x['rev'], 1.0, 0.05)
    if G('p_oe') is not None: chk(per, 'OE + aftermarket = sales', x['p_oe'] + x['p_am'] + x['c_oe'] + x['c_am'], x['rev'], 0.15)
    if G('adj_oi_pub') is not None:
        chk(per, 'non-GAAP: reported OI in release = OI + basis', x['ng_rep_oi'], x['oi'] + x['oa_basis'], 0.06)
        chk(per, 'OI + items = published adjusted OI', x['oi'] + x['oa_basis'] + x['oa_realign'] + x['oa_acq'] + x['oa_amort'] + x['oa_disc'], x['adj_oi_pub'], 0.06)
    if G('adj_eps_pub') is not None and G('adj_ni_pub') is not None and G('sh_d'):
        chk(per, 'adjusted NI / diluted shares = adjusted EPS', x['adj_ni_pub'] / x['sh_d'], x['adj_eps_pub'], 0.0151)
    if 'bs_ta' in x:
        chk(per, 'assets = components', x['bs_tca'] + x['bs_ppe'] + x['bs_gw'] + x['bs_int'] + x['bs_onca'], x['bs_ta'])
        chk(per, 'other current assets >= 0', min(x['bs_oca'], 0), 0)
        chk(per, 'other liabilities >= 0', min(x['bs_ol'], 0), 0)
    if 'cf_cfo' in x:
        if G('cf_net_pub') is not None: chk(per, 'CFO + CFI + CFF + FX = net change', x['cf_net'], x['cf_net_pub'])
        if G('cf_beg') is not None and G('cf_end') is not None: chk(per, 'beginning cash + net change = ending cash', x['cf_beg'] + x['cf_net'], x['cf_end'], 0.06)
    else: print('MISSING cash flow', per)
# quarters vs fiscal year
for y in range(2013, 2026):
    qs = [D.get(f'Q{q}-{str(y)[2:]}', {}).get('x', {}) for q in (1, 2, 3, 4)]; a = D[str(y)]['x']
    for k in ('rev', 'gp', 'oi', 'ni', 'cf_cfo', 'cf_capex', 'p_sales', 'c_sales', 'adj_oi_pub'):      # bookings: orders cancelled within the year-to-date period are removed, so quarters need not sum
        if all(k in q for q in qs) and k in a: chk(str(y), f'sum of quarters = FY: {k}', sum(q[k] for q in qs), a[k], 3.0 if k in ('p_sales', 'c_sales') else 0.85 if k == 'adj_oi_pub' else 0.06)
print(f'{n} checks, {fails} failures')
