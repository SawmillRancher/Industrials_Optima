"""Rewire the Bull-Base-Bear, DCF and Charts tabs of the MLM template (current layout: DCF with live valuation date, fade period,
implied ROIC, target-IRR entry price, reverse DCF and Mauboussin EV/NOPAT; Bull-Base-Bear with buyback rows) to the HXL Model rows;
keep the template chart XML. The template's DCF_old tab is not carried.

Columns are identical to the template (calendar year; 2025A = BV, 2026E = CA, 2027E-2030E = CB-CE, switch = CF2), so only rows are
remapped. DCF: 2026E is shown but excluded from the valuation (inclusion flag row 28 = 0) because net debt is taken at the 2026E
year end (about six weeks after the valuation date) - otherwise the 2026 cash flow would be counted twice."""
import re, zipfile, shutil
from openpyxl.utils import get_column_letter as L
from fw import R, TEMPLATE, ANN, NOTE

# template Model row -> HXL row key
MAP = {158: 'is_rev', 164: 'r_cash', 166: 'is_op', 182: 'is_dda', 186: 'sh_dil', 211: 'r_adj', 212: 'r_adj_m', 219: 'r_ebit', 221: 'r_adj',
       229: 'e_adjni', 231: 'e_eps', 238: 'gm_ca', 245: 'gm_ebitda_m', 247: 'gm_op_m', 260: 'cf_wc', 262: 'cf_capex', 263: 'cf_acq',
       280: 'fcf', 282: 'fcf_m', 290: 'bb_px', 291: 'bb_cash', 292: 'bb_sh', 331: 'bs_nci', 408: 'ra_ic', 411: 'ra_roic', 422: 'rn_ronta',
       428: 'lv_nd', 433: 'v_px', 434: 'v_sh', 353: 'bs_nci', 355: 'bs_nci'}
CMAP = {}
REF = re.compile(r"Model!(\$?)([A-Z]{1,3})(\$?)(\d+)")

def remap(f):
    def rep(m):
        c, r = m.group(2), int(m.group(4))
        c2 = CMAP.get(c, c)
        r2 = R[MAP[r]] if r in MAP else r
        if c == 'CF' and r == 2: r2 = 2
        return f'Model!{m.group(1)}{c2}{m.group(3)}{r2}'
    return REF.sub(rep, f)

TEXT = {
    'Bull-Base-Bear': {
        'B2': 'Hexcel Corporation (HXL) — Bull / Base / Bear Case P&L Summary',
        'B3': ('Adjusted figures (company definitions: adjusted operating income, adjusted net income / EPS; adjusted EBITDA = model definition) · USD millions · Live panel linked to Model — '
               'toggle scenario via Model!CF2. Bull and Bear panels are value snapshots generated from the Model with the switch set to each case. 2026E = Q1–Q3 actual + Q4 '
               'calibrated to the FY26 guidance (net sales $2.025–2.125bn, adjusted diluted EPS $2.30–2.40).'),
        'G26': 25, 'H26': 25, 'S26': 28, 'T26': 28, 'AE26': 20, 'AF26': 20,
    },
    'DCF': {
        'B2': 'DCF VALUATION — HEXCEL CORPORATION (HXL)',
        'C5': 0.0425, 'D5': 'Assumption (~US 10Y Treasury yield; government rate sources are not reachable from the build environment) — UNVERIFIED; update to market',
        'D6': 'Assumption: US implied ERP ~4.5–5.5% — UNVERIFIED (not from EDGAR)',
        'C7': 1.15, 'D7': 'Assumption: aerospace materials / components peers ~1.0–1.3; ~2/3 of sales tied to commercial aircraft build rates (cyclical; 2020 sales −36%) — UNVERIFIED (not from EDGAR)',
        'C9': 0.055, 'D9': '4.9% senior notes due 2031 (2026) and 5.875% senior notes due 2035 (Feb-2025); credit facility 4.79% weighted average (Q3 2026 10-Q)',
        'C10': 0.21, 'D10': 'Model 2027E+ effective tax rate (assumption)',
        'C12': 0.12, 'D12': 'Net debt ~$0.86bn at 30-Sep-2026 vs ~$6.1bn market cap ($80.00 × ~77m diluted shares); ~2.5x LTM adjusted EBITDA, returning to the targeted range',
        'D15': 'Periods = (Dec-31-Year − today) / 365.25; cash flows assumed at year-end. 2026E is excluded from the valuation (row 28): net debt is taken at the 2026E year end.',
        'B18': 'Adj. EBIT (= adjusted operating income) less restructuring & other adjusting items',
        'B21': 'plus D&A (depreciation + amortization of intangibles)',
        'B22': '− Capex (PP&E) and acquisitions (bolt-ons; M&A lever 2027E–30E)',
        'B26': 'Fade-period growth (2031E–35E; 7.0% → 5.0% linear)', 'I26': 0.07, 'M26': 0.05, 'C27': 0.035,
        'B28': 'Included in valuation (1 = yes)',
        'D32': ("Hexcel's adjusted operating income already deducts amortization of intangibles and stock-based compensation (neither is adjusted out); total D&A is added back in row 21. "
                'Restructuring and other adjusting items (cash; excluded by the company) are deducted inside row 18. Row 22 includes bolt-on acquisitions in 2027E–30E (Base: none); the fade period '
                'and terminal value assume no acquisitions. 2026E is shown but excluded (row 28 = 0): YE2026E net debt (row 48) already reflects the 2026 cash flows.'),
        'D43': 'Opening IC = Model 2025A book IC (equity + net debt), rolled forward with capex + M&A − D&A + ΔWC.',
        'B45': 'Sum of PV (explicit + fade, 2027E–2035E)',
        'B48': 'Less: Net debt + NCI (Model 2026E year end)',
        'D48': 'HXL: no noncontrolling interests; net debt at the 2026E year end, so the 2026E cash flow is excluded above (no double counting). Retirement obligations (~$29m) and leases are not treated as debt.',
        'B50': 'Diluted shares (m, Model 2026E period end)',
        'D76': 'Rationale (Hexcel characteristics)',
        'C78': 0.11, 'D78': 'Model adjusted operating income CAGR 2026–30E: high-single-digit sales growth (commercial aircraft rate ramps on installed capacity) with margin recovery toward pre-2020 levels → low-double-digit NOPAT growth',
        'C79': 0.14, 'D79': 'Sole-source, qualified composite content on long-lived aircraft programs (A350, 787, A320neo, 737 MAX, F-35, CH-53K); capital-intensive carbon-fiber and prepreg capacity (2015–19 capex 9–16% of sales) limits incremental returns; ROIC was ~11–12% at the 2019 peak',
        'C80': 12, 'D80': 'Qualification barriers and multi-decade program lives sustain the advantage period; exposure to aircraft production rates, two airframer customers and FX',
        'B90': 'VALUATION  —  Applied to 2028E NOPAT',
        'B91': '2028E Adj. EBIT less restructuring & other adjusting items',
        'B108': 'HXL market-implied EV/NOPAT (on 2028E NOPAT)',
    },
    'Charts': {
        'B2': 'Hexcel Corporation — Historical Operating Performance (2006–2025)',
        'B3': ('All historicals · USDm · Linked to Model. Bars = contribution of each segment to total net-sales growth (pp). Adjusted EBITDA = model definition (adjusted operating income + D&A); '
               'operating income = GAAP. ROIC / RONTA on adjusted operating income.'),
        'B8': 'Composite Materials contribution to growth (pp)', 'B9': 'Engineered Products contribution to growth (pp)', 'B12': 'Adjusted EBITDA', 'B13': 'Operating income (GAAP)',
        'B14': 'Adj. EBITDA Margin %', 'B15': 'GAAP Op. Margin %',
    },
}
BBB_ROWS = {9: 'Net sales', 10: '   Net sales y/y %', 11: '   Commercial Aerospace sales y/y %', 12: 'Adjusted EBITDA (model definition)',
            15: 'Operating income (GAAP)', 16: '   Operating income y/y %', 17: '   Operating margin (GAAP) %', 19: 'Adjusted Net Income',
            35: 'Adjusted EBITDA (leverage basis)', 36: '   Adjusted EBITDA % of net sales'}
CHART_TITLES = {
    'Aggregates Revenue Drivers: Shipment Volume vs. Price (ASP), y/y %': 'Net Sales Growth: Composite Materials vs. Engineered Products Contribution, pp',
    'Adjusted EBITDA &amp; Earnings from Operations (USDm)': 'Adjusted EBITDA &amp; Operating Income (USDm)',
}

def build_charts(ws):
    for i, y in enumerate(range(2006, 2026)):
        c = L(3 + i); mc = ANN[y].c
        ws[f'{c}7'] = y
        ws[f'{c}8'] = f'=IFERROR(Model!{mc}{R["gc_cm"]}+0,0)'
        ws[f'{c}9'] = f'=IFERROR(Model!{mc}{R["gc_ep"]}+0,0)'
        ws[f'{c}11'] = f'={c}7'
        ws[f'{c}12'] = f'=Model!{mc}{R["r_adj"]}'
        ws[f'{c}13'] = f'=Model!{mc}{R["is_op"]}'
        ws[f'{c}14'] = f'=Model!{mc}{R["gm_ebitda_m"]}'
        ws[f'{c}15'] = f'=Model!{mc}{R["gm_op_m"]}'
        ws[f'{c}17'] = f'={c}7'
        ws[f'{c}18'] = f'=IFERROR(Model!{mc}{R["ra_roic"]}+0,NA())'
        ws[f'{c}19'] = f'=IFERROR(Model!{mc}{R["rn_ronta"]}+0,NA())'
        ws[f'{c}20'] = f'=IFERROR(Model!{mc}{R["gm_ebitda_m"]}+0,NA())'
        ws[f'{c}21'] = f'=IFERROR(Model!{mc}{R["fcf_m"]}+0,NA())'

def do_all(wb):
    import copy
    for name in ('Bull-Base-Bear', 'DCF', 'Charts'):
        ws = wb[name]
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and 'Model!' in c.value: c.value = remap(c.value)
                if c.comment is not None: c.comment = None
        for addr, t in TEXT.get(name, {}).items():
            ws[addr] = t
    b = wb['Bull-Base-Bear']
    for r, t in BBB_ROWS.items():
        for c in ('B', 'N', 'Z'): b[f'{c}{r}'] = t
    from openpyxl.comments import Comment
    cm = Comment('P/E on adjusted diluted EPS (company definition). HXL at $80.00 trades at ~34x 2026E adjusted EPS ($2.35) and ~27x 2027E. Exit multiples are assumptions: '
                 'Base 25x, Bull 28x, Bear 20x applied to 2029E–30E, converging toward aerospace-supplier peers as the build-rate recovery matures.', 'HXL model')
    cm.width, cm.height = 420, 120; b['N26'].comment = cm
    cm2 = Comment(f'Snapshot (values) of Model rows {R["bb_cash"]}, {R["bb_px"]} and {R["bb_sh"]} (Share Buyback Schedule) with Model!{NOTE}2 = Bull / Bear. '
                  'Base panel (D40:H42) is live-linked.', 'HXL model')
    cm2.width, cm2.height = 420, 90; b['P40'].comment = cm2
    for c in ('B', 'N', 'Z'):
        if b[f'{c}40'].value: b[f'{c}40'] = '   Share repurchases ($m; 2026E = Q4)'
    d = wb['DCF']
    a25, a26 = ANN[2025].c, ANN[2026].c
    d['D34'] = f'=Model!{a25}{R["ra_ic"]}'
    d['C48'] = f'=Model!{a26}{R["lv_nd"]}+Model!{a26}{R["bs_nci"]}'
    for i, col in enumerate('DEFGHIJKLM'):
        d[f'{col}28'] = 0 if col == 'D' else 1
        d[f'{col}28']._style = copy.copy(d[f'{col}19']._style); d[f'{col}28'].number_format = '0'
        d[f'{col}31'] = f'={col}24*{col}30*{col}28'
    d['B28']._style = copy.copy(d['B29']._style)
    d['P18'] = '=(H18/E18)^(1/(COLUMNS(E18:H18)-1))-1'; d['P24'] = '=(H24/E24)^(1/(COLUMNS(E24:H24)-1))-1'
    d['Q18'] = '=(M18/E18)^(1/(COLUMNS(E18:M18)-1))-1'; d['Q24'] = '=(M24/E24)^(1/(COLUMNS(E24:M24)-1))-1'
    d['P17'] = 'CAGR 27–30E'; d['Q17'] = 'CAGR 27–35E'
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
    (Charts!C:V = 2006-2025) and cached values removed so Excel redraws from the HXL cells."""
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
