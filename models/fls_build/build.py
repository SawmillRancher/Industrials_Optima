"""Build FLS_Model.xlsx from the MLM template (same layout, formatting and process as the prior models)."""
import sys, copy, os, json
from openpyxl.styles import Font
from fw import *
import fw
from spec import build_spec, scen_layout, SCEN_ROWS, SC
from spec2 import build_spec2

OUT = os.path.join(os.path.dirname(BASE), 'FLS_Model.xlsx')
G26 = MAN['guidance_fy26']

# ====================================================================== data patches (derived model keys)
for _p, _d in DATA.items():
    _x = _d['x']
    if 'cf_dep' in _x and 'cf_amort' in _x: _x['cf_dda'] = round(_x['cf_dep'] + _x['cf_amort'], 3)
    _alt = _x.get('restated') or _x.get('original')
    if _alt:
        for _k, _m in (('oi', 'alt_oi'), ('ni', 'alt_ni'), ('eps_d', 'alt_eps')):
            if _k in _alt: _x[_m] = _alt[_k]
DATA['Q3-26']['x']['debt_lt'] = MAN['debt']['notes_term_leases']
DATA['Q3-26']['x']['debt_st'] = MAN['debt']['revolver']
MAN['ppa'] = {k: v for k, v in MAN['ppa'].items() if v.get('cons') is not None}

# ====================================================================== inputs (V0)
def wc_inputs():
    q = DATA['2025']['x']
    rev, cogs = q['rev'], q['cogs']
    return {'dso': round(q['bs_ar'] / rev * 365), 'dio': round(q['bs_inv'] / cogs * 365), 'dpo': round(q['bs_ap'] / cogs * 365),
            'cap': round(q['bs_ca'] / rev, 3), 'clp': round(q['bs_cl'] / rev, 3), 'ocl': round(q['bs_ocl'] / rev, 3)}
WC = wc_inputs()
WC['note'] = (f'Forecast inputs at year-end (31-Dec-2025) levels on FY2025 sales / cost of sales (DSO {WC["dso"]}d, contract assets {WC["cap"]:.1%} of sales, inventory {WC["dio"]}d, '
              f'payables {WC["dpo"]}d, contract liabilities {WC["clp"]:.1%}, other current liabilities {WC["ocl"]:.1%} of sales); year ends are compared with year ends. '
              'Trillium Valves (consolidated from 30-Jun-2026) contributes six months of sales in 2026E, so year-end 2026E working capital is modestly understated relative to its run-rate.')
AM = MAN['amort_sched']
_ni9 = sum(DATA[f'Q{q}-26']['x']['int_exp'] - DATA[f'Q{q}-26']['x']['int_inc'] for q in (1, 2, 3))
_capex9 = -sum(DATA[f'Q{q}-26']['x']['cf_capex'] for q in (1, 2, 3))

V0 = {
    'out_hdr': 'FY26 guidance — Q3-26 release (28-Oct-2026; Form 8-K Ex. 99.1)',
    'out_note': ('Total sales growth +2% to +3% (organic −2.5% to −1.5%, acquisitions / divestitures ~+350 bps, FX ~+100 bps), adjusted EPS $4.10–4.20 (low end raised from $4.05), '
                 'net interest expense ~$85m, adjusted tax rate 21–22%, capex ~$90m. All guidance is from SEC EDGAR filings (no guidance from outside EDGAR is used).'),
    'outlook': [
        ('out_g', '  FY26 total sales growth', tuple(G26['total_sales_growth']), 'pct', 'Guided +2% to +3%. Drives the Q4/26E sales calibration.'),
        ('out_eps', '  FY26 adjusted EPS ($)', tuple(G26['adj_eps']), 'ps', 'Guided $4.10–4.20. Drives the Q4/26E segment-margin calibration.'),
        ('out_org', '  FY26 organic sales growth — memo', tuple(G26['organic']), 'pct', 'Guided −2.5% to −1.5% (information row; compare the model).'),
        ('bb26', '  Q4/26E share repurchases ($m)', (100.0, 50.0, 0.0), 'm', '9M 2026 $75.2m ($50.2m in Q3); remaining capacity raised to $500m on 26-Oct-2026 (Q3-26 10-Q Part II Item 2).'),
    ],
    'points': [
        ('pt_netint', '  FY26 net interest expense guidance ($m)', G26['net_interest'], 'm1', 'Guided ~$85m (9M 2026 $63.9m).'),
        ('pt_int', '  Q4/26E interest expense ($m)', round(G26['net_interest'] - _ni9 + 2.4, 1), 'm1', f'FY26 net interest guidance ~$85m − 9M actual ${_ni9:.1f}m + Q4 interest income $2.4m (Q3 interest expense $26.6m).'),
        ('pt_intinc', '  Q4/26E interest income ($m)', 2.4, 'm1', 'Q3 $2.4m.'),
        ('pt_oth', '  Q4/26E other income (expense), net — adjusted ($m)', -2.0, 'm1', 'Adjusted other income (expense): Q3 −$2.1m, 9M −$5.3m.'),
        ('pt_aff', '  Q4/26E net earnings from affiliates ($m)', 5.0, 'm1', 'Q3 $6.0m; FAMCO consolidated from 11-May-2026.'),
        ('pt_nci', '  Q4/26E noncontrolling interests ($m)', 4.0, 'm1', 'Q3 $4.0m; 9M $11.3m.'),
        ('pt_amort', '  Q4/26E amortization of intangible and other assets ($m)', 16.0, 'm1', 'Estimate: Trillium backlog (~$8m a quarter over one year) and customer relationships (~$4m), FAMCO (~$1m), other intangibles (~$3.5m).'),
        ('pt_dep', '  Q4/26E depreciation ($m)', 21.5, 'm1', '9M 2026 $61.5m (~$20.5m a quarter) plus a full quarter of Trillium Valves.'),
        ('pt_etr', '  Q4/26E tax rate (GAAP & adjusted)', 0.245, 'pct', 'FY26 adjusted rate guided 21–22%; 9M 2026 adjusted 20.0% → Q4 ~24.5% for a full-year rate of ~21.5%.'),
        ('pt_capex', '  FY26 capital expenditures ($m)', G26['capex'], 'm1', f'Guided ~$90m (9M ${_capex9:.1f}m).'),
        ('pt_realign', '  Q4/26E realignment charges ($m)', 20.0, 'm1', '9M 2026 $85.5m net of gains (Q3 $15.8m after the $16.2m PMV gain); 2025 Realignment Programs total ~$202m anticipated.'),
        ('pt_acqc', '  Q4/26E acquisition and divestiture related costs ($m)', 3.0, 'm1', 'Q3 $5.3m (Trillium Valves integration, PMV).'),
        ('pt_acq', '  FY26 acquisitions / divestitures impact on sales growth (guidance)', G26['acq_div'], 'pct', 'Guided ~+350 bps (information).'),
        ('pt_fx', '  FY26 foreign exchange translation impact on sales growth (guidance)', G26['fx'], 'pct', 'Guided ~+100 bps (information).'),
    ],
    'lev': (1.5, 1.25, 1.0),
    'lev_note': ('Net debt $1,315m at 30-Sep-26 ≈ 1.6x adjusted EBITDA (model definition) after the Trillium Valves acquisition (FY2021–25: 0.9–1.6x). Target = leverage up to which surplus cash is returned '
                 'via buybacks ($500m remaining capacity from 26-Oct-2026); below it free cash flow repays the revolver. Bull = more buybacks (higher target). Assumption (no published leverage target used).'),
    'blocks': [
        ('FPD_OE', 'FPD_OE (FPD original equipment y/y)', 0.03, -0.05, [0.05, 0.05, 0.04, 0.04],
         '9M 2026 −16% (project delays; Middle East disruption) against record backlog ($3.5bn, +20% y/y) and OE bookings +14% 9M: conversion of backlog in 2027E.', 'pct', False),
        ('FPD_AM', 'FPD_AM (FPD aftermarket y/y)', 0.02, -0.03, [0.06, 0.05, 0.05, 0.05],
         '9M 2026 +8% (Q3 +11%; FAMCO and Greenray consolidated); record aftermarket bookings $728m in Q3-26; 2030 target: mid-single-digit organic sales CAGR.', 'pct', False),
        ('FCD_OE', 'FCD_OE (FCD original equipment y/y, organic)', 0.03, -0.05, [0.04, 0.05, 0.04, 0.04],
         '9M 2026 −4% (Q3 +7% with Trillium Valves); nuclear and power demand; Trillium is added through the acquisition-contribution row in 2027E.', 'pct', False),
        ('FCD_AM', 'FCD_AM (FCD aftermarket y/y, organic)', 0.02, -0.03, [0.05, 0.05, 0.05, 0.05],
         '9M 2026 +5% (Q3 +15% with Trillium Valves); MOGAS and Trillium installed bases.', 'pct', False),
        ('FPD_M', 'FPD_M (FPD adjusted segment margin)', 0.010, -0.020, [0.217, 0.224, 0.230, 0.235],
         '9M 2026 20.8% (FY2025 19.7%, FY2023 14.8%): Flowserve Business System, CORE complexity reduction, aftermarket mix. 2030 target: ~20% adjusted operating margin for the company (Base reaches ~18%: below the target; Bull ~19%).', 'pct', False),
        ('FCD_M', 'FCD_M (FCD adjusted segment margin)', 0.010, -0.020, [0.168, 0.176, 0.184, 0.190],
         '9M 2026 15.0% (FY2025 15.2%; Q3-26 16.3%): MOGAS synergies, Trillium Valves ("high teens" EBITDA margin) and realignment savings.', 'pct', False),
        ('MNA', 'M&A_spend (bolt-on acquisitions, $m)', 150.0, -150.0, [150.0, 150.0, 150.0, 150.0],
         'Flowserve spent $305m (MOGAS, 2024), $66m (Greenray, 2025) and $518m (Trillium Valves, FAMCO; 9M 2026). Base $150m p.a. (assumption).', 'm', True),
    ],
    'c_acq': {2027: 0.08, 2028: 0.0, 2029: 0.0, 2030: 0.0},
    'c_acq_note': ('Trillium Valves (TVD) was consolidated from 30-Jun-2026: Q3-26 sales $62.3m. 2027E adds the first half that was not owned in 2026 (~2 × $62m ≈ $125m ≈ 8% of FCD 2026E sales; estimate). '
                   'Q4/26E: the Q3/26 y/y growth already includes TVD.'),
    'corp_pct': -0.031,
    'dep_pct': {2027: 0.0172, 2028: 0.0172, 2029: 0.017, 2030: 0.017},
    'sga_pct': {2027: 0.214, 2028: 0.209, 2029: 0.206, 2030: 0.204},
    'sbc_pct': 0.0085, 'etr': 0.215, 'aff': 20.0, 'oth': -8.0, 'nci': {2027: 17.0, 2028: 18.0, 2029: 19.0, 2030: 20.0}, 'nci_payout': 0.5,
    'capex_pct': {2027: 0.020, 2028: 0.020, 2029: 0.020, 2030: 0.020},
    'b2b_q4': 1.0, 'b2b': {2027: 1.02, 2028: 1.02, 2029: 1.01, 2030: 1.01},
    'b2b_note': 'Book-to-bill: FY2022 1.23x, FY2023 0.99x, FY2024 1.02x, FY2025 1.00x, 9M 2026 1.11x. Forecast input (bookings are an output; the sales forecast is driven by the growth levers).',
    'dps_q': 0.22, 'dps_g': 0.05, 'def_q4': 0.0, 'def_ae': 0.0, 'eq_q4': 0.0, 'eq_ae': -15.0, 'iss_q4': 0.05, 'iss_ae': 0.5, 'dil': 0.9,
    'ae_realign': {2027: 40.0, 2028: 15.0, 2029: 0.0, 2030: 0.0},
    'realign_note': ('2025 Realignment Programs (CORE complexity reduction, portfolio and footprint optimization, executed through 2026–27): total net investment ~$202m anticipated, of which ~$23m non-cash '
                     '(Q3-26 10-Q). 2027E / 2028E inputs are assumptions for the remaining programme.'),
    'amort_leg': {2027: 10.0, 2028: 10.0, 2029: 10.0, 2030: 10.0},
    'amort_sched': {2027: 46.0, 2028: 30.0, 2029: 29.9, 2030: 27.0},
    'amort_note': (AM['src'] + ' Model: 10-K schedule + Trillium customer relationships (~$15.4m p.a. at ~8 years), remaining Trillium backlog (~$16m in 1H-2027) and FAMCO (~$3.8m p.a.): '
                   '2027E $46m, 2028E $30m, 2029E $30m, 2030E $27m (assumption; replace with the FY2026 Form 10-K schedule).'),
    'iss_notes': {2026: 0.0, 2027: 0.0, 2028: 0.0, 2029: 0.0, 2030: 500.0},
    'repay': {2026: 0.0, 2027: 0.0, 2028: 11.25, 2029: 22.5, 2030: 522.5},
    'mat': {2026: 9.895, 2027: 11.25, 2028: 22.5, 2029: 522.5, 2030: 22.5},
    'repay_note': ('Term loan $450m: no scheduled repayments until 30-Jun-2028, then assumed 5% p.a. ($22.5m; two quarters in 2028E) to maturity on 15-Apr-2031 (the amortization schedule is in the credit agreement, not reproduced; assumption). '
                   '3.50% senior notes $500m due 1-Oct-2030, assumed refinanced (input row above). 2.80% notes due Jan-2032 and 5.70% notes due May-2036 are outside the forecast.'),
    'min_cash': 600.0,
    'r_notes': {2027: 0.0455, 2028: 0.0455, 2029: 0.0455, 2030: 0.0465},
    'r_notes_note': ('Weighted rate ~4.5% on $1.97bn: 5.70% 2036 notes, 3.50% 2030 notes, 2.80% 2032 notes ($500m each), term loan $450m at Term SOFR + 1.375% (5.45% at 30-Sep-2026) and finance leases. '
                     '2030E: refinancing of the 3.50% notes at a higher coupon (assumption).'),
    'r_rev': 0.051, 'fees': 6.0, 'r_cash': 0.017,
    'wc': WC,
    'px': MAN['price']['px'],
    'px_note': ('VALUATION — share price input $81.00, provided by the user on 20-Nov-2026 (not an SEC-filed price; ~$10.3bn market capitalisation on ~127.5m diluted shares); update to market'),
    'mna_note': 'Scenario lever M&A_spend (Base $150m p.a. of bolt-ons). Funded from cash / revolver (debt schedule).',
    'rev_guid_note': 'Company FY26 total sales growth guidance +2% to +3% (28-Oct-2026; prior approx. +3%, initial +5% to +7% on 5-Feb-2026). Drives the sales calibration.',
    'eps_guid_note': 'Company FY26 adjusted EPS guidance $4.10–4.20 (28-Oct-2026; prior $4.05–4.20, initial $4.00–4.20). Drives the segment-margin calibration.',
}

# ====================================================================== compute engine
def hist_value(row, col):
    kw = row.kw; path = kw.get('data')
    if not path: return None
    if kw.get('ppa'):
        v = MAN['ppa'].get(pkey(col), {}).get(path.split('_', 1)[1])
        return v if kw.get('textdata') else num(v)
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
CAGR_G = {'is_rev', 'g_rev', 'p_rev', 'c_rev', 'p_oe', 'p_am', 'c_oe', 'c_am', 'mx_am', 'bk_book', 'bk_backlog', 'p_book', 'c_book',
          'o_adj', 'g_adj', 'r_adj', 'r_ebitda', 'is_oi', 'd_dda', 'e_adjni', 'e_eps', 'cf_cfo', 'fcf', 'bs_ta', 'bs_teq', 'sh_dil', 'is_gp', 'is_sga',
          'd_amort', 'd_dep', 'p_oi', 'c_oi', 'is_ni', 'eps_dil', 'dps'}
CAGR_A = {'p_m', 'c_m', 'g_adjm', 'o_adj_m', 'r_adj_m', 'is_gm', 'is_oi_m', 'r_ebit_m', 'gm_rev', 'gm_p', 'gm_c', 'gm_gm', 'gm_ebitda_m',
          'gm_op_m', 'gm_net_m', 'gm_sga', 'gm_adjop_m', 'fcf_m', 'fcf_conv', 'capex_pct', 'ra_roic', 'rn_ronta', 'roe', 'lv_x',
          'd_sga', 'd_dep_pct', 'd_sbc_pct', 'wc_nwc_p', 'is_etr', 'e_rate', 'fcf_eb', 'corp_pct', 'p_aft', 'c_aft', 'mx_am_p', 'bk_b2b', 'p_b2b', 'c_b2b'}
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
                if t: comment(cell, f'Company adjusted items ({pkey(col)}; add-back in operating income, $m): {t}', 420, 170)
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

XS = 'Source: Flowserve Forms 10-K / 10-Q (XBRL company facts, as first filed) — '
REL = 'Source: Flowserve earnings releases (Form 8-K Item 2.02, Ex. 99.1) — '
LABEL_SOURCES = {
    'p_oe': ('Source: Flowserve Forms 10-Q / 10-K, revenue note "Disaggregated Revenue" (Original Equipment / Aftermarket by segment; current two segments from 2019; Q4 = year (10-K) − nine months (Q3 10-Q)).'),
    'p_pub': ('Source: Forms 10-K / 10-Q, MD&A segment tables (bookings, sales, gross profit, segment operating income; current-period column of each filing; Q4 = year − nine months). '
              'FPD = EPD + IPD (2010–18) = FPD + FSD (2006–09), summed as reported. 2016 and 2020 on the revised basis (see row 4).'),
    'p_adj_pub': REL + 'segment results tables (adjusted operating income by segment, rounded to $0.1m, to Q1-2023); "Segment Reconciliation of Non-GAAP Financial Measures" from Q2-2023.',
    'bk_book': 'Source: Forms 10-K / 10-Q MD&A ("Bookings, Sales and Backlog"); original equipment / aftermarket bookings and quarter-end backlog from the releases (Form 8-K Ex. 99.1).',
    'is_rev': XS + 'consolidated statements of income. FY2006–08 from the FY2008 Form 10-K (text). 2016, Q1-2017 and 2020 on the revised basis (Forms 10-K/A / 10-Q/A of 11-Aug-2017; 2021 Form 10-Q and FY2021 10-K comparatives).',
    'd_amort': XS + 'statements of cash flows ("Depreciation"; "Amortization of intangible and other assets"; "Stock-based compensation").',
    'd_realign': REL + '"Reconciliation of Non-GAAP Measures" (Q2-2017 to Q1-2023: columns As Reported / Realignment / Other Items / As Adjusted) and "Consolidated Reconciliation of Non-GAAP Financial Measures" (from Q2-2023). The company wording and amounts of each period are in the cell comments.',
    'o_pub': REL + 'adjusted operating income (first furnished in the Q2-2017 release, with 2016 and Q1-2017 comparatives). Q3-2017 and Q1-2018 releases were not furnished on Form 8-K: values from the Q3-2018 and Q1-2019 release comparatives.',
    'e_pub': REL + 'adjusted net earnings and adjusted EPS (first furnished in the Q2-2017 release).',
    'cf_ni': XS + 'condensed consolidated statements of cash flows (year to date; discrete quarters derived, Q4 = FY − 9M). Working capital & other, other investing and other financing lines are derived so that the reported subtotals tie.',
    'bs_cash': XS + 'consolidated balance sheets (period ends). Other current assets, other non-current assets, other current liabilities and other liabilities are derived from the reported totals. Shares outstanding = shares issued − treasury shares.',
    'ppa_cons': 'Source: Q3-26 Form 10-Q Note 2 (Trillium Flow Technologies\' Valves Division, acquired 30-Jun-2026; preliminary allocation as adjusted in Q3-2026).',
    'sh_basic': XS + 'weighted average shares. 3-for-1 stock split of 21-Jun-2013: shares × 3 and per-share data ÷ 3 for all documents filed before the split.',
    'ds_total': 'Source: balance sheets; Q3-26 Form 10-Q Note 7 (debt); 8-K of 15-Apr-2026 (Third Amended and Restated Credit Agreement) and 8-K of 12-May-2026 (5.70% senior notes due 2036).',
    'bk_org': REL + 'key-figures table (organic sales growth; from Q4-2025).',
}
CELL_COMMENTS = {}
def comments_setup():
    q = lambda y, n: QC[(y, n)].c
    o16 = DATA['2016']['x'].get('original', {}); o20 = DATA['2020']['x'].get('original', {})
    CELL_COMMENTS['is_rev'] = {
        A[2016]: (f'FY2016 on the revised basis of the Form 10-K/A of 11-Aug-2017 (immaterial prior-period errors at two non-U.S. sites, 2013–Q1 2017). As first reported: sales ${o16.get("rev", 0):,.1f}m, '
                  f'operating income ${o16.get("oi", 0):,.1f}m, net earnings ${o16.get("ni", 0):,.1f}m, diluted EPS ${o16.get("eps_d", 0):.2f}.'),
        A[2020]: (f'FY2020 on the revised basis of the FY2021 Form 10-K (prior-period revisions recorded in Q3-2020 and in 2021). As first reported: operating income ${o20.get("oi", 0):,.1f}m, '
                  f'net earnings ${o20.get("ni", 0):,.1f}m, diluted EPS ${o20.get("eps_d", 0):.2f}.'),
        q(2017, 1): 'Q1-2017 from the Form 10-Q/A of 11-Aug-2017 (revised quarter).',
    }
    CELL_COMMENTS['is_gain'] = {A[2025]: 'Loss on divestiture of the legacy asbestos-related assets and liabilities ($140.1m, Q4-2025; adjusted out).',
                                A[2017]: 'Gain on sale of the Gestra and Vogt businesses ($141.3m).'}
    CELL_COMMENTS['bk_book'] = {A[2013]: 'Annual bookings as reported; the sum of the quarters is higher because orders cancelled within the year-to-date period are removed.'}
    CELL_COMMENTS['d_below'] = {q(2025, 3): 'Includes −$266.0m: Chart Industries merger termination fee received (other income), excluded from adjusted EPS; +$5.4m below-the-line FX; +$1.5m pension settlement.'}
    CELL_COMMENTS['p_pub'] = {A[2018]: MAN['segment_recast_2019']}
    CELL_COMMENTS['cf_beg'] = {A[2009]: MAN['corrections'][0]}
    CELL_COMMENTS['bs_cash'] = {q(2016, 1): 'Cash per the revised cash-flow comparatives of the 2017 Form 10-Q/A ($2.9m below the $310.3m first reported; the difference is kept in the derived other current assets line).',
                                q(2016, 2): 'Cash per the revised cash-flow comparatives of the Q2-2017 Form 10-Q ($2.9m below the balance first reported; difference in other current assets).'}

DEFS = {}
def defs_setup():
    q = lambda y, n: QC[(y, n)].c
    DEFS['o_def'] = {
        'C': ('2006–2015: no adjusted measures furnished on EDGAR — adjusted = GAAP operating income (flag)',
              'Flowserve furnished no quarterly earnings releases on Form 8-K between Q2-2008 and Q1-2017 (results were released with the Form 10-Q); no reconciled adjusted operating income exists on EDGAR for these years.'),
        A[2016]: ('FY2016: adjusted operating income = GAAP excluding realignment charges and other specific discrete items (company definition; FY2017 release comparatives, revised basis)', None),
        q(2016, 1): ('2016+: adjusted = GAAP excl. realignment and other discrete items — first furnished in the Q2-2017 release (27-Jul-2017) with 2016 comparatives on the revised basis',
                     'Q1-2016, Q2-2016 and Q1-2017 from the Q2-2017 release; Q4-2016 and FY2016 from the Q4-2017 release (15-Feb-2018). Q3-2016 was not furnished (9M-2016 not published).'),
        q(2017, 3): ('Q3-2017: no release furnished on Form 8-K — from the Q3-2018 release comparatives (recast for ASU 2017-07; basis-difference row)', None),
        q(2018, 1): ('Q1-2018: no release furnished — from the Q1-2019 release comparatives', None),
        q(2020, 1): ('2020: revised basis (2021 release comparatives)', 'Q1-2020 adjusted operating income $52.4m / adjusted EPS $0.21 as first published (7-May-2020); $49.6m / $0.19 as revised in the Q1-2021 release. Q2-2020: $107.0m / $0.53 first published; $104.7m / $0.51 revised. The checks use the revised figures.'),
        q(2023, 2): ('From Q2-2023: row-format reconciliation (realignment; acquisition-related; discrete items; below-the-line FX) with segment reconciliations', None),
        q(2024, 4): ('From Q4-2024: purchase-accounting step-up and amortization of acquired intangibles (MOGAS and later acquisitions) also excluded', None),
        q(2026, 3): ('From Q3-2026: label "Amortization of intangible assets" (incl. Trillium Valves); 2025 comparatives not re-presented', None),
    }
    DEFS['e_def'] = {
        'C': ('2006–2015: no adjusted EPS furnished on EDGAR — adjusted = GAAP diluted EPS (flag)', None),
        q(2016, 1): ('2016+: adjusted EPS = GAAP EPS excluding realignment, other discrete items and below-the-line FX, net of tax (company definition)', None),
        q(2020, 1): ('2020: revised basis (2021 release comparatives)', None),
        q(2024, 4): ('From Q4-2024: purchase-accounting step-up and acquired-intangible amortization excluded; discrete tax items shown separately', None),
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
    comment(ws[f'{NOTE}2'], 'Scenario toggle. Choose Bull / Base / Bear. Drives: FY26 total-sales-growth and adjusted-EPS guidance end-points (high / mid / low), '
            'Q4/26E buybacks, 2027E–2030E original-equipment and aftermarket sales growth by segment, adjusted segment margins, M&A spend and the leverage target for 2027E+ buybacks '
            f'(scenario table {SL}:{SNOTE}).')
    from openpyxl.worksheet.datavalidation import DataValidation
    dv = DataValidation(type='list', formula1='"Bull,Base,Bear"', allow_blank=False); ws.add_data_validation(dv); dv.add(f'{NOTE}2')
    ws['B2'] = 'Flowserve Corporation (NYSE: FLS) — 3-Statement Financial Model'
    ws['B3'] = ('US GAAP · USD millions (per-share data in USD; shares in millions) · Calendar fiscal year · '
                'Source: Flowserve Forms 10-K / 10-Q (XBRL company facts and MD&A), Form 8-K earnings releases (Ex. 99.1) and deal / financing 8-Ks, SEC EDGAR (CIK 0000030625) only; '
                'guidance from the Q3-2026 release of 28-Oct-2026 (EDGAR; no guidance from outside EDGAR is used)')
    ws['B4'] = ('Basis notes: as originally reported, except 2016, Q1-2017 and 2020, which are on the revised basis (Forms 10-K/A and 10-Q/A of 11-Aug-2017; 2021 comparatives) — the first published adjusted '
                'measures for those periods start from the revised figures; other re-presented figures are memo rows. 3-for-1 split 21-Jun-2013 applied. Segments: FPD (= EPD + IPD 2010–18, FPD + FSD 2006–09) and FCD. '
                'Deals: SIHI Jan-15, Gestra sold May-17, MOGAS Oct-24, Greenray Dec-25, FAMCO May-26, Trillium Valves 30-Jun-26, PMV sold Aug-26; Chart merger terminated Jul-25; asbestos liabilities divested Dec-25. '
                'Q4/26E calibrated to FY26 sales-growth and adjusted-EPS guidance (28-Oct-2026).')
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
        p = os.path.join(BASE, f'FLS_{scen}.xlsx')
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
    p = os.path.join(BASE, 'FLS_recalc.xlsx')
    shutil.copy(OUT, p)
    res = recalc(p); print('recalc', res.get('status'), res.get('total_errors'))
    inject_values(OUT, p)
    os.remove(p)

if __name__ == '__main__':
    main()
    if '--snap' in sys.argv: scenario_snapshots()
    if '--recalc' in sys.argv: store_values()
