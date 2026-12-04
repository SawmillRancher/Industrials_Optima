"""Consistency checks on the normalised Melrose data: statement arithmetic, segment sums, the operating-profit / profit-after-tax
bridges to the published adjusted measures, EPS, adjusted EBITDA, cash-flow and balance-sheet tie-outs, the company free-cash-flow
reconciliation, net debt, and half years vs full years."""
import normalize
D = normalize.run()
def x(p): return D.get(p, {}).get('x', {})
def n(v): return v or 0.0
bad, ok, info = [], [0], []
def chk(name, a, b, tol=1.01):
    if a is None or b is None: return
    ok[0] += 1
    if abs(a - b) > tol: bad.append(f'{name}: {a:.2f} vs {b:.2f} ({a - b:+.2f})')
OC = normalize.OCATS
BSA = ['bs_gwint', 'bs_ppe', 'bs_invt', 'bs_dta', 'bs_deriv_anc', 'bs_orec', 'bs_pens_a', 'bs_inv', 'bs_rec', 'bs_deriv_ac', 'bs_oca', 'bs_cash']
BSL = ['bs_pay', 'bs_debt_c', 'bs_lease_c', 'bs_deriv_lc', 'bs_tax_l', 'bs_prov_c', 'bs_opay', 'bs_debt_nc', 'bs_lease_nc', 'bs_deriv_lnc', 'bs_dtl', 'bs_pens_l', 'bs_prov_nc']
for p in normalize.periods():
    v = x(p)
    if not v: bad.append(f'{p}: no data'); continue
    chk(f'{p} gp', v['rev'] - v['cos'], v['gp']); chk(f'{p} op', v['gp'] - v['opex'], v['op'])
    chk(f'{p} pbt', v['op'] - v['fin_cost'] + v['fin_inc'], v['pbt']); chk(f'{p} pat', v['pbt'] - v['tax'], v['pat'])
    chk(f'{p} seg rev', v['eng_rev'] + v['air_rev'], v['rev'])
    chk(f'{p} seg adj op', v['eng_oi'] + v['air_oi'] + v['corp'], v['adj_op_pub'])
    chk(f'{p} seg op', n(v.get('eng_op')) + n(v.get('air_op')) + n(v.get('corp_op')), v['op'])
    items = sum(n(v.get('oa_' + c)) for c in OC)
    chk(f'{p} adj op bridge', v['op'] + items, v['adj_op_pub'])
    chk(f'{p} adj pbt bridge', v['pbt'] + items + v['oa_fin'], v['adj_pbt_pub'])
    chk(f'{p} adj pat bridge', v['pat'] + items + v['oa_fin'] + v['oa_tax'], v['adj_pat_pub'])
    if v.get('sh_d'): chk(f'{p} eps', (v['pat'] - n(v.get('nci_cont'))) / (v['sh_d'] if v['pat'] > 0 else v['sh_b']) * 100, v['eps_d'], 0.16)
    if v.get('sh_da'): chk(f'{p} adj eps', v['adj_pat_pub'] / v['sh_da'] * 100, v['e_pub'], 0.16)
    if v.get('ebitda_pub') is not None: chk(f'{p} adj ebitda', v['adj_op_pub'] + v['cf_dep'] + v['cf_sw'], v['ebitda_pub'])
    if v.get('cf_cfo') is not None:
        chk(f'{p} cfo', sum(v[k] for k in ('cf_adjop', 'cf_dep', 'cf_sw', 'cf_restr', 'cf_pens', 'cf_inv', 'cf_rec', 'cf_pay', 'cf_tax', 'cf_intl', 'cf_intlease', 'cf_oop')), v['cf_cfo'])
        chk(f'{p} cf adj op', v['cf_adjop'], v['adj_op_pub'])
        tot = v['cf_cfo'] + v['cf_cfi'] + v['cf_cff'] + v['cf_disc_o'] + v['cf_disc_i'] + v['cf_disc_f']
        chk(f'{p} net change', tot, v['cf_net']); chk(f'{p} cash', v['cf_beg'] + v['cf_net'] + v['cf_fx'], v['cf_end'])
        if v.get('fr_debt') is not None: chk(f'{p} fcf recon', v['cf_net'] + v['fr_debt'] + v['fr_eq'] + v['fr_ad'], v['fcf_pub'])
        else: info.append(f'{p}: no glossary FCF reconciliation')
        if v.get('fr_debt') is not None: chk(f'{p} fcf debt lines', -v['fr_debt'], v['cf_debt'] + v['cf_dcost'], 0.5)
    if v.get('bs_ta') is not None:
        chk(f'{p} assets', sum(v[k] for k in BSA), v['bs_ta']); chk(f'{p} liabilities', sum(v[k] for k in BSL), v['bs_tl'])
        chk(f'{p} bs', v['bs_ta'] - v['bs_tl'], v['bs_teq']); chk(f'{p} cash vs cf', v['bs_cash'] - n(v.get('overdraft')), v['cf_end'])
        if v.get('nd_pub') is not None and abs(v['debt_tot'] - v['bs_cash'] - v['nd_pub']) > 0.5:
            info.append(f"{p}: debt - cash {v['debt_tot'] - v['bs_cash']:.0f} vs published net debt {v['nd_pub']:.0f} (fair-value adjustment excluded by the company)")
for y in range(2022, 2026):
    h, f = x(f'H1-{str(y)[2:]}'), x(str(y))
    for k in ('rev', 'adj_op_pub', 'eng_rev', 'air_rev', 'eng_oi', 'air_oi'):
        if h.get(k) is not None and f.get(k) is not None and not (0 < h[k] < f[k]): info.append(f'{y} {k}: H1 {h[k]} vs FY {f[k]} (H2 = {f[k] - h[k]})')
    if h.get('cf_beg') is not None and f.get('cf_beg') is not None: chk(f'{y} opening cash H1 vs FY', h['cf_beg'], f['cf_beg'])
for a, b in (('2022', 'H1-23'), ('2023', 'H1-24'), ('2024', 'H1-25'), ('2025', 'H1-26')):
    if x(a).get('cf_end') is not None and x(b).get('cf_beg') is not None: chk(f'{a} closing cash vs {b} opening', x(a)['cf_end'], x(b)['cf_beg'])
print('\n'.join(bad) or 'all checks pass')
print(f'{ok[0]} checks, {len(bad)} issues')
print('info:\n  ' + '\n  '.join(info + normalize.LOG))
