"""Rewire the Bull-Base-Bear, DCF and Charts tabs of the MLM template (current layout: DCF with live valuation date, fade period,
implied ROIC, target-IRR entry price, reverse DCF and Mauboussin EV/NOPAT; Bull-Base-Bear with buyback rows) to the FLS Model rows;
keep the template chart XML (retitled). The template's DCF_old tab is not carried. The Model columns are the template's
(BV = 2025A, CA = 2026E ... CE = 2030E, CF = notes / switch), so only rows are remapped."""
import re, zipfile, shutil
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.formula import ArrayFormula
from openpyxl.comments import Comment
from fw import R, TEMPLATE, ANN, NOTE

# template Model row -> FLS row key
MAP = {158: 'is_rev', 164: 'r_cash', 166: 'is_oi', 182: 'd_dep', 186: 'sh_dil', 211: 'r_adj', 212: 'r_adj_m', 219: 'o_adj', 221: 'r_adj',
       229: 'e_adjni', 231: 'e_eps', 238: 'mx_am_g', 245: 'gm_ebitda_m', 247: 'gm_op_m', 260: 'cf_wc', 262: 'cf_capex', 263: 'cf_acq',
       280: 'fcf', 282: 'fcf_m', 290: 'bb_px', 291: 'bb_cash', 292: 'bb_sh', 331: 'bs_nci', 408: 'ra_ic', 411: 'ra_roic', 422: 'rn_ronta',
       428: 'lv_nd', 433: 'v_px', 434: 'v_sh', 12: 'gc_p', 30: 'gc_p', 14: 'gc_c', 31: 'gc_c', 353: 'ppa_cons', 355: 'ppa_cons'}
REF = re.compile(r"Model!(\$?)([A-Z]{1,3})(\$?)(\d+)")

def remap(f):
    def rep(m):
        r = int(m.group(4))
        if m.group(2) == 'CF' and r == 2: return m.group(0)          # scenario switch
        if r in MAP: return f'Model!{m.group(1)}{m.group(2)}{m.group(3)}{R[MAP[r]]}'
        raise KeyError(f'unmapped template Model row {r} in {f}')
    return REF.sub(rep, f)

BBB = {
    'B2': 'Flowserve Corporation (FLS) — Bull / Base / Bear Case P&L Summary',
    'B3': ('Adjusted figures (company definitions: adjusted operating income, adjusted EPS; Adjusted EBITDA = model definition) · USD millions · Live panel linked to Model — '
           'toggle scenario via Model!CF2. Bull and Bear panels are value snapshots generated from the Model with the switch set to each case. 2026E = Q1–Q3 actual + Q4 '
           'calibrated to the FY26 guidance (total sales growth +2% to +3%, adjusted EPS $4.10–4.20); Trillium Valves consolidated from 30-Jun-2026.'),
    'B9': 'Sales', 'B10': '   Sales y/y %', 'B11': '   Aftermarket sales y/y %',
    'B12': 'Adjusted EBITDA (model definition)', 'B15': 'Operating Income (GAAP)', 'B16': '   Operating income y/y %',
    'B19': 'Adjusted Net Earnings (attributable to Flowserve)',
    'B35': 'Adjusted EBITDA (leverage basis; model definition)', 'B36': '   Adjusted EBITDA % of sales',
    'B40': '   Share repurchases ($m; 2026E = Q4)',
}
for k in list(BBB):
    if k[0] == 'B' and k not in ('B2', 'B3'):
        BBB['N' + k[1:]] = BBB[k]; BBB['Z' + k[1:]] = BBB[k]

DCF = {
    'B2': 'DCF VALUATION — FLOWSERVE CORPORATION (FLS)',
    'C5': 0.0425, 'D5': 'Assumption (~US 10Y Treasury yield; government rate sources are not reachable from the build environment); update to market',
    'C6': 0.05, 'D6': 'Assumption: US implied equity risk premium ~4.5–5.5%',
    'C7': 1.15, 'D7': 'Assumption: flow-control and industrial-machinery peers (ITT, IDEX, Xylem, Crane, SPX Flow history) ~1.0–1.3; ~35–40% of bookings from oil & gas and chemicals (cyclical original-equipment projects), ~55% aftermarket',
    'C9': 0.057, 'D9': 'Investment grade; 5.70% senior notes due 2036 issued 12-May-2026 at 99.864 (8-K); term loan at Term SOFR + 1.375% (5.45% at 30-Sep-2026)',
    'C10': 0.215, 'D10': 'Model 2027E+ effective tax rate (FY26 adjusted-rate guidance 21–22%)',
    'C12': 0.12, 'D12': 'Net debt ~$1.3bn at 30-Sep-2026 vs ~$10.3bn market capitalisation ($81.00 × ~127.5m diluted shares); ~1.6x adjusted EBITDA (model definition)',
    'D15': 'Periods = (31-Dec of year − today) / 365.25; cash flows assumed at year-end',
    'B18': 'Adjusted operating income less realignment and acquisition-related cash costs',
    'B21': 'plus depreciation (amortization of acquired intangibles is excluded from adjusted operating income above)',
    'B22': '− Capex (PP&E) and acquisitions (bolt-ons; M&A lever 2027E–30E)',
    'B26': 'Fade-period growth (2031E–35E; 5.0% → 4.0% linear)', 'I26': 0.05, 'M26': 0.04, 'C27': 0.03,
    'B28': 'Include 2026E unlevered FCF (1 = yes; 0 = no)', 'C28': 0,
    'D28': ('0: net debt in row 48 is taken at year-end 2026E, which already reflects the 2026E cash flow (incl. the $518m paid for Trillium Valves and FAMCO), so the 2026E '
            'unlevered FCF is excluded to avoid double counting.'),
    'D32': ("Flowserve's adjusted operating income expenses stock-based compensation and excludes the amortization of intangibles acquired since Oct-2024 (MOGAS, Greenray, FAMCO, Trillium Valves; "
            'non-cash, finite-lived): NOPAT is taxed on adjusted operating income and only depreciation is added back in row 21, so the terminal value carries no perpetual amortization add-back. '
            'Realignment and acquisition-related costs (cash; adjusted out by the company) are deducted inside row 18. Row 22 includes bolt-on acquisitions in 2027E–30E; '
            'the fade period and terminal value assume no new acquisitions. Adjusted operating income includes ~$20m p.a. of net earnings from affiliates (after tax at the affiliates).'),
    'D43': 'Opening IC = Model 2025A book invested capital (equity + net debt), rolled forward with capex + M&A (incl. the 2026 Trillium Valves / FAMCO payments) − depreciation + ΔWC.',
    'B48': 'Less: Net debt + NCI (Model 2026E year end)',
    'D48': 'FLS-specific: noncontrolling interests (~$72m at 30-Sep-2026) are deducted with net debt; year-end 2026E net debt already reflects the Trillium Valves acquisition and the 2026E cash flow.',
    'B50': 'Diluted shares (m, Model 2026E period end)',
    'B36': 'less depreciation',
    'D76': 'Rationale (Flowserve characteristics)',
    'C78': 0.08, 'D78': 'Model adjusted operating income CAGR 2026–30E: mid-single-digit organic sales growth (2030 target), Trillium Valves, 60–80 bps p.a. margin expansion toward the ~20% 2030 target → ~7–8% NOPAT growth before M&A',
    'C79': 0.18, 'D79': ('Aftermarket (~55% of sales) on a large installed base earns high returns on little capital (capex ~2% of sales, working capital ~25% of sales); '
                        'original-equipment projects earn less and acquired growth (Trillium Valves at ~12x EBITDA) earns ~7–9% after tax on the purchase price'),
    'C80': 12, 'D80': 'Installed base and engineering specifications sustain the aftermarket franchise; exposure to energy and chemical capital-spending cycles and project execution shortens the competitive-advantage period vs pure-aftermarket peers',
    'B91': '2028E adjusted operating income less realignment and acquisition-related costs',
    'B96': 'Less: YE2027 net debt + NCI (Model)',
    'B108': 'FLS market-implied EV/NOPAT (on 2028E NOPAT)',
}
CHARTS = {
    'B2': 'Flowserve Corporation — Historical Operating Performance (2006–2025)',
    'B3': ('All historicals · USDm · Linked to Model. Bars = contribution of each segment to total sales growth (pp; FPD = EPD + IPD 2010–18, FPD + FSD 2006–09; 2016 and 2020 on the revised basis). '
           'Adjusted EBITDA = model definition (adjusted operating income + D&A not added back; adjusted measures furnished on EDGAR from 2016, earlier years = GAAP). ROIC / RONTA on adjusted operating income.'),
    'B8': 'FPD contribution to sales growth (pp)', 'B9': 'FCD contribution to sales growth (pp)', 'B12': 'Adjusted EBITDA (model)', 'B13': 'Operating Income (GAAP)',
}
CHART_TITLES = {
    'Aggregates Revenue Drivers: Shipment Volume vs. Price (ASP), y/y %': 'Sales Growth: FPD vs. FCD Contribution, pp',
    'Adjusted EBITDA &amp; Earnings from Operations (USDm)': 'Adjusted EBITDA &amp; Operating Income (USDm)',
}

def _rewire(ws):
    for row in ws.iter_rows():
        for c in row:
            v = c.value
            if isinstance(v, ArrayFormula):
                if 'Model!' in (v.text or ''): c.value = ArrayFormula(v.ref, remap(v.text))
            elif isinstance(v, str) and 'Model!' in v:
                c.value = remap(v)

def _comment(cell, text, w=420, h=120):
    cm = Comment(text, 'FLS model'); cm.width, cm.height = w, h
    cell.comment = cm

def do_all(wb):
    if 'DCF_old' in wb.sheetnames: del wb['DCF_old']
    wb['DCF']['D34'] = None                       # template-specific opening IC (deal consideration) — rebuilt below
    for name, text in (('Bull-Base-Bear', BBB), ('DCF', DCF), ('Charts', CHARTS)):
        ws = wb[name]
        _rewire(ws)
        for addr, t in text.items(): ws[addr] = t
    d = wb['DCF']
    d['D34'] = f'=Model!BV{R["ra_ic"]}'
    d['D24'] = '=(D20+D21+D22+D23)*$C$28'
    d['P24'] = '=IFERROR((H24/E24)^(1/(COLUMNS(E24:H24)-1))-1,"")'; d['Q24'] = '=IFERROR((M24/E24)^(1/(COLUMNS(E24:M24)-1))-1,"")'
    d['P23'] = 'UFCF CAGRs from 2027E (2026E excluded)'
    for a in ('B28', 'C28', 'D28'):
        d[a]._style = __import__('copy').copy(d['B27' if a == 'B28' else 'C27' if a == 'C28' else 'D32']._style)
    b = wb['Bull-Base-Bear']
    for c in ('F26', 'G26', 'H26'): b[c] = 18
    for c in ('R26', 'S26', 'T26'): b[c] = 21
    for c in ('AD26', 'AE26', 'AF26'): b[c] = 14
    b['N26'].comment = None; b['P40'].comment = None
    _comment(b['N26'], 'P/E on adjusted EPS (company definition). At $81.00 FLS trades at ~19.5x 2026E adjusted EPS (guidance mid-point $4.15) and ~17x 2027E. Exit multiples are assumptions: '
             'Base 18x, Bull 21x, Bear 14x applied to 2028E–2030E (assumptions; diversified flow-control and industrial-machinery peers trade at ~15–25x).')
    _comment(b['P40'], f'Snapshot (values) of Model rows {R["bb_px"]}–{R["bb_sh"]} (Share Buyback Schedule) with Model!{NOTE}2 = Bull; Bear panel AB40:AF42 likewise. '
             'Base panel (D40:H42) is live-linked.', 420, 90)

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
    """Replace openpyxl-rewritten chart parts with the template chart XML (keeps the combo chart, colours and layout), retitled;
    cached values removed so that Excel redraws from the FLS cells."""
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
