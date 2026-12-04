"""Rewire the Bull-Base-Bear, DCF and Charts tabs of the MLM template to the MRO Model rows / columns; keep the template chart XML.
The template's DCF_old tab is not carried.

Column mapping: the template's 2025A base column becomes MRO FY2026E (year ending 31-Dec-2026, four weeks after the valuation
date; H1 actual, H2 = guidance less H1) and the template's 2026E-2030E become FY2027E-FY2031E, so the DCF's explicit years start
in FY2027E and net debt is taken at 31-Dec-2026E (the current year is not double counted).
Per-share values are in pence and the Model is in GBP m: formulas dividing by or multiplying with a share count carry a x100 / ÷100.
Charts: the template plots 20 annual points (Charts!C:V); Melrose has ten (FY2022-FY2031E), placed in M:V with the chart ranges
re-pointed to M:V."""
import re, zipfile, shutil
from openpyxl.utils import get_column_letter as L
from openpyxl.comments import Comment
from fw import R, TEMPLATE, ANN, NOTE

MAP = {158: 'is_rev', 164: 'r_cash', 166: 'is_op', 182: 'is_dda', 186: 'sh_dil', 211: 'r_adj', 212: 'r_adj_m', 219: 'r_ebit', 221: 'r_adj',
       229: 'e_adjni', 231: 'e_eps', 238: 'gm_eng', 245: 'gm_ebitda_m', 247: 'gm_op_m', 260: 'cf_wc', 262: 'cf_capex', 263: 'cf_acq',
       280: 'fcf', 282: 'fcf_m', 290: 'bb_px', 291: 'bb_cash', 292: 'bb_sh', 331: 'bs_nci', 408: 'ra_ic', 411: 'ra_roic', 422: 'rn_ronta',
       428: 'lv_nd', 433: 'v_px', 434: 'v_sh'}
CMAP = {'BV': ANN[2026].c, 'CA': ANN[2027].c, 'CB': ANN[2028].c, 'CC': ANN[2029].c, 'CD': ANN[2030].c, 'CE': ANN[2031].c, 'CF': NOTE}
REF = re.compile(r"Model!(\$?)([A-Z]{1,3})(\$?)(\d+)")
HIST = [ANN[y].c for y in range(2022, 2026)]

def remap(f):
    def rep(m):
        c, r = m.group(2), int(m.group(4))
        c2 = CMAP.get(c, c)
        r2 = R[MAP[r]] if r in MAP else r
        if c == 'CF' and r == 2: r2 = 2
        return f'Model!{m.group(1)}{c2}{m.group(3)}{r2}'
    return REF.sub(rep, f)

def hist_stat(f):
    """LT historical AVERAGE / MIN / MAX over the template's annual columns -> MRO FY2022-FY2025 annual columns."""
    m = re.match(r'=IFERROR\((AVERAGE|MIN|MAX)\(Model!C(\d+),', f)
    if not m: return None
    fn, r = m.group(1), int(m.group(2))
    rr = R[MAP[r]]
    return f'=IFERROR({fn}({",".join(f"Model!{c}{rr}" for c in HIST)}),"")'

def fy_dates(f):
    f = re.sub(r'DATE\((\d{4}),12,31\)', lambda m: f'DATE({int(m.group(1)) + 1},12,31)', f)
    f = re.sub(r'DATE\((\d{4})-1,12,31\)', lambda m: f'DATE({int(m.group(1)) + 1}-1,12,31)', f)
    return f

UNV = 'company RNS via the FCA National Storage Mechanism; not on EDGAR — unverified against EDGAR'
TEXT = {
    'Bull-Base-Bear': {
        'B2': 'Melrose Industries PLC (MRO) — Bull / Base / Bear Case P&L Summary',
        'B3': ('Adjusted figures (company definitions: adjusted operating profit, adjusted EBITDA, adjusted EPS) · GBP millions, per-share data in pence · years ended 31 December · Live panel linked to '
               f'Model — toggle scenario via Model!{NOTE}2. Bull and Bear panels are value snapshots generated from the Model with the switch set to each case. FY2026E = H1 actual + H2 = FY26 guidance '
               f'(revenue £3,750–3,950m, adjusted operating profit £700–750m, excluding Garden Grove; {UNV}) less H1, with the Garden Grove impact layered on.'),
        'G26': 15, 'H26': 15, 'S26': 18, 'T26': 18, 'AD26': 11, 'AE26': 11, 'AF26': 11,
    },
    'DCF': {
        'B2': 'DCF VALUATION — MELROSE INDUSTRIES PLC (MRO)',
        'C5': 0.045, 'D5': 'Assumption (~UK 10-year gilt yield, Dec-2026; government rate sources not reachable from the build environment); update to market',
        'D6': 'Assumption: implied equity risk premium ~4.5–5.5%',
        'C7': 1.20, 'D7': 'Assumption: aerospace tier-one / engine-component peers (Safran, MTU, Rolls-Royce, Howmet, Hexcel, Senior) ~1.0–1.3; long-dated RRSP cash flows and ~1.8x leverage',
        'C9': 0.055, 'D9': 'Company expects a cost of drawn bank debt of ~5.3% (half-year report 31-Jul-2026); c.£2.4bn facilities refinanced 4-Nov-2026 with lower margins (company RNS; not on EDGAR)',
        'C10': 0.22, 'D10': 'Model 2027E+ adjusted effective tax rate (H1/26 21.3%); cash tax is far lower while UK losses are used',
        'C12': 0.18, 'D12': 'Net debt ~£1.5bn (1.8x adjusted EBITDA; excludes ~£0.3bn of leases and ~£0.4bn of factoring) vs ~£6.7bn market cap (535p × ~1,248m diluted shares)',
        'D15': 'Periods = (31-Dec of the year − today) / 365.25; cash flows assumed at year end; FY2026E (ending 31-Dec-2026) is the base year',
        'B16': '2. UNLEVERED FREE CASH FLOW BUILD (GBPm)',
        'B18': 'Adj. operating profit (full-cost) less cash paid on restructuring & provisions',
        'B21': 'plus D&A (depreciation, software & development and acquired-intangible amortisation)',
        'B22': '− Capex (PP&E, software & development) and lease payments (principal + interest)',
        'B23': '− Δ Working capital, pensions & unbilled work done (CF statement)',
        'B26': 'Fade-period growth (2032E–36E; 6.0% → 4.0% linear)', 'I26': 0.06, 'M26': 0.04, 'C27': 0.03,
        'D32': ('Adjusted operating profit (full-cost) deducts the amortisation of acquired intangibles (c.£245m p.a., non-cash; added back in row 21). Cash paid on restructuring, Garden Grove and other '
                'provisions is deducted inside row 18 (2027E includes the Garden Grove claims programme and fines accrued in 2026). Leases are treated as operating costs: principal and interest are '
                'deducted in row 22 and lease obligations are excluded from net debt. Row 23 carries the build of unbilled work done (variable consideration, c.£330–370m p.a.) — the main gap between '
                'profit and cash; the fade period and terminal value grow UFCF from the 2031E level, when that build is still ~£250m.'),
        'B33': 'IMPLIED ROIC — invested capital roll-forward (GBPm)',
        'D43': 'Opening IC = Model FY2026E book IC (equity + net debt at 31-Dec-2026E), rolled forward with capex and lease payments − D&A + ΔWC.',
        'B48': 'Less: Net debt + NCI (Model FY2026E year end, 31-Dec-2026E)',
        'D48': 'No non-controlling interests; net debt (company definition, excluding leases) at the base-year end so that FY2027E+ cash flows are not double counted.',
        'B50': 'Diluted shares (m, Model FY2026E period end)',
        'B51': 'Implied share price (pence)', 'B52': 'Current share price (pence; user-provided 4-Dec-2026)', 'B55': 'Max entry price for target IRR (pence)',
        'B58': '4. SENSITIVITY: IMPLIED PRICE (pence) — WACC × Terminal Growth',
        'D76': 'Rationale (Melrose / GKN Aerospace characteristics)',
        'C78': 0.10, 'D78': 'Model adjusted operating profit CAGR FY2026–31E in the low teens (Engines aftermarket mix, Airframes margin recovery), decelerating → ~10% NOPAT growth over the advantage period',
        'C79': 0.15, 'D79': 'Life-of-programme RRSP positions on 19 engine programmes earn high incremental returns, but cash arrives decades after the OE investment; Airframes returns are near the cost of capital',
        'C80': 12, 'D80': 'Sole- and dual-source certified positions and 30–40-year engine aftermarket lives support a long advantage period; exposure to OE build rates, GTF-type quality events and USD',
        'B90': 'VALUATION  —  Applied to FY2029E NOPAT', 'C90': 'GBPm',
        'B91': 'FY2029E Adj. operating profit (full-cost) less cash paid on restructuring & provisions',
        'B93': 'FY2029E NOPAT',
        'B95': 'Implied Enterprise Value (FY2029E basis)',
        'B96': 'Less: FY2028E year-end net debt + NCI (Model)',
        'B98': 'Diluted shares FY2029E (m, Model)',
        'B99': 'Implied share price FY2029 (pence)', 'B101': 'Current share price (pence)',
        'C104': 'GBPm',
        'B106': 'Plus: FY2026E year-end net debt + NCI',
        'B108': 'MRO market-implied EV/NOPAT (on FY2029E NOPAT)',
    },
    'Charts': {
        'B2': 'Melrose Industries PLC — Operating Performance (FY2022–FY2025, continuing operations) and Model Forecast (FY2026E–FY2031E)',
        'B3': ('GBPm · years ended 31 December · Linked to Model. Bars = contribution of each segment to group revenue growth (pp). Adjusted EBITDA = company definition; operating profit = IFRS '
               '(after amortisation of acquired intangibles, restructuring and derivative fair-value movements). ROIC / RONTA on adjusted operating profit, full-cost; no balance sheet before 2023 '
               '(pre-demerger group), so returns are blank before the first year with a balance sheet.'),
        'B8': 'Engines contribution to growth (pp)', 'B9': 'Airframes contribution to growth (pp)', 'B12': 'Adjusted EBITDA', 'B13': 'Operating profit (IFRS)',
        'B14': 'Adj. EBITDA Margin %', 'B15': 'Operating Margin (IFRS) %',
    },
}
BBB_ROWS = {7: '(GBPm, except EPS (pence) and shares)', 9: 'Revenue', 10: '   Revenue y/y %', 11: '   Engines revenue y/y %', 12: 'Adjusted EBITDA',
            15: 'Operating profit (IFRS)', 16: '   Operating profit y/y %', 17: '   Operating margin (IFRS) %', 19: 'Adjusted profit after tax',
            23: 'Adjusted EPS — Diluted (pence)', 27: 'Price Target (pence)', 29: 'IRR (to 31-Dec of Y-1)', 33: '   FCF / share (pence)',
            35: 'Adjusted EBITDA (leverage basis)', 36: '   Adjusted EBITDA % of revenue', 40: '   Share repurchases (£m; FY2026E = H2)',
            41: '   Implied avg buyback price (pence)', 47: 'Implied Market Cap (GBPm)', 49: 'Implied Enterprise Value (GBPm)'}
CHART_TITLES = {
    'Aggregates Revenue Drivers: Shipment Volume vs. Price (ASP), y/y %': 'Revenue Growth: Engines vs. Airframes Contribution, pp',
    'Adjusted EBITDA &amp; Earnings from Operations (USDm)': 'Adjusted EBITDA &amp; Operating Profit (GBPm)',
}
CH0 = 'M'                                         # first chart column in use (FY2022); template range starts at C

def build_charts(ws):
    for r in range(7, 22):
        for ci in range(3, 13): ws.cell(r, ci).value = None
    for i, y in enumerate(range(2022, 2032)):
        c = L(13 + i); mc = ANN[y].c
        ws[f'{c}7'] = y if y <= 2025 else f'{y}E'
        ws[f'{c}8'] = f'=IFERROR(Model!{mc}{R["gc_eng"]}+0,0)'
        ws[f'{c}9'] = f'=IFERROR(Model!{mc}{R["gc_air"]}+0,0)'
        ws[f'{c}11'] = f'={c}7'
        ws[f'{c}12'] = f'=Model!{mc}{R["r_adj"]}'
        ws[f'{c}13'] = f'=Model!{mc}{R["is_op"]}'
        ws[f'{c}14'] = f'=Model!{mc}{R["gm_ebitda_m"]}'
        ws[f'{c}15'] = f'=Model!{mc}{R["gm_op_m"]}'
        ws[f'{c}17'] = f'={c}7'
        if y >= 2023:                             # returns need a continuing-group balance sheet: first available 31-Dec-2023 (blank before, not #N/A)
            ws[f'{c}18'] = f'=IFERROR(Model!{mc}{R["ra_roic"]}+0,NA())'
            ws[f'{c}19'] = f'=IFERROR(Model!{mc}{R["rn_ronta"]}+0,NA())'
        else:
            ws[f'{c}18'] = None; ws[f'{c}19'] = None
        ws[f'{c}20'] = f'=IFERROR(Model!{mc}{R["gm_ebitda_m"]}+0,NA())'
        ws[f'{c}21'] = f'=IFERROR(Model!{mc}{R["fcf_m"]}+0,NA())'

def do_all(wb):
    for name in ('Bull-Base-Bear', 'DCF', 'Charts'):
        ws = wb[name]
        for row in ws.iter_rows():
            for c in row:
                v = c.value
                arr = hasattr(v, 'text')
                s = v.text if arr else v
                if not isinstance(s, str): continue
                if 'Model!' in s:
                    h = hist_stat(s) if name == 'Bull-Base-Bear' else None
                    s = h or remap(s)
                if 'DATE(' in s: s = fy_dates(s)
                if name == 'DCF' and arr: s = s.replace('/$C$50,', '/$C$50*100,')
                if arr: v.text = s
                else: c.value = s
        for addr, t in TEXT.get(name, {}).items():
            ws[addr] = t
    b = wb['Bull-Base-Bear']
    for r, t in BBB_ROWS.items():
        for c in ('B', 'N', 'Z'): b[f'{c}{r}'] = t
    for c0 in ('C', 'O', 'AA'):
        i = b[f'{c0}7'].column
        b.cell(7, i).value = '2026E'
        for k in range(1, 6): b.cell(7, i + k).value = f'{2026 + k}E'
        b.cell(7, i + 6).value = "26-'31 CAGR"
        for k in range(0, 6):                    # pence / GBP m unit conversions in every panel
            col = L(i + k)
            for r, a, z in ((33, f'{col}31/{col}21', f'{col}31/{col}21*100'), (47, f'{col}27*{col}21', f'{col}27*{col}21/100')):
                v = b[f'{col}{r}'].value
                if isinstance(v, str) and a in v: b[f'{col}{r}'] = v.replace(a, z)
    cm = Comment('P/E on adjusted diluted EPS (company definition, pence). At 535p (user-provided, 4-Dec-2026) the shares trade on ~16x FY2026E and ~12x FY2027E model adjusted EPS. '
                 'Adjusted EPS includes ~£350m a year of variable consideration that is billed in later years, so cash conversion is low and the multiple sits below aerospace peers. '
                 'Exit multiples are assumptions: Base 15x, Bull 18x, Bear 11x applied to FY2030E–31E (FY2029E–31E for Bear).', 'MRO model')
    cm.width, cm.height = 420, 130; b['N26'].comment = cm
    cm2 = Comment(f'Snapshot (values) of Model rows {R["bb_cash"]}, {R["bb_px"]} and {R["bb_sh"]} (Share Buyback Schedule) with Model!{NOTE}2 = Bull / Bear. '
                  'Base panel (D40:H42) is live-linked.', 'MRO model')
    cm2.width, cm2.height = 420, 90; b['P40'].comment = cm2
    b['J2'] = 'Share price (pence):'
    d = wb['DCF']
    for i, col in enumerate('DEFGHIJKLM'):
        d[f'{col}17'] = f'{2027 + i}E'
    a26 = ANN[2026].c
    for i, col in enumerate('DEFGH'):
        mc = ANN[2027 + i].c
        d[f'{col}22'] = f'=Model!{mc}{R["cf_capex"]}+Model!{mc}{R["cf_swdev"]}+Model!{mc}{R["cf_lease"]}+Model!{mc}{R["cf_intlease"]}'
    d['I22'] = '=H22*(1+I$26)'
    d['D34'] = f'=Model!{a26}{R["ra_ic"]}'
    d['C48'] = f'=Model!{a26}{R["lv_nd"]}+Model!{a26}{R["bs_nci"]}'
    d['C50'] = f'=Model!{a26}{R["v_sh"]}'
    d['C51'] = '=C49/C50*100'
    d['C52'] = f'=Model!{a26}{R["v_px"]}'
    d['C99'] = '=C97/C98*100'
    d['C105'] = '=C52*C50/100'
    d['P17'] = 'CAGR 27–31E'; d['Q17'] = 'CAGR 27–36E'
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
    """Replace openpyxl-rewritten chart parts with the template chart XML (combo charts, colours, layout), retitled, ranges re-pointed
    to Charts!M:V (FY2022-FY2031E) and cached values removed so Excel redraws from the MRO cells."""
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
                t = re.sub(r'Charts!\$C\$(\d+):\$V\$', lambda m: f'Charts!${CH0}${m.group(1)}:$V$', t)
                data = t.encode('utf-8')
            zout.writestr(item, data)
    shutil.move(tmp, path)
