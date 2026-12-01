"""Rewire the Bull-Base-Bear, DCF and Charts tabs of the MLM template (current layout: DCF with live valuation date, fade period,
implied ROIC, target-IRR entry price, reverse DCF and Mauboussin EV/NOPAT; Bull-Base-Bear with buyback rows) to the ESE Model rows /
columns; keep the template chart XML. The template's DCF_old tab is not carried.

Column mapping: the template's 2025A base column becomes ESE FY2026A (fiscal year ended 30-Sep-2026, actual) and the template's
2026E-2030E become ESE FY2027E-FY2031E, so the DCF's explicit years start in FY2027E (which includes the Megger cash consideration in
acquisitions), net debt is taken at 30-Sep-2026 (before the 1-Oct-2026 Megger close) and the share count is post-Megger."""
import re, zipfile, shutil
from openpyxl.utils import get_column_letter as L
from fw import R, TEMPLATE, ANN, NOTE, A26, E27

# template Model row -> ESE row key
MAP = {158: 'is_rev', 164: 'r_cash', 166: 'is_ebit', 182: 'd_adjda', 186: 'sh_dil', 211: 'r_adj', 212: 'r_adj_m', 219: 'r_ebit', 221: 'r_adj',
       229: 'e_adjni', 231: 'e_eps', 238: 'gm_usg', 245: 'gm_ebitda_m', 247: 'gm_op_m', 260: 'cf_wc', 262: 'capx_tot', 263: 'cf_acq',
       280: 'fcf', 282: 'fcf_m', 290: 'bb_px', 291: 'bb_cash', 292: 'bb_sh', 331: 'bs_nci', 408: 'ra_ic', 411: 'ra_roic', 422: 'rn_ronta',
       428: 'lv_nd', 433: 'v_px', 434: 'v_sh'}
CMAP = {'BV': ANN[2026].c, 'CA': ANN[2027].c, 'CB': ANN[2028].c, 'CC': ANN[2029].c, 'CD': ANN[2030].c, 'CE': ANN[2031].c, 'CF': NOTE}
REF = re.compile(r"Model!(\$?)([A-Z]{1,3})(\$?)(\d+)")
HIST = [ANN[y].c for y in range(2006, 2027)]

def remap(f):
    def rep(m):
        c, r = m.group(2), int(m.group(4))
        c2 = CMAP.get(c, c)
        r2 = R[MAP[r]] if r in MAP else r
        if c == 'CF' and r == 2: r2 = 2
        return f'Model!{m.group(1)}{c2}{m.group(3)}{r2}'
    return REF.sub(rep, f)

def hist_stat(f):
    """LT historical AVERAGE / MIN / MAX over the template's annual columns -> ESE FY2006-FY2026 annual columns."""
    m = re.match(r'=IFERROR\((AVERAGE|MIN|MAX)\(Model!C(\d+),', f)
    if not m: return None
    fn, r = m.group(1), int(m.group(2))
    rr = R[MAP[r]]
    return f'=IFERROR({fn}({",".join(f"Model!{c}{rr}" for c in HIST)}),"")'

def fy_dates(f):
    f = re.sub(r'DATE\((\d{4}),12,31\)', lambda m: f'DATE({int(m.group(1)) + 1},9,30)', f)
    f = re.sub(r'DATE\((\d{4})-1,12,31\)', lambda m: f'DATE({int(m.group(1)) + 1}-1,9,30)', f)
    return f

TEXT = {
    'Bull-Base-Bear': {
        'B2': 'ESCO Technologies Inc. (ESE) — Bull / Base / Bear Case P&L Summary',
        'B3': ('Adjusted figures (company definitions: adjusted EBIT and adjusted EPS exclude acquisition-related amortization from FY2025) · USD millions · fiscal years ended '
               '30 September · Live panel linked to Model — toggle scenario via Model!CK2. Bull and Bear panels are value snapshots generated from the Model with the switch set '
               'to each case. FY2026A actual; FY2027E calibrated to the FY27 guidance incl. Megger (sales $2.05-2.09bn, adjusted EPS $9.40-9.70).'),
        'G26': 24, 'H26': 24, 'S26': 28, 'T26': 28, 'AD26': 19, 'AE26': 19, 'AF26': 19,
    },
    'DCF': {
        'B2': 'DCF VALUATION — ESCO TECHNOLOGIES INC. (ESE)',
        'C5': 0.0425, 'D5': 'Assumption (~US 10Y Treasury yield, Dec-2026; government rate sources not reachable from the build environment); update to market',
        'D6': 'Assumption: US implied ERP ~4.5-5.5%',
        'C7': 1.0, 'D7': 'Assumption: industrial technology / A&D components / test & measurement peers ~0.9-1.2 (Navy and aerospace backlog vs utility and RF test cyclicality)',
        'C9': 0.06, 'D9': 'Senior secured TLA / TLB / revolver at SOFR / SONIA + spread; FY27 interest guided $61-63m on ~$1.0bn drawn (~6.2%); assumption',
        'C10': 0.225, 'D10': 'FY27 guided effective tax rate ~22.5% (model FY2028E+ input)',
        'C12': 0.12, 'D12': 'Pro forma net debt ~$0.85bn after the Megger close vs ~$7.8bn market cap ($250 × ~31.1m diluted shares); ~1.6x FY27E adjusted EBITDA',
        'D15': 'Periods = (30-Sep of fiscal year − today) / 365.25; cash flows assumed at fiscal year-end (30 September); FY2026A (ended 30-Sep-2026) is the base year',
        'B18': 'Adj. EBIT (excl. acquisition amortization) less restructuring, integration & acquisition costs',
        'B21': 'plus adjusted D&A (depreciation, software & other amortization)',
        'B22': '− Capex incl. capitalized software and acquisitions (FY2027E: Megger $922m cash; M&A lever 2028E-31E)',
        'B26': 'Fade-period growth (2032E-36E; 6.0% → 4.0% linear)', 'I26': 0.06, 'M26': 0.04, 'C27': 0.035,
        'D32': ("ESCO's adjusted EBIT excludes acquisition-related amortization (from FY2025) and restructuring / acquisition / integration items but expenses share-based "
                'compensation (not adjusted out). Row 18 deducts the adjusting items again as cash costs (Megger integration); row 21 adds back adjusted D&A only (depreciation, '
                'software and other amortization), so acquired-intangible amortization is never added back. Row 22 includes the $922m Megger cash consideration in FY2027E and '
                'bolt-on M&A in FY2028E-31E; the fade period and terminal value assume no new acquisitions.'),
        'D43': ('Opening IC = Model FY2026A book IC (equity + net debt at 30-Sep-2026) + the Megger share consideration (~$1.4bn, 5.10m shares); the $922m cash consideration '
                'enters through FY2027E acquisitions; rolled forward with capex + M&A − D&A + ΔWC.'),
        'B48': 'Less: Net debt + NCI (Model FY2026A year end, 30-Sep-2026; before the Megger close)',
        'D48': ('ESE: no noncontrolling interests. Net debt at 30-Sep-2026 (−$79m, net cash) is consistent with FY2027E UFCF, which deducts the $922m Megger cash consideration '
                'and includes Megger cash flows; the 5.10m consideration shares are in the share count.'),
        'B50': 'Diluted shares (m; post-Megger: 31.0m at 15-Nov-2026 + dilutive awards)',
        'D76': 'Rationale (ESCO characteristics)',
        'C78': 0.09, 'D78': 'Model adjusted EBIT CAGR FY2027-31E: mid / high-single-digit sales growth (Navy & aerospace backlog, utility grid investment) + Megger synergies and margin expansion',
        'C79': 0.15, 'D79': ('Engineered niche positions (Navy signature management, aerospace filtration, Doble / Megger utility test, RF shielding) earn mid-teens returns on '
                             'tangible capital; large goodwill from Megger dilutes reported ROIC'),
        'C80': 12, 'D80': 'Installed-base service and long Navy / aerospace programmes support a long competitive-advantage period; utility test and RF test are more cyclical',
        'B90': 'VALUATION  —  Applied to FY2029E NOPAT',
        'B91': 'FY2029E Adj. EBIT less restructuring, integration & acquisition costs',
        'B93': 'FY2029E NOPAT',
        'B95': 'Implied Enterprise Value (FY2029E basis)',
        'B96': 'Less: FY2028E year-end net debt + NCI (Model)',
        'B98': 'Diluted shares FY2029E (m, Model)',
        'B99': 'Implied share price FY2029 ($)',
        'B106': 'Plus: FY2026A year-end net debt + NCI',
        'B108': 'ESE market-implied EV/NOPAT (on FY2029E NOPAT)',
    },
    'Charts': {
        'B2': 'ESCO Technologies Inc. — Operating Performance (FY2012-FY2026) and Model Forecast (FY2027E-FY2031E)',
        'B3': ('USDm · fiscal years ended 30 September · Linked to Model. Bars = contribution to total net-sales growth (pp) of A&D and of USG (incl. Megger from FY2027E; '
               'Test is the remainder). Adjusted EBITDA = company definition (published from FY2017; earlier years = EBITDA). ROIC / RONTA on adjusted EBIT less cash adjusting items.'),
        'B8': 'A&D contribution to growth (pp)', 'B9': 'USG contribution to growth (pp, incl. Megger from FY27)', 'B12': 'Adjusted EBITDA', 'B13': 'EBIT (GAAP)',
        'B14': 'Adj. EBITDA Margin %', 'B15': 'EBIT Margin %',
    },
}
BBB_ROWS = {9: 'Net sales', 10: '   Net sales y/y %', 11: '   USG net sales y/y % (incl. Megger)', 12: 'Adjusted EBITDA',
            15: 'EBIT (GAAP)', 16: '   EBIT y/y %', 17: '   EBIT margin (GAAP) %', 19: 'Adjusted Net Earnings',
            35: 'Adjusted EBITDA (leverage basis)', 36: '   Adjusted EBITDA % of net sales'}
CHART_TITLES = {
    'Aggregates Revenue Drivers: Shipment Volume vs. Price (ASP), y/y %': 'Net Sales Growth: A&amp;D vs. USG Contribution, pp',
    'Adjusted EBITDA &amp; Earnings from Operations (USDm)': 'Adjusted EBITDA &amp; EBIT (USDm)',
}

def build_charts(ws):
    for i, y in enumerate(range(2012, 2032)):
        c = L(3 + i); mc = ANN[y].c
        ws[f'{c}7'] = y if y <= 2026 else f'{y}E'
        ws[f'{c}8'] = f'=IFERROR(Model!{mc}{R["gc_ad"]}+0,0)'
        ws[f'{c}9'] = f'=IFERROR(Model!{mc}{R["gc_usg"]}+0,0)'
        ws[f'{c}11'] = f'={c}7'
        ws[f'{c}12'] = f'=Model!{mc}{R["r_adj"]}'
        ws[f'{c}13'] = f'=Model!{mc}{R["is_ebit"]}'
        ws[f'{c}14'] = f'=Model!{mc}{R["gm_ebitda_m"]}'
        ws[f'{c}15'] = f'=Model!{mc}{R["gm_op_m"]}'
        ws[f'{c}17'] = f'={c}7'
        ws[f'{c}18'] = f'=IFERROR(Model!{mc}{R["ra_roic"]}+0,NA())'
        ws[f'{c}19'] = f'=IFERROR(Model!{mc}{R["rn_ronta"]}+0,NA())'
        ws[f'{c}20'] = f'=IFERROR(Model!{mc}{R["gm_ebitda_m"]}+0,NA())'
        ws[f'{c}21'] = f'=IFERROR(Model!{mc}{R["fcf_m"]}+0,NA())'

def do_all(wb):
    for name in ('Bull-Base-Bear', 'DCF', 'Charts'):
        ws = wb[name]
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and 'Model!' in c.value:
                    h = hist_stat(c.value) if name == 'Bull-Base-Bear' else None
                    c.value = h or remap(c.value)
                if isinstance(c.value, str) and 'DATE(' in c.value:
                    c.value = fy_dates(c.value)
        for addr, t in TEXT.get(name, {}).items():
            ws[addr] = t
    b = wb['Bull-Base-Bear']
    # clear the template's Bull / Bear snapshot values (numbers from the template company) before the ESE snapshots are written;
    # keep labels, formulas and the assumed-P/E inputs (row 26)
    for c in ['O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'AA', 'AB', 'AC', 'AD', 'AE', 'AF', 'AG', 'AH', 'AI', 'AJ']:
        for r in range(8, 51):
            if r == 26: continue
            v = b[f'{c}{r}'].value
            if isinstance(v, (int, float)) and not isinstance(v, bool): b[f'{c}{r}'] = None
    for r, t in BBB_ROWS.items():
        for c in ('B', 'N', 'Z'): b[f'{c}{r}'] = t
    for c0 in ('C', 'O', 'AA'):
        i = b[f'{c0}7'].column
        b.cell(7, i).value = '2026A'
        for k in range(1, 6): b.cell(7, i + k).value = f'{2026 + k}E'
        b.cell(7, i + 6).value = "26-'31 CAGR"
    from openpyxl.comments import Comment
    cm = Comment('P/E on adjusted EPS (company definition; excludes acquisition-related amortization). ESE at $250 (user-provided price) trades at ~26x FY2027E adjusted EPS '
                 '($9.55 guided mid-point). Exit multiples are assumptions: Base 24x, Bull 28x, Bear 19x, applied to FY2030E-31E (FY2029E-31E for Bear), reflecting a larger, '
                 'more utility-weighted portfolio after Megger and higher leverage.', 'ESE model')
    cm.width, cm.height = 420, 120; b['N26'].comment = cm
    cm2 = Comment(f'Snapshot (values) of Model rows {R["bb_cash"]}, {R["bb_px"]} and {R["bb_sh"]} (Share Buyback Schedule) with Model!{NOTE}2 = Bull / Bear. '
                  'Base panel (D40:H42) is live-linked.', 'ESE model')
    cm2.width, cm2.height = 420, 90; b['P40'].comment = cm2
    b['J2'] = 'Share price ($):'
    for c in ('B', 'N', 'Z'): b[f'{c}29'] = 'IRR (to 30-Sep of Y-1)'
    for c in ('B', 'N', 'Z'):
        if b[f'{c}40'].value: b[f'{c}40'] = '   Share repurchases ($m)'
    d = wb['DCF']
    for i, col in enumerate('DEFGHIJKLM'):
        d[f'{col}17'] = f'{2027 + i}E'
    d['D22'] = f'=Model!{E27}{R["capx_tot"]}+Model!{E27}{R["cf_acq"]}'
    d['D34'] = f'=Model!{A26}{R["ra_ic"]}+Model!{E27}{R["ppa_equity"]}'
    d['C48'] = f'=Model!{A26}{R["lv_nd"]}+Model!{A26}{R["bs_nci"]}'
    d['C50'] = f'=Model!{A26}{R["v_sh"]}'
    d['C52'] = f'=Model!{A26}{R["v_px"]}'
    d['P17'] = 'CAGR 27–31E'; d['Q17'] = 'CAGR 27–36E'
    for r in range(18, 26):          # FY2027E UFCF is negative (Megger cash consideration): CAGRs on a negative base are not meaningful
        for c in ('P', 'Q'):
            v = d[f'{c}{r}'].value
            if isinstance(v, str) and v.startswith('=') and 'IFERROR' not in v: d[f'{c}{r}'] = f'=IFERROR({v[1:]},"n/m")'
    build_charts(wb['Charts'])

def snapshot_values(wb, bull, bear):
    ws = wb['Bull-Base-Bear']
    cols = 'CDEFGHIJKL'
    for snap, off in ((bull, 'OPQRSTUVWX'), (bear, ['AA', 'AB', 'AC', 'AD', 'AE', 'AF', 'AG', 'AH', 'AI', 'AJ'])):
        for (r, c), v in snap.items():
            tgt = f'{off[cols.index(c)]}{r}'
            cur = ws[tgt].value
            if isinstance(cur, str) and cur.startswith('='): continue
            if r in (7, 26): continue
            ws[tgt] = v

def inject_charts(path):
    """Replace openpyxl-rewritten chart parts with the template chart XML (combo charts, colours, layout), retitled, ranges kept
    (Charts!C:V = FY2012-FY2031E) and cached values removed so Excel redraws from the ESE cells."""
    tz = zipfile.ZipFile(TEMPLATE)
    tmpl = {n: tz.read(n) for n in tz.namelist() if n.startswith('xl/charts/chart')}
    tmp = path + '.tmp'
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename in tmpl:
                t = tmpl[item.filename].decode('utf-8')
                for a, b2 in CHART_TITLES.items(): t = t.replace(a, b2)
                t = re.sub(r'<c:numCache>.*?</c:numCache>', '', t, flags=re.S)
                t = re.sub(r'<c:strCache>.*?</c:strCache>', '', t, flags=re.S)
                data = t.encode('utf-8')
            zout.writestr(item, data)
    shutil.move(tmp, path)
