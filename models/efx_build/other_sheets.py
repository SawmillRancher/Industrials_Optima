"""Re-point the valuation tabs of the ESE template to the Equifax Model rows / columns and rewrite what is company-specific:
Bull-Base-Bear, DCF, CAP DCF (scorecard, no deal block), Historical Valuation (EV / EBITDA basis, Bloomberg spill ranges cleared),
Comps (peer set re-laid: 9 peers in 3 groups), Charts, Data Sources and the Source Audit tab (from audit/source_ledger.csv and
audit/audit_summary.json). Template chart XML is re-injected after every save (inject_charts).

Column mapping: the template's last actual year (FY2026, column CA) becomes Equifax 2026E (Q1-Q3 actual + Q4 calibrated to guidance;
year end 31-Dec-2026, three weeks after the valuation date) and the template's 2027E-2031E (CF-CJ) become Equifax 2027E-2031E
(CB-CF). Annual history columns (C-I, N, S, ... BV) are the same letters in both workbooks."""
import copy, csv, json, os, re, shutil, zipfile
from collections import Counter
from openpyxl.comments import Comment
from openpyxl.formatting.formatting import ConditionalFormattingList
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter as L, column_index_from_string as CI
import fw
from fw import R, TEMPLATE, ANN, NOTE, BASE

TICK, NAME = 'EFX', 'Equifax'
# template Model row -> Equifax row key
MAP = {154: 'is_rev', 162: 'is_oi', 176: 'sh_dil', 190: 'r_adj', 210: 'r_adj', 211: 'r_adj_m', 216: 'r_ebit', 218: 'r_cash', 225: 'e_adjni',
       229: 'e_eps', 311: 'gm_ws', 313: 'gc_ws', 314: 'gc_oth', 323: 'gm_ebitda_m', 324: 'gm_op_m', 335: 'cf_wc', 338: 'cf_capex',
       339: 'cf_capsw', 340: 'cf_acq', 355: 'cf_capex', 356: 'fcf', 358: 'fcf_m', 368: 'bb_px', 369: 'bb_cash', 370: 'bb_sh', 403: 'v_nci',
       141: 'd_adjda', 423: 'wc_dnwc', 467: 'ra_ebit', 468: 'ra_t', 470: 'ra_ic', 473: 'ra_roic', 484: 'rn_ronta', 490: 'lv_nd', 493: 'lv_x',
       496: 'v_px', 497: 'v_sh', 499: 'v_nd', 500: 'v_nci'}
CMAP = {'CF': 'CB', 'CG': 'CC', 'CH': 'CD', 'CI': 'CE', 'CJ': 'CF', 'CK': NOTE}
REF = re.compile(r"Model!(\$?)([A-Z]{1,3})(\$?)(\d+)")
A26 = ANN[2026].c


def remap(f):
    def rep(m):
        c, r = m.group(2), int(m.group(4))
        if r == 2:
            r2 = 2
        elif r in MAP:
            r2 = R[MAP[r]]
        else:
            raise KeyError(f'template Model row {r} is not mapped: {f[:120]}')
        return f'Model!{m.group(1)}{CMAP.get(c, c)}{m.group(3)}{r2}'
    return REF.sub(rep, f)


TX = [(r"ESCO Technologies Inc\.", 'Equifax Inc.'), (r'ESCO Technologies', NAME), (r"\bESCO's", "Equifax's"), (r'\bESCO\b', NAME), (r'\bESE\b', TICK),
      (r'fiscal years ended 30 September', 'fiscal years ended 31 December'), (r'30-Sep', '31-Dec'), (r'\b2026A\b', '2026E'),
      (r'Net sales', 'Operating revenue'), (r'net sales', 'operating revenue'), (r'net-sales', 'revenue'),
      (r'Model!CK2', f'Model!{NOTE}2')]
TX_EBITA = [(r'Adjusted EBIT(?![A-Za-z])', 'Adjusted EBITA'), (r'adjusted EBIT(?![A-Za-z])', 'adjusted EBITA')]
TX_EBITDA = [(r'EBIT(?![A-Za-z])', 'EBITDA')]


def tx(s, extra=()):
    for a, b in list(TX) + list(extra):
        s = re.sub(a, b, s)
    return s


def val(c):
    v = c.value
    return v.text if hasattr(v, 'text') else v


def setval(c, s):
    if hasattr(c.value, 'text'):
        c.value.text = s
    else:
        c.value = s


def sweep(ws, extra=(), dates=False):
    """every string cell: template -> Equifax names, Model references re-pointed, fiscal year-end dates."""
    for row in ws.iter_rows():
        for c in row:
            v = val(c)
            if isinstance(v, str):
                n = v
                if 'Model!' in n and n.startswith('='):
                    n = remap(n)
                if dates and 'DATE(' in n:
                    n = re.sub(r'DATE\(([^,()]+),9,30\)', r'DATE(\1,12,31)', n)
                n = tx(n, extra)
                if n != v:
                    setval(c, n)
            if c.comment:
                t = tx(c.comment.text, extra)
                cm = Comment(t.replace('User: ', '').replace('User:\n', ''), f'{TICK} model'); cm.width, cm.height = c.comment.width, c.comment.height
                c.comment = cm


def note(cell, text, w=420, h=120):
    cm = Comment(text, f'{TICK} model'); cm.width, cm.height = w, h
    cell.comment = cm


# ====================================================================== Bull-Base-Bear
PE = {'F': 20, 'R': 24, 'AD': 16}          # exit P/E on adjusted EPS: Base / Bull / Bear (first of three columns each)


def do_bbb(ws):
    sweep(ws)
    ws['B2'] = f'{NAME} Inc. ({TICK}) — Bull / Base / Bear Case P&L Summary'
    ws['B3'] = ('Adjusted figures (company definitions: adjusted EBITDA and adjusted EPS exclude acquisition-related amortization and acquisition, integration, realignment and legal items) · '
                f'USD millions · fiscal years ended 31 December · Live panel linked to Model — toggle scenario via Model!{NOTE}2. Bull and Bear panels are value snapshots generated from '
                'the Model with the switch set to each case. 2026E = Q1–Q3 actual + Q4 calibrated to the FY26 guidance (revenue $6.646–6.676bn, adjusted EPS $8.45–8.55), with Círculo de Crédito '
                'assumed closed in Q4 2026.')
    lab = {9: 'Operating revenue', 10: '   Operating revenue y/y %', 11: '   Workforce Solutions revenue y/y %', 12: 'Adjusted EBITDA', 15: 'Operating income (GAAP)',
           16: '   Operating income y/y %', 17: '   Operating margin (GAAP) %', 18: '   Incremental operating margin (GAAP) % — Δ operating income ÷ Δ revenue',
           20: 'Adjusted net income', 30: 'IRR (to 31-Dec of Y-1)', 37: '   Adjusted EBITDA % of revenue', 41: '   Share repurchases ($m)'}
    for r, t in lab.items():
        for c in ('B', 'N', 'Z'): ws[f'{c}{r}'] = t
    for c0 in ('C', 'O', 'AA'):
        i = CI(c0)
        ws.cell(7, i).value = '2026E'
        for k in range(1, 6): ws.cell(7, i + k).value = f'{2026 + k}E'
        for k, y in ((3, 2029), (4, 2030), (5, 2031)):       # price target on year-Y EPS, reached at the end of year Y-1
            col = L(i + k)
            ws[f'{col}30'] = f'=IFERROR(({col}28/$K$2)^(1/((DATE({y}-1,12,31)-$K$3)/365.25))-1,"")'
    for c0, pe in PE.items():
        for k in range(3): ws.cell(27, CI(c0) + k).value = pe
    # snapshot panels: clear the template's cached values (refilled by snapshot_values)
    for r in range(9, 52):
        for ci in list(range(CI('O'), CI('X') + 1)) + list(range(CI('AA'), CI('AJ') + 1)):
            c = ws.cell(r, ci)
            if isinstance(c.value, (int, float)) and r != 27: c.value = None
    for a in ('I18', 'U18', 'AG18'):
        note(ws[a], 'Five-year incremental margin: Δ operating income 2026E–2031E ÷ Δ operating revenue 2026E–2031E.', 320, 70)
    note(ws['N27'], ('P/E on adjusted EPS (company definition). EFX at $182 (user-provided price, 8-Dec-2026) trades at ~21x 2026E adjusted EPS ($8.50 guidance midpoint) and ~19x 2027E. '
                     'Exit multiples are assumptions: Base 20x, Bull 24x, Bear 16x applied to 2029E–31E.'))
    note(ws['P41'], (f'Snapshot (values) of Model rows {R["bb_cash"]}, {R["bb_px"]} and {R["bb_sh"]} (Share Buyback Schedule) with Model!{NOTE}2 = Bull / Bear. '
                     'Base panel (D41:H43) is live-linked.'), 420, 90)


def snapshot_values(wb, bull, bear):
    ws = wb['Bull-Base-Bear']
    cols = 'CDEFGHIJKL'
    for snap, off in ((bull, 'OPQRSTUVWX'), (bear, ['AA', 'AB', 'AC', 'AD', 'AE', 'AF', 'AG', 'AH', 'AI', 'AJ'])):
        for (r, c), v in snap.items():
            tgt = f'{off[cols.index(c)]}{r}'
            cur = ws[tgt].value
            if isinstance(cur, str) and cur.startswith('='): continue
            if r in (7, 27): continue
            ws[tgt] = v


# ====================================================================== DCF
DCF_TEXT = {
    'B2': 'DCF VALUATION — EQUIFAX INC. (EFX)',
    'C5': 0.0425, 'D5': 'Assumption (~US 10Y Treasury yield, Dec-2026; government rate sources not reachable from the build environment); update to market',
    'D6': 'Assumption: US implied ERP ~4.5-5.5%',
    'C7': 1.15, 'D7': 'Assumption: information-services / credit-bureau peers ~1.0-1.3 (mortgage- and hiring-volume cyclicality; net debt ~2.6x adjusted EBITDA)',
    'C9': 0.05, 'D9': 'Senior notes issued in 2024-26 carry 4.80-5.10% coupons; weighted coupon of all notes ~4.5%, commercial paper ~4.1-4.2% (Q3-26 10-Q debt note)',
    'C10': 0.26, 'D10': 'Model 2027E+ adjusted tax rate 26.0% (9M 2026 adjusted ~26.3%; GAAP 27.6%)',
    'C12': 0.20, 'D12': 'Net debt ~$5.6bn at 2026E year end (incl. Círculo de Crédito) vs ~$21bn market cap ($182 × ~117m diluted shares); ~2.6x adjusted EBITDA',
    'D15': 'Periods = (31-Dec of fiscal year − today) / 365.25; cash flows assumed at fiscal year-end (31 December); 2026E (Q1-Q3 actual + Q4 estimate) is the base year',
    'B18': 'Adj. EBITA (adjusted EBITDA − adjusted D&A; before acquisition amortization) less acquisition, integration & realignment costs',
    'B21': 'plus adjusted D&A (depreciation and amortization excl. acquisition-related amortization)',
    'B22': '− Capex (incl. capitalized software) and acquisitions (M&A lever 2027E-31E)',
    'B26': 'Fade-period growth (2032E-36E; 7.0% → 4.5% linear)', 'I26': 0.07, 'M26': 0.045, 'C27': 0.035,
    'D32': ("Equifax's adjusted EBITDA excludes acquisition-related amortization and acquisition, integration, realignment and legal items but expenses stock-based compensation. "
            'Row 18 deducts adjusted D&A (depreciation and capitalized-software amortization) and the cash items the company adjusts out; D&A is added back in row 21. Row 22 includes '
            'bolt-on acquisitions in 2027E-31E (M&A lever); the fade period and terminal value assume no new acquisitions. Círculo de Crédito ($750m net of cash) is paid in 2026E and is '
            'therefore in the opening net debt, not in the explicit cash flows.'),
    'D43': 'Opening IC = Model 2026E book IC (equity incl. noncontrolling interests + net debt at 31-Dec-2026), rolled forward with capex + M&A − D&A + ΔWC.',
    'B48': 'Less: Net debt + NCI (Model 2026E year end, 31-Dec-2026; after the Círculo de Crédito payment)',
    'D48': 'Noncontrolling interests incl. the redeemable interest in Boa Vista Serviços (Brazil) at book value. Net debt at the base-year end, so 2027E+ cash flows are not double counted.',
    'B50': 'Diluted shares (m, Model 2026E period end)',
    'D76': 'Rationale (Equifax characteristics)',
    'C78': 0.10, 'D78': 'Model adjusted EBITA CAGR 2026E-31E ~10%: high-single-digit revenue growth (Workforce Solutions verification, mortgage recovery, new products) with ~170bp of adjusted EBITDA margin expansion',
    'C79': 0.20, 'D79': 'Incremental revenue on the cloud-native platform needs little capital (capex falling from 11% to ~7% of revenue); reported ROIC ~11% is held down by acquisition goodwill ($6.7bn)',
    'C80': 14, 'D80': 'Contributory data assets (The Work Number payroll records, consumer credit files) and regulation sustain a long advantage period; fintech / open-banking data and payroll-provider channels are the risks (CAP DCF scorecard)',
    'B90': 'VALUATION  —  Applied to 2029E NOPAT',
    'B91': '2029E Adj. EBITA less acquisition, integration & realignment costs',
    'B93': '2029E NOPAT', 'B95': 'Implied Enterprise Value (2029E basis)', 'B96': 'Less: 2028E year-end net debt + NCI (Model)',
    'B98': 'Diluted shares 2029E (m, Model)', 'B99': 'Implied share price 2029 ($)', 'B106': 'Plus: 2026E year-end net debt + NCI',
    'B108': 'EFX market-implied EV/NOPAT (on 2029E NOPAT)',
}


def do_dcf(ws):
    ws['D34'] = '=Model!CA470'
    sweep(ws, TX_EBITA, dates=True)
    for a, t in DCF_TEXT.items(): ws[a] = t


# ====================================================================== CAP DCF
SCORE = [
    (103, 'Rate of industry change (5 = slow, 1 = rapid)', 3,
     'Core credit files and employer payroll records change slowly, but delivery is moving to cloud platforms, alternative and open-banking data, and AI-built scores; FY25 10-K Item 1A cites '
     '"rapid technological changes" and new entrants with new data sources. Moderate.'),
    (104, 'Barrier — proprietary contributory data (The Work Number, credit files)', 5,
     'The Work Number holds employer-contributed payroll records that cannot be bought elsewhere; consumer credit files come from thousands of furnishers under give-to-get arrangements '
     '(FY25 10-K Item 1: one of "the three major consumer reporting agencies"). Decades to replicate.'),
    (105, 'Barrier — integration into customer workflows / switching costs', 4,
     'Verifications and credit reports are embedded in lender, mortgage and government eligibility systems; the mortgage tri-merge report requires all three bureaus (FY25 10-K Item 1), '
     'so a lender cannot drop one. Employers integrate payroll feeds once.'),
    (106, 'Barrier — regulation and licences', 3,
     'FCRA, CFPB supervision, state laws and data-security obligations raise the cost of entry, but the same rules cap pricing practices and create liability (2017 cybersecurity incident: '
     '>$1.3bn of costs); the FHFA can change score and report requirements for mortgages.'),
    (107, 'Barrier — scale economies and technology platform', 3,
     'High fixed-cost data and cloud infrastructure with high incremental margins (Workforce Solutions adjusted EBITDA margin ~52%), but Experian and TransUnion have comparable scale and '
     'the $3bn+ cloud transformation was needed to stay level, not ahead.'),
    (108, 'Industry structure — rivalry (Porter; 5 = benign)', 3,
     'Three-bureau oligopoly in credit data with rational pricing, yet Experian (Experian Verify) and payroll processors attack income verification, FICO controls score pricing, and '
     'large lenders and the GSEs have buyer power.'),
]


def do_cap(ws):
    for r in list(range(120, 129)):                      # deal value-at-risk block: not used (no material acquisition)
        for ci in range(2, 8):
            c = ws.cell(r, ci); c.value = None
    for row in ws.iter_rows():
        for c in row:
            v = val(c)
            if isinstance(v, str) and 'Model!' in v:
                v2 = re.sub(r'-N\(Model!\$?[A-Z]{1,3}\$?(428|431)\)', '', v)
                if v2 != v: setval(c, v2)
    sweep(ws, TX_EBITA, dates=True)
    t = {
        'B2': f'{NAME} ({TICK}) — Unlevered CAP DCF and reverse DCF (Mauboussin framework)',
        'E6': 'Years 1–5 follow the active scenario. Círculo de Crédito (Mexico; $750m net of cash, closing assumed in Q4 2026) is in every case: in 2026E net debt, with its revenue in the Model from 2027E.',
        'E7': f'Model current share price (Model row {R["v_px"]}): $182, user-provided, 8-Dec-2026.',
        'E8': f'Diluted shares at the 2026E year end (Model row {R["v_sh"]}): shares outstanding after Q4/26E buybacks plus dilutive awards.',
        'B10': 'Net debt at 2026E year end ($m)',
        'E10': f'Model 2026E net debt (Model row {R["v_nd"]}), after the Círculo de Crédito payment; acquisitions are therefore in net investment only from 2027E (no double count).',
        'C11': f'=Model!{A26}{R["v_nci"]}+Model!{A26}{R["bs_pen"]}',
        'E11': 'Noncontrolling interests incl. the redeemable interest in Boa Vista Serviços, plus long-term pension and other postretirement obligations (Model balance sheet, 2026E). '
               "Stock-based compensation is expensed in adjusted EBITDA, consistent with 'A Piece of the Action' (1998).",
        'C16': '=DATE(2026,12,31)',
        'E16': 'Year 1 = 2027E (fiscal year ending 31-Dec-2027). Values as of fiscal year-end 2026 (2026E = Q1–Q3 actual + Q4 estimate).',
        'C19': 0.06, 'C20': 0.26, 'C22': 1.0,
        'B102': 'Current ROIC less WACC — Model 2026E (score from spread)',
        'B130': ("• Value drivers follow Rappaport/Mauboussin: growth, operating margin, cash tax rate, incremental investment, cost of capital, and CAP. Equifax's sales driver is operating revenue; "
                 "the margin is adjusted EBITA (adjusted EBITDA − adjusted D&A) less cash adjusting items (acquisition, integration, realignment, legal) — the Model's ROIC definition."),
        'B133': ('• No deal value-at-risk block: the only pending acquisition, Círculo de Crédito ($825m; ~4% of equity market value; financials not disclosed), is too small to assess. '
                 'It is in 2026E net debt and its assumed revenue flows from the Model from 2027E. Stock-based compensation is expensed in adjusted EBITA.'),
        'B135': ("• The 1990s papers discuss base rates only as a behavioural bias (What Have You Learned in the Past 2 Seconds, 1997); Equifax's own history is used as the base rate (operating revenue "
                 'history includes acquisitions — TALX 2007, Veda 2016, Appriss Insights 2021, Boa Vista 2023 — and the 2009 and 2012 restatements for discontinued operations), with space in row 98 for population data.'),
    }
    for a, v in t.items(): ws[a] = v
    for r, lab, sc, why in SCORE:
        ws[f'B{r}'] = lab; ws[f'C{r}'] = sc; ws[f'E{r}'] = why
    ws['B92'] = '6b. EFX base rates — own history 2006–2026E (live from Model)'
    for c in ws[141]:
        if c.value == 2026: c.value = '2026E'


# ====================================================================== Historical Valuation
SPILL = ['B142:I391', 'C141:I141', 'Y142:AA391', 'Z141:AA141', 'AT142:BA391', 'AU141:BA141']


def do_hv(ws):
    for rng in SPILL:
        for row in ws[rng]:
            for c in row: c.value = None
    sweep(ws, TX_EBITDA)
    t = {
        'B2': f'{NAME} ({TICK}) — Historical valuation (Bloomberg, month-end)',
        'C6': f'{TICK} US Equity', 'E6': 'Bloomberg ticker (NYSE: EFX; USD).',
        'E7': 'First month-end requested (matches the Model history from 2006).',
        'H15': ("Bloomberg's LTM EV multiple (EV_TO_T12M_EBITDA) is quarterly only; NTM = month-end EV ÷ consensus EBITDA. Consensus EBITDA above 50% of consensus sales is treated as a data error "
                '(Equifax adjusted EBITDA margin ~30–36%); Stage 2 sets the filter from the data returned.'),
        'H23': 'Pending Bloomberg refresh (Stage 2). Bloomberg EV adds the Círculo de Crédito debt only once a balance sheet after the close is filed.',
        'H87': f'{TICK} ÷ index, on the same basis as section 3.',
        'E81': f'Index multiples are Bloomberg index-level figures. Relative above 1.00x = {TICK} at a premium; for FCF yield, above 1.00x = {TICK} cheaper.',
        'H88': 'Apr–May 2020: index forward P/E spiked as consensus earnings collapsed (COVID), which depresses any relative P/E in those months — genuine data, not an error.',
    }
    for a, v in t.items(): ws[a] = v
    for a, txt in (('B140', f'Source: Bloomberg ({TICK} US Equity, Bloomberg Data History (BDH) month-end history of 7 fields). Pending Bloomberg refresh (Stage 2). Full query on the Data Sources tab.'),
                   ('Y140', f'Source: Bloomberg ({TICK} US Equity, BDH quarterly last-twelve-months (LTM) enterprise value multiples). Pending Bloomberg refresh (Stage 2).'),
                   ('AT140', 'Source: Bloomberg (SPRCEWUP Index — S&P Composite 1500 Equal Weight, BDH month-end history of 7 fields). Pending Bloomberg refresh (Stage 2).')):
        note(ws[a], txt, 380, 90)


# ====================================================================== Comps
GROUPS = [
    ('Credit bureaus and credit decisioning — direct competitors', 'Credit', 'credit-bureau peer', [
        ('TRU', 'US', 'Named: FY25 10-K Item 1 — "the three major consumer reporting agencies (Equifax, Experian and TransUnion)"; FY23 10-K Item 1 Competition — "two global consumer credit reporting '
                      'companies, Experian and TransUnion, both of which offer a product suite similar to our credit information solutions". Proxy peer group (2026 DEF 14A).'),
        ('EXPN', 'LN', 'Named: FY25 10-K Item 1 (tri-merge sentence); FY23 10-K Item 1 Competition — credit information, commercial solutions and "verification companies, such as Experian". '
                       'LSE-listed, reports in USD, March year-end (calendarized); price in GBp — Stage 2 applies the currency override.'),
        ('FICO', 'US', 'Named: FY23 10-K Item 1 Competition — "We also compete with Fair Isaac Corporation with respect to certain of our analytical tools and solutions". Proxy peer group. '
                       'Scores are sold through the bureaus (same credit-decisioning ecosystem); September year-end.'),
    ]),
    ('Information services and data analytics — business-model peers', 'Info', 'information-services peer', [
        ('VRSK', 'US', 'Outside the box (proxy peer group): contributory insurance database sold by subscription — closest data-asset model; 5-yr revenue CAGR 6%, operating margin 44%, ROIC proxy 35%, net debt / EBITDA 1.6x.'),
        ('MCO', 'US', 'Outside the box (proxy peer group; named for commercial credit data in the FY23 10-K): ratings oligopoly plus recurring analytics; 5-yr revenue CAGR 7.5%, operating margin 43%, issuance-cycle exposure like mortgage volumes.'),
        ('SPGI', 'US', 'Outside the box (proxy peer group): ratings, indices and data subscriptions; operating margin 42%, cash conversion 122%, net debt / EBITDA 1.5x.'),
        ('MSCI', 'US', 'Outside the box: index and analytics subscriptions with embedded-workflow switching costs; 5-yr revenue CAGR 13%, operating margin 55%, net debt / EBITDA 3.0x (leverage similar to Equifax).'),
    ]),
    ('Payroll and HR services — Workforce Solutions peers', 'HR', 'payroll / HR peer', [
        ('ADP', 'US', 'Named: FY23 10-K Item 1 Competition (Employer Services) — "payroll processors such as ADP, Paychex and Ceridian". Proxy peer group ("added … to reflect our Workforce Solutions services offerings"). June year-end.'),
        ('PAYX', 'US', 'Named: FY23 10-K Item 1 Competition (Employer Services) — "payroll processors such as ADP, Paychex and Ceridian". Proxy peer group. May year-end; operating margin 39%.'),
    ]),
]
DROPPED = ('7. Peer selection. Named competitors come from the 10-K Item 1 text (the FY2025 and FY2024 10-Ks name only Experian and TransUnion; the FY2023 10-K "Competition" section names about 25) and '
           'the 2026 proxy compensation peer group (15 companies); the selection basis for each peer is in column EB of the data block. Considered and dropped: Dun & Bradstreet (taken private 2025); '
           'Ceridian / Dayforce (no current listing found); Thomas & Company, PwC, EY, ClearScore, Credit Simple, Credit Savvy (private); Credit Karma (Intuit subsidiary); LexisNexis Risk (one of four RELX '
           'divisions; GBP / IFRS), Oracle, SAP, Mercer (Marsh McLennan), Towers Watson (WTW), LifeLock (Gen Digital) (competing business is a small part); Workday, Intuit (software economics); '
           'Gartner, Broadridge (no proprietary contributory data, 16–17% operating margin); Intercontinental Exchange (exchange / clearing economics); FIS, Fiserv, Global Payments (payments). '
           'The 10-K performance-graph peer index is the S&P 500 Banks Index (not usable). FactSet (FDS) and Thomson Reuters (TRI) are alternates for the information-services group.')
NOTES = {
    35: ('1. Calendarization: fiscal-year figures are converted to December calendar years (CY) as (fiscal year-end month ÷ 12) × fiscal year N + the remainder × fiscal year N+1. '
         'Equifax, TransUnion, Verisk, Moody\'s, S&P Global and MSCI end in December; Experian in March, Paychex in May, ADP in June and Fair Isaac in September.'),
    36: (f'2. EFX uses the Model tab under the active scenario (Model!{NOTE}2); 2026E = Q1–Q3 actual + Q4 estimate. Market cap = Bloomberg price × Model diluted shares; enterprise value (EV) = market cap + '
         'Model 2026E net debt (after the Círculo de Crédito payment) + noncontrolling interests. Next twelve months (NTM) = time-weighted 2027E and 2028E (weight in the inputs block).'),
    37: ('3. EFX last-twelve-months (LTM) net debt / EBITDA uses the Model\'s 2026E net debt and adjusted EBITDA. The Model has no estimate-revision history, so EFX earnings per share (EPS) revision columns show n/a.'),
    38: ('4. Peers: Bloomberg consensus (BEST_SALES, BEST_EBITDA, BEST_EPS, BEST_ESTIMATE_FCF) through the Bloomberg Data Point (BDP) function with fiscal-year overrides; EPS revisions and forward P/E history '
         'through the Bloomberg Data History (BDH) function. Profit basis is adjusted EBITDA, the measure Equifax reports and guides to (same basis as the Historical Valuation tab). '
         'Adjusted EBITDA margin 10Y statistics use fiscal FY16–FY25.'),
    39: ('5. Experian (EXPN LN) reports in USD but is quoted in pence: Stage 2 applies and checks the currency override (market cap, EV, price-based multiples). All other peers report and trade in USD. '
         'Relative performance = stock price change − S&P 500 (SPX) price change. Free cash flow (FCF) yield = CY27 FCF ÷ market cap. NM = not meaningful; blank = no Bloomberg data.'),
    40: ('6. Comparison rows: dollar and valuation-multiple columns show EFX\'s premium/(discount) to the median (%); margin, growth, yield, relative performance and revision columns show the '
         'difference in percentage points (pp); net debt / EBITDA shows the difference in turns (x).'),
}
CELL = re.compile(r"(?<![A-Za-z_!.'])(\$?)([A-Z]{1,3})(\$?)(\d+)(?![\d(A-Za-z_])")
COMPS = {}


def trans(f, own_t, own_n, rmap):
    """re-point same-sheet references of a template Comps formula: own row -> new row, other rows through rmap; text in quotes and
    references to other sheets are left alone."""
    parts = f.split('"')
    for i in range(0, len(parts), 2):
        def rep(m):
            r = int(m.group(4))
            r2 = own_n if r == own_t else rmap.get(r)
            if r2 is None:
                raise KeyError(f'Comps row {r} not mapped in {f[:100]}')
            return f'{m.group(1)}{m.group(2)}{m.group(3)}{r2}'
        seg = re.split(r"((?:'[^']+'|[A-Za-z_][A-Za-z0-9_]*)!\$?[A-Z]{1,3}\$?\d+(?::\$?[A-Z]{1,3}\$?\d+)?)", parts[i])
        parts[i] = ''.join(x if k % 2 else CELL.sub(rep, x) for k, x in enumerate(seg))
    return '"'.join(parts)


def do_comps(wb):
    src = fw._tmpl_wb['Comps']; ws = wb['Comps']
    maxc = src.max_column
    blank = copy.copy(src.cell(200, 200)._style)
    for row in ws.iter_rows(min_row=1, max_row=max(ws.max_row, 120), max_col=maxc):
        for c in row:
            c.value = None; c.comment = None; c._style = copy.copy(blank)
    ws.conditional_formatting = ConditionalFormattingList()
    n = [len(g[3]) for g in GROUPS]; npeer = sum(n)
    plan = []                                  # (new row, template row, kind, info)
    r = 1
    for t in range(1, 7): plan.append((r, t, 'fix', None)); r += 1
    gpos = []
    for gi, (title, short, vs, peers) in enumerate(GROUPS):
        h, p, md, mn, bl = (7, 8, 14, 15, 16) if gi == 0 else (17, 18, 20, 21, 22)
        plan.append((r, h, 'ghdr', gi)); r += 1
        first = r
        for pi in range(len(peers)): plan.append((r, p, 'peer', (gi, pi))); r += 1
        last = r - 1
        plan.append((r, md, 'gstat', gi)); med = r; r += 1
        plan.append((r, mn, 'gstat', gi)); mean = r; r += 1
        plan.append((r, bl, 'fix', None)); r += 1
        gpos.append(dict(first=first, last=last, med=med, mean=mean))
    for t in (23, 24, 25, 26, 27, 28, 29): plan.append((r, t, {23: 'allhdr', 24: 'all', 25: 'all', 28: 'tgt', 29: 'vs'}.get(t, 'fix'), None)); r += 1
    for gi in range(len(GROUPS)): plan.append((r, 30 if gi == 0 else 31, 'vsg', gi)); r += 1
    plan.append((r, 32, 'rank', None)); r += 1
    for t in range(33, 41): plan.append((r, t, 'fix', None)); r += 1
    plan.append((r, 40, 'note7', None)); r += 1
    for t in range(41, 56): plan.append((r, t, 'fix', None)); r += 1
    dfirst = r
    for gi, g in enumerate(GROUPS):
        for pi in range(len(g[3])): plan.append((r, 56, 'data', (gi, pi))); r += 1
    plan.append((r, 64, 'dtgt', None)); r += 1
    plan.append((r, 65, 'fix', None)); r += 1
    for t in range(66, 70): plan.append((r, t, 'fix', None)); r += 1
    hfirst = r
    for k in range(npeer + 1):
        plan.append((r, 72 if k < npeer else 86, 'hdate', k)); r += 1
        plan.append((r, 73 if k < npeer else 87, 'hval', k)); r += 1
    hlast = r - 1
    new_of = {}
    for nr, t, kind, info in plan:
        if kind in ('fix', 'allhdr', 'all', 'tgt', 'vs', 'rank', 'dtgt'): new_of[t] = nr
    rm = dict(new_of)
    rm.update({8: gpos[0]['first'], 13: gpos[0]['last'], 14: gpos[0]['med'], 15: gpos[0]['mean'], 18: gpos[1]['first'], 19: gpos[1]['last'],
               20: gpos[1]['med'], 21: gpos[1]['mean'], 56: dfirst, 63: dfirst + npeer - 1, 70: hfirst, 87: hlast, 7: 7, 17: gpos[1]['first'] - 1})
    tgt_pres, tgt_data = new_of[28], new_of[64]
    extra = ''.join(f',{{c}}${g["first"]}:{{c}}${g["last"]}' for g in gpos[2:])
    g2 = gpos[1]

    def more_groups(f):
        """append the ranges of the groups after the second to every union of group 1 and group 2 ranges."""
        return re.sub(rf'(\$?[A-Z]{{1,3}})\${g2["first"]}:\1\${g2["last"]}', lambda m: m.group(0) + extra.format(c=m.group(1)), f)

    for nr, t, kind, info in plan:
        ws.row_dimensions[nr].height = src.row_dimensions[t].height
        over = dict(rm)
        drow = None
        if kind == 'peer':
            gi, pi = info
            drow = dfirst + sum(n[:gi]) + pi
            over = dict(rm); over.update({62: drow}); over[56] = rm[56]
        if kind in ('gstat', 'vsg') and info >= 1:
            g = gpos[info]; over.update({18: g['first'], 19: g['last'], 20: g['med'], 21: g['mean']})
        if kind == 'hdate': over.update({57: dfirst + info if info < npeer else tgt_data})
        if kind == 'hval': over.update({72: nr - 1, 86: nr - 1})
        for ci in range(1, maxc + 1):
            sc = src.cell(t, ci); c = ws.cell(nr, ci)
            c._style = copy.copy(sc._style)
            v = sc.value; arr = hasattr(v, 'text')
            if arr: v = v.text
            if kind in ('hdate', 'hval') and not (isinstance(v, str) and v.startswith('=')) and ci >= 4:
                continue                                   # cached Bloomberg P/E history of the template: not carried
            if isinstance(v, str) and v.startswith('='):
                own_t = t
                v = trans(v, own_t, nr, over)
                if kind in ('all', 'rank'): v = more_groups(v)
                if 'Model!' in v: v = remap(v)
                if arr:
                    a = copy.copy(sc.value); a.text = v; a.ref = c.coordinate; v = a
            elif isinstance(v, str):
                v = tx(v, TX_EBITDA)
            c.value = v
        if kind == 'ghdr': ws.cell(nr, 1).value = GROUPS[info][0]
        if kind == 'peer': ws.cell(nr, 1).value = f'=A{drow}'
        if kind == 'allhdr': ws.cell(nr, 1).value = f'All peers ({npeer})'
        if kind == 'vs': ws.cell(nr, 1).value = f'{TICK} vs all-peer median'
        if kind == 'vsg': ws.cell(nr, 1).value = f'{TICK} vs {GROUPS[info][2]} median'
        if kind == 'rank': ws.cell(nr, 1).value = f'{TICK} rank among {npeer + 1} (1 = highest)'
        if kind == 'note7': ws.cell(nr, 1).value = DROPPED
        if kind == 'data':
            gi, pi = info; tk, ex, why = GROUPS[gi][3][pi]
            ws.cell(nr, 1).value = tk
            ws.cell(nr, 2).value = f'=$A{nr}&" US Equity"' if ex == 'US' else f'{tk} {ex} Equity'
            ws.cell(nr, 4).value = GROUPS[gi][1]
            ws[f'EB{nr}'] = why
        if kind == 'dtgt':
            ws.cell(nr, 1).value = TICK; ws.cell(nr, 2).value = f'{TICK} US Equity'; ws.cell(nr, 3).value = f'{NAME} (Model tab)'; ws.cell(nr, 4).value = TICK
            ws[f'EB{nr}'] = 'Target: Model tab (active scenario); price, price changes and P/E history from Bloomberg.'
        if kind == 'hdate': ws.cell(nr, 1).value = f'=A{dfirst + info if info < npeer else tgt_data}'
        if kind == 'fix' and t in NOTES: ws.cell(nr, 1).value = NOTES[t]
    key = new_of[55]
    ws[f'EB{key - 2}'] = 'Input'; ws[f'EB{key}'] = 'Selection basis'
    for a in (f'EB{key - 2}', f'EB{key}'): ws[a]._style = copy.copy(ws[f'DY{key}']._style)
    ws.column_dimensions['EB'].width = 110
    ws['A1'] = f'{NAME} ({TICK}) — Credit Bureau, Information Services and Payroll / HR Peer Comps'
    ws['A2'] = (f'$mm unless noted. Peers: Bloomberg consensus, calendarized to December years. {TICK}: Model tab (active scenario; December year-end, 2026E = Q1–Q3 actual + Q4 estimate); '
                f'{TICK} price, price changes and P/E history from Bloomberg. Profit basis: adjusted EBITDA. Rows {new_of[29]}–{new_of[32]} compare {TICK} with the peer medians.')
    ws[f'A{new_of[27]}'] = f'{NAME} ({TICK}) — Model'
    ws[f'A{new_of[43]}'] = f'INPUTS AND DATA — Bloomberg consensus (peers) and Model tab ({TICK})'
    ws[f'C{new_of[44]}'] = '=DATE(2026,12,8)'
    ws[f'B{new_of[50]}'] = f'{TICK}: weight of 2027E in next-twelve-months (NTM) figures'
    ws[f'B{new_of[51]}'] = f'{TICK}: 2027 fiscal year-end'
    ws[f'C{new_of[51]}'] = '=DATE(2027,12,31)'
    ws[f'C{new_of[65]}'] = 'S&P 500 (benchmark)'
    for cf in src.conditional_formatting:
        for rule in cf.rules:
            ws.conditional_formatting.add(f'D{gpos[0]["first"]}:J{gpos[-1]["mean"]}', copy.copy(rule))
    note(ws[f'A{key}'], (f'Source: Bloomberg Excel add-in (Bloomberg Data Point (BDP) and Bloomberg Data History (BDH) consensus fields), {npeer + 2} rows ({npeer} peers, {TICK}, benchmark index). '
                         f'{TICK} fundamentals come from the Model tab. Pending Bloomberg refresh (Stage 2). Full query on the Data Sources tab.'), 420, 110)
    note(ws[f'A{hfirst}'], (f'Source: Bloomberg Excel add-in (BDH, BEST_PE_RATIO, blended forward 12 months, monthly), {2 * (npeer + 1)} rows (dates and P/E for {npeer} peers and {TICK}). '
                            'Pending Bloomberg refresh (Stage 2).'), 420, 90)
    COMPS.update(dfirst=dfirst, dlast=tgt_data + 1, hdr=new_of[53], key=key, hfirst=hfirst, hlast=hlast, hhdr=new_of[67], asof=new_of[44], npeer=npeer,
                 tickers=[p[0] + (' LN' if p[1] != 'US' else '') for g in GROUPS for p in g[3]], d0=dfirst, pe_field=new_of[68])
    # notes in the template refer to rows of the template: re-point the few that carry addresses
    for row in ws.iter_rows(min_row=1, max_row=key):
        for c in row:
            if isinstance(c.value, str) and not c.value.startswith('='):
                c.value = c.value.replace('(weight in C50)', f'(weight in C{new_of[50]})')


# ====================================================================== Charts
def do_charts(ws):
    sweep(ws)
    ws['B2'] = f'{NAME} Inc. — Operating Performance (2012–2025) and Model Forecast (2026E–2031E)'
    ws['B3'] = ('USDm · fiscal years ended 31 December · Linked to Model. Bars = contribution to total operating-revenue growth (pp) of Workforce Solutions and of all other revenue '
                '(U.S. Information Solutions, International, former segments and acquisitions). Adjusted EBITDA = company definition (published from 2016; earlier years = EBITDA). '
                'ROIC / RONTA on adjusted EBITA less cash adjusting items.')
    ws['B8'] = 'Workforce Solutions contribution to growth (pp)'
    ws['B9'] = 'USIS, International and other contribution to growth (pp)'
    ws['B13'] = 'Operating income (GAAP)'; ws['B15'] = 'Operating margin %'
    for c in ws[7]:
        if c.value == 2026: c.value = '2026E'


CHART_TITLES = [('Net Sales Growth: A&amp;D vs. USG Contribution, pp', 'Revenue Growth: Workforce Solutions vs. Other Contribution, pp'),
                ('Adjusted EBITDA &amp; EBIT (USDm)', 'Adjusted EBITDA &amp; Operating Income (USDm)'),
                ('EV / EBIT (x)', 'EV / EBITDA (x)'), ('EV / EBIT:', 'EV / EBITDA:'), ('ESE', TICK)]


def inject_charts(path):
    """Replace the chart parts openpyxl rewrote with the template chart XML (combo charts, colours, layout). openpyxl may renumber
    the charts, so each written chart is matched to the template chart that plots the same ranges. Titles are changed and cached
    values removed so Excel redraws from the Equifax cells."""
    def refs(xml): return tuple(sorted(set(re.findall(r'<(?:c:)?f>([^<]*)</(?:c:)?f>', xml))))
    tz = zipfile.ZipFile(TEMPLATE)
    tmpl = {}
    for nme in tz.namelist():
        if re.fullmatch(r'xl/charts/chart\d+\.xml', nme):
            t = tz.read(nme).decode('utf-8'); tmpl[refs(t)] = t
    tmp = path + '.tmp'; done = 0
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if re.fullmatch(r'xl/charts/chart\d+\.xml', item.filename):
                t = tmpl.get(refs(data.decode('utf-8')))
                if t is None:
                    raise RuntimeError('no template chart for ' + item.filename)
                for a, b in CHART_TITLES: t = t.replace(a, b)
                t = re.sub(r'<c:numCache>.*?</c:numCache>', '', t, flags=re.S)
                t = re.sub(r'<c:strCache>.*?</c:strCache>', '', t, flags=re.S)
                t = re.sub(r'<c:externalData[^>]*>.*?</c:externalData>|<c:externalData[^>]*/>', '', t, flags=re.S)
                t = re.sub(r'<c:userShapes[^>]*/>', '', t)
                data = t.encode('utf-8'); done += 1
            zout.writestr(item, data)
    shutil.move(tmp, path)
    return done


# ====================================================================== Data Sources
def do_sources(wb):
    ws = wb['Data Sources']
    for r in range(2, ws.max_row + 1):
        for ci in range(1, 12): ws.cell(r, ci).value = None
    first, last = R['sec_cons'], R['sec_gm'] - 2
    sec = f'${NOTE}${R["c_sec"]}'
    segs = [k for k in R if re.fullmatch(r'cs_[a-z]+_id', k)]
    c = COMPS
    pend, who = 'pending Bloomberg refresh', 'Model build (Stage 1); refresh in Excel with models/prompts/BLOOMBERG_REFRESH_PROMPT.md'
    rows = [
        ("'Historical Valuation'!B141:I391 (formula in B141; fields in C139:I139)", f'{TICK} US Equity — BEST_PE_RATIO, CURR_ENTP_VAL, BEST_EBITDA, BEST_SALES, CUR_MKT_CAP, FREE_CASH_FLOW_YIELD, BEST_ESTIMATE_FCF',
         '=BDH(\'Historical Valuation\'!$C$6,$C$139:$I$139,$C$7,$C$8,"BEST_FPERIOD_OVERRIDE",$C$10,"Per",$C$9,"Fill","B")', 'Start 31-Jan-2006; end 30-Nov-2026; Per=M; BEST_FPERIOD_OVERRIDE=BF; Fill=B',
         'none (derived multiples in columns K:T are formulas on the pulled data)',
         'Live formula; the template\'s cached values were cleared. EV / EBITDA basis (Equifax is run on adjusted EBITDA). Stage 2: review the NTM / LTM basis and the outlier filter in column L, and record excluded months here.'),
        ("'Historical Valuation'!Y141:AA391 (formula in Y141; fields in Z139:AA139)", f'{TICK} US Equity — EV_TO_T12M_EBITDA, EV_TO_T12M_SALES',
         '=BDH(\'Historical Valuation\'!$C$6,$Z$139:$AA$139,$C$7,$C$8,"Per",$C$9,"Fill","B")', 'Start 31-Jan-2006; end 30-Nov-2026; Per=M; Fill=B', 'none',
         'Live formula; quarterly data points only — used for the NTM vs LTM coverage comparison.'),
        ("'Historical Valuation'!AT141:BA391 (formula in AT141; fields in AU139:BA139)", 'SPRCEWUP Index (S&P Composite 1500 Equal Weight) — BEST_PE_RATIO, CURR_ENTP_VAL, BEST_EBITDA, BEST_SALES, FREE_CASH_FLOW_YIELD, EV_TO_T12M_EBITDA, EV_TO_T12M_SALES',
         '=BDH(\'Historical Valuation\'!$C$79,$AU$139:$BA$139,$C$7,$C$8,"BEST_FPERIOD_OVERRIDE",$C$10,"Per",$C$9,"Fill","B")',
         'Start 31-Jan-2006 (index valuation data from May-2019); end 30-Nov-2026; Per=M; BEST_FPERIOD_OVERRIDE=BF; Fill=B',
         f'none (index multiples on {TICK}\'s basis and {TICK} ÷ index ratios in columns BC:BK are formulas)',
         'Live formula. Index = broadest equal-weight US index with Bloomberg valuation data; SPW Index (S&P 500 Equal Weight) gives a longer history.'),
        (f'Model!B{first}:{NOTE}{last} (consensus rows; periods in row {R["c_per"]}; security in {NOTE}{R["c_sec"]}; segment IDs in ' + ', '.join(f'{NOTE}{R[k]}' for k in segs) + ')',
         f'{TICK} US Equity (BEST_SALES, BEST_EBITDA, BEST_EPS); segment IDs SEG_ID_PENDING (Workforce Solutions, U.S. Information Solutions, International) — sales_rev_turn, ebitda',
         f'=BDP({sec},"BEST_SALES","BEST_FPERIOD_OVERRIDE",{fw.QE}${R["c_per"]}) [same for BEST_EBITDA, BEST_EPS]; =BQL(<segment ID>,"sales_rev_turn(fpt="&{fw.QE}${R["c_type"]}&",fpr=\'"&{fw.QE}${R["c_ref"]}&"\',fa_act_est_data=E)") [segment adjusted EBITDA: ebitda(fpt, fpr)]',
         f'Periods 2026Q4, 2026Y–2031Y (Model row {R["c_per"]}); BQL values divided by 1,000,000', 'none (model links and deltas are formulas)',
         'Live formulas (array formulas, one per cell). Stage 2: find the three segment IDs on the terminal and replace SEG_ID_PENDING (then store them in efx_build/manual_items.json → bloomberg_segment_ids); '
         'confirm the segment profit field — Equifax reports segment adjusted EBITDA; if Bloomberg carries no segment EBITDA consensus, leave the rows and note it here. Headline profit field: BEST_EBITDA (adjusted EBITDA).'),
        (f'Comps!A{c["hdr"]}:DZ{c["dlast"]} (data block) and Comps!A{c["hhdr"]}:EZ{c["hlast"]} (forward P/E history)', ', '.join(c['tickers']) + f', {TICK} US Equity; SPX Index',
         f'=BDP($B{c["d0"]},field,"BEST_FPERIOD_OVERRIDE",period) for LONG_COMP_NAME, BEST_PERIOD_END_DATE, PX_LAST, CUR_MKT_CAP, CURR_ENTP_VAL, CHG_PCT_1M/3M/6M, NET_DEBT, TRAIL_12M_EBITDA, BEST_EBITDA, BEST_EPS, BEST_SALES, '
         f'BEST_ESTIMATE_FCF; =BDH($B{c["d0"]},"BEST_EPS",date,date,"BEST_FPERIOD_OVERRIDE","27Y"/"28Y"/"29Y","Dates=H","Fill=P","Days=A"); =BDH($B{c["hfirst"]},"BEST_PE_RATIO",start,as-of,"BEST_FPERIOD_OVERRIDE","BF","Per=M","Dir=H","Dates=S","Fill=P","Days=A")',
         f'Fiscal years 2016–2029 (overrides in Comps rows {c["hdr"]}–{c["hdr"] + 1}); as-of 08-Dec-2026, revisions at 3 and 6 months prior (Comps C{c["asof"]}:C{c["asof"] + 2}); P/E history 10 years monthly',
         f'Calendarized to December years and converted to ratios by formulas (Comps columns BJ:DX); {TICK} fundamentals come from the Model tab, not Bloomberg',
         'Live formulas; the template\'s cached P/E history was cleared. Stage 2: confirm coverage for all nine peers; apply and check the currency override for Experian (EXPN LN: quoted in GBp, reports in USD); explain blanks. '
         'Peer selection basis in Comps column EB.'),
    ]
    for i, (where, obj, q, par, chg, nt) in enumerate(rows):
        r = 2 + i
        for ci, v in enumerate([where, 'Bloomberg (Excel add-in)', obj, 'Live add-in formula written by the build', q[1:], par, pend, who, '', chg, nt], 1):
            ws.cell(r, ci).value = v
            ws.cell(r, ci)._style = copy.copy(ws.cell(2, ci)._style)
    r = 2 + len(rows)
    for ci, v in enumerate([f'Model!{A26}{R["v_px"]} (share price input)', 'User', 'EFX share price $182.00 as of 8-Dec-2026', 'Provided by the user with the build request', 'n/a', 'n/a',
                            '2026-12-08', 'User', '1', 'none', 'Not an SEC or Bloomberg figure; flagged "update to market" in the Model valuation section. Stage 2 updates it to the market price.'], 1):
        ws.cell(r, ci).value = v; ws.cell(r, ci)._style = copy.copy(ws.cell(2, ci)._style)


# ====================================================================== Source Audit
def do_audit(wb):
    if 'Source Audit' in wb.sheetnames: del wb['Source Audit']
    ws = wb.create_sheet('Source Audit')
    led_p, sum_p = os.path.join(BASE, 'audit', 'source_ledger.csv'), os.path.join(BASE, 'audit', 'audit_summary.json')
    led = list(csv.DictReader(open(led_p))) if os.path.exists(led_p) else []
    S = json.load(open(sum_p)) if os.path.exists(sum_p) else {}
    hf, bf = Font(name='Calibri', sz=11, b=True, color='FFFFFFFF'), Font(name='Calibri', sz=11, b=True)
    from openpyxl.styles import PatternFill
    fill = PatternFill('solid', fgColor='FF1F3864')
    r = [1]

    def line(*vals, bold=False, head=False):
        for i, v in enumerate(vals):
            c = ws.cell(r[0], 2 + i); c.value = v
            c.font = hf if head else bf if bold else Font(name='Calibri', sz=10)
            if head: c.fill = fill
            c.alignment = Alignment(vertical='top', wrap_text=False)
        r[0] += 1

    line(f'{NAME} Inc. ({TICK}) — Source Audit', bold=True)
    line(f'Build date {S.get("build_date", "2026-12-08")}. Every hard-coded historical number on the Model tab is traced to a regulatory filing. Ledger: models/efx_build/audit/source_ledger.csv')
    r[0] += 1
    line('COVERAGE', head=True); line('Item', 'Count', bold=True)
    st, ty = Counter(x['status'] for x in led), Counter(x['source_type'] for x in led)
    line('Hard-coded historical cells on the Model tab', len(led)); line('Ledger rows', len(led))
    line('Verified', st.get('verified', 0)); line('Derived (arithmetic on filed figures)', ty.get('derived', 0))
    line('Exceptions (difference left in place, documented below)', st.get('exception', 0)); line('Open', st.get('open', 0))
    line('Assumptions / non-SEC', ty.get('assumption', 0) + ty.get('non-SEC', 0))
    for k in sorted(ty): line(f'  Source type: {k}', ty[k])
    r[0] += 1
    line('PASS LOG', head=True)
    line('Pass', 'Date', 'Cells in scope', 'Tier 1 (data JSON + XBRL)', 'Tier 2 (blind re-extraction)', 'Tier 3 / 4 (arithmetic; release v. 10-Q / 10-K)', 'Mismatches found', 'Corrected', 'Still open', 'Summary', bold=True)
    for p in S.get('passes', []): line(*[p.get(k, '') for k in ('pass', 'date', 'scope', 'tier1', 'tier2', 'tier3', 'found', 'corrected', 'open', 'summary')])
    r[0] += 1
    line('CORRECTIONS', head=True)
    line('Cell(s)', 'Period', 'Line', 'Old value', 'New value', 'Filing and locator', 'Cause', 'Pass', bold=True)
    for x in S.get('corrections', []): line(*[x.get(k, '') for k in ('cell', 'period', 'line', 'old', 'new', 'source', 'cause', 'pass')])
    if not S.get('corrections'): line('none')
    r[0] += 1
    line('EXCEPTIONS (differences left in place)', head=True)
    line('Item', 'Period', 'Difference', 'Reason and filing evidence', bold=True)
    for x in S.get('exceptions', []): line(*[x.get(k, '') for k in ('item', 'period', 'diff', 'reason')])
    r[0] += 1
    line('NON-SEC AND ASSUMPTIONS (historical cells)', head=True)
    for x in S.get('non_sec', ['none — every hard-coded historical cell on the Model tab is an SEC-filed figure or arithmetic on SEC-filed figures']): line(x)
    r[0] += 1
    line('FILINGS USED', head=True)
    line('Form', 'Period', 'Filed', 'Accession', 'URL', 'Ledger rows', bold=True)
    for x in S.get('filings', []): line(*[x.get(k, '') for k in ('form', 'period', 'filed', 'acc', 'url', 'rows')])
    r[0] += 1
    line('RESULT', head=True)
    line(S.get('result', 'Verification loop not yet run'), bold=True)
    line(S.get('gate', ''))
    ws.column_dimensions['A'].width = 2; ws.column_dimensions['B'].width = 58
    for c in 'CDEFGHIJ': ws.column_dimensions[c].width = 22
    ws.column_dimensions['K'].width = 120
    ws.sheet_view.showGridLines = False


def do_all(wb):
    do_bbb(wb['Bull-Base-Bear'])
    do_dcf(wb['DCF'])
    do_cap(wb['CAP DCF'])
    do_hv(wb['Historical Valuation'])
    do_comps(wb)
    do_charts(wb['Charts'])
    do_sources(wb)
    do_audit(wb)
