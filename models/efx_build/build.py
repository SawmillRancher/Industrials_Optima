"""Build EFX_Model.xlsx from the ESE template (same layout, formatting and process as the prior models).

python3 build.py [--snap] [--recalc]    (MODEL_ONLY=1 builds the Model tab only, for debugging)
Also writes audit/_hist_cells.json: every hard-coded historical cell with its period and data key (input of make_ledger.py)."""
import sys, copy, os, json
from openpyxl.styles import Font
from openpyxl.worksheet.formula import ArrayFormula
from fw import *
import fw
from spec import build_spec, scen_layout, SCEN_ROWS, SC
from spec2 import build_spec2

OUT = os.path.join(os.path.dirname(BASE), 'EFX_Model.xlsx')
HIST_CELLS = []

# ====================================================================== inputs (V0)
V0 = {
    'out_hdr': 'FY26 guidance — Q3 2026 release (20-Oct-2026)',
    'out_note': ('Operating revenue $6.646–6.676bn (Q4 $1.605–1.635bn), adjusted EPS $8.45–8.55 (Q4 $2.07–2.17). The February-2026 framework put adjusted EBITDA at '
                 '~$2.12bn at the midpoint (memo row). Círculo de Crédito (Mexico; $825m, ~$750m net of cash) expected to close in Q4 2026 and is not in the guidance.'),
    'outlook': [
        ('out_rev', '  FY26 operating revenue ($m)', (6676.0, 6661.0, 6646.0), 'm', 'Guided $6.646–6.676bn (20-Oct-2026). Drives the Q4/26E revenue calibration.'),
        ('out_eps', '  FY26 adjusted EPS ($)', (8.55, 8.50, 8.45), 'ps', 'Guided $8.45–8.55 (9M 2026 actual $6.37). Drives the Q4/26E segment-margin calibration.'),
        ('bb26', '  Q4/26E share repurchases ($m)', (200.0, 150.0, 100.0), 'm',
         'Q1 $260m, Q2 $300m, Q3 $92m; ~$1.42bn left on the $3bn authorization (21-Apr-2025) at 30-Sep-2026. Slower in Q4 with the Círculo de Crédito funding (assumption).'),
    ],
    'points': [
        ('pt_acq', '  Q4/26E acquisitions, net of cash acquired ($m)', 750.0, 'm1',
         'Círculo de Crédito: $825m purchase price, ~$750m net of acquired cash (8-K / Q3-26 10-Q); closing expected Q4 2026, funded with commercial paper. Financials not disclosed.'),
        ('pt_ebg', '  FY26 adjusted EBITDA framework midpoint ($m) — memo', 2120.0, 'm1', 'February-2026 guidance midpoint ~$2.12bn (information row; compare the model).'),
        ('pt_amort', '  Q4/26E acquisition-related amortization ($m)', 59.2, 'm1', 'Q3-26 10-Q amortization schedule: $59.2m for the remainder of 2026.'),
        ('pt_adjda', '  Q4/26E depreciation and other amortization ($m)', 137.0, 'm1', 'Q3/26 run rate of D&A less acquisition-related amortization (capitalized software and equipment).'),
        ('pt_oth', '  Q4/26E other income, net ($m)', 3.5, 'm1', '9M 2026 run rate (interest income, equity-method earnings, pension items).'),
        ('pt_intinc', '  Q4/26E interest income ($m)', 1.9, 'm1', '9M 2026 $5.4m (~$1.8m a quarter).'),
        ('pt_items', '  Q4/26E other adjusting items, pre-tax ($m)', 15.0, 'm1', 'Acquisition / integration costs (Círculo de Crédito closing) and realignment; assumption.'),
        ('pt_int', '  Q4/26E interest expense ($m)', 63.0, 'm1', '$5.2bn debt at ~4.5% plus the Círculo de Crédito commercial paper for part of the quarter.'),
        ('pt_etr', '  Q4/26E effective tax rate (GAAP)', 0.27, 'pct', '9M 2026 27.6%; 2025 25.8%.'),
        ('pt_arate', '  Q4/26E adjusted tax rate', 0.263, 'pct', '9M 2026 adjusted rate implied by the adjusted-EPS reconciliation ~26.3%.'),
        ('pt_nci', '  Q4/26E net income attributable to noncontrolling interests ($m)', 1.5, 'm1', '9M 2026 run rate.'),
        ('pt_capex', '  Q4/26E capital expenditures ($m)', 125.0, 'm1', '9M 2026 $378.9m (~$126m a quarter); 2025 $481.4m.'),
    ],
    'lev': (2.5, 2.25, 2.0),
    'lev_note': ('Net debt / adjusted EBITDA ~2.4x at 30-Sep-2026 (before Círculo de Crédito; ~2.7x pro forma); revolver covenant 3.75x (4.25x after a material acquisition). Target = leverage '
                 'up to which surplus cash is returned via buybacks ($3bn authorization, ~$1.42bn left); above it free cash flow repays commercial paper. Bull = more buybacks (higher target).'),
    'blocks': [
        ('WS_VER', 'WS_VER (Verification Services y/y)', 0.02, -0.04, [0.08, 0.09, 0.09, 0.08, 0.08],
         'The Work Number: record growth, pricing, government and talent verticals; mortgage and hiring volumes cyclical. Long-term framework: Workforce Solutions the fastest-growing segment.', 'pct', False),
        ('WS_EMP', 'WS_EMP (Employer Services y/y)', 0.02, -0.04, [0.00, 0.02, 0.02, 0.02, 0.02],
         'Unemployment claims, I-9 / onboarding, tax credits: low growth, counter-cyclical claims; ERC and WOTC programme run-offs.', 'pct', False),
        ('US_OIS', 'US_OIS (Online Information Solutions y/y)', 0.02, -0.04, [0.07, 0.07, 0.07, 0.06, 0.06],
         'Company long-term framework USIS +6–8%: mortgage credit pricing and volume recovery, new products on the cloud platform; FICO score price pass-through inflates revenue.', 'pct', False),
        ('US_FMS', 'US_FMS (Financial Marketing Services y/y)', 0.02, -0.04, [0.04, 0.04, 0.04, 0.04, 0.04],
         'Pre-screen and portfolio-review batch data: tied to lender marketing budgets.', 'pct', False),
        ('INTL', 'INTL (International revenue y/y, reported)', 0.02, -0.04, [0.07, 0.07, 0.07, 0.06, 0.06],
         'Local-currency growth high-single digits (Latin America incl. Boa Vista, Europe debt services, Canada, Asia Pacific); reported growth after FX. Círculo de Crédito via the M&A lever.', 'pct', False),
        ('WS_M', 'WS_M (Workforce Solutions adjusted EBITDA margin)', 0.01, -0.02, [0.522, 0.525, 0.528, 0.530, 0.530],
         '2025 51.5%, 9M 2026 51.9%; operating leverage on verification volume vs record-acquisition and partner revenue-share costs.', 'pct', False),
        ('US_M', 'US_M (U.S. Information Solutions adjusted EBITDA margin)', 0.01, -0.02, [0.335, 0.340, 0.345, 0.350, 0.350],
         '2025 35.2%, 9M 2026 32.8% (score-cost pass-through dilutes the margin); cloud cost savings and mortgage recovery.', 'pct', False),
        ('IN_M', 'IN_M (International adjusted EBITDA margin)', 0.01, -0.02, [0.290, 0.295, 0.300, 0.305, 0.310],
         '2025 28.5%, 9M 2026 28.0%; cloud migrations completing (decommissioning savings).', 'pct', False),
        ('MNA', 'M&A_spend (bolt-on acquisitions, $m)', 200.0, -300.0, [300.0, 300.0, 300.0, 300.0, 300.0],
         'Company long-term framework adds 1–2 points of revenue growth from bolt-on M&A. Base $300m p.a. (assumption); 2026E = Círculo de Crédito (point estimate above).', 'm', True),
    ],
    'corp_pct': {2027: -0.079, 2028: -0.078, 2029: -0.077, 2030: -0.076, 2031: -0.075},
    'mna_note': 'Scenario lever M&A_spend (Base $300m p.a. of bolt-ons); 2026E = Círculo de Crédito ($750m net of cash, Q4 2026). Funded with commercial paper (debt schedule).',
    'm_mult26': 6.0, 'm_mult': 5.0,
    'm_mult_note': ('Assumption — Círculo de Crédito revenue is not disclosed: 6.0x EV / sales assumed (Boa Vista 2023 ~5x; Veda 2016 ~8x), i.e. ~$125m of annual revenue from 2027E. '
                    'Later bolt-ons at 5.0x.'),
    'm_margin': 0.30, 'm_intp': 0.30,
    'rev_guid_note': 'Company FY26 operating revenue guidance $6.646–6.676bn (20-Oct-2026). Drives the Q4/26E revenue calibration.',
    'eps_guid_note': 'Company FY26 adjusted EPS guidance $8.45–8.55 (20-Oct-2026). Drives the Q4/26E segment-margin calibration.',
    'cos_pct': 0.455,
    'amort_sched': {2027: 228.8, 2028: 167.9, 2029: 152.7, 2030: 142.0, 2031: 130.0},
    'amort_note': ('Q3-26 10-Q (intangibles note): $59.2m remainder of 2026, $228.8m 2027, $167.9m 2028, $152.7m 2029, $142.0m 2030, $415.2m thereafter; 2031 $130m assumed. '
                   'Amortization of intangibles from modelled acquisitions is added in the M&A block.'),
    'adjda_pct': {2027: 0.075, 2028: 0.073, 2029: 0.071, 2030: 0.069, 2031: 0.067},
    'sbc_pct': 0.013, 'oth': 3.0,
    'items': {2027: 40.0, 2028: 25.0, 2029: 25.0, 2030: 25.0, 2031: 25.0},
    'items_note': 'Acquisition, integration and realignment costs excluded from adjusted EBITDA (assumption; 2027E includes the Círculo de Crédito integration).',
    'etr': 0.265, 'arate': 0.26, 'nci': 6.0,
    'dps_q': 0.56, 'dps_g': 0.10, 'def_q4': 0.0, 'def_ae': 0.0, 'eq_q4': 8.0, 'eq_ae': 40.0, 'iss_q4': 0.10, 'iss_ae': 0.60, 'dil': 0.8,
    'capex_pct': {2027: 0.070, 2028: 0.068, 2029: 0.067, 2030: 0.066, 2031: 0.066},
    'debt_note': ('Q3-26 10-Q debt note (30-Sep-2026): senior notes $5,075m — 5.10% Dec-27 $750m, 5.10% Jun-28 $700m, 6.90% Jul-28 $125m, 5.00% Aug-29 $500m, 4.80% Sep-29 $650m, '
                  '3.10% May-30 $600m, 2.35% Sep-31 $1,000m, 5.65% Aug-33 $500m, 7.00% Jul-37 $250m — commercial paper $149.0m, other $8.7m; $2.0bn revolver / CP programme (Apr-2026).'),
    'iss_notes': {2027: 750.0, 2028: 1250.0, 2029: 1650.0, 2030: 1100.0, 2031: 1500.0},
    'repay': {2027: 750.0, 2028: 825.0, 2029: 1150.0, 2030: 600.0, 2031: 1000.0},
    'repay_note': 'Maturities per the Q3-26 10-Q debt note: Dec-2027 $750m; 2028 $700m + $125m; 2029 $500m + $650m; May-2030 $600m; Sep-2031 $1,000m. Assumed refinanced with new notes (row above).',
    'mat': {2026: 750.0, 2027: 825.0, 2028: 1150.0, 2029: 600.0, 2030: 1000.0, 2031: 0.0},
    'min_cash': 200.0,
    'cp_note': 'Commercial paper is the balancing item: acquisitions and buybacks above free cash flow are funded with CP; surplus cash repays it. 31-Dec-2025 $762.0m; 30-Sep-2026 $149.0m (Q3-26 10-Q).',
    'r_notes': {2027: 0.0447, 2028: 0.0447, 2029: 0.0455, 2030: 0.046, 2031: 0.049},
    'r_notes_note': 'Weighted coupon of the senior notes at 30-Sep-2026 ~4.47%; rising as the 2.35% / 3.10% notes are refinanced at ~5% (assumption).',
    'r_cp': 0.042, 'fees': 8.0, 'r_cash': 0.04,
    'px': MAN['price']['px'],
    'px_note': 'VALUATION — share price input $182.00 (user-provided, as of 8-Dec-2026; ~$21bn market cap); update to market',
}

# ====================================================================== compute engine
def hist_value(row, col):
    kw = row.kw; path = kw.get('data')
    if not path: return None
    v = xget(pkey(col), path)
    return v if kw.get('textdata') else num(v)

def first(kw, keys):
    for k in keys:
        if k in kw: return k
    return None

def compute(row, col):
    kw = row.kw; k = col.kind
    CTX.col = col
    if kw.get('ann') and col.q: return None, False
    if k in HISTK:
        v = hist_value(row, col)
        if v is not None: return v, True
        for key in ('hist', 'all'):
            if key in kw:
                return kw[key](), False
        return None, False
    if k == 'QE':
        if row.spec2: return None, False
        if 'qe_in' in kw:
            v = kw['qe_in']; return (v[col.q] if isinstance(v, dict) else v), True
        key = first(kw, ('qe', 'fc', 'all'))
        return (kw[key](), False) if key else (None, False)
    if k == 'E26':
        if 'e26_in' in kw: return kw['e26_in'], True
        if 'e26' in kw: return kw['e26'](), False
        if kw.get('avg') and ('qe' in kw or 'qe_in' in kw): return f'=AVERAGE({Q1}{row.r}:{QE}{row.r})', False
        if kw.get('flow') and not row.spec2 and any(x in kw for x in ('qe', 'qe_in', 'fc')): return S26(row.key), False
        key = first(kw, ('fc', 'all'))
        return (kw[key](), False) if key else (None, False)
    if k == 'AE':
        if 'ae_in' in kw:
            v = kw['ae_in']; return (v[col.year] if isinstance(v, dict) else v), True
        key = first(kw, ('ae', 'fc', 'all'))
        return (kw[key](), False) if key else (None, False)
    return None, False

# ====================================================================== writers
CAGR_G = {'is_rev', 'g_rev', 'ws_rev', 'us_rev', 'in_rev', 'ws_ver', 'ws_emp', 'us_ois', 'us_fms', 'in_eur', 'in_lat', 'in_can', 'in_apac', 'ws_eb', 'us_eb', 'in_eb',
          'g_eb', 'r_adj', 'r_ebitda', 'r_ebit', 'is_oi', 'is_da', 'is_ni', 'eps_dil', 'dps', 'e_adjni', 'e_eps', 'cf_cfo', 'fcf', 'bs_ta', 'bs_teq', 'sh_dil', 'is_cos',
          'is_sga', 'd_amort', 'd_adjda', 'cf_capex'}
CAGR_A = {'ws_m', 'us_m', 'in_m', 'g_ebm', 'r_adj_m', 'r_ebit_m', 'is_oi_m', 'gm_rev', 'gm_ws', 'gm_us', 'gm_in', 'gm_ebitda_m', 'gm_op_m', 'gm_net_m', 'gm_cos', 'gm_sga',
          'gm_da', 'fcf_m', 'fcf_conv', 'capex_pct', 'ra_roic', 'rn_ronta', 'roe', 'lv_x', 'd_cos', 'd_adjda_pct', 'd_sbc_pct', 'wc_nwc_p', 'is_etr', 'e_rate', 'fcf_eb',
          'corp_pct', 'ws_mix', 'us_mix', 'in_mix'}
A = {y: ANN[y].c for y in ANN}

def style_cagr(ws, r, on):
    src = 154 if on else 12
    for c in CAGR:
        ws[f'{c}{r}']._style = copy.copy(TM[f'{L(CI(c) + TSHIFT)}{src}']._style)

def write_row(ws, row):
    r = row.r; arch = ARCH[row.arch]
    clone_row_style(ws, arch, r)
    ws.cell(r, 2).value = row.label or None
    if row.kw.get('note'): ws[f'{NOTE}{r}'] = row.kw['note']
    style_cagr(ws, r, row.key in CAGR_G or row.key in CAGR_A)
    if row.arch in ('section', 'block', 'blank', 'sub') and not row.kw.get('data'):
        return
    if row.key in DEFS:
        write_defs(ws, row); return
    nf = NF[row.nf]
    for col in COLS:
        v, inp = compute(row, col)
        if v is None: continue
        cell = ws[f'{col.c}{r}']
        if isinstance(v, tuple) and v[0] == 'ARRAY':
            v = ArrayFormula(ref=cell.coordinate, text=v[1])
        cell.value = v
        if inp and col.kind in HISTK and row.kw.get('data') and not row.kw.get('textdata'):
            HIST_CELLS.append(['Model', cell.coordinate, pkey(col), row.kw['data'], v])
        if not row.kw.get('textdata'): cell.number_format = nf
        if inp:
            set_color(cell, BLUE, bold=True if col.kind in FCK else None)
            lk = row.kw.get('labkey')
            if lk and col.kind in HISTK and isinstance(v, (int, float)) and abs(v) > 1e-9:
                t = xget(pkey(col), lk)
                if t: comment(cell, f'Company items ({pkey(col)}): {t}', 380, 110)
        elif row.arch == 'growth' and col.kind in HISTK:
            set_color(cell, GRAY)
        else:
            set_color(cell, BLACK)
    rc = CELL_COMMENTS.get(row.key, {})
    for c, t in rc.items(): comment(ws[f'{c}{r}'], t)
    if row.key in CAGR_G:
        ws[f'{CAGR[0]}{r}'] = f'=IFERROR(({A[2031]}{r}/{A[2026]}{r})^(1/5)-1,"n/m")'
        ws[f'{CAGR[1]}{r}'] = f'=IFERROR(({A[2025]}{r}/{A[2020]}{r})^(1/5)-1,"n/m")'
        ws[f'{CAGR[2]}{r}'] = f'=IFERROR(({A[2025]}{r}/{A[2015]}{r})^(1/10)-1,"n/m")'
        ws[f'{CAGR[3]}{r}'] = f'=IFERROR(({A[2025]}{r}/{A[2006]}{r})^(1/19)-1,"n/m")'
        for c in CAGR: ws[f'{c}{r}'].number_format = '0%;\\(0%\\);"n/m"'
    elif row.key in CAGR_A:
        ws[f'{CAGR[0]}{r}'] = f'=IFERROR(AVERAGE({",".join(f"{A[y]}{r}" for y in range(2027, 2032))}),"n/m")'
        ws[f'{CAGR[1]}{r}'] = f'=IFERROR(AVERAGE({",".join(f"{A[y]}{r}" for y in range(2021, 2026))}),"n/m")'
        ws[f'{CAGR[2]}{r}'] = f'=IFERROR(AVERAGE({",".join(f"{A[y]}{r}" for y in range(2016, 2026))}),"n/m")'
        ws[f'{CAGR[3]}{r}'] = f'=IFERROR(AVERAGE({",".join(f"{A[y]}{r}" for y in range(2006, 2026))}),"n/m")'
        for c in CAGR: ws[f'{c}{r}'].number_format = NF['pct']
    t = LABEL_SOURCES.get(row.key)
    if t: comment(ws.cell(r, 2), t)

REL = 'Source: Equifax earnings releases (Form 8-K Item 2.02, Ex. 99.1) — '
LABEL_SOURCES = {
    'ws_ver': REL + 'Q&A table "operating revenue by operating segment" (three months; fiscal years from the fourth-quarter release). Periods the company re-presented for a whole year are '
              'taken from the prior-year columns of the following year\'s releases (2014, 2015, 2021, 2024; Q4 / FY2020): see basis notes.',
    'ws_eb': REL + 'reconciliation of segment operating income to segment adjusted EBITDA (published from Q1 2016; 2015 = prior-year columns of the 2016 releases).',
    'ws_oi': REL + 'Q&A table "operating income by operating segment"; 2012 re-presented and Q3 / Q4 2013 from the FY2013 Form 10-K and Q3 2013 Form 10-Q (segment note).',
    'corp': REL + 'segment adjusted EBITDA reconciliation, "General Corporate Expense" column (adjusted EBITDA).',
    'is_rev': REL + 'consolidated statements of income. Where the Form 10-Q / 10-K statement differs from the release (Q3 2013; FY2016 cash flow; FY2023 balance sheet and cash flow) the filing is used '
              '(audit/filing_check). 2009 and 2012 from the prior-year columns of the following year (discontinued operations re-presented).',
    'r_items': REL + 'reconciliation of net income attributable to Equifax to adjusted EBITDA (published from Q1 2016). Items per period in the cell comments.',
    'r_adj_pub': REL + 'reconciliation of net income to adjusted EBITDA; 2015 = total of the segment adjusted EBITDA reconciliation in the 2016 releases.',
    'e_amort': REL + 'reconciliation of net income attributable to Equifax to adjusted net income / adjusted EPS. Items net of tax to Q1 2016, pre-tax with a separate tax-impact line from Q2 2016.',
    'e_pub': REL + 'adjusted EPS attributable to Equifax as published in each release (2006 from the fourth-quarter 2007 release comparatives).',
    'cf_ni': REL + 'consolidated statements of cash flows (year to date; discrete quarters derived, Q4 = FY − nine months).',
    'bs_cash': REL + 'consolidated balance sheets (period ends).',
    'sh_basic': REL + 'statements of income (weighted-average shares). No stock split in 2006–2026.',
    'ds_cp': 'Source: Q3 2026 Form 10-Q, debt note (commercial paper outstanding at 30-Sep-2026 and 31-Dec-2025).',
}
LABEL_SOURCES = {k: v for k, v in LABEL_SOURCES.items()}
CELL_COMMENTS = {}
def comments_setup():
    q = lambda y, n: QC[(y, n)].c
    CELL_COMMENTS['is_oi'] = {q(2013, 3): 'Q3 2013 per the Form 10-Q ($150.0m). The release of 23-Oct-2013 showed $157.7m before a $7.7m correction to depreciation and amortization made in the 10-Q.'}
    CELL_COMMENTS['cf_cfo'] = {A[2016]: 'FY2016 per the Form 10-K ($795.8m); the fourth-quarter release showed $784.5m.'}
    CELL_COMMENTS['bs_ar'] = {A[2023]: 'FY2023 per the Form 10-K ($908.2m); the fourth-quarter release showed $917.2m (deferred revenue $118.5m v. $109.5m).'}
    CELL_COMMENTS['is_oth'] = {q(2020, 1): 'Q1–Q3 2020 as revised for the change in pension accounting to mark-to-market (Q4 2020 release, revised quarterly table).'}
    for k in list(CELL_COMMENTS):
        if k not in R: del CELL_COMMENTS[k]

DEFS = {}
def defs_setup():
    q = lambda y, n: QC[(y, n)].c
    DEFS['r_def'] = {
        'C': ('2006–14: no adjusted EBITDA published — row = EBITDA (net income + taxes + interest + D&A); flag', 'Equifax published adjusted EPS only until 2015.'),
        A[2015]: ('2015: segment adjusted EBITDA first shown (prior-year columns of the 2016 releases)', None),
        q(2016, 1): ('Q1/16+: adjusted EBITDA published (Veda acquisition costs, later the 2017 cybersecurity incident)', None),
        q(2018, 1): ('2018–20: technology-transformation costs excluded from adjusted EBITDA', 'Costs of the cloud technology and data-security transformation were excluded in 2018–2020 and are included from Q1 2021.'),
        q(2021, 1): ('Q1/21+: transformation costs no longer excluded; acquisition, integration, realignment and legal items only', None),
    }
    DEFS['e_def'] = {
        'C': ('2006–Q1/16: adjusted EPS = EPS + acquisition-related amortization and items, net of tax', None),
        q(2016, 2): ('Q2/16+: items shown pre-tax with a separate "tax impact of adjustments" line', None),
        q(2018, 1): ('2018–20: technology-transformation costs excluded', None),
        q(2020, 4): ('Q4/20: pension accounting changed to mark-to-market (Q1–Q3/20 revised); mark-to-market excluded', None),
        q(2021, 1): ('Q1/21+: transformation costs included', None),
    }
def write_defs(ws, row):
    for c, (txt, cm) in DEFS[row.key].items():
        cell = ws[f'{c}{row.r}']; cell.value = txt
        cell.font = Font(name='Calibri', sz=10, b=True, i=True, color='FFC00000')
        if cm: comment(cell, cm)

def write_scen(ws):
    srcrow = {'hdr': 9, 'out_hdr': 11, 'pt_hdr': 24, 'out': 12, 'pt': 25, 'lev': 36, 'blk': 38, 'yr': 39}
    for spec_ in SCEN_ROWS:
        r, kind = spec_[0], spec_[1]
        for ci in range(CI(SL), CI(SNOTE) + 1):
            ws.cell(r, ci)._style = copy.copy(TM.cell(srcrow[kind], ci + TSHIFT)._style)
        if kind in ('hdr', 'out_hdr', 'pt_hdr'):
            _, _, a, b, c_, d_, e = spec_
            for col, v in zip([SL, SBULL, SBASE, SBEAR, SNOTE], [a, b, c_, d_, e]):
                if v is not None: ws[f'{col}{r}'] = v
        elif kind == 'out':
            _, _, lab, hi, mid, lo, note, nf = spec_
            ws[f'{SL}{r}'] = lab
            for col, v in zip([SBULL, SBASE, SBEAR], [hi, mid, lo]):
                ws[f'{col}{r}'] = v; ws[f'{col}{r}'].number_format = NF[nf]; set_color(ws[f'{col}{r}'], BLUE)
            ws[f'{SNOTE}{r}'] = note
        elif kind == 'pt':
            _, _, lab, _, val, _, note, nf = spec_
            ws[f'{SL}{r}'] = lab; ws[f'{SBASE}{r}'] = val; ws[f'{SBASE}{r}'].number_format = NF[nf]; set_color(ws[f'{SBASE}{r}'], BLUE); ws[f'{SNOTE}{r}'] = note
        elif kind == 'lev':
            _, _, lab, a, b, c_, note = spec_
            ws[f'{SL}{r}'] = lab
            for col, v in zip([SBULL, SBASE, SBEAR], [a, b, c_]):
                ws[f'{col}{r}'] = v; ws[f'{col}{r}'].number_format = NF['x']
            ws[f'{SNOTE}{r}'] = note
        elif kind == 'blk':
            _, _, lab, db, mid, de, note, nf = spec_
            ws[f'{SL}{r}'] = lab; ws[f'{SBULL}{r}'] = db; ws[f'{SBASE}{r}'] = mid; ws[f'{SBEAR}{r}'] = de; ws[f'{SNOTE}{r}'] = note
            for col in (SBULL, SBEAR):
                ws[f'{col}{r}'].number_format = '\\+#,##0;\\-#,##0' if nf == 'm' else '\\+0.0%;\\-0.0%'
        elif kind == 'yr':
            _, _, lab, hdr, base, clamp, _, nf = spec_
            ws[f'{SL}{r}'] = lab; ws[f'{SBASE}{r}'] = base
            if clamp:
                ws[f'{SBULL}{r}'] = f'=MAX(0,{SBASE}{r}+${SBULL}${hdr})'; ws[f'{SBEAR}{r}'] = f'=MAX(0,{SBASE}{r}+${SBEAR}${hdr})'
            else:
                ws[f'{SBULL}{r}'] = f'={SBASE}{r}+${SBULL}${hdr}'; ws[f'{SBEAR}{r}'] = f'={SBASE}{r}+${SBEAR}${hdr}'
            for col in (SBULL, SBASE, SBEAR): ws[f'{col}{r}'].number_format = NF[nf]

def write_header(ws):
    for r in range(1, 8):
        clone_row_style(ws, r, r, 2, CI(LASTC))
    ws[f'{NOTE}1'] = 'SCENARIO SWITCH ▼ (Bull / Base / Bear) — drives all scenario-linked forecast drivers'
    ws[f'{NOTE}2'] = 'Base'
    comment(ws[f'{NOTE}2'], 'Scenario toggle. Choose Bull / Base / Bear. Drives: FY26 revenue and adjusted-EPS guidance end-points (high / mid / low), '
            'Q4/26E buybacks, 2027E–2031E revenue growth by line, segment adjusted EBITDA margins, M&A spend and the leverage target for 2027E+ buybacks '
            f'(scenario table {SL}:{SNOTE}).')
    from openpyxl.worksheet.datavalidation import DataValidation
    dv = DataValidation(type='list', formula1='"Bull,Base,Bear"', allow_blank=False); ws.add_data_validation(dv); dv.add(f'{NOTE}2')
    ws['B2'] = 'Equifax Inc. (NYSE: EFX) — 3-Statement Financial Model'
    ws['B3'] = ('US GAAP as reported · USD millions (per-share data in USD; shares in millions) · Fiscal years ended 31 December · '
                'Source: Equifax Forms 10-K / 10-Q and Form 8-K earnings releases (Ex. 99.1), SEC EDGAR (CIK 33185); XBRL company facts as a cross-check; '
                'investor-relations releases are the same documents as filed on EDGAR')
    ws['B4'] = ('Basis notes: as first reported, except (i) 2009 and 2012 income statements re-presented for discontinued operations (following year\'s release); (ii) segment revenue of 2014, 2015, '
                '2021, 2024 and Q4 / FY2020 on the following year\'s structure — Q1–Q3 2014 (Q1-15 structure) do not add to FY2014 (Global Consumer Solutions structure); series breaks 2008/09 and '
                '2011/12; (iii) Q1–Q3 2020 revised for mark-to-market pension accounting; (iv) Form 10-Q / 10-K figures where they differ from the release (Q3 2013, FY2016 cash flow, FY2023 balance sheet). '
                'Headline measure: adjusted EBITDA (published from 2016). Q4/26E calibrated to FY26 revenue and adjusted-EPS guidance (20-Oct-2026); Círculo de Crédito assumed closed in Q4 2026.')
    ws[f'{CAGR[0]}5'] = 'Forecast'
    for c in CAGR[1:]: ws[f'{c}5'] = 'Historical'
    ws['B6'] = '(USDm)'
    for col in COLS: ws[f'{col.c}6'] = col.label
    ws[f'{NOTE}6'] = 'Modelling Notes'
    for c, a, b in zip(CAGR, ['5Y CAGR', '5Y CAGR', '10Y CAGR', '19Y CAGR'], ["26-'31", "20-'25", "15-'25", "06-'25"]):
        ws[f'{c}6'] = a; ws[f'{c}7'] = b

def set_columns(ws):
    for k in list(ws.column_dimensions.keys()): del ws.column_dimensions[k]
    ws.column_dimensions['A'].width = TM.column_dimensions['A'].width
    ws.column_dimensions['B'].width = TM.column_dimensions['B'].width
    wid = {'A': 13.0, 'Q': 9.5703125, 'QE': 11.42578125, 'E26': 14.140625, 'AE': 13.0}
    for col in COLS:
        cd = ws.column_dimensions[col.c]; cd.width = wid[col.kind]
        if col.q:
            cd.outlineLevel = 1; cd.hidden = True
    for ci in range(CI(NOTE), CI(LASTC) + 1):
        ws.column_dimensions[L(ci)].width = TM.column_dimensions[L(ci + TSHIFT)].width or 13.0
    ws.sheet_format.outlineLevelCol = 1

def main():
    import openpyxl
    wb = openpyxl.load_workbook(TEMPLATE)
    if 'DCF_old' in wb.sheetnames: del wb['DCF_old']
    ws = wb['Model']
    blank_style = copy.copy(ws['A1']._style)
    for rowc in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=ws.max_column):
        for c in rowc:
            c.value = None; c.comment = None; c._style = copy.copy(blank_style)
    for k in list(ws.row_dimensions.keys()):
        rd = ws.row_dimensions[k]; rd.outlineLevel = 0; rd.hidden = False
    ws.data_validations.dataValidation = []
    scen_layout(V0)
    build_spec(V0)
    n1 = len(fw.SPEC)
    build_spec2(V0)
    for i, row in enumerate(fw.SPEC): row.spec2 = i >= n1
    last = number_rows(8)
    for r in range(1, last + 1): ws.row_dimensions[r].height = 15.0
    ws.row_dimensions[2].height = 21.0
    defs_setup(); comments_setup()
    write_header(ws)
    for row in fw.SPEC: write_row(ws, row)
    write_scen(ws)
    set_columns(ws)
    ws.freeze_panes = 'C8'
    ws.sheet_view.zoomScale = 70
    os.makedirs(os.path.join(BASE, 'audit'), exist_ok=True)
    json.dump(HIST_CELLS, open(os.path.join(BASE, 'audit', '_hist_cells.json'), 'w'))
    wb.calculation.fullCalcOnLoad = True
    if os.environ.get('MODEL_ONLY'):
        wb.save(OUT); print('rows', fw.SPEC[-1].r, 'saved (Model only)', OUT); return wb
    import other_sheets as osh
    osh.do_all(wb)
    wb.save(OUT)
    osh.inject_charts(OUT)
    print('rows', fw.SPEC[-1].r, 'saved', OUT)
    return wb

RECALC = os.environ.get('XLSX_RECALC', '/mnt/skills/public/xlsx/scripts/recalc.py')
def recalc(path, timeout=600):
    import subprocess
    out = subprocess.run(['python3', RECALC, path, str(timeout)], capture_output=True, text=True, cwd=os.path.dirname(RECALC))
    try:
        return json.loads(out.stdout)
    except Exception:
        return {'raw': out.stdout[-2000:], 'err': out.stderr[-2000:]}

def scenario_snapshots():
    import openpyxl
    import other_sheets as osh
    snaps = {}
    for scen in ('Bull', 'Bear'):
        p = os.path.join(BASE, f'EFX_{scen}.xlsx')
        wb = openpyxl.load_workbook(OUT); wb['Model'][f'{NOTE}2'] = scen; wb.save(p)
        res = recalc(p); print(scen, res.get('status'), res.get('total_errors'))
        v = openpyxl.load_workbook(p, data_only=True)['Bull-Base-Bear']
        snaps[scen] = {(r, c): v[f'{c}{r}'].value for r in range(9, 51) for c in 'CDEFGHIJKL' if v[f'{c}{r}'].value is not None}
        os.remove(p)
    wb = openpyxl.load_workbook(OUT)
    osh.snapshot_values(wb, snaps['Bull'], snaps['Bear'])
    wb.calculation.fullCalcOnLoad = True
    wb.save(OUT)
    osh.inject_charts(OUT)

NS = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
def inject_values(src_xlsx, recalc_xlsx):
    """Store cached formula results (from a LibreOffice-recalculated copy) in the openpyxl file, so the workbook reads correctly in any
    viewer; fullCalcOnLoad stays set so Excel recalculates on open. Same approach as the LECO / ESAB finishing step."""
    import zipfile, shutil, openpyxl
    from lxml import etree
    wbv = openpyxl.load_workbook(recalc_xlsx, data_only=True)
    zin = zipfile.ZipFile(src_xlsx)
    wbxml = etree.fromstring(zin.read('xl/workbook.xml'))
    rels = etree.fromstring(zin.read('xl/_rels/workbook.xml.rels'))
    rid2t = {r.get('Id'): r.get('Target') for r in rels}
    sheets = {}
    for s in wbxml.iter('{%s}sheet' % NS):
        rid = s.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')
        sheets['xl/' + rid2t[rid].lstrip('/').replace('xl/', '')] = s.get('name')
    tmp = src_xlsx + '.tmp'
    zout = zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED)
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename in sheets:
            ws = wbv[sheets[item.filename]]
            root = etree.fromstring(data)
            for c in root.iter('{%s}c' % NS):
                f = c.find('{%s}f' % NS)
                if f is None: continue
                v = ws[c.get('r')].value
                old = c.find('{%s}v' % NS)
                if old is not None: c.remove(old)
                if v is None: continue
                ve = etree.SubElement(c, '{%s}v' % NS)
                if isinstance(v, bool):
                    c.set('t', 'b'); ve.text = '1' if v else '0'
                elif isinstance(v, (int, float)):
                    if 't' in c.attrib: del c.attrib['t']
                    ve.text = repr(float(v)) if isinstance(v, float) else str(v)
                elif isinstance(v, str) and v.startswith('#'):
                    c.set('t', 'e'); ve.text = v
                else:
                    c.set('t', 'str'); ve.text = str(v)
            data = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
        zout.writestr(item, data)
    zout.close(); zin.close()
    shutil.move(tmp, src_xlsx)

def store_values():
    import shutil
    p = os.path.join(BASE, 'EFX_recalc.xlsx')
    shutil.copy(OUT, p)
    res = recalc(p); print('recalc', res.get('status'), res.get('total_errors'))
    inject_values(OUT, p)
    os.remove(p)

if __name__ == '__main__':
    main()
    if '--snap' in sys.argv: scenario_snapshots()
    if '--recalc' in sys.argv: store_values()
