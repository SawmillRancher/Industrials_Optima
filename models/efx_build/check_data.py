"""Arithmetic and tie-out checks on the normalised Equifax data (Tier 3 of the source-verification loop).
Usage: python3 check_data.py   -> prints every failed check; exit 1 if any fails that is not a documented exception."""
import sys, collections
import normalize as n

TOL = 0.15          # releases are rounded to $0.1m
EXC = {}            # (period, check) -> reason; filled from manual_items.json "check_exceptions"


def main():
    D = n.run()
    EXC.update({tuple(k.split('|')): v for k, v in n.MAN.get('check_exceptions', {}).items()})
    bad, ran = [], 0

    for p in n.periods():
        x = D[p]['x']
        N = lambda k: x.get(k) or 0.0

        def chk(name, a, b, tol=TOL):
            nonlocal ran
            ran += 1
            if a is None or b is None:
                bad.append((p, name, 'missing')); return
            if abs(a - b) > tol:
                bad.append((p, name, round(a - b, 2)))
        chk('opex = cost of services + SG&A + D&A', N('cos') + N('sga') + N('da'), x.get('opex_rep'))
        chk('revenue - opex = operating income', x['rev'] - x['opex_rep'], x['oi_rep'])
        cni = x['oi_rep'] - x['int'] + N('oth') - x['tax'] + N('disc')
        chk('net income attributable', cni - N('nci'), x['ni_rep'], 0.25)
        chk('diluted EPS = NI / diluted shares', x['ni_rep'] / x['sh_dil'], x['eps'], 0.011)
        chk('total assets = sum of lines', sum(N(k) for k in ('bs_cash', 'bs_ar', 'bs_prepaid', 'bs_oca', 'bs_ppe', 'bs_gw', 'bs_indef', 'bs_pia',
                                                             'bs_gwi', 'bs_ppa', 'bs_oa')), x.get('bs_ta_rep'))
        chk('total liabilities = sum of lines', sum(N(k) for k in ('bs_std', 'bs_ap', 'bs_accr', 'bs_sal', 'bs_defrev', 'bs_ocl', 'bs_ltd', 'bs_dtl',
                                                                  'bs_pen', 'bs_oltl', 'bs_cap')), x.get('bs_tl_rep'))
        chk('liabilities + equity', N('bs_tl_rep') + N('bs_rnci') + N('bs_eq') + N('bs_nci'), x.get('bs_tle_rep'))
        chk('total assets = total liabilities and equity', x.get('bs_ta_rep'), x.get('bs_tle_rep'))
        chk('beginning cash + CFO + CFI + CFF + FX = ending cash', N('cf_beg') + N('cf_cfo') + N('cf_cfi') + N('cf_cff') + N('cf_fx'), x.get('cf_end'), 0.25)
        chk('cash-flow ending cash = balance-sheet cash', x.get('cf_end'), x.get('bs_cash'))
        chk('segment revenue sum', sum(N('sr_' + k) for k in n.SEGS), x.get('sr_tot'), 0.25)
        chk('segment revenue total = revenue', x.get('sr_tot'), x['rev'])
        chk('segment operating income + corporate = operating income', sum(N('so_' + k) for k in n.SEGS + ['corp']), x.get('oi_rep'), 0.25)
        if 'a_ni' in x:
            chk('adjusted net income bridge', x['a_start'] + sum(N('a_' + c) for c in n.CATK) + N('a_taximp'), x['a_ni'], 0.25)
            chk('adjusted EPS = adjusted NI / diluted shares', x['a_ni'] / (x.get('a_sh') or x['sh_dil']), x['a_eps'], 0.011)
        else:
            bad.append((p, 'adjusted EPS reconciliation', 'missing'))
        if 'b_ebitda' in x:
            chk('adjusted EBITDA bridge', x['b_ni'] + x['tax'] + x['b_netint'] + x['da'] + x['b_items'], x['b_ebitda'], 0.25)
            chk('segment adjusted EBITDA sum', sum(N('se_' + k) for k in n.SEGS + ['corp']), x['b_ebitda'], 0.25)
        fy, q = n.fyq(p)
        if q is None and fy >= n.YQ0:                   # sum of the quarters = fiscal year
            qs = [D[n.qk(fy, i)]['x'] for i in (1, 2, 3, 4)]
            for k in ('rev', 'oi_rep', 'ni_rep', 'da', 'tax', 'cf_cfo', 'cf_capex', 'sr_ws', 'sr_us', 'sr_in', 'so_ws', 'so_us', 'so_in', 'b_ebitda', 'a_ni'):
                if k in x and all(k in qq for qq in qs):
                    chk(f'sum of quarters = FY: {k}', sum(qq[k] for qq in qs), x[k], 0.35)
    out = [b for b in bad if (b[0], b[1]) not in EXC]
    print(ran, 'checks;', len(bad), 'failed;', len(bad) - len(out), 'documented exceptions')
    for b in out:
        print('FAIL', b)
    for b in bad:
        if (b[0], b[1]) in EXC:
            print('exception', b, '-', EXC[(b[0], b[1])][:140])
    for l in n.LOG:
        print('LOG', l)
    return 1 if out else 0


if __name__ == '__main__':
    sys.exit(main())
