"""Row specification of the FLS Model sheet, part 1 (MLM template layout and process):
segment x revenue-type sales build (Flowserve Pumps Division / Flow Control Division: original equipment / aftermarket) ->
adjusted segment operating income at the segment margin -> + adjusted "Eliminations and All Other" = adjusted operating income ->
bookings & backlog -> M&A lever -> group total & FY26 guidance calibration -> cost drivers -> income statement ->
GAAP-to-adjusted bridges -> growth & margins."""
from fw import *

def CH(r):
    return f'CHOOSE(MATCH({SW},{{"Bull","Base","Bear"}},0),${SBULL}${r},${SBASE}${r},${SBEAR}${r})'
def PT(name): return f'${SBASE}${SC[name]}'
SC = {}

def growth(key):
    def f():
        if CTX.col.prior is None: return None
        return f'=IF(AND(ISNUMBER({V(key)}),ISNUMBER({P(key)})),IFERROR({V(key)}/{P(key)}-1,""),"")'
    return f
def ratio(n, d): return lambda: f'=IF(AND(ISNUMBER({V(n)}),ISNUMBER({V(d)})),IFERROR({V(n)}/{V(d)},""),"")'
def incr(n, d):
    def f():
        if CTX.col.prior is None: return None
        return f'=IFERROR(({V(n)}-{P(n)})/({V(d)}-{P(d)}),"")'
    return f
def nsum(keys): return '+'.join(f'N({V(k)})' for k in keys)
def QEa(key): return f'${QE}${R[key]}'                    # Q4/26E (absolute)
def QEc(key): return f'{QE}{R[key]}'                      # Q4/26E
def ACT(key): return f'SUM({Q1}{R[key]}:{Q3}{R[key]})'    # 9M 2026 actual (Q1-Q3/26)
def ACT0(key): return f'SUM({PQ1}{R[key]}:{PQ3}{R[key]})' # 9M 2025 actual (Q1-Q3/25)
def B1(key): return f'{LQ}{R[key]}'                       # 30-Sep-2026 balance
def tol(a, b, t=0.15, nd=1): return f'IF(ABS({a}-({b}))<={t},0,ROUND({a}-({b}),{nd}))'

SEG = [('p', 'Flowserve Pumps Division', 'FPD', [('oe', 'Original equipment', 'p_oe'), ('am', 'Aftermarket', 'p_am')]),
       ('c', 'Flow Control Division', 'FCD', [('oe', 'Original equipment', 'c_oe'), ('am', 'Aftermarket', 'c_am')])]
LINES = [f'{s}_{t}' for s, _, _, ts in SEG for t, _, _ in ts]
SEGK = [s for s, *_ in SEG]
ADJ = ['d_realign', 'd_acq', 'd_amortadj', 'd_disc', 'd_basis']

# ====================================================================== scenario table
SCEN_ROWS = []
def scen_layout(V0):
    r = 9
    SCEN_ROWS.append((r, 'hdr', 'SCENARIO INPUT TABLE — driver assumptions per Bull / Base / Bear', 'Bull', 'Base', 'Bear',
                      'Bull / Bear = Base + Δ (Δ inputs on each block header). Outlook block = high / mid / low end of the FY26 guidance ranges.'))
    r = 11
    SCEN_ROWS.append((r, 'out_hdr', V0['out_hdr'], 'High', 'Mid', 'Low', V0['out_note'])); r += 1
    for key, lab, (hi, mid, lo), nf, note in V0['outlook']:
        SC[key] = r; SCEN_ROWS.append((r, 'out', lab, hi, mid, lo, note, nf)); r += 1
    r += 1
    SCEN_ROWS.append((r, 'pt_hdr', 'Q4/26E and FY26 point estimates (all cases)', None, None, None, None)); r += 1
    for key, lab, vals, nf, note in V0['points']:
        SC[key] = r
        SCEN_ROWS.append((r, 'pt', lab, None, vals, None, note, nf)); r += 1
    r += 1
    SC['LEV'] = r
    SCEN_ROWS.append((r, 'lev', '  Maximum net debt / adjusted EBITDA before buybacks (x) — buyback floor 2027E+', *V0['lev'], V0['lev_note']))
    r += 2
    for name, lab, dbull, dbear, base, note, nf, clamp in V0['blocks']:
        SCEN_ROWS.append((r, 'blk', lab, dbull, 'Δ →', dbear, note, nf)); hdr = r; r += 1
        SC[name] = {}
        for y, b in zip(range(FYC + 1, FYL + 1), base):
            SC[name][y] = r; SCEN_ROWS.append((r, 'yr', f'  {y}E', hdr, b, clamp, None, nf)); r += 1
    return r

# ====================================================================== row spec
def build_spec(V0):
    S = add
    # ------------------------------------------------------------------ SEGMENT BUILD
    S('sec_seg', 'SEGMENT P&L — FLOWSERVE PUMPS DIVISION · FLOW CONTROL DIVISION (original equipment / aftermarket sales × adjusted segment margin)', 'section',
      note='SEGMENT BUILD — modelling logic (sales by segment and revenue type → adjusted segment operating income at the segment margin → + adjusted Eliminations and All Other = adjusted operating income → GAAP P&L)')
    blank()
    descr = {'p': 'Flowserve Pumps Division — FPD (engineered and industrial pumps, mechanical seals, aftermarket parts and services; = EPD + IPD 2010–18, FPD + FSD 2006–09)',
             'c': 'Flow Control Division — FCD (isolation and control valves, actuation; MOGAS from Oct-2024, Trillium Valves from 30-Jun-2026)'}
    for s, title, code, types in SEG:
        S(f'{s}_hdr', descr[s], 'block', note=f'{code} — modelling logic')
        for t, tl, dk in types:
            key = f'{s}_{t}'
            first_t = t == types[0][0]
            def g_ae(key=key, code=code, t=t, s=s):
                base = CH(SC[f'{code}_{t.upper()}'][CTX.col.year])
                return f'={base}+{V("c_acq")}' if s == 'c' else '=' + base
            S(key, f'  {tl} sales', 'line', 'm1', data=dk, flow=True,
              qe=lambda key=key: f'={P(key)}*(1+{V(key + "_g")})', ae=lambda key=key: f'={P(key)}*(1+{V(key + "_g")})',
              note=('Sales to external customers by revenue type (Form 10-Q / 10-K revenue note, by current segment from 2019; Q4 = year − nine months). Q4/26E: prior-year quarter × (1 + growth). '
                    '2027E+: prior year × (1 + scenario lever).') if first_t else None)
            S(key + '_g', '    y/y %', 'growth', 'pct', all=growth(key),
              qe=lambda key=key: f'={V(key + "_pre")}+{QEa("cal_g")}', ae=g_ae,
              note=('Q4/26E: Q3/26 y/y growth of the line (includes Trillium Valves and FX) + sales-guidance calibration Δ (Group block). 2027E–2030E: scenario lever (Bull/Base/Bear table →)'
                    + (' + acquisition contribution (Trillium, first half of 2027).' if s == 'c' else '.')) if first_t else None)
            S(key + '_pre', '    Q4/26E growth before sales calibration (Q3/26 y/y)', 'driver', 'pct',
              qe=lambda key=key: f'=IFERROR({Q3}{R[key]}/{PQ3}{R[key]}-1,0)')
        first = f'{s}_{types[0][0]}'
        S(f'{s}_rev', f'  {code} — segment sales', 'line_b', 'm1',
          hist=lambda s=s, types=types, first=first: f'=IF(ISNUMBER({V(first)}),{"+".join(V(s + "_" + t) for t, _, _ in types)},{V(s + "_pub")})',
          fc=lambda s=s, types=types: '=' + '+'.join(V(s + '_' + t) for t, _, _ in types),
          note='History: Σ revenue types (sales to external customers) from 2019; before, segment sales as reported in the MD&A (incl. inter-segment sales; eliminated in the Group block).' if s == 'p' else None)
        S(f'{s}_rev_g', '  Segment sales y/y %', 'growth', 'pct', all=growth(f'{s}_rev'))
        S(f'{s}_mix', '  % of total sales', 'pct', 'pct', all=ratio(f'{s}_rev', 'is_rev'))
        S(f'{s}_aft', f'  Aftermarket % of {code} sales', 'pct', 'pct',
          all=lambda s=s: f'=IF(ISNUMBER({V(s + "_am")}),IFERROR({V(s + "_am")}/{V(s + "_rev")},""),"")')
        S(f'{s}_pub', f'  Memo: {code} segment sales as reported (MD&A; incl. inter-segment sales)', 'memo', 'm1', data=f'{s}_sales', flow=True)
        S(f'{s}_ics', '  Memo: inter-segment sales (segment sales as reported − sales to external customers)', 'memo_calc', 'm1',
          hist=lambda s=s, first=first: f'=IF(AND(ISNUMBER({V(first)}),ISNUMBER({V(s + "_pub")})),{V(s + "_pub")}-{V(s + "_rev")},"")')
        if s == 'c':
            S('c_acq', '  Acquisition contribution to FCD sales growth (pp; Trillium Valves, closed 30-Jun-2026)', 'driver', 'pct', qe_in=0.0, ae_in=V0['c_acq'],
              note=V0['c_acq_note'])
        S(f'{s}_oi', f'  {code} adjusted segment operating income', 'line', 'm1', flow=True,
          hist=lambda s=s: f'=IF(ISNUMBER({V(s + "_adj_pub")}),{V(s + "_adj_pub")},IF(ISNUMBER({V(s + "_oi_gaap")}),{V(s + "_oi_gaap")},""))',
          qe=lambda s=s: f'={V(s + "_rev")}*{V(s + "_m")}', ae=lambda s=s: f'={V(s + "_rev")}*{V(s + "_m")}',
          note=('Company measure (segment operating income excluding the adjusted items; published in the releases from Q2-2017; = GAAP segment operating income where not published). '
                'Forecast = segment sales × adjusted segment margin.') if s == 'p' else None)
        S(f'{s}_m', '  Adjusted segment margin %', 'pct', 'pct', all=ratio(f'{s}_oi', f'{s}_rev'),
          qe=lambda s=s: f'={V(s + "_m_pre")}+{QEa("cal_m")}', ae=lambda s=s, code=code: '=' + CH(SC[f'{code}_M'][CTX.col.year]),
          note='Q4/26E: margin before calibration + adjusted-EPS-guidance calibration Δ (Group block). 2027E+: scenario lever.' if s == 'p' else None)
        S(f'{s}_m_pre', '  Q4/26E margin before EPS calibration (prior-year quarter + 9M 2026 y/y drift)', 'driver', 'pct',
          qe=lambda s=s: f'={P(s + "_m")}+IFERROR({ACT(s + "_oi")}/{ACT(s + "_rev")}-{ACT0(s + "_oi")}/{ACT0(s + "_rev")},0)')
        S(f'{s}_inc', '  Incremental adjusted segment margin (Δ income / Δ sales)', 'pct', 'pct', all=incr(f'{s}_oi', f'{s}_rev'))
        S(f'{s}_adj_pub', f'  Memo: {code} adjusted segment operating income as published', 'memo', 'm1', data=f'{s}_adj_pub', flow=True,
          note='Releases (Form 8-K Ex. 99.1): segment tables to Q1-2023 (rounded to $0.1m), segment reconciliations from Q2-2023. Not furnished on EDGAR for Q3-2017 and Q1-2018.' if s == 'p' else None)
        S(f'{s}_adjit', '  Adjusted items in the segment (adjusted − GAAP segment operating income)', 'line', 'm1', flow=True,
          hist=lambda s=s: f'=IF(AND(ISNUMBER({V(s + "_adj_pub")}),ISNUMBER({V(s + "_oi_gaap")})),{V(s + "_adj_pub")}-{V(s + "_oi_gaap")},IF(ISNUMBER({V(s + "_oi_gaap")}),0,""))',
          fc=lambda s=s: f'={V("o_tot")}*{V(s + "_rev")}/{V("is_rev")}', note='Forecast: consolidated adjusted items allocated by sales.' if s == 'p' else None)
        S(f'{s}_oi_gaap', f'  {code} segment operating income (GAAP, as reported)', 'line', 'm1', data=f'{s}_oi', flow=True,
          fc=lambda s=s: f'={V(s + "_oi")}-{V(s + "_adjit")}')
        S(f'{s}_gm', '  Memo: segment gross profit (GAAP, as reported)', 'memo', 'm1', data=f'{s}_gp', flow=True)
        S(f'{s}_book', f'  {code} bookings', 'line', 'm1', data=f'{s}_book', flow=True, fc=lambda s=s: f'={V(s + "_rev")}*{V("bk_b2b")}',
          note='Bookings as reported (MD&A). Forecast = segment sales × book-to-bill (Bookings block).' if s == 'p' else None)
        S(f'{s}_b2b', '  Book-to-bill (x)', 'line', 'x2', all=lambda s=s: f'=IF(AND(ISNUMBER({V(s + "_book")}),ISNUMBER({V(s + "_rev")})),IFERROR({V(s + "_book")}/{V(s + "_rev")},""),"")')
        S(f'{s}_backlog', '  Backlog at period end', 'memo', 'm1', data=f'{s}_backlog', bs=True)
        if s == 'p':
            S('p_leg_h', '  Legacy pump segments, as originally reported (sales incl. inter-segment):', 'sub', 'gen')
            for k, lab in (('epd', 'Engineered Product Division (EPD, 2010–18)'), ('ipd', 'Industrial Product Division (IPD, 2010–18)'),
                           ('fpd', 'Flowserve Pump Division (legacy FPD, 2006–09)'), ('fsd', 'Flow Solutions Division (FSD, seals, 2006–09)')):
                S(f'l_{k}_sales', f'    {lab} — sales', 'memo', 'm1', data=f'l_{k}_sales', flow=True)
                S(f'l_{k}_oi', f'    {lab} — segment operating income', 'memo', 'm1', data=f'l_{k}_oi', flow=True)
            S('p_leg_chk', '    Check: legacy segments vs pump segment sales (should be 0)', 'check', 'm1',
              hist=lambda: (f'=IF(OR(ISNUMBER({V("l_epd_sales")}),ISNUMBER({V("l_fpd_sales")})),'
                            + tol(f'N({V("l_epd_sales")})+N({V("l_ipd_sales")})+N({V("l_fpd_sales")})+N({V("l_fsd_sales")})', V('p_pub')) + ',"")'))
        blank()
    S('co_hdr', 'Eliminations and All Other (corporate costs, inter-segment eliminations)', 'block',
      note='ELIMINATIONS AND ALL OTHER — corporate headquarters costs and eliminations; derived as consolidated less the two segments')
    S('ns_gaap', '  Eliminations and All Other — operating income (GAAP; consolidated − segments)', 'line', 'm1', flow=True,
      hist=lambda: f'=IF(AND(ISNUMBER({V("is_oi")}),ISNUMBER({V("p_oi_gaap")})),{V("is_oi")}-{V("p_oi_gaap")}-{V("c_oi_gaap")},"")',
      fc=lambda: f'={V("corp")}-({V("o_tot")}-{V("p_adjit")}-{V("c_adjit")})')
    S('corp', '  Eliminations and All Other — adjusted (adjusted operating income − adjusted segments)', 'line', 'm1', flow=True,
      hist=lambda: f'=IF(AND(ISNUMBER({V("o_adj")}),ISNUMBER({V("p_oi")})),{V("o_adj")}-{V("p_oi")}-{V("c_oi")},"")',
      qe=lambda: f'={P("corp")}*(1+{V("corp_g")})', ae=lambda: f'={V("is_rev")}*{V("corp_pct")}',
      note='Q4/26E: prior-year quarter × (1 + 9M 2026 y/y). 2027E+: % of sales.')
    S('corp_g', '  Adjusted Eliminations and All Other y/y %', 'growth', 'pct', all=growth('corp'), qe=lambda: f'=IFERROR({ACT("corp")}/{ACT0("corp")}-1,0)')
    S('corp_pct', '  Adjusted Eliminations and All Other % of sales', 'pct', 'pct', all=ratio('corp', 'is_rev'), ae_in=V0['corp_pct'])
    S('elim', '  Inter-segment sales eliminations (consolidated sales − Σ segment sales)', 'line', 'm1', flow=True,
      hist=lambda: f'=IF(AND(ISNUMBER({V("is_rev")}),ISNUMBER({V("p_rev")})),{V("is_rev")}-{V("p_rev")}-{V("c_rev")},"")', fc=lambda: '=0',
      note='Nil from 2019 (the segment rows are sales to external customers); before 2019 segment sales include inter-segment sales.')
    blank()
    # ------------------------------------------------------------------ bookings & backlog
    S('bk_hdr', 'Bookings & backlog (consolidated)', 'block', note='BOOKINGS & BACKLOG — outputs (the sales forecast is driven by the growth levers; bookings = sales × book-to-bill)')
    S('bk_book', '  Bookings', 'line_b', 'm1', data='book', flow=True, fc=lambda: f'={V("is_rev")}*{V("bk_b2b")}',
      note='As reported (MD&A / releases). Orders cancelled within the year-to-date period are removed, so quarters need not sum to the year. Q4 = year − nine months.')
    S('bk_book_g', '  Bookings y/y %', 'growth', 'pct', all=growth('bk_book'))
    S('bk_oe', '  Original equipment bookings', 'memo', 'm1', data='book_oe', flow=True)
    S('bk_am', '  Aftermarket bookings', 'memo', 'm1', data='book_am', flow=True)
    S('bk_b2b', '  Book-to-bill (x)', 'line', 'x2', all=lambda: f'=IF(AND(ISNUMBER({V("bk_book")}),ISNUMBER({V("is_rev")})),IFERROR({V("bk_book")}/{V("is_rev")},""),"")',
      qe_in=V0['b2b_q4'], ae_in=V0['b2b'], e26=lambda: f'=IFERROR({V("bk_book")}/{V("is_rev")},"")', note=V0['b2b_note'])
    S('bk_backlog', '  Backlog at period end', 'line_b', 'm1', data='backlog', bs=True,
      qe=lambda: f'={PQ("bk_backlog")}+{V("bk_book")}-{V("is_rev")}', e26=lambda: f'={QEc("bk_backlog")}', ae=lambda: f'={P("bk_backlog")}+{V("bk_book")}-{V("is_rev")}',
      note='History as reported (year ends from the Form 10-K; quarter ends from the releases, 2017+). Forecast: prior backlog + bookings − sales.')
    S('bk_adj', '  Backlog adjustments — FX, cancellations, acquired backlog (derived: Δ backlog − bookings + sales)', 'memo_calc', 'm1',
      hist=lambda: ((f'=IF(AND(ISNUMBER({V("bk_backlog")}),ISNUMBER({(CTX.col.prevq if CTX.col.q else CTX.col.prior)}{R["bk_backlog"]}),ISNUMBER({V("bk_book")})),'
                     f'{V("bk_backlog")}-{(CTX.col.prevq if CTX.col.q else CTX.col.prior)}{R["bk_backlog"]}-{V("bk_book")}+{V("is_rev")},"")')
                    if (CTX.col.prevq if CTX.col.q else CTX.col.prior) else None))
    S('bk_cov', '  Backlog ÷ sales of the period, annualised (x)', 'line', 'x2',
      all=lambda: f'=IF(AND(ISNUMBER({V("bk_backlog")}),ISNUMBER({V("is_rev")})),IFERROR({V("bk_backlog")}/({V("is_rev")}*{4 if CTX.col.q else 1}),""),"")')
    S('bk_org', '  Memo: organic sales growth as published (ex currency translation and acquisitions / divestitures)', 'memo', 'pct', data='organic_pct',
      note='Published in the release key-figure table from Q4-2025 (quarter). 2026 guidance: organic −2.5% to −1.5%, acquisitions / divestitures ~+350 bps, FX ~+100 bps.')
    S('mx_am', '  Aftermarket sales (FPD + FCD)', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("p_am")}),{V("p_am")}+{V("c_am")},"")')
    S('mx_am_p', '  Aftermarket % of total sales', 'pct', 'pct', all=lambda: f'=IF(ISNUMBER({V("mx_am")}),IFERROR({V("mx_am")}/{V("is_rev")},""),"")')
    S('mx_am_g', '  Aftermarket sales y/y %', 'growth', 'pct', all=growth('mx_am'))
    S('gc_p', '  Contribution to total sales growth — FPD (pp)', 'growth', 'pct',
      all=lambda: (f'=IFERROR(({V("p_rev")}-{P("p_rev")})/{P("is_rev")},"")' if CTX.col.prior else None))
    S('gc_c', '  Contribution to total sales growth — FCD (pp)', 'growth', 'pct',
      all=lambda: (f'=IFERROR(({V("c_rev")}-{P("c_rev")})/{P("is_rev")},"")' if CTX.col.prior else None))
    blank()

    # ------------------------------------------------------------------ future M&A lever
    S('m_hdr', 'Future acquisitions (M&A lever — bolt-on flow-control acquisitions, unallocated; deals closed from 2027E)', 'block',
      note='M&A LEVER — acquired revenue = spend ÷ EV/sales; mid-year convention')
    S('m_spend', '  Acquisition spend (USDm, scenario)', 'line', 'm', e26_in=0.0, ae=lambda: f'=MAX(0,{CH(SC["MNA"][CTX.col.year])})', note=V0['mna_note'])
    S('m_mult', '  Purchase multiple — EV / sales (x)', 'driver', 'x2', ae_in=2.2, e26_in=0.0,
      note='Trillium Valves (Jun-2026) $490m on ~$200m annualized revenue (~2.45x; ~12.3x 2025 adjusted EBITDA). 2.2x input (assumption).')
    S('m_acq_sales', '  Annualised revenue acquired in the year', 'line', 'm', e26_in=0.0, ae=lambda: f'=IFERROR({V("m_spend")}/{V("m_mult")},0)')
    S('m_g', '  Growth of acquired businesses after acquisition %', 'driver', 'pct', e26_in=0.0, ae_in=0.05)
    S('m_run', '  Run-rate revenue of businesses acquired (year end)', 'line', 'm', e26_in=0.0, ae=lambda: f'={P("m_run")}*(1+{V("m_g")})+{V("m_acq_sales")}')
    S('m_rev', '  Revenue from future acquisitions', 'line_b', 'm', e26_in=0.0, ae=lambda: f'={P("m_run")}*(1+{V("m_g")})+0.5*{V("m_acq_sales")}',
      note='Mid-year convention.')
    S('m_m', '  Adjusted operating margin of acquired businesses (before amortization) %', 'driver', 'pct', e26_in=0.0, ae_in=0.16,
      note='Trillium Valves: adjusted EBITDA margin "high teens" (release of 5-Feb-2026). 16% input (assumption).')
    S('m_oi', '  Adjusted operating income from future acquisitions', 'line', 'm', e26_in=0.0, ae=lambda: f'={V("m_rev")}*{V("m_m")}')
    S('m_ppe', '  PP&E % of spend', 'driver', 'pct', e26_in=0.0, ae_in=0.05)
    S('m_intp', '  Acquired intangibles % of spend', 'driver', 'pct', e26_in=0.0, ae_in=0.35,
      note='Trillium Valves preliminary PPA: intangibles $180.0m = 37% of the $492.7m purchase price; PP&E 4%.')
    S('m_life', '  Intangible amortization life (years)', 'driver', 'gen', e26_in=0, ae_in=8)
    S('m_cum', '  Cumulative acquired intangibles (gross)', 'line', 'm', e26_in=0.0, ae=lambda: f'={P("m_cum")}+{V("m_spend")}*{V("m_intp")}')
    S('m_amort', '  Amortization of future-acquisition intangibles (adjusted out)', 'line', 'm', e26_in=0.0,
      ae=lambda: f'=IFERROR(({P("m_cum")}+0.5*{V("m_spend")}*{V("m_intp")})/{V("m_life")},0)')
    blank()

    # ------------------------------------------------------------------ group total & guidance calibration
    S('g_hdr', 'Group Total — sales & adjusted operating income (segment build) → FY26 guidance calibration', 'block',
      note='GROUP TOTAL (CONSOLIDATED) — modelling logic')
    S('g_rev', 'Sales (segment build)', 'total', 'm1',
      hist=lambda: f'=IF(ISNUMBER({V("p_rev")}),{V("p_rev")}+{V("c_rev")}+N({V("elim")}),{V("is_rev")})',
      fc=lambda: f'={V("p_rev")}+{V("c_rev")}+N({V("elim")})+N({V("m_rev")})',
      note='Σ segment sales − inter-segment eliminations (+ future acquisitions from 2027E).')
    S('g_rev_g', '  Sales y/y %', 'growth', 'pct', all=growth('g_rev'))
    S('g_chk_rev', '  Check: segment build vs consolidated sales (should be 0)', 'check', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("g_rev")}),{tol(V("g_rev"), V("is_rev"))},"")')
    S('g_adj', 'Adjusted operating income (segment build)', 'total', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("p_oi")}),{V("p_oi")}+{V("c_oi")}+{V("corp")}+N({V("m_oi")}),"")',
      note="Σ adjusted segment operating income + adjusted Eliminations and All Other (+ future acquisitions). Flowserve's adjusted operating income (company definition); drives the GAAP P&L below.")
    S('g_adjm', '  Adjusted operating margin %', 'pct', 'pct', all=ratio('g_adj', 'is_rev'))
    S('g_adj_g', '  Adjusted operating income y/y %', 'growth', 'pct', all=growth('g_adj'))
    S('g_chk_adj', '  Check: segment build vs adjusted operating income bridge (should be 0)', 'check', 'm1',
      all=lambda: f'=IF(AND(ISNUMBER({V("g_adj")}),ISNUMBER({V("o_adj")})),{tol(V("g_adj"), V("o_adj"))},"")')
    S('cal_guid', '  Memo: FY26 sales guidance (scenario end-point = FY2025 × (1 + guided total sales growth))', 'memo', 'm1',
      e26=lambda: f'={Y("is_rev", 2025)}*(1+{CH(SC["out_g"])})', note=V0['rev_guid_note'])
    S('cal_pre', '  Sales before calibration (Q4/26E helper)', 'line', 'm1', qe=lambda: '=' + '+'.join(f'{P(k)}*(1+{V(k + "_pre")})' for k in LINES))
    S('cal_sens', '  Sales sensitivity to +1.00 of growth (Q4/26E helper)', 'line', 'm1', qe=lambda: '=' + '+'.join(P(k) for k in LINES))
    S('cal_g', '  Guidance calibration: Δ y/y growth applied to all four sales lines (Q4/26E)', 'driver', 'pct',
      qe=lambda: f'=({V("cal_guid", E26)}-{ACT("g_rev")}-{V("cal_pre")})/{V("cal_sens")}',
      note='Solves the uniform growth shift (vs the Q3/26 y/y rates) so that FY26 sales = the guidance end-point for the active scenario.')
    S('cal_rev_chk', '  Check: FY26 sales vs guidance end-point (should be 0)', 'check', 'm1', e26=lambda: f'=ROUND({V("g_rev")}-{V("cal_guid")},1)')
    S('cal_eps', '  Memo: FY26 adjusted EPS guidance (scenario end-point, $)', 'eps_memo', 'ps', e26=lambda: '=' + CH(SC['out_eps']), note=V0['eps_guid_note'])
    S('cal_ni', '  Adjusted net earnings required (FY26E diluted shares × EPS guidance)', 'memo_calc', 'm1', e26=lambda: f'={V("cal_eps")}*{V("e_sh")}')
    S('cal_oi', '  Q4/26E adjusted operating income required ((NI − 9M actual + Q4 NCI) ÷ (1 − Q4 tax rate) + Q4 interest expense − interest income − other income)', 'memo_calc', 'm1',
      e26=lambda: f'=({V("cal_ni")}-{ACT("e_adjni")}+{QEc("is_nci")})/(1-{PT("pt_etr")})+{QEc("is_int")}-{QEc("is_intinc")}-{QEc("e_oth")}')
    S('cal_oi_pre', '  Adjusted operating income before margin calibration (Q4/26E helper)', 'line', 'm1',
      qe=lambda: '=' + '+'.join(f'{V(s + "_rev")}*{V(s + "_m_pre")}' for s in SEGK) + f'+{V("corp")}')
    S('cal_segrev', '  Segment sales (Q4/26E helper)', 'line', 'm1', qe=lambda: '=' + '+'.join(V(s + '_rev') for s in SEGK))
    S('cal_m', '  Guidance calibration: Δ adjusted segment margin (Q4/26E)', 'driver', 'pct',
      qe=lambda: f'=({V("cal_oi", E26)}-{V("cal_oi_pre")})/{V("cal_segrev")}',
      note='Solves the uniform segment-margin shift so that FY26 adjusted EPS = the guidance end-point for the active scenario.')
    S('cal_eps_chk', '  Check: FY26 adjusted EPS vs guidance end-point (should be 0.00)', 'check', 'ps', e26=lambda: f'=ROUND({V("e_eps")}-{V("cal_eps")},2)')
    S('cal_org', '  Memo: FY26 organic sales growth guidance (scenario end-point) — information, not forced', 'memo', 'pct', e26=lambda: '=' + CH(SC['out_org']))
    S('cal_org_m', '    Model FY26 sales growth less guided acquisitions / divestitures (+350 bps) and FX (+100 bps)', 'memo_calc', 'pct',
      e26=lambda: f'={V("g_rev_g")}-{PT("pt_acq")}-{PT("pt_fx")}')
    S('cal_ni_i', '  Memo: FY26 net interest expense guidance ($m) — information', 'memo', 'm1', e26=lambda: f'={PT("pt_netint")}')
    S('cal_ni_d', '    Model FY26 net interest expense − guidance', 'memo_calc', 'm1', e26=lambda: f'={V("is_int")}-{V("is_intinc")}-{V("cal_ni_i")}')
    S('cal_tx', '  Memo: FY26 adjusted tax rate (model) vs guidance 21–22% — information', 'memo_calc', 'pct', e26=lambda: f'={V("e_rate")}')
    S('cal_t30', '  Memo: 2030 target — adjusted operating margin ~20% (release of 5-Feb-2026); model 2030E', 'memo_calc', 'pct', ae=lambda: (f'={V("g_adjm")}' if CTX.col.year == 2030 else None),
      note=MAN['targets_2030']['text'])
    blank()

    # ------------------------------------------------------------------ cost drivers
    S('d_hdr', 'Cost drivers, D&A & adjusted items', 'block', note='COST DRIVERS — inputs that drive forecast cost lines (Q4/26E: point estimates; 2027E+: % of sales or schedules)')
    S('d_dda', '  Depreciation & amortization (total)', 'line', 'm1', flow=True,
      all=lambda: f'=IF(AND(ISNUMBER({V("d_dep")}),ISNUMBER({V("d_amort")})),{V("d_dep")}+{V("d_amort")},"")')
    S('d_amort', '  Amortization of intangible and other assets (cash-flow statement)', 'line', 'm1', data='cf_amort', flow=True,
      qe=lambda: f'={PT("pt_amort")}', ae=lambda: f'={V("d_amort_sch")}+N({V("m_amort")})',
      note='Q4/26E: point estimate. 2027E+: schedule of intangibles held at 30-Sep-2026 (input) + future-acquisition amortization. Largely adjusted out of adjusted operating income (acquisitions since Oct-2024).')
    S('d_amort_sch', '  Amortization schedule — intangibles held at 30-Sep-2026 (input)', 'driver', 'm1', ae_in=V0['amort_sched'], note=V0['amort_note'])
    S('d_dep', '  Depreciation', 'line', 'm1', data='cf_dep', flow=True, qe=lambda: f'={PT("pt_dep")}', ae=lambda: f'={V("is_rev")}*{V("d_dep_pct")}')
    S('d_dep_pct', '  Depreciation % of sales', 'pct', 'pct', all=ratio('d_dep', 'is_rev'), ae_in=V0['dep_pct'])
    S('d_sga', '  SG&A % of sales', 'pct', 'pct', all=ratio('is_sga', 'is_rev'),
      qe=lambda: f'={P("d_sga")}+IFERROR({ACT("is_sga")}/{ACT("is_rev")}-{ACT0("is_sga")}/{ACT0("is_rev")},0)', ae_in=V0['sga_pct'],
      note='Q4/26E: prior-year quarter ratio + 9M 2026 y/y drift; 2027E+ input. Gross profit is implied: operating income (from the adjusted build) + SG&A − net earnings from affiliates.')
    S('d_sbc', '  Stock-based compensation (cash-flow statement)', 'line', 'm1', data='cf_sbc', flow=True,
      qe=lambda: f'={P("d_sbc")}*(1+IFERROR({ACT("d_sbc")}/{ACT0("d_sbc")}-1,0))', ae=lambda: f'={V("is_rev")}*{V("d_sbc_pct")}',
      note='Q4/26E: prior-year quarter × 9M 2026 y/y; 2027E+: % of sales. Not adjusted out by Flowserve (except the 2025–26 one-time pension-freeze grant).')
    S('d_sbc_pct', '  Stock-based compensation % of sales', 'pct', 'pct', all=ratio('d_sbc', 'is_rev'), ae_in=V0['sbc_pct'])
    S('d_aff', '  Net earnings from affiliates — recurring, input', 'line', 'm1', qe=lambda: f'={PT("pt_aff")}', ae_in=V0['aff'],
      note='9M 2026 $42.0m incl. the $27.7m FAMCO remeasurement gain (adjusted out); FAMCO is consolidated from 11-May-2026. Q3/26 $6.0m. Input (assumption).')
    S('d_oth', '  Other income (expense), net — recurring, input', 'line', 'm1', qe=lambda: f'={PT("pt_oth")}', ae_in=V0['oth'],
      note='Adjusted other income (expense), net: 9M 2026 −$5.3m (Q3 −$2.1m). Below-the-line FX and pension settlement items are adjusted out and forecast at nil.')
    S('d_nci', '  Net earnings attributable to noncontrolling interests — input', 'line', 'm1', qe=lambda: f'={PT("pt_nci")}', ae_in=V0['nci'],
      note='9M 2026 $11.3m (Q3 $4.0m); FY2025 $23.6m. Input (assumption).')
    S('d_adj_h', '  Adjusted items (pre-tax, excluded by the company from adjusted operating income; forecast inputs):', 'sub', 'gen')
    S('d_realign', '  Realignment charges (net of related gains on sales of businesses / facilities)', 'line', 'm1', data='oa_realign', flow=True, labkey='oa_labels',
      qe=lambda: f'={PT("pt_realign")}', ae_in=V0['ae_realign'], note=V0['realign_note'])
    S('d_acq', '  Acquisition, divestiture and merger-related items', 'line', 'm1', data='oa_acq', flow=True,
      qe=lambda: f'={PT("pt_acqc")}', ae=lambda: f'={V("m_spend")}*{V("d_acq_pct")}')
    S('d_acq_pct', '  Acquisition & integration costs % of acquisition spend', 'pct', 'pct', ae_in=0.02)
    S('d_amortadj', '  Purchase-accounting step-up and amortization of acquired intangible assets (acquisitions since MOGAS, Oct-2024)', 'line', 'm1', data='oa_amort', flow=True,
      fc=lambda: f'=MAX(0,{V("d_amort")}-{V("d_amort_leg")})',
      note=('To Q3-2024: not adjusted. From Q4-2024: step-up of acquired inventories and amortization of intangibles of the acquisitions since MOGAS ("Amortization of intangible assets" from the Q3-2026 release, '
            'with Trillium Valves). Forecast = total amortization − amortization of the older intangibles (input below).'))
    S('d_amort_leg', '  Amortization not adjusted out (intangibles of pre-2024 acquisitions and other assets; input)', 'driver', 'm1', qe_in=2.5, ae_in=V0['amort_leg'],
      note='Amortization ran at $10–11m a year in 2023–24, before any add-back. Assumption: ~$10m a year stays inside adjusted operating income.')
    S('d_disc', '  Discrete and other items (asset write-downs, asbestos, Russia exit, legal, transformation costs, impairments)', 'line', 'm1', data='oa_disc', flow=True, fc=lambda: '=0')
    S('d_basis', '  Basis difference: company reconciliation start vs operating income as first reported (comparatives recast in a later release)', 'line', 'm1', data='oa_basis', flow=True,
      fc=lambda: '=0', note='Q3-2017 and FY2017 adjusted measures on EDGAR come from 2018 releases, whose 2017 comparatives were recast for ASU 2017-07 (pension cost presentation).')
    S('d_below', '  Adjusted items below operating income (below-the-line FX, pension settlements, debt extinguishment, merger termination fee; pre-tax)', 'line', 'm1',
      data='oa_below', flow=True, fc=lambda: '=0', note='Positive = cost added back. Q3-2025: −$266.0m Chart Industries merger termination fee received (excluded from adjusted EPS).')
    S('d_indda', '  Memo: adjusted items that are amortization already in D&A (model: lower of the amortization add-back and total amortization)', 'memo_calc', 'm1', flow=True,
      hist=lambda: f'=IF(ISNUMBER({V("d_amortadj")}),MIN(MAX({V("d_amortadj")},0),N({V("d_amort")})),"")', fc=lambda: f'={V("d_amortadj")}')
    blank()

    # ------------------------------------------------------------------ INCOME STATEMENT
    S('sec_is', 'CONSOLIDATED STATEMENT OF INCOME (US GAAP)', 'section',
      note='CONSOLIDATED IS — forecast logic (operating income = adjusted operating income − adjusted items; gross profit implied)')
    S('is_rev', 'Sales', 'total', 'm1', data='rev', flow=True, fc=lambda: f'={V("g_rev")}', note='Forecast linked to the segment build.')
    S('is_cogs', 'Cost of sales', 'line', 'm1', data='cogs', flow=True, fc=lambda: f'={V("is_rev")}-{V("is_gp")}')
    S('is_gp', 'Gross profit', 'line_b', 'm1', hist=lambda: f'=IF(ISNUMBER({V("is_cogs")}),{V("is_rev")}-{V("is_cogs")},"")',
      fc=lambda: f'={V("is_oi")}+{V("is_sga")}-{V("is_gain")}-{V("is_aff")}',
      note='Forecast = operating income + SG&A − gains − net earnings from affiliates (implied by the adjusted operating income build).')
    S('is_gm', '  Gross margin %', 'pct', 'pct', all=ratio('is_gp', 'is_rev'))
    S('is_sga', 'Selling, general and administrative expense', 'line', 'm1', data='sga', flow=True, fc=lambda: f'={V("is_rev")}*{V("d_sga")}')
    S('is_gain', 'Gain / (loss) on sale of businesses and other operating items shown separately (derived)', 'line', 'm1', data='gain', flow=True, fc=lambda: '=0',
      note='Operating income − (gross profit − SG&A + net earnings from affiliates): Gestra sale gain 2017, losses on sales 2016 / 2018, PMV gain Q3-2026, loss on asbestos divestiture Q4-2025 (−$140.1m).')
    S('is_aff', 'Net earnings from affiliates', 'line', 'm1', data='aff', flow=True, fc=lambda: f'={V("d_aff")}')
    S('is_oi', 'Operating income', 'total', 'm1',
      hist=lambda: f'=IF(ISNUMBER({V("is_gp")}),{V("is_gp")}-{V("is_sga")}+{V("is_gain")}+{V("is_aff")},"")',
      fc=lambda: f'={V("g_adj")}-{V("o_tot")}',
      note='Forecast = adjusted operating income − adjusted items.')
    S('is_oi_m', '  Operating margin %', 'pct', 'pct', all=ratio('is_oi', 'is_rev'))
    S('is_int', 'Interest expense', 'line', 'm1', data='int_exp', flow=True, qe=lambda: f'={PT("pt_int")}',
      ae=lambda: f'={P("ds_notes")}*{V("ds_r_notes")}+{P("ds_rev")}*{V("ds_r_rev")}+{V("ds_fees")}',
      note='Q4/26E point estimate (FY26 net interest guidance ~$85m). 2027E+ = rate × opening notes & term loan + rate × opening revolver + fees (no circularity).')
    S('is_intinc', 'Interest income', 'line', 'm1', data='int_inc', flow=True, qe=lambda: f'={PT("pt_intinc")}', ae=lambda: f'={P("cf_end")}*{V("ds_r_cash")}')
    S('is_oth', 'Other income (expense), net', 'line', 'm1', data='oth', flow=True, fc=lambda: f'={V("d_oth")}-{V("d_below")}')
    S('is_debtext', 'Loss on extinguishment of debt (shown separately in 2021; derived)', 'line', 'm1', data='debt_ext', flow=True, fc=lambda: '=0')
    S('is_ebt', 'Earnings before income taxes', 'line_b', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("is_oi")}),{V("is_oi")}-{V("is_int")}+{V("is_intinc")}+{V("is_oth")}+N({V("is_debtext")}),"")')
    S('is_tax', 'Provision for income taxes', 'line', 'm1', data='tax', flow=True, fc=lambda: f'={V("is_ebt")}*{V("is_etr")}')
    S('is_etr', '  Effective tax rate', 'pct', 'pct', all=ratio('is_tax', 'is_ebt'), qe=lambda: f'={PT("pt_etr")}', ae_in=V0['etr'],
      note='Q4/26E: point estimate consistent with the 21–22% FY26 adjusted-rate guidance. 2027E+: input.')
    S('is_disc', 'Discontinued operations, net of tax (2006)', 'line', 'm1', data='disc', flow=True, fc=lambda: '=0')
    S('is_niincl', 'Net earnings, including noncontrolling interests', 'line_b', 'm1', all=lambda: f'=IF(ISNUMBER({V("is_ebt")}),{V("is_ebt")}-{V("is_tax")}+N({V("is_disc")}),"")')
    S('is_nci', 'Less: net earnings attributable to noncontrolling interests', 'line', 'm1', data='nci', flow=True, fc=lambda: f'={V("d_nci")}')
    S('is_ni', 'Net earnings attributable to Flowserve Corporation', 'total', 'm1', all=lambda: f'=IF(ISNUMBER({V("is_niincl")}),{V("is_niincl")}-{V("is_nci")},"")')
    S('is_ni_chk', '  Check: net earnings attributable vs reported (should be 0; ±0.1 rounding)', 'check', 'm1',
      hist=lambda: f'=IF(ISNUMBER({V("is_ni_pub")}),{tol(V("is_ni"), V("is_ni_pub"))},"")')
    S('is_ni_pub', '  Memo: net earnings attributable to Flowserve Corporation as reported', 'memo', 'm1', data='ni', flow=True)
    S('is_dda', '  Memo: depreciation & amortization (total)', 'memo_calc', 'm1', all=lambda: f'={V("d_dda")}')
    S('is_sbc', '  Memo: stock-based compensation', 'memo_calc', 'm1', all=lambda: f'={V("d_sbc")}')
    S('eps_hdr', '(Earnings per share — Flowserve common stock; restated for the 3-for-1 split of 21-Jun-2013)', 'sub', 'gen')
    S('sh_basic', '  Weighted-average basic shares (m)', 'line', 'm1', data='sh_b', avg=True,
      qe=lambda: f'={B1("bs_shares")}-${E26}${R["bb_sh"]}*0.5+${E26}${R["bb_iss"]}*0.5',
      ae=lambda: f'=AVERAGE({V("bb_beg")},{V("bb_end")})',
      note='Q4/26E: shares outstanding at 30-Sep-2026 − Q4 buybacks (mid-quarter) + equity-plan issuance. 2027E+: average of beginning and ending shares.')
    S('sh_dil', '  Weighted-average diluted shares (m)', 'line', 'm1', data='sh_d', avg=True,
      qe=lambda: f'={V("sh_basic")}+({Q3}{R["sh_dil"]}-{Q3}{R["sh_basic"]})', ae=lambda: f'={V("sh_basic")}+{V("ds_dil")}')
    S('eps_dil', 'EPS – diluted ($)', 'eps_total', 'ps', all=lambda: f'=IF(ISNUMBER({V("sh_dil")}),IFERROR({V("is_ni")}/{V("sh_dil")},""),"")',
      note='Net earnings attributable / weighted diluted shares (±$0.015 vs reported).')
    S('eps_dil_g', '  EPS – diluted y/y %', 'growth', 'pct', all=growth('eps_dil'))
    S('eps_pub', '  Memo: EPS – diluted as reported ($)', 'eps_memo', 'ps', data='eps_d')
    S('eps_chk', '  Check: model vs reported diluted EPS (should be 0.00; ±0.015 rounding)', 'check', 'ps',
      hist=lambda: f'=IF(AND(ISNUMBER({V("eps_pub")}),ISNUMBER({V("eps_dil")})),IF(ABS({V("eps_dil")}-{V("eps_pub")})<=0.0151,0,ROUND({V("eps_dil")}-{V("eps_pub")},2)),"n/p")')
    S('dps', '  Cash dividends declared per share ($)', 'line', 'ps', data='dps', flow=True, qe_in=V0['dps_q'],
      ae=lambda: f'={P("dps")}*(1+{V("dps_g")})', note='Quarterly dividend $0.22 in 2026 ($0.21 in 2025). 2027E+: prior year × (1 + growth).')
    S('dps_g', '  Dividend per share growth %', 'driver', 'pct', all=growth('dps'), ae_in=V0['dps_g'])
    S('rs_h', '  Memo: figures as re-presented in later filings (the model keeps the basis stated in row 4)', 'sub', 'gen')
    S('rs_oi', '    Operating income — other basis (re-presented, or as first reported for 2016 / 2020)', 'memo', 'm1', data='alt_oi', flow=True,
      note='FY2014–15 and FY2019: as revised in the following filings (10-K/A of 11-Aug-2017; FY2020 10-K). FY2016 and FY2020: as first reported (the model uses the revised basis for those years).')
    S('rs_ni', '    Net earnings attributable — other basis', 'memo', 'm1', data='alt_ni', flow=True)
    S('rs_eps', '    Diluted EPS — other basis ($)', 'eps_memo', 'ps', data='alt_eps')
    blank()

    # ------------------------------------------------------------------ RECON 1: OI -> adjusted OI
    S('sec_r1', 'RECONCILIATION: OPERATING INCOME → ADJUSTED OPERATING INCOME (company definition, as furnished on EDGAR from Q2-2017)', 'section',
      note='ADJUSTED OPERATING INCOME — per the release reconciliations; the company labels and amounts of each period are in the cell comments of the realignment row')
    S('o_op', 'Operating income (GAAP)', 'line_b', 'm1', all=lambda: f'={V("is_oi")}')
    for k, lab, d in (('o_realign', '  (+) Realignment charges', 'd_realign'), ('o_acq', '  (+) Acquisition, divestiture and merger-related items', 'd_acq'),
                      ('o_amort', '  (+) Amortization of intangible assets and purchase-accounting step-up', 'd_amortadj'),
                      ('o_disc', '  (+) Discrete and other items', 'd_disc'), ('o_basis', '  (+) Basis difference (company start vs model)', 'd_basis')):
        S(k, lab, 'line', 'm1', hist=lambda d=d: f'=IF(ISNUMBER({V("o_op")}),N({V(d)}),"")', fc=lambda d=d: f'=N({V(d)})')
    S('o_tot', '  Total adjusted items (pre-tax, in operating income)', 'line_b', 'm1',
      hist=lambda: f'=IF(ISNUMBER({V("o_op")}),{nsum(["o_realign", "o_acq", "o_amort", "o_disc", "o_basis"])},"")',
      fc=lambda: '=' + nsum(["o_realign", "o_acq", "o_amort", "o_disc", "o_basis"]))
    S('o_adj', '  = Adjusted operating income (model bridge)', 'total', 'm1', all=lambda: f'=IF(ISNUMBER({V("o_op")}),{V("o_op")}+{V("o_tot")},"")',
      note='Rebuilt from the published reconciliation items; forecast = operating income + forecast adjusted items (equals the segment build — check in the Group block).')
    S('o_adj_m', '  Adjusted operating margin %', 'pct', 'pct', all=ratio('o_adj', 'is_rev'))
    S('o_pub', '  Company-published adjusted operating income', 'memo', 'm1', data='adj_oi_pub', flow=True)
    S('o_chk', '  Check: model bridge vs company-published (should be 0)', 'check', 'm1',
      hist=lambda: f'=IF(ISNUMBER({V("o_pub")}),{tol(V("o_adj"), V("o_pub"))},"n/p")')
    S('o_def', '  Definition / basis (company adjusted definition in force)', 'text', 'gen',
      note='Basis changes are flagged in the column where they take effect (cell comment gives the detail).')
    S('o_adj_g', '  Adjusted operating income y/y %', 'growth', 'pct', all=growth('o_adj'))
    S('o_inc', '  Incremental adjusted operating margin (Δ adjusted operating income / Δ sales)', 'pct', 'pct', all=incr('o_adj', 'is_rev'))
    blank()

    # ------------------------------------------------------------------ RECON 2: net earnings -> EBITDA -> adjusted EBITDA (model)
    S('sec_r2', 'RECONCILIATION: NET EARNINGS → EBITDA → ADJUSTED EBITDA (model definition — Flowserve publishes no EBITDA)', 'section',
      note='ADJUSTED EBITDA (MODEL DEFINITION) — operating income + depreciation + amortization = EBITDA; + adjusted items not already in D&A = adjusted EBITDA (= adjusted operating income + D&A not added back)')
    S('r_ni', 'Net earnings attributable to Flowserve Corporation', 'line_b', 'm1', all=lambda: f'={V("is_ni")}')
    S('r_nci', '  (+) Noncontrolling interests, less discontinued operations', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("r_ni")}),{V("is_nci")}-N({V("is_disc")}),"")')
    S('r_tax', '  (+) Provision for income taxes', 'line', 'm1', all=lambda: f'={V("is_tax")}')
    S('r_int', '  (+) Interest expense, net of interest income', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("r_ni")}),{V("is_int")}-{V("is_intinc")},"")')
    S('r_oth', '  (−) Other income (expense), net and loss on extinguishment of debt', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("r_ni")}),-{V("is_oth")}-N({V("is_debtext")}),"")')
    S('r_gebit', '  = Operating income', 'line_b', 'm1', all=lambda: f'=IF(ISNUMBER({V("r_ni")}),{V("r_ni")}+{V("r_nci")}+{V("r_tax")}+{V("r_int")}+{V("r_oth")},"")')
    S('r_gebit_chk', '  Check: bridge vs operating income in the income statement (should be 0)', 'check', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("r_gebit")}),{tol(V("r_gebit"), V("is_oi"))},"")')
    S('r_dep', '  (+) Depreciation', 'line', 'm1', all=lambda: f'={V("d_dep")}')
    S('r_amort', '  (+) Amortization of intangible and other assets', 'line', 'm1', all=lambda: f'={V("d_amort")}')
    S('r_ebitda', '  = EBITDA (model definition)', 'total', 'm1', all=lambda: f'=IF(AND(ISNUMBER({V("r_gebit")}),ISNUMBER({V("r_dep")})),{V("r_gebit")}+{V("r_dep")}+{V("r_amort")},"")')
    S('r_adjx', '  (+) Adjusted items not already in D&A (total adjusted items − amortization add-back)', 'line', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("o_tot")}),{V("o_tot")}-N({V("d_indda")}),"")')
    S('r_adj', '  = Adjusted EBITDA (model definition)', 'total', 'm1', all=lambda: f'=IF(AND(ISNUMBER({V("r_ebitda")}),ISNUMBER({V("r_adjx")})),{V("r_ebitda")}+{V("r_adjx")},"")',
      note='Model definition (Flowserve publishes none): adjusted operating income + depreciation + amortization not already added back. Used for leverage (net debt / adjusted EBITDA) and EV / EBITDA.')
    S('r_adj_m', '  Adjusted EBITDA margin %', 'pct', 'pct', all=ratio('r_adj', 'is_rev'))
    S('r_chk', '  Check: adjusted EBITDA = adjusted operating income + D&A − amortization add-back (should be 0)', 'check', 'm1',
      all=lambda: f'=IF(AND(ISNUMBER({V("r_adj")}),ISNUMBER({V("o_adj")})),{tol(V("r_adj"), V("o_adj") + "+" + V("d_dda") + "-N(" + V("d_indda") + ")")},"")')
    S('r_ebit_h', 'To adjusted EBIT, full-cost (after all D&A; memo):', 'sub', 'gen')
    S('r_ddan', '  (−) Depreciation & amortization (total)', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("d_dda")}),-{V("d_dda")},"")')
    S('r_ebit', '  = Adjusted EBIT, full-cost (adjusted EBITDA − total D&A)', 'total', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("r_adj")}),{V("r_adj")}+{V("r_ddan")},"")',
      note='After amortization of acquired intangibles (which adjusted operating income excludes for acquisitions since Oct-2024). NOPAT / ROIC / DCF use adjusted operating income (before that amortization).')
    S('r_ebit_m', '  Adjusted EBIT (full-cost) margin %', 'pct', 'pct', all=ratio('r_ebit', 'is_rev'))
    S('r_cash', '  Memo: realignment and acquisition-related costs (cash costs adjusted out; deducted in the DCF)', 'memo_calc', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("o_acq")}),MAX(0,{V("o_acq")}+{V("o_realign")}),"")')
    blank()

    # ------------------------------------------------------------------ RECON 3: adjusted EPS
    S('sec_r3', 'RECONCILIATION: NET EARNINGS / DILUTED EPS → ADJUSTED NET EARNINGS → ADJUSTED EPS (company definition)', 'section',
      note='ADJUSTED EPS — net earnings + pre-tax adjusted items (in and below operating income) − tax effect of the adjustments and discrete tax items')
    S('e_ni', 'Net earnings attributable to Flowserve Corporation (GAAP)', 'line_b', 'm1', all=lambda: f'={V("is_ni")}')
    S('e_op', '  (+) Adjusted items in operating income (pre-tax; bridge above)', 'line', 'm1', all=lambda: f'={V("o_tot")}')
    S('e_below', '  (+) Adjusted items below operating income (pre-tax)', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("e_ni")}),N({V("d_below")}),"")')
    S('e_tax', '  (−) Tax effect of the adjustments, discrete tax items and rounding (derived)', 'line', 'm1', flow=True,
      hist=lambda: f'=IF(ISNUMBER({V("e_pubni")}),{V("e_pubni")}-{V("e_ni")}-{V("e_op")}-{V("e_below")},IF(ISNUMBER({V("e_ni")}),0,""))',
      fc=lambda: f'={V("is_tax")}-{V("e_adjtax")}',
      note='Historical: published adjusted net earnings − net earnings − pre-tax items (periods without a published figure: nil, adjusted = GAAP). Forecast: GAAP tax − adjusted tax.')
    S('e_adjni', '  = Adjusted net earnings (model bridge)', 'total', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("e_tax")}),{V("e_ni")}+{V("e_op")}+{V("e_below")}+{V("e_tax")},"")')
    S('e_pubni', '  Company-published adjusted net earnings', 'memo', 'm1', data='adj_ni_pub', flow=True)
    S('e_sh', '  Weighted-average diluted shares (m)', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("sh_dil")}),{V("sh_dil")},"")')
    S('e_eps', 'Adjusted EPS – diluted ($) (model bridge)', 'eps_total', 'ps', all=ratio('e_adjni', 'e_sh'))
    S('e_pub', '  Company-published adjusted EPS ($)', 'eps_memo', 'ps', data='adj_eps_pub')
    S('e_chk', '  Check: model vs company-published (should be 0.00; ±0.015 rounding)', 'check', 'ps',
      hist=lambda: f'=IF(AND(ISNUMBER({V("e_pub")}),ISNUMBER({V("e_eps")})),IF(ABS({V("e_eps")}-{V("e_pub")})<=0.0151,0,ROUND({V("e_eps")}-{V("e_pub")},2)),"n/p")')
    S('e_eps_g', '  Adjusted EPS y/y %', 'growth', 'pct', all=growth('e_eps'))
    S('e_oth', '  Adjusted other income (expense), net (other income + loss on debt extinguishment + items below operating income)', 'line', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("is_oth")}),{V("is_oth")}+N({V("is_debtext")})+N({V("d_below")}),"")')
    S('e_adjebt', '  Adjusted earnings before tax (adjusted operating income − net interest + adjusted other income)', 'line', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("o_adj")}),{V("o_adj")}-N({V("is_int")})+N({V("is_intinc")})+{V("e_oth")},"")')
    S('e_adjtax', '  Adjusted income tax (adjusted earnings before tax − NCI − adjusted net earnings)', 'line', 'm1', flow=True,
      hist=lambda: f'=IF(AND(ISNUMBER({V("e_adjni")}),ISNUMBER({V("e_adjebt")})),{V("e_adjebt")}-{V("is_nci")}+N({V("is_disc")})-{V("e_adjni")},"")',
      fc=lambda: f'={V("e_adjebt")}*{V("e_rate")}')
    S('e_rate', '  Adjusted effective tax rate', 'pct', 'pct', all=ratio('e_adjtax', 'e_adjebt'), qe=lambda: f'={PT("pt_etr")}', ae=lambda: f'={V("is_etr")}',
      note='9M 2026 adjusted rate 20.0%; FY26 guidance 21–22%. Forecast = GAAP effective tax rate input.')
    S('e_def', '  Definition / basis (company adjusted EPS definition)', 'text', 'gen')
    blank()

    # ------------------------------------------------------------------ growth & margins
    S('sec_gm', 'GROWTH & MARGINS', 'section', note='GROWTH & MARGINS (consolidated) — forecast outputs')
    S('gm_rev', '  Sales y/y %', 'growth', 'pct', all=growth('is_rev'))
    S('gm_p', '  FPD segment sales y/y %', 'growth', 'pct', all=growth('p_rev'))
    S('gm_c', '  FCD segment sales y/y %', 'growth', 'pct', all=growth('c_rev'))
    S('gm_book', '  Bookings y/y %', 'growth', 'pct', all=growth('bk_book'))
    S('gm_adjop', '  Adjusted operating income y/y %', 'growth', 'pct', all=growth('o_adj'))
    S('gm_ebitda', '  Adjusted EBITDA y/y %', 'growth', 'pct', all=growth('r_adj'))
    S('gm_op', '  Operating income (GAAP) y/y %', 'growth', 'pct', all=growth('is_oi'))
    S('gm_ni', '  Net earnings y/y %', 'growth', 'pct', all=growth('is_ni'))
    S('gm_eps', '  Adjusted EPS y/y %', 'growth', 'pct', all=growth('e_eps'))
    S('gm_gm', '  Gross margin %', 'pct', 'pct', all=ratio('is_gp', 'is_rev'))
    S('gm_adjop_m', '  Adjusted operating margin %', 'pct', 'pct', all=ratio('o_adj', 'is_rev'))
    S('gm_inc', '  Incremental adjusted operating margin (Δ adjusted operating income / Δ sales)', 'pct', 'pct', all=incr('o_adj', 'is_rev'))
    S('gm_ebitda_m', '  Adjusted EBITDA margin %', 'pct', 'pct', all=ratio('r_adj', 'is_rev'))
    S('gm_op_m', '  Operating margin (GAAP) %', 'pct', 'pct', all=ratio('is_oi', 'is_rev'))
    S('gm_net_m', '  Net margin %', 'pct', 'pct', all=ratio('is_ni', 'is_rev'))
    S('gm_sga', '  SG&A % of sales', 'pct', 'pct', all=ratio('is_sga', 'is_rev'))
    blank()
