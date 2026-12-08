"""Tier 1: compare the release-extracted data with XBRL company facts as first filed in the 10-Q / 10-K. Run: python3 xbrl_check.py"""
import normalize as n, xbrl
MAPQ = [('rev', ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'SalesRevenueServicesNet']), ('oi_rep', ['OperatingIncomeLoss']),
        ('ni_rep', ['NetIncomeLoss']), ('eps', ['EarningsPerShareDiluted']), ('tax', ['IncomeTaxExpenseBenefit']),
        ('int', ['InterestExpense']),
        ('sh_dil', ['WeightedAverageNumberOfDilutedSharesOutstanding'])]
MAPI = [('bs_ta_rep', ['Assets']), ('bs_tl_rep', ['Liabilities']), ('bs_cash', ['CashAndCashEquivalentsAtCarryingValue']), ('bs_ltd', ['LongTermDebtNoncurrent']),
        ('bs_gw', ['Goodwill']), ('bs_eq', ['StockholdersEquity']), ('bs_ar', ['AccountsReceivableNetCurrent'])]
MAPY = [('da', ['DepreciationDepletionAndAmortization', 'DepreciationAndAmortization']), ('cfo', ['NetCashProvidedByUsedInOperatingActivities']), ('capex', ['PaymentsToAcquirePropertyPlantAndEquipment']), ('sbc', ['ShareBasedCompensation']),
        ('tsy', ['PaymentsForRepurchaseOfCommonStock']), ('div', ['PaymentsOfDividendsCommonStock']), ('cni', ['ProfitLoss'])]


def run(pick='first'):
    D = n.run(); nchk = 0; diffs = []; ok = set()
    for p in n.periods():
        fy, q = n.fyq(p); x = D[p]['x']
        for k, tags in MAPQ:
            if q == 4: continue
            v = xbrl.first_of(tags, fy, 'FY' if q is None else 'Q', q, pick=pick)
            if v is None or k not in x: continue
            if k == 'sh_dil' and v > 1000: v /= 1e6
            nchk += 1
            if abs(abs(v) - abs(x[k])) > (0.006 if k == 'eps' else 0.051): diffs.append((p, k, x[k], round(v, 3)))
            else: ok.add((p, k))
        for k, tags in MAPI:
            v = xbrl.first_of(tags, fy, 'I', q or 4, pick=pick)
            if v is None or k not in x: continue
            nchk += 1
            if abs(v - x[k]) > 0.051: diffs.append((p, k, x[k], round(v, 3)))
            else: ok.add((p, k))
        y = n.YTD.get(p, {})
        for k, tags in MAPY:
            v = xbrl.first_of(tags, fy, 'YTD', q or 4, pick=pick)
            if v is None or k not in y: continue
            yv = y[k][0] if isinstance(y[k], (list, tuple)) else y[k]
            nchk += 1
            if abs(abs(v) - abs(yv)) > 0.051: diffs.append((p, 'ytd_' + k, yv, round(v, 3)))
            else: ok.add((p, 'cf_' + k))
    return nchk, diffs, ok


if __name__ == '__main__':
    nchk, diffs, ok = run()
    print(nchk, 'XBRL comparisons;', len(diffs), 'differences (release value, XBRL as first filed)')
    for d in diffs: print(d)
