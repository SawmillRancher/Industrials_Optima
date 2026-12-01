"""Build ESE_Model.xlsx from the MLM template (same layout, formatting and process as the prior models)."""
import sys, copy, os, json
from openpyxl.styles import Font
from fw import *
import fw
from spec import build_spec, scen_layout, SCEN_ROWS, SC
from spec2 import build_spec2

OUT = os.path.join(os.path.dirname(BASE), 'ESE_Model.xlsx')
G = MAN['guidance_fy27']

# ====================================================================== inputs (V0)
def wc_inputs():
    q = DATA['2026']['x']
    rev, cogs = q['rev'], q['cogs']
    return {'dso': round(q['bs_ar'] / rev * 365), 'dio': round(q['bs_inv'] / cogs * 365), 'dpo': round(q['bs_ap'] / cogs * 365),
            'cap': round(q['bs_ltc'] / rev, 3), 'ocap': round(q['bs_oca'] / rev, 3), 'clp': round(q['bs_defrev'] / rev, 3), 'oclp': round(q['bs_ocl'] / rev, 3)}
WC = wc_inputs()
WC['note'] = (f'Forecast inputs at fiscal-year-end (30-Sep-2026) levels on FY2026 net sales / cost of sales (DSO {WC["dso"]}d, inventory {WC["dio"]}d, payables {WC["dpo"]}d; '
              f'contract assets {WC["cap"]:.1%}, other current assets {WC["ocap"]:.1%}, contract liabilities {WC["clp"]:.1%}, other current liabilities {WC["oclp"]:.1%} '
              'of sales), applied to the enlarged group including Megger (assumption); year ends are compared with year ends.')
AM = MAN['amort_sched']

V0 = {
    'out_hdr': 'FY27 guidance — Q4 FY26 release (19-Nov-2026), incl. Megger',
    'out_note': G['text'],
    'outlook': [
        ('out_sales', '  FY27 net sales ($m)', tuple(G['sales']), 'm', 'Guided $2.05-2.09bn (+55-58%). Drives the sales calibration.'),
        ('out_ad_g', '  FY27 A&D net sales growth', tuple(G['ad_growth']), 'pct', 'Guided +7-9%.'),
        ('out_usg_g', '  FY27 USG organic growth (ex-Megger)', tuple(G['usg_org_growth']), 'pct', 'Guided +7-9% organic (USG +170-175% incl. Megger).'),
        ('out_test_g', '  FY27 Test net sales growth', tuple(G['test_growth']), 'pct', 'Guided +5-7%.'),
        ('out_meg', '  FY27 Megger revenue ($m)', tuple(G['megger_rev']), 'm', 'Guided $640-660m.'),
        ('out_eps', '  FY27 adjusted EPS ($)', tuple(G['adj_eps']), 'ps', 'Guided $9.40-9.70. Drives the Q2-Q4/27E margin calibration.'),
        ('out_q1eps', '  Q1 FY27 adjusted EPS ($)', tuple(G['q1_adj_eps']), 'ps', 'Guided $1.85-1.95. Drives the Q1/27E margin calibration.'),
        ('out_ebitm', '  FY27 adjusted EBIT margin — memo', tuple(G['adj_ebit_margin']), 'pct', 'Guided 21.2-21.8% (information row).'),
        ('out_ebitdam', '  FY27 adjusted EBITDA margin — memo', tuple(G['adj_ebitda_margin']), 'pct', 'Guided 24.2-24.8% (information row).'),
        ('out_int', '  FY27 interest expense ($m)', tuple(G['interest']), 'm', 'Guided $61-63m (Bull = low end, Bear = high end).'),
        ('bb27', '  FY27 share repurchases ($m)', (0.0, 0.0, 0.0), 'm', 'No buybacks assumed while leverage is reduced after Megger (none in FY25-26; $200m programme runs to 30-Sep-2027). Assumption.'),
    ],
    'points': [
        ('pt_etr', '  FY27 tax rate (GAAP & adjusted)', G['etr'], 'pct', 'Guided ~22.5%.'),
        ('pt_corp_g', '  FY27 adjusted corporate expense growth', 0.10, 'pct', 'Assumption: larger group after Megger (FY26 adjusted corporate $37.6m, 2.8% of sales).'),
        ('pt_mg_m', '  Megger standalone adjusted EBIT margin (before synergies)', 0.153, 'pct',
         'Assumption derived from the deal terms: $2.35bn at ~14x 2026 EBITDA incl. ~$60m synergies → ~$108m standalone EBITDA on ~$590m (18.3%), less ~3% D&A.'),
        ('pt_mg_syn', '  FY27 Megger cost synergies realised ($m)', 15.0, 'm', 'Assumption: 25% of the ~$60m three-year target in year one.'),
        ('pt_mg_intp', '  Megger PPA: intangibles % of consideration', 0.45, 'pct', 'Assumption (PPA not yet disclosed; Maritime 74%, bolt-ons lower).'),
        ('pt_mg_life', '  Megger PPA: amortization life (years)', 15, 'gen', 'Assumption (Maritime customer relationships 15 years; ESCO weighted average 12 years).'),
        ('pt_adjda', '  FY27 adjusted D&A % of net sales', 0.030, 'pct', 'Implied by the guided adjusted EBITDA (24.2-24.8%) and adjusted EBIT (21.2-21.8%) margins.'),
        ('pt_items', '  FY27 other adjusting items ($m; Megger integration & restructuring)', 25.0, 'm', 'Assumption (Q4 FY26 $6m of Megger debt-financing & acquisition costs; integration under way).'),
        ('pt_sh', '  FY27 diluted shares at the start of the year (m)', round(MAN['shares']['cover_2026_11_15'] + 0.073, 3), 'm1',
         '31.012m outstanding at 15-Nov-2026 (FY26 10-K cover, incl. 5.10m Megger shares) + 0.073m dilutive awards (Q4 FY26 diluted 25.985m − 25.912m outstanding).'),
        ('pt_dil', '  Dilutive awards (m)', 0.073, 'm1', 'Q4 FY26 diluted shares 25.985m − shares outstanding 25.912m at 30-Sep-2026.'),
    ],
    'lev': (1.5, 1.0, 0.5),
    'lev_note': ('Target = leverage up to which surplus cash is returned via buybacks (2028E+); above it free cash flow prepays the facilities. ESCO ran 0-1.5x before Megger; '
                 'pro forma ~1.9x at the close (memo row in the ratio block). No published target: assumption.'),
    'blocks': [
        ('AD_G', 'AD_G (A&D net sales y/y)', 0.02, -0.03, [0.08, 0.07, 0.07, 0.06],
         'FY26 +36% (+12% organic + Maritime); record backlog $1.1bn (1.7x sales); Navy (submarine) and commercial / military aerospace; FY27 guided +7-9%.', 'pct', False),
        ('USG_G', 'USG_G (USG legacy — Doble / NRG — y/y)', 0.02, -0.03, [0.07, 0.07, 0.06, 0.06],
         'FY26 +4% (Doble +10%, NRG −27% on US renewables tax credits); FY27 guided +7-9% organic; utility grid investment.', 'pct', False),
        ('TEST_G', 'TEST_G (RF Test & Measurement y/y)', 0.02, -0.03, [0.05, 0.05, 0.05, 0.04],
         'FY26 +16%, FY25 +13%, FY24 −5%; FY27 guided +5-7%; military / automotive projects, data-centre filters.', 'pct', False),
        ('MEG_G', 'MEG_G (Megger net sales y/y)', 0.02, -0.03, [0.07, 0.07, 0.06, 0.06],
         '~$590m expected in calendar 2026 (8-K 15-Apr-2026); FY27 guided $640-660m. Grid testing & monitoring, data centres, renewables. Assumption.', 'pct', False),
        ('AD_M', 'AD_M (A&D adjusted EBIT margin)', 0.01, -0.02, [0.300, 0.305, 0.310, 0.310],
         'FY26 28.8% (FY25 27.1%); price and volume leverage, Maritime integration.', 'pct', False),
        ('USG_M', 'USG_M (USG legacy adjusted EBIT margin)', 0.01, -0.02, [0.255, 0.260, 0.265, 0.265],
         'FY26 24.4% (FY25 25.0%); NRG volume recovery, Doble price / mix.', 'pct', False),
        ('TEST_M', 'TEST_M (Test adjusted EBIT margin)', 0.01, -0.02, [0.170, 0.175, 0.180, 0.180],
         'FY26 15.9% (FY25 14.6%, FY24 13.6%).', 'pct', False),
        ('MEG_M', 'MEG_M (Megger standalone adjusted EBIT margin, before synergies)', 0.01, -0.02, [0.160, 0.165, 0.170, 0.170],
         'Derived ~15% standalone (deal terms, assumption) rising with volume; synergies added separately.', 'pct', False),
        ('MEG_SYN', 'MEG_SYN (Megger cost synergies in adjusted EBIT, $m)', 5.0, -20.0, [40.0, 60.0, 60.0, 60.0],
         'Company: ~$60m cost synergies within three years of closing. Phasing is an assumption.', 'm', True),
        ('MNA', 'M&A_spend (bolt-on acquisitions, $m)', 100.0, -150.0, [150.0, 200.0, 200.0, 250.0],
         'ESCO is a serial acquirer (Maritime $472m FY25; MPE, CMT, NEco, Altanova, Morgan Schaffer, Globe bolt-ons): M&A is the first use of cash after deleveraging. Assumption.', 'm', True),
    ],
    'corp_pct': -0.022,
    'adjda_pct': {2028: 0.030, 2029: 0.030, 2030: 0.030, 2031: 0.030},
    'sga_pct': {2028: 0.200, 2029: 0.198, 2030: 0.196, 2031: 0.195},
    'oam_pct': 0.008, 'sbc_pct': 0.011, 'etr': 0.225,
    'int_cost': {2028: 10.0, 2029: 0.0, 2030: 0.0, 2031: 0.0},
    'items_note': ('History: total company adjusting items (adjusted − GAAP EBIT) less the D&A adjustment; company wording in the definition-row comments. FY27: Megger integration & '
                   'restructuring (point estimate, assumption); 2028E+: integration input + acquisition costs.'),
    'capex_pct': 0.025, 'capsw_pct': 0.008,
    'dps_q': 0.08, 'dps_g': 0.0, 'iss_ae': 0.08, 'iss_q': 0.02, 'dil': 0.07, 'dtl_unwind': 0.25,
    'b2b': {'ad': 1.02, 'usg': 1.02, 'test': 1.02},
    'amort_sched': {y: AM[str(y)] for y in range(2027, 2032)},
    'amort_note': AM['src'] + ' Megger PPA amortization is added separately (assumption).',
    'min_cash': 100.0, 'ds_cost': 0.0, 'fees': 2.0,
    'r_debt': {2028: 0.060, 2029: 0.059, 2030: 0.058, 2031: 0.058},
    'r_note': ('FY27 guided interest $61-63m on ~$1.0bn drawn at the close (~6.2% all-in). SOFR / SONIA + spread on the senior secured facilities (spreads not disclosed in the 8-K); '
               'former facility 5.22% in FY26. Assumption.'),
    'wc': WC,
    'px': MAN['price']['px'],
    'px_note': 'VALUATION — share price input $250.00 (user-provided, 1-Dec-2026); update to market. Latest SEC-filed price: $229.44 (Form 4 withholding, 16-Nov-2026).',
    'px_cell': MAN['price']['src'],
    'mna_note': 'Scenario lever M&A_spend (Base $150-250m a year of bolt-ons). Funded from cash / the revolver (debt schedule).',
    'rev_guid_note': 'Company FY27 net sales guidance $2.05-2.09bn incl. Megger (19-Nov-2026). Drives the sales calibration.',
    'eps_guid_note': 'Company FY27 adjusted EPS guidance $9.40-9.70 and Q1 FY27 $1.85-1.95 (19-Nov-2026). Drive the segment-margin calibration.',
    'mg_m_note': ('Q1-Q4/27E: standalone margin input (assumption from the deal terms) + EPS-guidance calibration Δ (same Δ as the legacy segments). '
                  '2028E+: scenario lever. Megger is not a stand-alone SEC filer; its financial statements are due by 8-K/A (not filed at the build date).'),
    'sh_note': ('Q1-Q4/27E: 31.085m at the start of FY27 (incl. the 5.10m Megger shares) + equity-plan issuance; no buybacks. 2028E+: average of beginning and ending shares + dilutive awards.'),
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
        if kw.get('avg') and ('qe' in kw or 'qe_in' in kw): return f'=AVERAGE({QE1}{row.r}:{QE4}{row.r})', False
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
CAGR_G = {'is_rev', 'g_rev', 'ad_rev', 'usg_rev', 'test_rev', 'usgt_rev', 'ad_oi', 'usg_oi', 'test_oi', 'ord_tot', 'bkl_tot',
          'o_adj', 'g_adj', 'r_adj', 'r_ebitda', 'is_ebit', 'd_dda', 'e_adjni', 'e_eps', 'cf_cfo', 'fcf', 'bs_ta', 'sh_dil', 'is_gp', 'is_sga',
          'd_amort', 'd_adjda', 'is_cont', 'eps_cont', 'dps'}
CAGR_A = {'ad_m', 'usg_m', 'test_m', 'g_adjm', 'o_adj_m', 'r_adj_m', 'is_gm', 'is_ebit_m', 'r_ebit_m', 'gm_rev', 'gm_ad', 'gm_usg', 'gm_test', 'gm_gm',
          'gm_ebitda_m', 'gm_op_m', 'gm_net_m', 'gm_sga', 'gm_adjop_m', 'fcf_m', 'fcf_conv', 'capex_pct', 'ra_roic', 'rn_ronta', 'roe', 'lv_x',
          'd_sga', 'd_adjda_pct', 'd_sbc_pct', 'wc_nwc_p', 'is_etr', 'e_rate', 'fcf_eb', 'corp_pct', 'b2b_tot'}
A = {y: ANN[y].c for y in ANN}

def style_cagr(ws, r, on):
    src = 16 if on else 12
    for c in CAGR:
        ws[f'{c}{r}']._style = copy.copy(TM[f'{L(CI(c) + TSHIFT)}{src}']._style)

RECAST_ROWS = {'is_rev'}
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
                if t: comment(cell, f'Company lines ({pkey(col)}): {t}', 380, 110)
            if col.kind in HISTK:
                cm = (DATA.get(pkey(col), {}).get('cmt') or {})
                if row.key in RECAST_ROWS and cm.get('recast'):
                    comment(cell, f'{pkey(col)}: {DATA[pkey(col)]["x"].get("pl_basis")}. {cm["recast"]}', 420, 120)
                elif row.key == 'e_pub' and cm.get('adj_eps'):
                    comment(cell, cm['adj_eps'], 380, 80)
                elif row.key == 'dps' and cm.get('dps'):
                    comment(cell, cm['dps'], 380, 80)
                elif row.key in ('d_dda', 'is_rev', 'cf_cfo', 'bkl_tot', 'eps_pub') and DATA.get(pkey(col), {}).get('notes'):
                    nts = [n for n in DATA[pkey(col)]['notes'] if (('D&A' in n) == (row.key == 'd_dda')) and (('orders' in n) == (row.key == 'bkl_tot'))
                           and (('Cash flow' in n or 'cash flow' in n) == (row.key == 'cf_cfo')) and (('Q4 derived' in n) == (row.key == 'eps_pub'))]
                    if nts: comment(cell, ' '.join(nts), 380, 100)
        elif row.arch == 'growth' and col.kind in HISTK:
            set_color(cell, GRAY)
        else:
            set_color(cell, BLACK)
    rc = CELL_COMMENTS.get(row.key, {})
    for c, t in rc.items(): comment(ws[f'{c}{r}'], t)
    if row.key in CAGR_G:
        ws[f'{CAGR[0]}{r}'] = f'=IFERROR(({A[2031]}{r}/{A[2026]}{r})^(1/5)-1,"n/m")'
        ws[f'{CAGR[1]}{r}'] = f'=IFERROR(({A[2026]}{r}/{A[2021]}{r})^(1/5)-1,"n/m")'
        ws[f'{CAGR[2]}{r}'] = f'=IFERROR(({A[2026]}{r}/{A[2016]}{r})^(1/10)-1,"n/m")'
        ws[f'{CAGR[3]}{r}'] = f'=IFERROR(({A[2026]}{r}/{A[2006]}{r})^(1/20)-1,"n/m")'
        for c in CAGR: ws[f'{c}{r}'].number_format = '0%;\\(0%\\);"n/m"'
    elif row.key in CAGR_A:
        ws[f'{CAGR[0]}{r}'] = f'=IFERROR(AVERAGE({",".join(f"{A[y]}{r}" for y in range(2027, 2032))}),"n/m")'
        ws[f'{CAGR[1]}{r}'] = f'=IFERROR(AVERAGE({",".join(f"{A[y]}{r}" for y in range(2022, 2027))}),"n/m")'
        ws[f'{CAGR[2]}{r}'] = f'=IFERROR(AVERAGE({",".join(f"{A[y]}{r}" for y in range(2017, 2027))}),"n/m")'
        ws[f'{CAGR[3]}{r}'] = f'=IFERROR(AVERAGE({",".join(f"{A[y]}{r}" for y in range(2006, 2027))}),"n/m")'
        for c in CAGR: ws[f'{c}{r}'].number_format = NF['pct']
    t = LABEL_SOURCES.get(row.key)
    if t: comment(ws.cell(r, 2), t)

REL = 'Source: ESCO earnings releases (Form 8-K Item 2.02, Ex. 99.1) — '
LABEL_SOURCES = {
    'ad_rev': REL + ('condensed business segment information (net sales; EBIT GAAP and "as adjusted"). Basis: prior-year quarters as re-presented in the following year\'s releases '
                     'where all four quarters are recast (FY2013 ex-Aclara, FY2016, FY2019 ex-Technical Packaging, FY2020-23, FY2025 ex-VACCO); FY2015 and FY2024 as originally '
                     'reported. FY2006-12: following year\'s 10-K segment note (USD m to one decimal).'),
    'ad_ord': REL + '"Other Selected Financial Data — Backlog and Entered Orders" tables (as originally reported in each release).',
    'mg_rev': 'Source: 8-K 15-Apr-2026 Ex. 99.1 (Megger agreement), 8-K 2-Oct-2026 (completion), Q4 FY26 release FY27 outlook (Megger revenue $640-660m).',
    'corp': REL + 'segment schedules (Corporate GAAP and as adjusted).',
    'is_rev': REL + ('condensed consolidated statements of operations (three-month columns; Q4 FY2015 = fiscal year − nine months). FY2006-12: following year\'s 10-K Exhibit 13 '
                     '(continuing operations as re-presented). Recast cells carry the originally reported figures in a comment.'),
    'd_dda': REL + 'EBITDA reconciliation (D&A and "as adjusted" D&A, from Q2 FY2017); earlier releases\' D&A notes and 10-K segment notes (continuing operations, USD m to one decimal).',
    'o_pub': REL + 'segment schedules "Consolidated EBIT" GAAP vs as adjusted (from Q2 FY2014); EBITDA reconciliation "As Adj" columns.',
    'e_pub': REL + 'statements of operations ("Diluted — As Adjusted Basis") and "EPS — Adjusted Basis Reconciliation" tables (from Q1 FY2013).',
    'r_ebitda_pub': REL + 'EBITDA reconciliation to net earnings (published from Q2 FY2017; as adjusted from Q3 FY2017).',
    'cf_ni': REL + ('condensed consolidated statements of cash flows (year to date; discrete quarters derived, Q4 = FY − 9M); FY2006-13 from the 10-K Exhibit 13. '
                    'As originally reported, including discontinued operations.'),
    'bs_cash': REL + 'condensed consolidated balance sheets (period ends); FY2006-13 year ends from the 10-K Exhibit 13; shares outstanding = issued − treasury (XBRL).',
    'sh_dil': REL + 'statements of operations (diluted average common shares O/S). No stock splits in the period.',
    'ds_total': 'Source: release balance sheets; FY26 10-K Note 7 (debt) and 8-Ks of 3-Jun-2026 (credit agreement) and 2-Oct-2026 (Megger close and borrowings).',
    'ppa_h': MAN['megger']['src_close'] + ' ' + MAN['megger']['ppa_note'],
    'dps': 'Source: XBRL CommonStockDividendsPerShareDeclared (quarterly to FY2020; fiscal-year totals after) and release dividend announcements; FY2006-09 no dividend (none paid).',
}
CELL_COMMENTS = {}
def comments_setup():
    CELL_COMMENTS['ppa_cons'] = {E27: MAN['megger']['src_close']}
    CELL_COMMENTS['mg_rev'] = {E27: MAN['megger']['src_announce']}
    CELL_COMMENTS['d_amort_sch'] = {E27: AM['src']}
    CELL_COMMENTS['bb_cover'] = {E27: MAN['shares']['src']}
    CELL_COMMENTS['v_px'] = {A26: MAN['price']['src']}

DEFS = {}
def first_q(pred):
    for col in COLS:
        if col.kind == 'Q' and pred(DATA.get(pkey(col), {}).get('x', {})): return col.c
    return None
def defs_setup():
    q = lambda y, n: QC[(y, n)].c
    DEFS['o_def'] = {
        'C': ('FY2006-12: no adjusted measures published — adjusted EBIT = GAAP EBIT (flag); segments Communications / USG, Filtration, Test', None),
        q(2014, 2): ('Q2 FY2014+: adjusted EBIT by segment published ("GAAP / Adjustments / As Adjusted"): restructuring (Crissair, ETS, Doble Lemke)',
                     'Q2 FY2014 release onward; FY2013 adjusted EPS was published per share only (Test / Doble Lemke restructuring).'),
        q(2017, 1): ('FY2017+: purchase-accounting inventory step-up and acquisition costs adjusted out; EBITDA reconciliation from Q2 FY2017',
                     'Q1 FY2017 adjusted figures were not published (Mayday step-up; GAAP = adjusted for Q1 in the model).'),
        q(2020, 4): ('Q4 FY2020: pension plan termination charge ($40.6m) adjusted out; FY2019-20 Doble facility gains / move costs', None),
        q(2025, 1): ('FY2025+: acquisition-related amortization adjusted out (D&A "As Adj"); FY2024 kept as originally reported (company restated it: Q1 FY24 adjusted EPS $0.62 → $0.76)',
                     'The FY2025 releases re-presented FY2024 adjusted EPS on the new definition (Q1 $0.76, Q2 $1.09, Q3 $1.28, Q4 $1.79; FY $4.77 in the Q4 FY25 release; '
                     'Q1-Q2 still include VACCO, Q3-Q4 and FY exclude it). The model keeps FY2024 as originally reported ($0.62 / $0.94 / $1.16 / $1.46; FY $4.18) because no '
                     'consistent recast exists; the re-presented figures are in the memo row below the adjusted-EPS check.'),
        q(2026, 1): ('FY2026: Megger acquisition / debt-financing costs (Corporate and interest) adjusted out', None),
    }
    DEFS['e_def'] = {
        'C': ('FY2006-12: no adjusted EPS published — adjusted = GAAP diluted EPS from continuing operations (flag)', None),
        q(2013, 1): ('FY2013+: EPS "as adjusted" published (restructuring); per-share only to FY2014 — adjusted net earnings = adjusted EPS × diluted shares', None),
        q(2015, 1): ('FY2015+: adjusted net earnings tabled in the segment schedules (or EBITDA reconciliation)', None),
        q(2025, 1): ('FY2025+: adjusted EPS excludes acquisition-related amortization (after tax)', None),
    }
    c_int = first_q(lambda x: abs(x.get('oa_int') or 0) > 0.05)
    if c_int: DEFS['e_def'][c_int] = ('Acquisition financing costs in interest expense adjusted out', None)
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
    comment(ws[f'{NOTE}2'], 'Scenario toggle. Choose Bull / Base / Bear. Drives: FY27 guidance end-points (sales, segment growth, Megger revenue, Q1 and FY adjusted EPS, '
            'interest; high / mid / low), FY27 buybacks, 2028E-2031E segment growth and margins, Megger growth / margin / synergies, M&A spend and the leverage target '
            f'for 2028E+ buybacks (scenario table {SL}:{SNOTE}).')
    from openpyxl.worksheet.datavalidation import DataValidation
    dv = DataValidation(type='list', formula1='"Bull,Base,Bear"', allow_blank=False); ws.add_data_validation(dv); dv.add(f'{NOTE}2')
    ws['B2'] = 'ESCO Technologies Inc. (NYSE: ESE) — 3-Statement Financial Model'
    ws['B3'] = ('US GAAP · USD millions (per-share data in USD; shares in millions) · Fiscal years ended 30 September (2026 = Oct-2025 – Sep-2026) · '
                'Source: ESCO Forms 10-K (incl. Exhibit 13 annual reports) / 10-Q, Form 8-K earnings releases (Ex. 99.1) and deal / financing 8-Ks, SEC EDGAR (CIK 866706); '
                'XBRL company facts; investor-relations releases at escotechnologies.com are the same documents as filed on EDGAR. FY27 guidance from the 19-Nov-2026 release.')
    ws['B4'] = ('Basis notes: income statement / segments / adjusted measures = following-year comparatives where all four quarters are recast (FY2013 ex-Aclara, FY2016, FY2019 '
                'ex-Technical Packaging, FY2020-23, FY2025 ex-VACCO); FY2015 and FY2024 as originally reported; FY2006-12 from the following year\'s 10-K. Balance sheet, cash flow '
                'and orders as originally reported. Disc. ops: Filtertek FY08, Aclara FY13-14, Technical Packaging FY19-20, VACCO FY25. Acquisitions: Doble Nov-10, '
                'Maritime Apr-25, Megger 1-Oct-26 ($2.3bn; FY27 block). FY27 calibrated to the FY27 sales and Q1 / FY adjusted-EPS guidance (19-Nov-2026).')
    ws[f'{CAGR[0]}5'] = 'Forecast'
    for c in CAGR[1:]: ws[f'{c}5'] = 'Historical'
    ws['B6'] = '(USDm)'
    for col in COLS: ws[f'{col.c}6'] = col.label
    ws[f'{NOTE}6'] = 'Modelling Notes'
    for c, a, b in zip(CAGR, ['5Y CAGR', '5Y CAGR', '10Y CAGR', '20Y CAGR'], ["26-'31", "21-'26", "16-'26", "06-'26"]):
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
        p = os.path.join(BASE, f'ESE_{scen}.xlsx')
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
    p = os.path.join(BASE, 'ESE_recalc.xlsx')
    shutil.copy(OUT, p)
    res = recalc(p); print('recalc', res.get('status'), res.get('total_errors'))
    inject_values(OUT, p)
    os.remove(p)

if __name__ == '__main__':
    main()
    if '--snap' in sys.argv: scenario_snapshots()
    if '--recalc' in sys.argv: store_values()
