"""Flowserve face statements per period, as originally reported.

FY2009+ and all quarters: XBRL company facts (earliest-filed 10-K / 10-Q fact for each period; Q4 flows = FY - nine months;
cash flow de-cumulated later in normalize.py). FY2006-FY2008: the face statements in each year's own Form 10-K (text).
Exception: Q1-2017 uses the Form 10-Q/A of 11-Aug-2017 (the revised quarter is the base of the 2017 year-to-date figures).
Amounts in USD millions (three decimals = USD thousands as filed); shares in millions; per-share data as filed (the 3-for-1 split
of 21-Jun-2013 is applied in normalize.py by filing date)."""
import os, re, glob
import xbrl
from xbrl import value, first_of

S = xbrl.S
M = 1e6
REVISED = ('2017-08-01', '2017-12-31')
REVISED20Q, REVISED20Y = ('2021-04-01', '2021-11-30'), ('2022-02-01', '2022-03-31')
def revised_window(year, q):
    """periods taken on a revised basis: 2016 and Q1-2017 (Forms 10-K/A / 10-Q/A of 11-Aug-2017 and the 2017 10-Q comparatives);
    2020 (prior-period revisions of Q3-2020 and 2021: quarters from the 2021 Form 10-Q comparatives, year from the FY2021 10-K)."""
    if year == 2016 or (year, q) == (2017, 1): return REVISED
    if year == 2020: return REVISED20Q if q in (1, 2, 3) else REVISED20Y
    return None
REV = ['RevenueFromContractWithCustomerExcludingAssessedTax', 'SalesRevenueNet', 'Revenues']
IS_TAGS = {
    'rev': REV, 'cogs': ['CostOfGoodsAndServicesSold', 'CostOfRevenue'], 'gp': ['GrossProfit'], 'sga': ['SellingGeneralAndAdministrativeExpense'],
    'gain_sale': ['GainLossOnSaleOfBusiness', 'GainLossOnDispositionOfAssets1'], 'aff': ['IncomeLossFromEquityMethodInvestments'], 'oi': ['OperatingIncomeLoss'],
    'int_exp': ['InterestExpense', 'InterestExpenseNonoperating'], 'int_inc': ['InterestIncomeDepositsWithFinancialInstitutions', 'InvestmentIncomeInterest', 'InterestIncomeOther'],
    'oth': ['OtherNonoperatingIncomeExpense'], 'debt_ext': ['GainsLossesOnExtinguishmentOfDebt'], 'tax': ['IncomeTaxExpenseBenefit'], 'ni_incl': ['ProfitLoss'],
    'nci': ['NetIncomeLossAttributableToNoncontrollingInterest'], 'ni': ['NetIncomeLoss'],
}
PS_TAGS = {'eps_b': ['EarningsPerShareBasic'], 'eps_d': ['EarningsPerShareDiluted'], 'dps': ['CommonStockDividendsPerShareDeclared']}
SH_TAGS = {'sh_b': ['WeightedAverageNumberOfSharesOutstandingBasic'], 'sh_d': ['WeightedAverageNumberOfDilutedSharesOutstanding']}
CF_TAGS = {
    'cf_ni': ['ProfitLoss', 'NetIncomeLoss'], 'cf_dep': ['Depreciation'], 'cf_amort': ['AmortizationOfIntangibleAssets', 'AdjustmentForAmortization'],
    'cf_sbc': ['ShareBasedCompensation'], 'cf_def': ['IncreaseDecreaseInDeferredIncomeTaxes', 'DeferredIncomeTaxExpenseBenefit'],
    'cf_ar': ['IncreaseDecreaseInAccountsReceivable'], 'cf_inv': ['IncreaseDecreaseInInventories'], 'cf_ap': ['IncreaseDecreaseInAccountsPayable'],
    'cf_cfo': ['NetCashProvidedByUsedInOperatingActivities'], 'cf_capex': ['PaymentsToAcquireProductiveAssets'],
    'cf_acq': ['PaymentsToAcquireBusinessesNetOfCashAcquired'], 'cf_ppe_sale': ['ProceedsFromSaleOfPropertyPlantAndEquipment'],
    'cf_divest': ['ProceedsFromDivestitureOfBusinesses', 'ProceedsFromDivestitureOfBusinessesNetOfCashDivested'],
    'cf_cfi': ['NetCashProvidedByUsedInInvestingActivities'], 'cf_bb': ['PaymentsForRepurchaseOfCommonStock'], 'cf_div': ['PaymentsOfDividends', 'PaymentsOfDividendsCommonStock'],
    'cf_cff': ['NetCashProvidedByUsedInFinancingActivities'],
    'cf_fx': ['EffectOfExchangeRateOnCashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents', 'EffectOfExchangeRateOnCashAndCashEquivalents'],
    'cf_net': ['CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalentsPeriodIncreaseDecreaseIncludingExchangeRateEffect', 'CashAndCashEquivalentsPeriodIncreaseDecrease'],
}
CF_NEG = {'cf_capex', 'cf_acq', 'cf_bb', 'cf_div'}          # tagged as positive payments -> presented as outflows
CF_FLIP = {'cf_ar', 'cf_inv', 'cf_def'}                                # tagged as increase (decrease) in the asset -> cash-flow sign
BS_TAGS = {
    'bs_cash': ['CashAndCashEquivalentsAtCarryingValue', 'CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents'],
    'bs_ar': ['AccountsReceivableNetCurrent'], 'bs_ca': ['ContractWithCustomerAssetNet', 'ContractWithCustomerAssetNetCurrent'], 'bs_inv': ['InventoryNet'],
    'bs_tca': ['AssetsCurrent'], 'bs_ppe': ['PropertyPlantAndEquipmentNet', 'PropertyPlantAndEquipmentAndFinanceLeaseRightOfUseAssetAfterAccumulatedDepreciationAndAmortization'],
    'bs_rou': ['OperatingLeaseRightOfUseAsset'], 'bs_gw': ['Goodwill'], 'bs_int': ['IntangibleAssetsNetExcludingGoodwill'], 'bs_ta': ['Assets'],
    'bs_ap': ['AccountsPayableCurrent'], 'bs_accr': ['AccruedLiabilitiesCurrent'], 'bs_cl': ['ContractWithCustomerLiabilityCurrent'],
    'bs_std': ['DebtCurrent', 'LongTermDebtCurrent'], 'bs_tcl': ['LiabilitiesCurrent'], 'bs_ltd': ['LongTermDebtNoncurrent'],
    'bs_eq': ['StockholdersEquity'], 'bs_nci': ['MinorityInterest'], 'bs_teq': ['StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest'],
    'bs_tle': ['LiabilitiesAndStockholdersEquity'],
}

def _v(tags, *a, **k):
    r = first_of(tags, *a, **k)
    return None if r is None else r

def xbrl_period(year, q=None):
    """q=None: fiscal year; q=1..3: quarter (discrete IS + year-to-date CF + quarter-end BS). Returns dict(is, cf, bs, src)."""
    forms = None
    pick = 'first'
    # revised basis: 2016 (all periods) and Q1-2017 from the filings of Aug-Dec 2017 (Forms 10-K/A, 10-Q/A and the 2017 10-Q comparatives)
    window = revised_window(year, q)
    out = {'is': {}, 'cf': {}, 'bs': {}, 'src': set(), 'ytd_months': 12 if q is None else 3 * q}
    kind = 'FY' if q is None else 'Q'
    # quarter-end balance sheets of 2016 and 2020 stay as originally reported (the comparatives carry only the year-end balance sheet)
    win_bs = None if (year in (2016, 2020) and q) else window
    def get(tags, kind_, qq, skip0=False):
        w = win_bs if kind_ == 'I' else window
        r = first_of(tags, year, kind_, qq, pick=pick, skip0=skip0, forms=forms, window=w)
        if r is None and w: r = first_of(tags, year, kind_, qq, pick=pick, skip0=skip0)
        if r is None: return None
        out['src'].add((r[2], r[1], r[3]))
        return r[0]
    for k, tags in IS_TAGS.items():
        v = get(tags, kind, q, skip0=(k == 'rev'))
        if v is not None: out['is'][k] = round(v / M, 3)
    for k, tags in PS_TAGS.items():
        v = get(tags, kind, q)
        if v is not None: out['is'][k] = v
    for k, tags in SH_TAGS.items():
        v = get(tags, kind, q)
        if v is not None: out['is'][k] = round(v / M, 3)
    for k, tags in CF_TAGS.items():
        v = get(tags, 'YTD', q or 4)
        if v is None: continue
        v = v / M
        if k in CF_NEG or k in CF_FLIP: v = -v
        out['cf'][k] = round(v, 3)
    for k, tags in BS_TAGS.items():
        v = get(tags, 'I', q or 4)
        if v is not None: out['bs'][k] = round(v / M, 3)
    # shares outstanding at period end = issued - treasury (tagged in thousands or units)
    def sh(tags):
        v = get(tags, 'I', q or 4)
        if v is None: return None
        return v / 1e3 if v < 1e6 else v / 1e6
    iss, tre = sh(['CommonStockSharesIssued']), sh(['TreasuryStockCommonShares', 'TreasuryStockShares'])
    if iss is not None and tre is not None: out['bs']['shares_out'] = round(iss - tre, 3)
    return out

# ---------------------------------------------------------------------------------------------- FY2006-08: Form 10-K text
def num(s):
    s = s.strip().replace('$', '').replace(',', '').replace(' ', '')
    if s in ('—', '-', '–', '— —'): return 0.0
    neg = s.startswith('(')
    s = s.strip('()')
    try: v = float(s)
    except ValueError: return None
    return -v if neg else v

TXT_IS = [('rev', r'^Sales$'), ('cogs', r'^Cost of sales$'), ('gp', r'^Gross profit$'), ('sga', r'^Selling, general and administrative expense$'),
          ('aff', r'^Net earnings from affiliates$'), ('oi', r'^Operating income$'), ('int_exp', r'^Interest expense$'), ('int_inc', r'^Interest income$'),
          ('debt_loss', r'^Loss on (early extinguishment of debt|debt repayment and extinguishment)'), ('oth', r'^Other (income|\(expense\) income|income \(expense\)|expense), net$'),
          ('ebt', r'^Earnings before income taxes$'), ('tax', r'^Provision for income taxes$'), ('cont', r'^Income from continuing operations$'),
          ('disc1', r'^(Loss|Income|Earnings|\(Loss\) income) from discontinued operations, net of tax'), ('disc2', r'^Gain (\(loss\) )?from sale of discontinued operations, net of tax'),
          ('ni', r'^Net earnings$'), ('dps', r'^Cash dividends declared per share$')]
TXT_BS = [('bs_cash', r'^Cash and cash equivalents$'), ('bs_rcash', r'^Restricted cash$'), ('bs_ar', r'^Accounts receivable, net'), ('bs_inv', r'^Inventories, net$'),
          ('bs_tca', r'^Total current assets$'), ('bs_ppe', r'^Property, plant and equipment, net$'), ('bs_gw', r'^Goodwill$'),
          ('bs_int', r'^Other intangible assets, net$'), ('bs_ta', r'^Total assets$'), ('bs_ap', r'^Accounts payable$'), ('bs_accr', r'^Accrued liabilities$'),
          ('bs_std', r'^Debt due within one year$'), ('bs_tcl', r'^Total current liabilities$'), ('bs_ltd', r'^Long-term debt due after one year$'),
          ('bs_eq', r'^Total shareholders’ equity$'), ('bs_tle', r'^Total liabilities and shareholders’ equity$')]
TXT_CF = [('cf_ni', r'^Net earnings$'), ('cf_dep', r'^Depreciation$'), ('cf_amort', r'^Amortization of intangible and other assets$'),
          ('cf_sbc', r'^Stock-based compensation$'), ('cf_def', r'^Net deferred taxes$'), ('cf_ar', r'^Accounts receivable, net$'), ('cf_inv', r'^Inventories, net$'),
          ('cf_ap', r'^Accounts payable$'), ('cf_cfo', r'^Net cash flows provided by operating activities$'), ('cf_capex', r'^Capital expenditures$'),
          ('cf_acq', r'^Payments for acquisitions?, net of cash acquired$'), ('cf_ppe_sale', r'^Proceeds from disposal of assets$'),
          ('cf_divest', r'^Proceeds from sale of discontinued operations$'), ('cf_cfi', r'^Net cash flows used by investing activities$'),
          ('cf_bb', r'^Repurchase of common shares$'), ('cf_div', r'^Payments of dividends$'), ('cf_cff', r'^Net cash flows used by financing activities$'),
          ('cf_fx', r'^Effect of exchange rate changes on cash$'), ('cf_net', r'^Net change in cash and cash equivalents$'),
          ('cf_beg', r'^Cash and cash equivalents at beginning of year$'), ('cf_end', r'^Cash and cash equivalents at end of year$')]

def _lines(path):
    return [l.strip() for l in open(path, encoding='utf-8', errors='ignore').read().split('\n') if l.strip()]

def _section(lines, start_pat, end_pat, nth=0):
    idx = [i for i, l in enumerate(lines) if re.search(start_pat, l)]
    i0 = idx[nth]
    for j in range(i0 + 1, len(lines)):
        if re.search(end_pat, lines[j]): return lines[i0:j]
    return lines[i0:]

def _grab(sec, specs, col=0):
    out = {}
    for ln in sec:
        if '|' not in ln: continue
        cells = [c.strip() for c in ln.split('|')]
        lab = re.sub(r'\s+', ' ', cells[0])
        for key, pat in specs:
            if key in out: continue
            if re.search(pat, lab):
                vals = [num(c) for c in cells[1:]]
                vals = [v for v in vals if v is not None]
                if len(vals) > col: out[key] = round(vals[col] / 1000.0, 3) if key != 'dps' else vals[col]
                break
    return out

def text_year(year):
    """FY2006-08 income statement and cash flow from the FY2008 Form 10-K (three-year statements; the FY2006-07 figures are
    unchanged from the original 10-Ks); balance sheet: 2008 and 2007 from the FY2008 10-K, 2006 from the FY2007 10-K."""
    p08 = sorted(glob.glob(os.path.join(S, 'txt', '2009-02-*_10-K_*.txt')))[0]
    p07 = sorted(glob.glob(os.path.join(S, 'txt', '2008-02-*_10-K_*.txt')))[0]
    L = _lines(p08); col = 2008 - year
    is_sec = None
    for i in [i for i, l in enumerate(L) if l.startswith('Cost of sales |')]:
        sec = L[i - 2: i + 34]
        if any(l.startswith('Provision for income taxes |') for l in sec) and any(l.startswith('Interest income |') for l in sec):
            is_sec = sec; break
    i_cf = [i for i, l in enumerate(L) if l.startswith('Cash and cash equivalents at end of year |')][-1]
    cf_sec = L[i_cf - 75: i_cf + 1]
    k0 = [i for i, l in enumerate(cf_sec) if l.startswith('Net earnings |')][-1]
    cf_sec = cf_sec[k0:]
    isd = _grab(is_sec, TXT_IS, col)
    eps = [num(l.split('|')[1 + col]) for l in is_sec if l.startswith('Net earnings |')]
    if len(eps) >= 3: isd['eps_b'], isd['eps_d'] = eps[1], eps[2]
    isd['disc'] = round(isd.pop('disc1', 0.0) + isd.pop('disc2', 0.0), 3)
    bpath, bcol = (p08, col) if year >= 2007 else (p07, 1)
    LB = _lines(bpath)
    i_bs = [i for i, l in enumerate(LB) if l.startswith('Debt due within one year |')][0]
    bs = _grab(LB[max(0, i_bs - 26): i_bs + 26], TXT_BS, bcol)
    cf = _grab(cf_sec, TXT_CF, col)
    srcs = {('10-K', os.path.basename(p)[:10], os.path.basename(p).split('_')[2]) for p in {p08, bpath}}
    return {'is': isd, 'bs': bs, 'cf': cf, 'src': srcs, 'ytd_months': 12}

if __name__ == '__main__':
    import json, sys
    for y in (2006, 2007, 2008):
        d = text_year(y); d['src'] = sorted(d['src'])
        print(y, json.dumps({k: d[k] for k in ('is', 'bs', 'cf')}, indent=0)[:3000])
    d = xbrl_period(2026, 3); d['src'] = sorted(d['src']); print(json.dumps(d, indent=0)[:2500])
