"""Build HXL_Model.xlsx from the MLM template (same layout, formatting and process as the prior models)."""
import sys, copy, os, json
from openpyxl.styles import Font
from fw import *
import fw
from spec import build_spec, scen_layout, SCEN_ROWS, SC
from spec2 import build_spec2

OUT = os.path.join(os.path.dirname(BASE), 'HXL_Model.xlsx')
G26 = MAN['guidance_fy26']

# ====================================================================== inputs (V0)
def wc_inputs():
    q = DATA['2025']['x']
    rev, cogs = q['rev'], q['cogs']
    return {'dso': round(q['bs_ar'] / rev * 365), 'dio': round(q['bs_inv'] / cogs * 365), 'dpo': round(q['bs_ap'] / cogs * 365),
            'ocl': round(q['bs_ocl'] / rev, 3)}
WC = wc_inputs()
WC['note'] = (f'Forecast inputs at year-end (31-Dec-2025) levels on FY2025 net sales / cost of sales (DSO {WC["dso"]}d, inventory {WC["dio"]}d, '
              f'payables {WC["dpo"]}d, accrued liabilities {WC["ocl"]:.1%} of sales); year ends are compared with year ends.')
YRS = list(range(FYC + 1, FYL + 1))
def yr(vals): return dict(zip(YRS, vals))

V0 = {
    'out_hdr': 'FY26 guidance — Q3 2026 release (21-Oct-2026)',
    'out_note': G26['source'],
    'outlook': [
        ('out_rev', '  FY26 net sales ($m)', tuple(G26['sales']), 'm', 'Guided $2.025–2.125bn (raised 29-Jul-2026 from $2.0–2.1bn). Drives the Q4/26E sales calibration.'),
        ('out_eps', '  FY26 adjusted diluted EPS ($)', tuple(G26['adj_eps']), 'ps', 'Guided $2.30–2.40 (raised 29-Jul-2026 from $2.10–2.30). Drives the Q4/26E segment-margin calibration.'),
        ('bb26', '  Q4/26E share repurchases ($m)', (50.0, 0.0, 0.0), 'm',
         'None in 9M 2026 (debt repayment after the $350m ASR of Oct-2025 prioritised until year-end); authorization raised to $750m on 21-Oct-2026. Assumption.'),
    ],
    'points': [
        ('pt_int', '  Q4/26E interest expense, net ($m)', 12.0, 'm1', 'Not guided; Q3 $12.1m, Q2 $12.2m (assumption).'),
        ('pt_dda', '  Q4/26E depreciation & amortization ($m)', 30.5, 'm1', 'Not guided; 9M $90.5m (Q3 $30.0m) (assumption).'),
        ('pt_etr', '  Q4/26E tax rate (GAAP & adjusted)', 0.20, 'pct',
         'Assumption — no tax-rate guidance in the release. 9M 2026 adjusted rate ~16% incl. discrete benefits in Q3 (GAAP Q3 9.7%); 9M 2025 GAAP 25.6%.'),
        ('pt_capex', '  FY26 capital expenditures ($m)', 95.0, 'm1', 'Guided "less than $100 million" (9M $68.6m). Point estimate (assumption).'),
        ('pt_restr', '  Q4/26E other operating expense — adjusting items ($m)', 0.0, 'm1', '9M $10.5m (Leicester, UK shutdown; professional fees); Q3 a $0.4m credit. Nil assumed.'),
        ('pt_fcf', '  FY26 free cash flow guidance — greater than ($m)', G26['fcf_min'], 'm1', 'Guided > $195m (information row; 9M $102.5m).'),
        ('pt_capex_g', '  FY26 capital expenditures guidance — less than ($m)', G26['capex_max'], 'm1', 'Guided < $100m (information row).'),
    ],
    'lev': (2.0, 1.75, 1.5),
    'lev_note': ('Net debt $857m at 30-Sep-26 ≈ 2.5x LTM adjusted EBITDA (model definition) after the $350m ASR of Oct-2025; the Q3 2026 release expects a return "to our targeted leverage range by the end of 2026". '
                 'The range itself (1.5–2.0x) is from company commentary outside EDGAR — UNVERIFIED. Target = leverage up to which surplus cash is returned via buybacks ($750m authorization); '
                 'below it free cash flow repays the credit facility. Bull = more buybacks (higher target).'),
    'blocks': [
        ('CM_CA', 'CM_CA (Composite Materials — Commercial Aerospace y/y)', 0.03, -0.05, [0.12, 0.11, 0.09, 0.07],
         '9M 2026 +17% (A350, 787, A320neo and 737 MAX rate increases after the 2025 destocking; FY25 −3%). FY2019 peak $1,355m vs ~$1.1bn in 2026E. '
         'Airframer production-rate plans are published by Airbus / Boeing, not on EDGAR — UNVERIFIED; the lever is an assumption.', 'pct', False),
        ('CM_DSO', 'CM_DSO (Composite Materials — Defense, Space & Other y/y)', 0.02, -0.04, [0.04, 0.04, 0.04, 0.03],
         '9M 2026 −9% (Neumarkt industrial business divested 30-Sep-2025, Leicester closed 2026; lower launcher and rocket-motor sales). Divestiture anniversaries in Q4/26; defense and space programs thereafter. Assumption.', 'pct', False),
        ('EP_CA', 'EP_CA (Engineered Products — Commercial Aerospace y/y)', 0.03, -0.05, [0.12, 0.10, 0.08, 0.06],
         '9M 2026 +31% (engine nacelle / structures content on widebody and narrowbody ramps); FY25 −10%. Assumption.', 'pct', False),
        ('EP_DSO', 'EP_DSO (Engineered Products — Defense, Space & Other y/y)', 0.02, -0.04, [0.04, 0.04, 0.03, 0.03],
         '9M 2026 −2% (Hartford business divested 2025, Welkenraedt closed 2025); military rotorcraft and RF-absorbing materials. Assumption.', 'pct', False),
        ('CM_M', 'CM_M (Composite Materials adjusted segment margin, on external sales)', 0.01, -0.02, [0.185, 0.195, 0.205, 0.210],
         '9M 2026 17.5% (FY25 15.9%, FY24 16.7%, FY2019 23.4%); operating leverage on installed capacity as build rates recover vs hiring / training costs ahead of the ramp. Assumption.', 'pct', False),
        ('EP_M', 'EP_M (Engineered Products adjusted segment margin, on external sales)', 0.01, -0.02, [0.145, 0.150, 0.155, 0.155],
         '9M 2026 14.0% (FY25 11.2%, FY24 12.7%, FY2019 16.9%). Assumption.', 'pct', False),
        ('MNA', 'M&A_spend (bolt-on acquisitions, $m)', 100.0, 0.0, [0.0, 0.0, 0.0, 0.0],
         'No acquisitions since ARC Technologies (Jan-2019, ~$160m); 2025–26 portfolio pruning. Base $0; Bull $100m p.a. (assumption).', 'm', True),
    ],
    'corp_pct': -0.036,
    'dda_pct': yr([0.055, 0.051, 0.048, 0.046]),
    'sga_pct': yr([0.090, 0.088, 0.086, 0.085]),
    'rd_pct': 0.033, 'sbc_pct': 0.011, 'etr': 0.21, 
    'capex_pct': yr([0.050, 0.050, 0.045, 0.045]),
    'dps_q': 0.18, 'dps_g': 0.06, 'def_q4': 5.0, 'def_ae': 15.0, 'eq_q4': 0.0, 'eq_ae': 5.0, 'iss_q4': 0.05, 'iss_ae': 0.60, 'dil': 0.9,
    'ae_restr': yr([0.0, 0.0, 0.0, 0.0]),
    'iss_notes': {y: 0.0 for y in range(FYC, FYL + 1)},
    'repay': {y: 0.0 for y in range(FYC, FYL + 1)},
    'mat': {y: 0.0 for y in range(FYC, FYL + 1)},
    'repay_note': 'No scheduled maturities before 2031 (4.9% senior notes $400m and the credit facility, March 2031); 5.875% senior notes $300m due 2035.',
    'min_cash': 75.0,
    'r_notes': yr([0.0535, 0.0535, 0.0535, 0.0535]),
    'r_notes_note': 'Coupons: $400m at 4.9% (2031) and $300m at 5.875% (2035) = 5.32% on face; ~5.35% on the carrying amount (net of discounts and financing costs).',
    'wc': WC,
    'px': MAN['price']['px'],
    'px_note': ('VALUATION — share price input $80.00 (provided by the user, 20-Nov-2026; ~$6.1bn market cap); update to market'),
    'mna_note': 'Scenario lever M&A_spend (Base $0; Bull $100m p.a. of bolt-ons). Funded from cash / credit facility (debt schedule).',
    'rev_guid_note': 'Company FY26 net sales guidance $2.025–2.125bn (Q3 2026 release, unchanged). Drives the sales calibration.',
    'eps_guid_note': 'Company FY26 adjusted diluted EPS guidance $2.30–2.40 (Q3 2026 release, unchanged). Drives the segment-margin calibration.',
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
CAGR_G = {'is_rev', 'g_rev', 'cm_rev', 'ep_rev', 'cm_ca', 'cm_dso', 'ep_ca', 'ep_dso', 'mk_ca', 'mk_dso', 'o_adj', 'g_adj', 'r_adj', 'r_ebitda', 'is_op',
          'd_dda', 'e_adjni', 'e_eps', 'cf_cfo', 'fcf', 'bs_ta', 'bs_teq', 'sh_dil', 'is_gp', 'is_sga', 'cm_oi', 'ep_oi', 'is_ni', 'eps_dil', 'dps'}
CAGR_A = {'cm_m', 'ep_m', 'g_adjm', 'o_adj_m', 'r_adj_m', 'is_gm', 'is_op_m', 'r_ebit_m', 'gm_rev', 'gm_cm', 'gm_ep', 'gm_ca', 'gm_gm', 'gm_ebitda_m',
          'gm_op_m', 'gm_net_m', 'gm_sga', 'gm_rd', 'gm_adjop_m', 'fcf_m', 'fcf_conv', 'capex_pct', 'ra_roic', 'rn_ronta', 'roe', 'lv_x',
          'd_sga', 'd_dda_pct', 'd_sbc_pct', 'wc_nwc_p', 'is_etr', 'e_rate', 'fcf_eb', 'corp_pct', 'mk_ca_p', 'cm_mix', 'ep_mix'}
A = {y: ANN[y].c for y in ANN}

def style_cagr(ws, r, on):
    src = 16 if on else 12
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
        cell.value = v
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
        ws[f'{CAGR[0]}{r}'] = f'=IFERROR(({A[2030]}{r}/{A[2025]}{r})^(1/5)-1,"n/m")'
        ws[f'{CAGR[1]}{r}'] = f'=IFERROR(({A[2025]}{r}/{A[2020]}{r})^(1/5)-1,"n/m")'
        ws[f'{CAGR[2]}{r}'] = f'=IFERROR(({A[2025]}{r}/{A[2015]}{r})^(1/10)-1,"n/m")'
        ws[f'{CAGR[3]}{r}'] = f'=IFERROR(({A[2025]}{r}/{A[2006]}{r})^(1/19)-1,"n/m")'
        for c in CAGR: ws[f'{c}{r}'].number_format = '0%;\\(0%\\);"n/m"'
    elif row.key in CAGR_A:
        ws[f'{CAGR[0]}{r}'] = f'=IFERROR(AVERAGE({",".join(f"{A[y]}{r}" for y in range(2026, 2031))}),"n/m")'
        ws[f'{CAGR[1]}{r}'] = f'=IFERROR(AVERAGE({",".join(f"{A[y]}{r}" for y in range(2021, 2026))}),"n/m")'
        ws[f'{CAGR[2]}{r}'] = f'=IFERROR(AVERAGE({",".join(f"{A[y]}{r}" for y in range(2016, 2026))}),"n/m")'
        ws[f'{CAGR[3]}{r}'] = f'=IFERROR(AVERAGE({",".join(f"{A[y]}{r}" for y in range(2006, 2026))}),"n/m")'
        for c in CAGR: ws[f'{c}{r}'].number_format = NF['pct']
    t = LABEL_SOURCES.get(row.key)
    if t: comment(ws.cell(r, 2), t)

REL = 'Source: Hexcel earnings releases (Form 8-K Item 2.02, Ex. 99.1) — '
LABEL_SOURCES = {
    'cm_ca': ('Source: Hexcel Form 8-K Ex. 99.2 "Net Sales by Segment and Market" (furnished with every earnings release). Each period as originally reported in its own release; '
              'FY2006 from the FY2007 release comparative (continuing operations). Markets: Commercial Aerospace / Space & Defense / Industrial to Q4/24; Commercial Aerospace / '
              'Defense, Space & Other from Q1/25.'),
    'cm_oi': REL + 'Table B / C "Segment Information": operating income (loss), other operating expense and business consolidation & restructuring expenses by segment.',
    'corp': REL + 'segment table (Corporate & Other) and the operating-income reconciliation.',
    'mk_ca_cc': REL + 'Table A "Net Sales to Third-Party Customers by Market": as reported, FX effect and constant-currency change vs the prior-year period.',
    'is_rev': REL + 'condensed consolidated statements of operations, as originally reported (FY2006: prior-year column of the Q4-2007 release, continuing operations).',
    'd_dda': REL + 'condensed consolidated statements of cash flows (year to date; discrete quarters derived, Q4 = FY − 9M).',
    'o_pub': REL + 'Reconciliation of GAAP and non-GAAP operating income (Table C; Table F in 2007); where a release shows no reconciliation the summary table / GAAP figure is used (flag row).',
    'e_pub': REL + 'Reconciliation of GAAP and non-GAAP net income and EPS (Table C; Table G in 2007).',
    'r_adj_pub': REL + 'Table C: "Adjusted EBITDA" = adjusted operating income + stock compensation expense + depreciation and amortization (FY2011–Q3/17; labelled "EBITDA" in 2016).',
    'cf_ni': REL + 'condensed consolidated statements of cash flows (year to date; discrete quarters derived).',
    'bs_cash': REL + 'condensed consolidated balance sheets (period ends); shares outstanding = shares issued − treasury shares (balance-sheet captions).',
    'sh_basic': REL + 'statements of operations (weighted-average shares). No stock splits in the period covered.',
    'ds_total': REL + 'Schedule of Total Debt, Net of Cash (Table D); Q3 2026 Form 10-Q Note 5 (Credit Agreement of 31-Mar-2026).',
}
CELL_COMMENTS = {}
def comments_setup():
    a06 = A[2006]
    c06 = ('FY2006 from the prior-year column of the Q4-2007 release (8-K 25-Jan-2008): continuing operations after the 2007 divestitures (European architectural business; '
           'U.S. electronics, ballistics and general industrial businesses) and the two-segment structure. The Q4-2006 release (8-K 25-Jan-2007) still included those businesses.')
    for k in ('is_rev', 'cm_ca', 'is_op', 'o_pub', 'e_pubni'): CELL_COMMENTS[k] = {a06: c06}
    CELL_COMMENTS['mk_dso_pub'] = {QC[(2025, 1)].c: 'From Q1/25 Hexcel reports two markets: Commercial Aerospace and Defense, Space & Other (the former Space & Defense and Industrial markets combined). '
                                   'Earlier columns show Space & Defense + Industrial (sum of published figures).'}
    CELL_COMMENTS['is_nonop'] = {A[2023]: 'FY2023: $71.6m, mainly the non-cash charge on the buy-out of the UK pension plan (Q4 2023 release; excluded from adjusted net income by the company).'}

DEFS = {}
def defs_setup():
    q = lambda y, n: QC[(y, n)].c
    DEFS['o_def'] = {
        'C': ('FY2006–09: non-GAAP operating income excludes business consolidation & restructuring, pension settlement, impairment, environmental, secondary-offering and similar items (FY2006 on the FY2007 release basis)',
              'Q4-2007 release Table F: GAAP operating income + business consolidation & restructuring expense + pension settlement expense + impairment costs + environmental remediation costs + secondary offering transaction costs = non-GAAP operating income.'),
        A[2010]: ('FY2010+: adjusted operating income = operating income excluding "other operating (income) expense" (environmental, insurance and legal settlements, gains on sales, restructuring, merger costs)', None),
        q(2013, 1): ('Q1/13, Q1/14, Q1/19: no reconciliation table in the release (no adjusting items) — adjusted = GAAP; FY2017–Q3/19: adjusted operating income from the release summary table',
                     'Where the release has no operating-income reconciliation the adjusted figure is taken from the "Non-GAAP measures" summary table at the top of the release, or equals GAAP when there are no items.'),
        q(2020, 1): ('2020+: other operating expense = restructuring (COVID-19 actions 2020–21, Welkenraedt / Leicester closures 2025–26), Woodward merger costs (2020), divestiture losses and impairments', None),
    }
    DEFS['r_def'] = {
        'C': ('FY2006–10: no EBITDA measure published — model definition (adjusted operating income + D&A)', None),
        A[2011]: ('FY2011–Q3/17: company "Adjusted EBITDA" = adjusted operating income + stock compensation + D&A (memo rows; "EBITDA" in 2016)', None),
        q(2017, 4): ('Q4/17+: not published — model definition only', None),
    }
    DEFS['e_def'] = {
        'C': ('FY2006–08: non-GAAP net income from continuing operations (items net of tax; tax adjustments; gain on sale of affiliate) — bridge from total net income, so discontinued operations sit in the derived line', None),
        A[2009]: ('FY2009+: adjusted net income = net income excluding other operating expense and non-operating items (net of tax) and discrete tax items', None),
        q(2018, 1): ('2018+: labelled "Non-GAAP" net income / EPS; 2017 excludes the US Tax Reform benefit ($22.1m)', None),
        q(2020, 1): ('2020+: also excludes merger costs (2020), valuation-allowance releases / charges and (2023) the pension settlement charge', None),
    }
def write_defs(ws, row):
    for c, (txt, cm) in DEFS[row.key].items():
        cell = ws[f'{c}{row.r}']; cell.value = txt
        cell.font = Font(name='Calibri', sz=10, b=True, i=True, color='FFC00000')
        if cm: comment(cell, cm)

def write_scen(ws):
    srcrow = {'hdr': 9, 'out_hdr': 11, 'pt_hdr': 15, 'out': 12, 'pt': 16, 'lev': 28, 'blk': 30, 'yr': 31}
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
    comment(ws[f'{NOTE}2'], 'Scenario toggle. Choose Bull / Base / Bear. Drives: FY26 net-sales and adjusted-EPS guidance end-points (high / mid / low), '
            'Q4/26E buybacks, 2027E–2030E segment × market sales growth, adjusted segment margins, M&A spend and the leverage target for 2027E+ buybacks '
            f'(scenario table {SL}:{SNOTE}).')
    from openpyxl.worksheet.datavalidation import DataValidation
    dv = DataValidation(type='list', formula1='"Bull,Base,Bear"', allow_blank=False); ws.add_data_validation(dv); dv.add(f'{NOTE}2')
    ws['B2'] = 'Hexcel Corporation (NYSE: HXL) — 3-Statement Financial Model'
    ws['B3'] = ('US GAAP as reported · USD millions (per-share data in USD; shares in millions) · Calendar fiscal year · '
                'Source: Hexcel Form 8-K earnings releases (Ex. 99.1) and "Net Sales by Segment and Market" (Ex. 99.2), Forms 10-K / 10-Q and financing 8-Ks, SEC EDGAR (CIK 717605); '
                'investor-relations releases at hexcel.com are the same documents as filed on EDGAR')
    ws['B4'] = ('Basis notes: each period as originally reported in its own release; FY2006 = continuing-operations comparatives of the Q4-2007 release (2007 divestitures). Segments: Composite Materials, '
                'Engineered Products. Markets: Commercial Aerospace; Defense, Space & Other (= Space & Defense + Industrial before Q1/25; legacy split in memo rows). Acquisitions: Formax 2016, Structil / OPM 2017, '
                'ARC Technologies Jan-19; divestitures / closures: Neumarkt and Hartford 2025, Welkenraedt 2025, Leicester 2026. Q4/26E calibrated to FY26 net-sales and adjusted-EPS guidance (21-Oct-2026).')
    ws[f'{CAGR[0]}5'] = 'Forecast'
    for c in CAGR[1:]: ws[f'{c}5'] = 'Historical'
    ws['B6'] = '(USDm)'
    for col in COLS: ws[f'{col.c}6'] = col.label
    ws[f'{NOTE}6'] = 'Modelling Notes'
    for c, a, b in zip(CAGR, ['5Y CAGR', '5Y CAGR', '10Y CAGR', '19Y CAGR'], ["25-'30", "20-'25", "15-'25", "06-'25"]):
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
    import other_sheets as osh
    osh.do_all(wb)
    wb.calculation.fullCalcOnLoad = True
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
        p = os.path.join(BASE, f'HXL_{scen}.xlsx')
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
    p = os.path.join(BASE, 'HXL_recalc.xlsx')
    shutil.copy(OUT, p)
    res = recalc(p); print('recalc', res.get('status'), res.get('total_errors'))
    inject_values(OUT, p)
    os.remove(p)

if __name__ == '__main__':
    main()
    if '--snap' in sys.argv: scenario_snapshots()
    if '--recalc' in sys.argv: store_values()
