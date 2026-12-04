"""Build MRO_Model.xlsx from the MLM template (same layout, formatting and process as the prior models)."""
import sys, copy, os, json
from openpyxl.styles import Font
from fw import *
import fw
from spec import build_spec, scen_layout, SCEN_ROWS, SC
from spec2 import build_spec2

OUT = os.path.join(os.path.dirname(BASE), 'MRO_Model.xlsx')
G26, GG = MAN['guidance_fy26'], MAN['garden_grove']
UNV = 'Company RNS via the FCA National Storage Mechanism; not on SEC EDGAR — unverified against EDGAR.'

# ====================================================================== inputs (V0)
def wc_inputs():
    q = DATA['2025']['x']
    return {'dso': round(q['bs_rec'] / q['rev'] * 365), 'dio': round(q['bs_inv'] / q['cos'] * 365), 'dpo': round(q['bs_pay'] / q['cos'] * 365)}
WC = wc_inputs()
WC['note'] = (f'Forecast inputs at year-end (31-Dec-2025) levels on FY2025 revenue / cost of sales (receivables {WC["dso"]}d, inventory {WC["dio"]}d, '
              f'payables {WC["dpo"]}d); year ends are compared with year ends (30-June balances are seasonally higher). Factoring (£387m at 30-Jun-2026) is held at its current share of receivables.')
gg = GG['fy26']
V0 = {
    'out_hdr': 'FY26 guidance, excluding Garden Grove — half-year report 31-Jul-2026, unchanged 18-Nov-2026',
    'out_note': ('Revenue £3,750–3,950m (Engines £1,700–1,800m, Airframes £2,050–2,150m); adjusted operating profit £700–750m (Engines £565–595m, Airframes £170–190m, PLC costs c.£(35)m); '
                 'variable consideration £340–380m; free cash flow £150–200m; at GBP 1 = US$1.37. ' + UNV),
    'outlook': [
        ('out_erev', '  FY26 Engines revenue (£m)', tuple(G26['eng_rev']), 'm', 'Guided £1,700–1,800m. Drives H2/26E Engines revenue. ' + UNV),
        ('out_arev', '  FY26 Airframes revenue excl. Garden Grove (£m)', tuple(G26['air_rev']), 'm', 'Guided £2,050–2,150m. Drives H2/26E Airframes revenue. ' + UNV),
        ('out_eop', '  FY26 Engines adjusted operating profit (£m)', tuple(G26['eng_op']), 'm', 'Guided £565–595m. Drives H2/26E. ' + UNV),
        ('out_aop', '  FY26 Airframes adjusted operating profit excl. Garden Grove (£m)', tuple(G26['air_op']), 'm', 'Guided £170–190m. Drives H2/26E. ' + UNV),
        ('out_rev', '  FY26 group revenue excl. Garden Grove (£m) — memo / check', tuple(G26['rev']), 'm', 'Guided £3,750–3,950m (= Σ segment ranges). Check row in the Group block. ' + UNV),
        ('out_op', '  FY26 group adjusted operating profit excl. Garden Grove (£m) — memo / check', tuple(G26['adj_op']), 'm', 'Guided £700–750m (= Σ segments + PLC costs). ' + UNV),
        ('out_vc', '  FY26 variable consideration (£m)', tuple(G26['vc']), 'm', 'Guided £340–380m (H1 £206m). Drives the unbilled-work-done build. ' + UNV),
        ('out_fcf', '  FY26 free cash flow excl. Garden Grove (£m) — memo', tuple(G26['fcf']), 'm', 'Guided £150–200m after interest and tax (information row). ' + UNV),
        ('gg_rev', '  FY26 Garden Grove revenue impact (£m)', tuple(gg['rev']), 'm1', 'Trading update 18-Nov-2026: £(50)–(55)m for FY26E (H1 actual £(16)m). Bull = smaller impact. ' + UNV),
        ('gg_op', '  FY26 Garden Grove adjusted operating profit impact (£m)', tuple(gg['op']), 'm1', 'Trading update 18-Nov-2026: £(40)–(45)m for FY26E (H1 actual £(9)m). ' + UNV),
    ],
    'points': [
        ('pt_corp', '  FY26 corporate (PLC) costs (£m)', float(G26['corp']), 'm', 'Guided c.£(35)m (H1 £(18)m). ' + UNV),
        ('pt_fin', '  H2/26E finance costs (£m)', 68.0, 'm', 'Not guided; H1 £65m; higher average drawings in H2 (borrowings £1,730m at 30-Jun-2026). Assumption.'),
        ('pt_etr', '  H2/26E adjusted tax rate', 0.215, 'pct', 'H1/26 21.3%; FY2025 20.4%. Assumption.'),
        ('pt_dep', '  H2/26E depreciation of PP&E (£m)', 54.0, 'm', 'H1 £53m.'),
        ('pt_sw', '  H2/26E amortisation of software & development costs (£m)', 17.0, 'm', 'H1 £17m.'),
        ('pt_amort', '  H2/26E amortisation of acquired intangibles (£m)', 124.0, 'm', 'H1 £124m (FY2025 £252m).'),
        ('pt_restr', '  H2/26E restructuring costs (£m)', 0.0, 'm', 'Multi-year programme completed in 2025; none in H1/26.'),
        ('pt_gg_pl', '  H2/26E Garden Grove exceptional costs (£m, adjusting item)', 125.5, 'm1',
         'Trading update 18-Nov-2026, H2 2026E: claims programme c.£73m + legal and other £30–35m (mid £34.5m; FY £45–50m less H1 £13m) + fines and penalties c.£18m. ' + UNV),
        ('pt_prov_cash', '  H2/26E cash paid on restructuring, Garden Grove and other provisions (£m)', 50.0, 'm',
         'Garden Grove exceptional cash H2E: claims c.£7m + legal £30–35m (trading update 18-Nov-2026) ≈ £39.5m; plus ~£10m of other provision utilisation (H1 total £13m). Assumption.'),
        ('pt_gg_tot', '  FY26 Garden Grove total cash impact (£m) — memo', -75.0, 'm', 'Trading update 18-Nov-2026: total cash impact £(70)–(80)m for FY26E (operational £(25)–(30)m + exceptional). ' + UNV),
        ('pt_pens', '  H2/26E defined benefit pension contributions (£m)', 18.0, 'm', 'Company expects c.£20m in 2026 (FY2025 results); H1 £2m.'),
        ('pt_tax', '  H2/26E tax paid (£m)', 8.0, 'm', 'H1 £9m; FY2025 £12m.'),
        ('pt_capex', '  H2/26E purchase of PP&E (£m)', 55.0, 'm', 'H1 £47m; FY2025 £86m. Assumption.'),
        ('pt_swdev', '  H2/26E software & development spend (£m)', 5.0, 'm', 'H1 £5m.'),
        ('pt_dcost', '  H2/26E costs of raising debt finance (£m)', 8.0, 'm', 'Refinancing of c.£2.4bn of bank facilities completed 4-Nov-2026 (H1 £3m). Assumption.'),
        ('pt_lease', '  H2/26E lease principal repaid (£m)', 18.0, 'm', 'H1 £18m.'),
        ('pt_bb', '  H2/26E purchase of own shares (£m)', 0.0, 'm', 'The £175m programme (from 1-Apr-2026) was paused at the half-year results pending clarity on Garden Grove; no restart announced by 18-Nov-2026.'),
        ('pt_gtf', '  H2/26E GTF powder-metal payments (£m)', 25.0, 'm', 'H1 £27m; FY2025 £68m. Assumption.'),
    ],
    'lev': (1.75, 1.5, 1.5),
    'lev_note': ('Company target leverage 1.5–2.0x net debt / EBITDA (1.8x at 30-Jun-2026; covenant test 3.5x). Target = leverage up to which surplus cash is returned via buybacks; '
                 'below it free cash flow repays bank debt. Base and Bear = bottom of the range (adjusted EBITDA includes c.£350m a year of unbilled variable consideration, the £175m buyback is paused and net debt stays inside the c.£2.4bn facilities); Bull = mid-range (more buybacks; see the facility-headroom memo row).'),
    'blocks': [
        ('ENG_G', 'ENG_G (Engines revenue y/y)', 0.03, -0.04, [0.11, 0.10, 0.09, 0.08, 0.07],
         'H1/26 +19% at constant currency (OE +23%, aftermarket +15%); FY26 guidance mid-point ≈ +7% reported (GBP 1 = US$1.37 vs 1.32 in 2025). RRSP aftermarket on newer engines (GTF, LEAP, GEnx, Trent XWB), '
         'OE rate ramps, additive fabrication. 2029 company target: £5bn group revenue.', 'pct', False),
        ('AIR_G', 'AIR_G (Airframes revenue y/y, excl. Garden Grove)', 0.02, -0.04, [0.08, 0.07, 0.06, 0.05, 0.05],
         'H1/26 +4% (+6% excl. Garden Grove; Defence +14%, Civil −1%); Jul–Oct +9% excl. Garden Grove. Airbus A320 rate 70–75 / month by end-2027, 737 MAX and widebody ramps, defence demand.', 'pct', False),
        ('ENG_M', 'ENG_M (Engines adjusted operating margin)', 0.015, -0.03, [0.345, 0.36, 0.37, 0.375, 0.38],
         'FY26 guidance mid-point 33.1% (H1/26 33.8%, FY2025 31.9%, FY2023 23.8%). Mix shift to RRSP aftermarket and variable consideration; repair growth.', 'pct', False),
        ('AIR_M', 'AIR_M (Airframes adjusted operating margin, excl. Garden Grove)', 0.01, -0.025, [0.10, 0.115, 0.125, 0.13, 0.135],
         'FY26 guidance mid-point 8.6% excl. Garden Grove (H1/26 7.2% excl.; FY2025 8.0%). Restructuring benefits, pricing and exit of non-core work; 2029 company target of £1.2bn+ group adjusted operating profit '
         'implies low-teens.', 'pct', False),
    ],
    'vc': {2027: 370.0, 2028: 360.0, 2029: 330.0, 2030: 290.0, 2031: 250.0},
    'vc_note': ('Variable consideration: RRSP aftermarket revenue recognised at engine delivery and billed over the engine life (unbilled work done within non-current other receivables). '
                'FY2025 £324m; FY26 guidance £340–380m (scenario). 2027E+ inputs are assumptions (the company expects the build to slow as the fleet matures; no schedule is filed with the regulator). '
                'History: as stated in the results (H1 from H1/25).'),
    'gg_rev': {2027: -10.0, 2028: 0.0, 2029: 0.0, 2030: 0.0, 2031: 0.0},
    'gg_op': {2027: -6.0, 2028: 0.0, 2029: 0.0, 2030: 0.0, 2031: 0.0},
    'gg_note': GG['text'] + ' H1/26 actual −16 (company); FY26E £(50)–(55)m (scenario); 2027E residual during the phased return to normal output (assumption). ' + UNV,
    'gg_exc_note': ('FY26E exceptional costs per the 18-Nov-2026 trading update: claims programme c.£73m (cash c.£7m in 2026), legal and other £45–50m (cash £35–40m), fines and penalties c.£18m (no cash in 2026). '
                    'H1 actual £13m. No provision for the civil class actions (contingent liability); insurance recoveries not assumed. ' + UNV),
    'dep_pct': 0.028, 'sw_pct': 0.009, 'opx_pct': 0.088,
    'amort': {2027: 245.0, 2028: 240.0, 2029: 235.0, 2030: 230.0, 2031: 225.0},
    'amort_note': 'Intangibles acquired with GKN (2018): customer relationships and technology. FY2025 £252m, H1/26 £124m. 2027E+ inputs assume a slow decline (assumption; no schedule published).',
    'restr': 0.0,
    'prov_cash': {2027: 100.0, 2028: 15.0, 2029: 10.0, 2030: 10.0, 2031: 10.0},
    'prov_cash_note': ('H2/26E point estimate (scenario table). 2027E: Garden Grove claims programme (c.£73m charged less c.£7m paid in 2026) and fines (c.£18m) accrued in 2026, plus ~£16m of other provision utilisation; '
                       'then ~£10–15m a year (loss-making contract and legacy provisions). Assumption.'),
    'dps_fin26': 5.4, 'dps_g': 0.10, 'dps_fs': 0.667,
    'dps_note': ('Declared dividends: interim in the H1 column, final in H2 (2022: two interims, post-consolidation equivalents as restated). H2/26E final 5.4p = FY2025 final 4.8p × 1.125 '
                 '(the 2026 interim rose 12.5% to 2.7p) — assumption. 2027E+: prior year × (1 + growth).'),
    'etr': 0.22, 'pens': -20.0, 'capex_pct': 0.027, 'swdev_pct': 0.003,
    'gtf': {2027: 35.0, 2028: 10.0, 2029: 0.0, 2030: 0.0, 2031: 0.0},
    'gtf_note': ('Payments for the Pratt & Whitney PW1100G (GTF) powder-metal issue under the RRSP: around £200m expected over several years (FY2023 results); FY2024 £35m (incl. other RRSP matters), '
                 'FY2025 £68m, H1/26 £27m. H2/26E and 2027E+ inputs spread the remainder (assumption).'),
    'tx_cash': {2027: 0.04, 2028: 0.06, 2029: 0.08, 2030: 0.10, 2031: 0.12},
    'tx_cash_note': 'FY2025: £12m paid on £515m of adjusted profit before tax (2.3%). Rising as UK tax losses are used (assumption).',
    'ls_add26': 10.0, 'ls_add': 30.0, 'ls_pay': 36.0, 'ls_r': 0.043,
    'min_cash': 150.0,
    'ds_r': 0.062,
    'ds_r_note': ('Interest paid on loans, overdrafts and factoring ÷ average borrowings: FY2025 6.9%, H1/26 6.7% annualised (includes charges on ~£390m of factored receivables). '
                  'The company expects a cost of drawn debt of ~5.3%; fixed rates before margin 3.7% (USD), 2.5% (EUR), 3.9% (GBP); margins cut by 20–65bp in the Nov-2026 refinancing. Input 6.2% (assumption).'),
    'fin_oth26': 4.0, 'fin_oth': 8.0,
    'debt_note': MAN['debt']['at_2026_06_30'] + ' ' + MAN['debt']['refinancing'],
    'wc': WC, 'dil': 2.0,
    'px': MAN['price']['px'],
    'px_note': 'VALUATION — share price input 535p (LSE: MRO), provided by the user on 4-Dec-2026 (not from a filing); ~£6.7bn market cap; update to market',
    'rev_guid_note': 'FY26 revenue guidance £3,750–3,950m excluding Garden Grove, at GBP 1 = US$1.37 (half-year report 31-Jul-2026; unchanged 18-Nov-2026). ' + UNV,
    'op_guid_note': 'FY26 adjusted operating profit guidance £700–750m excluding Garden Grove (c.19% margin at the mid-point). A 1 cent move in USD = £5m. ' + UNV,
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

def h2_value(row, col):
    """Second half of a historical year: not published - derived in the sheet from the full year and the first half."""
    kw = row.kw; path = kw.get('data')
    if not path or kw.get('noh2') or kw.get('textdata'): return None
    fy, h1 = ANN[col.year].c, QC[(col.year, 1)].c
    vf, vh = num(xget(str(col.year), path)), num(xget(f'H1-{str(col.year)[2:]}', path))
    if row.key == 'cf_beg':
        return f'={h1}{R["cf_end"]}' if num(xget(f'H1-{str(col.year)[2:]}', 'cf_end')) is not None else None
    if kw.get('bs'): return f'={fy}{row.r}' if vf is not None else None
    if vf is None or vh is None: return None
    if kw.get('flow'): return f'={fy}{row.r}-{h1}{row.r}'
    if kw.get('avg'): return f'=2*{fy}{row.r}-{h1}{row.r}'
    return None

def compute(row, col):
    kw = row.kw; k = col.kind
    CTX.col = col
    if kw.get('ann') and col.q: return None, False
    if k == 'A' and col.year in MEMO_YEARS:
        if not kw.get('memo19'): return None, False
        v = hist_value(row, col)
        if v is not None: return v, True
        return (kw['hist'](), False) if 'hist' in kw else (None, False)
    if k in HISTK:
        if k == 'Q' and col.q == 2:
            f = h2_value(row, col)
            if f is not None: return f, False
        else:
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
        if kw.get('avg') and ('qe' in kw or 'qe_in' in kw): return f'=AVERAGE({H1}{row.r}:{QE}{row.r})', False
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
CAGR_G = {'is_rev', 'g_rev', 'eng_rev', 'air_rev', 'eng_oi', 'air_oi', 'o_adj', 'g_adj', 'r_adj', 'r_ebit', 'is_gp', 'd_dda', 'e_adjni', 'e_eps', 'cf_cfo', 'fcf',
          'bs_ta', 'bs_teq', 'sh_dil', 'dps', 'vc', 'bs_orec'}
CAGR_A = {'eng_m', 'air_m', 'air_mx', 'g_adjm', 'o_adj_m', 'r_adj_m', 'is_gm', 'is_op_m', 'r_ebit_m', 'gm_rev', 'gm_eng', 'gm_air', 'gm_gm', 'gm_ebitda_m',
          'gm_op_m', 'gm_net_m', 'gm_adjop_m', 'fcf_m', 'fcf_conv', 'capex_pct', 'ra_roic', 'rn_ronta', 'roe', 'lv_x', 'd_opx', 'd_dep_pct', 'wc_nwc_p', 'e_rate',
          'fcf_eb', 'eng_mix', 'air_mix', 'vc_pct', 'geo_na_p', 'tx_cash'}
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
                if t: comment(cell, f'Company items ({pkey(col)}, £m): {t}', 380, 110)
        elif row.arch == 'growth' and col.kind in HISTK:
            set_color(cell, GRAY)
        else:
            set_color(cell, BLACK)
    rc = CELL_COMMENTS.get(row.key, {})
    for c, t in rc.items(): comment(ws[f'{c}{r}'], t)
    if row.key in CAGR_G:
        ws[f'{CAGR[0]}{r}'] = f'=IFERROR(({A[2031]}{r}/{A[2026]}{r})^(1/5)-1,"n/m")'
        ws[f'{CAGR[1]}{r}'] = f'=IFERROR(({A[2025]}{r}/{A[2022]}{r})^(1/3)-1,"n/m")'
        ws[f'{CAGR[2]}{r}'] = f'=IFERROR(({A[2025]}{r}/{A[2023]}{r})^(1/2)-1,"n/m")'
        ws[f'{CAGR[3]}{r}'] = f'=IFERROR({A[2025]}{r}/{A[2024]}{r}-1,"n/m")'
        for c in CAGR: ws[f'{c}{r}'].number_format = '0%;\\(0%\\);"n/m"'
    elif row.key in CAGR_A:
        ws[f'{CAGR[0]}{r}'] = f'=IFERROR(AVERAGE({",".join(f"{A[y]}{r}" for y in range(2027, 2032))}),"n/m")'
        ws[f'{CAGR[1]}{r}'] = f'=IFERROR(AVERAGE({",".join(f"{A[y]}{r}" for y in range(2022, 2026))}),"n/m")'
        ws[f'{CAGR[2]}{r}'] = f'=IFERROR(AVERAGE({",".join(f"{A[y]}{r}" for y in range(2023, 2026))}),"n/m")'
        ws[f'{CAGR[3]}{r}'] = f'=IFERROR(AVERAGE({",".join(f"{A[y]}{r}" for y in range(2024, 2026))}),"n/m")'
        for c in CAGR: ws[f'{c}{r}'].number_format = NF['pct']
    t = LABEL_SOURCES.get(row.key)
    if t: comment(ws.cell(r, 2), t)

NSM = 'Source: Melrose results announcements (RNS) filed with the FCA National Storage Mechanism (the UK equivalent of EDGAR; Melrose is not an SEC registrant) — '
LABEL_SOURCES = {
    'eng_rev': NSM + 'note 3 "Segment information" of the Final Results and Half-year reports, as originally reported; FY2022 and H1/22 are the restated comparatives (FY2023 Final Results 7-Mar-2024; 2023 Half-year report 7-Sep-2023).',
    'air_rev': NSM + 'note 3 "Segment information". The segment was called "Structures" until it was renamed "Airframes" in the FY2025 results (no recast).',
    'corp': NSM + 'note 3b (corporate cost centre).',
    'aero_rev_memo': NSM + 'Final Results for FY2019 (5-Mar-2020), FY2020 (4-Mar-2021) and FY2021 (3-Mar-2022), note 3: "Aerospace" segment of the pre-demerger group, current-year columns.',
    'gg_rev': 'Source: half-year report 31-Jul-2026 and trading update 18-Nov-2026 (appendix "Garden Grove financial impact"). ' + UNV,
    'is_rev': NSM + 'consolidated income statement, as originally reported; FY2022 and H1/22 restated for discontinued operations. H2 = FY − H1 (formulas).',
    'd_amort': NSM + 'note 4a "Reconciliation of adjusted profit measures" (items added back to operating profit).',
    'd_dda': NSM + 'cash-flow note (reconciliation of operating profit to net cash from operating activities).',
    'o_pub': NSM + 'income statement / note 4a.',
    'e_pub': NSM + 'note 4c and the earnings-per-share note (adjusted diluted EPS; weighted average diluted shares).',
    'r_adj_pub': NSM + 'glossary (alternative performance measures): "Adjusted EBITDA" — shown for full years from FY2024; earlier glossaries show only the banking-covenant measure.',
    'cf_adjop': NSM + 'consolidated statement of cash flows and the cash-flow note (operating section from adjusted operating profit; investing and financing lines of continuing operations).',
    'fr_debt': NSM + 'glossary reconciliation "Free cash flow" (from the net increase / decrease in cash to free cash flow).',
    'bs_gwint': NSM + 'consolidated balance sheet. Balance sheets before 30-Jun-2023 include Dowlais and are not shown.',
    'sh_basic': NSM + 'earnings-per-share note (weighted average shares). 1-for-3 consolidation on 20-Apr-2023; 2022 figures are the post-consolidation restated comparatives.',
    'ds_total': NSM + 'balance sheet; finance review (bank facilities, covenants, hedging); trading update 18-Nov-2026 (refinancing).',
    'v_px': MAN['price']['note'],
}
CELL_COMMENTS = {}
def comments_setup():
    CELL_COMMENTS['is_rev'] = {A[2022]: 'FY2022 restated for discontinued operations (FY2023 Final Results, 7-Mar-2024). As originally reported (incl. Automotive, Powder Metallurgy and Other Industrial) revenue was £7,537m.'}
    CELL_COMMENTS['bs_ta'] = {A[2023]: 'As originally reported (£6,929m). Restated to £7,104m in the FY2024 results for an IFRS 15 gross presentation of contract balances; the model keeps the original.'}
    CELL_COMMENTS['v_px'] = {A[2026]: MAN['price']['note']}
    CELL_COMMENTS['lv_pub'] = {A[2022]: 'n/a — the published 31-Dec-2022 leverage (1.4x) includes Dowlais.'}

DEFS = {}
def defs_setup():
    q = lambda y, n: QC[(y, n)].c
    DEFS['o_def'] = {
        q(2022, 1): ('2022 / H1-22: restated for discontinued operations (Dowlais demerged 20-Apr-2023) — continuing group = GKN Aerospace (Engines, Structures) + corporate',
                     'FY2022 from the restated comparatives of the FY2023 Final Results; H1/22 from the restated comparatives of the 2023 Half-year report.'),
        q(2023, 1): ('2023+: as originally reported; adjusting items = amortisation of acquired intangibles, restructuring, derivative fair-value movements, acquisition / disposal items, equity-settled scheme', None),
        q(2025, 1): ('2025: multi-year restructuring programme completed; Structures renamed Airframes (FY2025 results)', None),
        q(2026, 1): ('2026: Garden Grove incident costs added as an adjusting item; guidance stated excluding Garden Grove', None),
    }
    DEFS['e_def'] = {
        q(2022, 1): ('2022: per-share data post the 1-for-3 share consolidation (Apr-2023), as restated by the company; adjusting items include finance items (bond settlement gains)', None),
        q(2024, 1): ('2024+: adjusted EPS = adjusted profit after tax ÷ weighted diluted shares (pence); no finance adjusting items', None),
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
    comment(ws[f'{NOTE}2'], 'Scenario toggle. Choose Bull / Base / Bear. Drives: FY26 guidance end-points (high / mid / low) for segment revenue, adjusted operating profit and variable '
            'consideration, the Garden Grove impact, 2027E–2031E segment revenue growth and margins, and the leverage target for 2027E+ buybacks '
            f'(scenario table {SL}:{SNOTE}).')
    from openpyxl.worksheet.datavalidation import DataValidation
    dv = DataValidation(type='list', formula1='"Bull,Base,Bear"', allow_blank=False); ws.add_data_validation(dv); dv.add(f'{NOTE}2')
    ws['B2'] = 'Melrose Industries PLC (LSE: MRO) — 3-Statement Financial Model'
    ws['B3'] = ('IFRS as reported · GBP millions (per-share data in pence; shares in millions) · Years ended 31 December; half-year reporter (H1 / H2 / FY; H2 = FY − H1) · '
                'NOT AN SEC REGISTRANT: EDGAR holds only ADR registration forms (F-6, CIK 1516535) and two tender-offer schedules, none with Melrose financial statements, and no XBRL facts. '
                'Source (per user instruction): results announcements and annual reports filed with the UK FCA National Storage Mechanism (data.fca.org.uk, LEI 213800RGNXXZY2M7TR85). '
                'All guidance is from company RNS, not EDGAR — unverified against EDGAR. Share price 535p provided by the user (4-Dec-2026).')
    ws['B4'] = ('Basis notes: continuing operations (GKN Aerospace: Engines, Airframes + corporate) after the Dowlais demerger of 20-Apr-2023; FY2022 and H1/22 are the restated comparatives, later '
                'periods as originally reported. Balance sheet from 30-Jun-2023 (first post-demerger). FY2019–21 columns hold only the pre-demerger Aerospace segment (memo, not comparable). '
                '1-for-3 share consolidation Apr-2023. H2/26E = FY26 guidance (31-Jul-2026, unchanged 18-Nov-2026) less H1 actual, with the Garden Grove incident impact layered on top.')
    ws[f'{CAGR[0]}5'] = 'Forecast'
    for c in CAGR[1:]: ws[f'{c}5'] = 'Historical'
    ws['B6'] = '(GBPm)'
    for col in COLS: ws[f'{col.c}6'] = col.label
    for y in MEMO_YEARS: ws[f'{ANN[y].c}7'] = 'memo'
    ws[f'{NOTE}6'] = 'Modelling Notes'
    for c, a, b in zip(CAGR, ['5Y CAGR', '3Y CAGR', '2Y CAGR', '1Y growth'], ["26-'31", "22-'25", "23-'25", "24-'25"]):
        ws[f'{c}6'] = a; ws[f'{c}7'] = b

def set_columns(ws):
    for k in list(ws.column_dimensions.keys()): del ws.column_dimensions[k]
    ws.column_dimensions['A'].width = TM.column_dimensions['A'].width
    ws.column_dimensions['B'].width = TM.column_dimensions['B'].width
    wid = {'A': 13.0, 'Q': 10.5, 'QE': 11.42578125, 'E26': 14.140625, 'AE': 13.0}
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
        p = os.path.join(BASE, f'MRO_{scen}.xlsx')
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
    p = os.path.join(BASE, 'MRO_recalc.xlsx')
    shutil.copy(OUT, p)
    res = recalc(p); print('recalc', res.get('status'), res.get('total_errors'))
    inject_values(OUT, p)
    os.remove(p)

if __name__ == '__main__':
    main()
    if '--snap' in sys.argv: scenario_snapshots()
    if '--recalc' in sys.argv: store_values()
