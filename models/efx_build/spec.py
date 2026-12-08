"""Row specification of the EFX Model sheet, part 1 (ESE template layout and process):
segment x revenue-line build (Workforce Solutions: Verification / Employer Services; U.S. Information Solutions: Online Information
Solutions / Financial Marketing Services; International: Europe / Latin America / Canada / Asia Pacific) -> segment adjusted EBITDA
at the segment margin -> + general corporate expense = adjusted EBITDA (company measure) -> M&A lever (incl. Circulo de Credito) ->
group total & FY26 guidance calibration -> cost drivers -> income statement -> GAAP-to-adjusted bridges -> Model vs. Consensus ->
growth & margins."""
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
def tie(a, b, tol=0.25, nd=1, blank='""'):
    """check formula: 0 inside the rounding tolerance of figures published to $0.1m, else the difference."""
    return f'=IF(AND(ISNUMBER({a}),ISNUMBER({b})),IF(ABS({a}-({b}))<={tol},0,ROUND({a}-({b}),{nd})),{blank})'
def QEa(key): return f'${QE}${R[key]}'                    # Q4/26E (absolute)
def QEc(key): return f'{QE}{R[key]}'                      # Q4/26E
def ACT(key): return f'SUM({Q1}{R[key]}:{Q3}{R[key]})'    # 9M 2026 actual (Q1-Q3/26)
def ACT0(key): return f'SUM({PQ1}{R[key]}:{PQ3}{R[key]})' # 9M 2025 actual (Q1-Q3/25)
def B1(key): return f'{LQ}{R[key]}'                       # 30-Sep-2026 balance

# segment, title, lever code, [(line, label, data key, lever)], legacy lines [(line, label, data key)]
SEG = [('ws', 'Workforce Solutions', 'WS',
        [('ver', 'Verification Services', 'sr_ws_ver', 'WS_VER'), ('emp', 'Employer Services', 'sr_ws_emp', 'WS_EMP')], []),
       ('us', 'U.S. Information Solutions', 'US',
        [('ois', 'Online Information Solutions (incl. Mortgage Solutions from 2024)', 'sr_us_ois', 'US_OIS'),
         ('fms', 'Financial Marketing Services', 'sr_us_fms', 'US_FMS')],
        [('mtg', 'Mortgage Solutions (separate line to 2023; in Online Information Solutions from 2024)', 'sr_us_mtg'),
         ('dms', 'Direct Marketing Services (to 2008; sold 2010)', 'sr_us_dms')]),
       ('in', 'International', 'IN',
        [('eur', 'Europe', 'sr_in_eur', 'INTL'), ('lat', 'Latin America', 'sr_in_lat', 'INTL'), ('can', 'Canada', 'sr_in_can', 'INTL'),
         ('apac', 'Asia Pacific (Veda, from Feb-2016)', 'sr_in_apac', 'INTL')], [])]
LINES = [f'{s}_{t}' for s, _, _, ts, _ in SEG for t, *_ in ts]
SEGK = [s for s, *_ in SEG]
CATS = [('amort', 'Acquisition-related amortization of certain acquired intangibles'), ('cyber', '2017 cybersecurity incident (legal, regulatory and related costs)'),
        ('acq', 'Acquisition-related costs other than amortization; transaction and integration costs'),
        ('restr', 'Realignment of resources / restructuring charges'), ('inv', 'Investment fair-value adjustments, gains, losses and impairments'),
        ('pens', 'Pension mark-to-market and settlement items'), ('fx', 'Foreign currency (Argentina highly inflationary accounting and other)'),
        ('legal', 'Legal settlements, antitrust litigation costs and other items'), ('taxd', 'Discrete income tax items'),
        ('taximp', 'Tax impact of adjustments (pre-tax presentation from Q2/16)')]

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
    SCEN_ROWS.append((r, 'pt_hdr', 'Q4/26E point estimates (all cases)', None, None, None, None)); r += 1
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
    S('sec_seg', 'SEGMENT P&L — WORKFORCE SOLUTIONS · U.S. INFORMATION SOLUTIONS · INTERNATIONAL (revenue by line × segment adjusted EBITDA margin)', 'section',
      note='SEGMENT BUILD — modelling logic (revenue by line → segment revenue → segment adjusted EBITDA at the segment margin → + general corporate expense = adjusted EBITDA → GAAP P&L)')
    blank()
    descr = {'ws': 'Workforce Solutions (TALX, acquired May-2007: The Work Number income and employment verification; employer services — unemployment claims, I-9, tax credits)',
             'us': 'U.S. Information Solutions (USCIS to mid-2014: consumer and commercial credit, mortgage, identity and fraud, marketing data; U.S. consumer-direct from Q4/21)',
             'in': 'International (Europe; Latin America incl. Boa Vista Serviços, Brazil, from Aug-2023; Canada; Asia Pacific — Veda, Australia / New Zealand, from Feb-2016)'}
    for s, title, code, types, legacy in SEG:
        S(f'{s}_hdr', descr[s], 'block', note=f'{title.upper()} — modelling logic')
        first = f'{s}_{types[0][0]}'
        for t, tl, dk, lever in types:
            key = f'{s}_{t}'
            S(key, f'  {tl} revenue', 'line', 'm1', data=dk, flow=True,
              qe=lambda key=key: f'={P(key)}*(1+{V(key + "_g")})', ae=lambda key=key: f'={P(key)}*(1+{V(key + "_g")})',
              note=('Operating revenue by line (release Q&A table "operating revenue by operating segment"). Q4/26E: prior-year quarter × (1 + growth). '
                    '2027E+: prior year × (1 + scenario lever).') if key == first else None)
            S(key + '_g', '    y/y %', 'growth', 'pct', all=growth(key),
              qe=lambda key=key: f'={V(key + "_pre")}+{QEa("cal_g")}',
              ae=lambda lever=lever: '=' + CH(SC[lever][CTX.col.year]),
              note='Q4/26E: 9M 2026 y/y growth of the line + revenue-guidance calibration Δ (Group block). 2027E–2031E: scenario lever (Bull/Base/Bear table →).' if key == first else None)
            S(key + '_pre', '    Q4/26E growth before revenue calibration (9M 2026 y/y)', 'driver', 'pct',
              qe=lambda key=key: f'=IFERROR({ACT(key)}/{ACT0(key)}-1,0)')
        for t, tl, dk in legacy:
            S(f'{s}_{t}', f'  {tl}', 'line', 'm1', data=dk, flow=True)
        allk = [f'{s}_{t}' for t, *_ in types] + [f'{s}_{t}' for t, *_ in legacy]
        S(f'{s}_una', '  Revenue not allocated to the lines above (segment total − Σ lines; U.S. / international consumer-direct revenue of Q1–Q3/20 re-presented from GCS)',
          'line', 'm1', hist=lambda s=s, allk=allk: f'=IF(AND(ISNUMBER({V(s + "_rev")}),{"+".join(f"N({V(k)})" for k in allk)}<>0),ROUND({V(s + "_rev")}-({"+".join(f"N({V(k)})" for k in allk)}),1),"")',
          note='Zero except where the segment total was re-presented without the line detail (Q4-21 release, Q&A 4: Q1–Q3 2020).' if s == 'ws' else None)
        S(f'{s}_rev', f'  {title} — segment operating revenue', 'line_b', 'm1', data=f'sr_{s}', flow=True,
          fc=lambda types=types, s=s: '=' + '+'.join(V(f'{s}_{t}') for t, *_ in types),
          note='History: segment total as reported (re-presented where the company re-presented a full year: see basis notes, row 4). Forecast: Σ revenue lines.' if s == 'ws' else None)
        S(f'{s}_rev_g', '  Segment revenue y/y %', 'growth', 'pct', all=growth(f'{s}_rev'))
        S(f'{s}_mix', '  % of total operating revenue', 'pct', 'pct', all=ratio(f'{s}_rev', 'g_rev'))
        S(f'{s}_eb', f'  {title} — segment adjusted EBITDA', 'line', 'm1', data=f'se_{s}', flow=True,
          qe=lambda s=s: f'={V(s + "_rev")}*{V(s + "_m")}', ae=lambda s=s: f'={V(s + "_rev")}*{V(s + "_m")}',
          note=('Segment adjusted EBITDA (company measure, reconciliation of segment operating income to adjusted EBITDA; published from Q1/16, 2015 from the prior-year '
                'columns of the 2016 releases). Forecast = segment revenue × segment margin.') if s == 'ws' else None)
        S(f'{s}_m', '  Segment adjusted EBITDA margin %', 'pct', 'pct', all=ratio(f'{s}_eb', f'{s}_rev'),
          qe=lambda s=s: f'={V(s + "_m_pre")}+{QEa("cal_m")}', ae=lambda code=code: '=' + CH(SC[f'{code}_M'][CTX.col.year]),
          note='Q4/26E: margin before calibration + adjusted-EPS-guidance calibration Δ (Group block). 2027E+: scenario lever.' if s == 'ws' else None)
        S(f'{s}_m_pre', '  Q4/26E margin before EPS calibration (prior-year quarter + 9M 2026 y/y drift)', 'driver', 'pct',
          qe=lambda s=s: f'={P(s + "_m")}+IFERROR({ACT(s + "_eb")}/{ACT(s + "_rev")}-{ACT0(s + "_eb")}/{ACT0(s + "_rev")},0)')
        S(f'{s}_inc', '  Incremental segment adjusted EBITDA margin (Δ EBITDA / Δ revenue)', 'pct', 'pct', all=incr(f'{s}_eb', f'{s}_rev'))
        S(f'{s}_oi', f'  Memo: {title} segment operating income (GAAP)', 'memo', 'm1', data=f'so_{s}', flow=True)
        S(f'{s}_oim', '  Memo: segment operating margin %', 'pct', 'pct', hist=ratio(f'{s}_oi', f'{s}_rev'))
        S(f'{s}_da', '  Memo: segment depreciation and amortization', 'memo', 'm1', data=f'sd_{s}', flow=True)
        blank()
    S('lg_hdr', 'Former segments (history only): Global Consumer Solutions / Personal Solutions (folded into USIS and International in Q4/21) · North America Commercial Solutions (folded in mid-2014)',
      'block', note='LEGACY SEGMENTS — as reported until re-presented; kept so that the segment build sums to consolidated revenue in every period')
    S('gcs_rev', '  Global Consumer Solutions / (North America) Personal Solutions — operating revenue', 'line', 'm1', data='sr_gcs', flow=True)
    S('gcs_eb', '  Global Consumer Solutions — segment adjusted EBITDA', 'line', 'm1', data='se_gcs', flow=True)
    S('gcs_oi', '  Memo: Global Consumer Solutions / Personal Solutions — operating income', 'memo', 'm1', data='so_gcs', flow=True)
    S('nacs_rev', '  North America Commercial Solutions — operating revenue', 'line', 'm1', data='sr_nacs', flow=True)
    S('nacs_oi', '  Memo: North America Commercial Solutions — operating income', 'memo', 'm1', data='so_nacs', flow=True)
    blank()
    S('co_hdr', 'General corporate expense (shared technology, security, finance, legal and other costs not allocated to the segments)', 'block',
      note='CORPORATE — general corporate expense on the adjusted EBITDA basis (company reconciliation column "General Corporate Expense")')
    S('corp', '  General corporate expense — adjusted EBITDA basis', 'line', 'm1', data='se_corp', flow=True,
      qe=lambda: f'={P("corp")}*(1+{V("corp_g")})', ae=lambda: f'={V("is_rev")}*{V("corp_pct")}',
      note='Q4/26E: prior-year quarter × (1 + 9M 2026 y/y). 2027E+: % of operating revenue (input).')
    S('corp_g', '  General corporate expense y/y %', 'growth', 'pct', all=growth('corp'), qe=lambda: f'=IFERROR({ACT("corp")}/{ACT0("corp")}-1,0)')
    S('corp_pct', '  General corporate expense % of operating revenue', 'pct', 'pct', all=ratio('corp', 'is_rev'), ae_in=V0['corp_pct'],
      note='2025 −8.7%, 9M 2026 −8.1% (incentive compensation and the completion of the cloud technology transformation). Input.')
    S('corp_oi', '  Memo: general corporate expense (GAAP operating income basis)', 'memo', 'm1', data='so_corp', flow=True)
    blank()
    S('mx_hdr', 'Revenue mix and growth memo (outputs)', 'block', note='MIX — outputs; company-published growth rates as printed (whole percentages)')
    S('mx_lc', '  Memo: total revenue growth, local currency (company-published)', 'memo', 'pct', data='g_lc')
    S('mx_org', '  Memo: total revenue growth, organic local currency (company-published)', 'memo', 'pct', data='g_org')
    S('gc_ws', '  Contribution to total revenue growth — Workforce Solutions (pp)', 'growth', 'pct',
      all=lambda: (f'=IFERROR(({V("ws_rev")}-{P("ws_rev")})/{P("g_rev")},"")' if CTX.col.prior else None))
    S('gc_oth', '  Contribution to total revenue growth — USIS, International, former segments and acquisitions (pp)', 'growth', 'pct',
      all=lambda: (f'=IFERROR((({V("g_rev")}-{V("ws_rev")})-({P("g_rev")}-{P("ws_rev")}))/{P("g_rev")},"")' if CTX.col.prior else None))
    S('mx_ver', '  Verification Services % of total revenue', 'pct', 'pct', all=ratio('ws_ver', 'g_rev'))
    blank()

    # ------------------------------------------------------------------ future M&A lever
    S('m_hdr', 'Acquisitions (M&A lever — Círculo de Crédito, Mexico: $825m purchase price, ~$75m cash acquired, expected to close Q4/26; bolt-ons from 2027E)', 'block',
      note='M&A LEVER — acquired revenue = spend ÷ EV/sales; mid-year convention; Círculo de Crédito assumed to close at year-end 2026 (no 2026 revenue)')
    S('m_spend', '  Acquisition spend, net of cash acquired (USDm; 2026E = Círculo de Crédito; 2027E+ scenario)', 'line', 'm',
      e26=lambda: f'={PT("pt_acq")}', ae=lambda: f'=MAX(0,{CH(SC["MNA"][CTX.col.year])})', note=V0['mna_note'])
    S('m_mult', '  Purchase multiple — EV / sales (x)', 'driver', 'x2', e26_in=V0['m_mult26'], ae_in=V0['m_mult'], note=V0['m_mult_note'])
    S('m_acq_sales', '  Annualised revenue acquired in the year', 'line', 'm', e26=lambda: f'=IFERROR({V("m_spend")}/{V("m_mult")},0)',
      ae=lambda: f'=IFERROR({V("m_spend")}/{V("m_mult")},0)')
    S('m_g', '  Growth of acquired businesses after acquisition %', 'driver', 'pct', e26_in=0.0, ae_in=0.08)
    S('m_run', '  Run-rate revenue of businesses acquired (year end)', 'line', 'm', e26=lambda: f'={V("m_acq_sales")}',
      ae=lambda: f'={P("m_run")}*(1+{V("m_g")})+{V("m_acq_sales")}')
    S('m_rev', '  Revenue from acquisitions (not in the segment lines above)', 'line_b', 'm', e26_in=0.0,
      ae=lambda: f'={P("m_run")}*(1+{V("m_g")})+0.5*{V("m_acq_sales")}', note='Mid-year convention for deals of the year; Círculo de Crédito contributes a full year from 2027E.')
    S('m_m', '  Adjusted EBITDA margin of acquired businesses %', 'driver', 'pct', e26_in=0.0, ae_in=V0['m_margin'],
      note='Assumption: credit-bureau bolt-ons at about the International segment margin (28–30%); Círculo de Crédito financials are not disclosed.')
    S('m_eb', '  Adjusted EBITDA from acquisitions', 'line', 'm', e26_in=0.0, ae=lambda: f'={V("m_rev")}*{V("m_m")}')
    S('m_intp', '  Purchased intangibles % of spend', 'driver', 'pct', e26_in=V0['m_intp'], ae_in=V0['m_intp'],
      note='Boa Vista Serviços (Aug-2023): purchased intangibles $242.7m of $873.3m net assets acquired (28%), goodwill the balance. Input 30%.')
    S('m_life', '  Purchased-intangible amortization life (years)', 'driver', 'gen', e26_in=10, ae_in=10)
    S('m_cum', '  Cumulative purchased intangibles from the M&A lever (gross)', 'line', 'm', e26=lambda: f'={V("m_spend")}*{V("m_intp")}',
      ae=lambda: f'={P("m_cum")}+{V("m_spend")}*{V("m_intp")}')
    S('m_amort', '  Acquisition-related amortization of M&A-lever intangibles (excluded from adjusted results)', 'line', 'm', e26_in=0.0,
      ae=lambda: f'=IFERROR(({P("m_cum")}+0.5*{V("m_spend")}*{V("m_intp")})/{V("m_life")},0)')
    blank()

    # ------------------------------------------------------------------ group total & guidance calibration
    S('g_hdr', 'Group Total — operating revenue & adjusted EBITDA (segment build) → FY26 guidance calibration', 'block',
      note='GROUP TOTAL (CONSOLIDATED) — modelling logic')
    S('g_rev', 'Operating revenue (segment build)', 'total', 'm1',
      hist=lambda: f'=IF(ISNUMBER({V("ws_rev")}),{nsum(["ws_rev", "us_rev", "in_rev", "gcs_rev", "nacs_rev"])},{V("is_rev")})',
      fc=lambda: f'={V("ws_rev")}+{V("us_rev")}+{V("in_rev")}+N({V("m_rev")})',
      note='Σ segments (+ former segments in history; + acquisitions from 2027E).')
    S('g_rev_g', '  Operating revenue y/y %', 'growth', 'pct', all=growth('g_rev'))
    S('g_chk_rev', '  Check: segment build vs consolidated operating revenue (should be 0)', 'check', 'm1', all=lambda: tie(V('g_rev'), V('is_rev')))
    S('g_eb', 'Adjusted EBITDA (segment build)', 'total', 'm1',
      hist=lambda: f'=IF(ISNUMBER({V("ws_eb")}),{nsum(["ws_eb", "us_eb", "in_eb", "gcs_eb", "corp"])},"")',
      fc=lambda: f'={V("ws_eb")}+{V("us_eb")}+{V("in_eb")}+{V("corp")}+N({V("m_eb")})',
      note="Σ segment adjusted EBITDA + general corporate expense (+ acquisitions). Equifax's adjusted EBITDA (company definition); drives the GAAP P&L below.")
    S('g_ebm', '  Adjusted EBITDA margin %', 'pct', 'pct', all=ratio('g_eb', 'is_rev'))
    S('g_eb_g', '  Adjusted EBITDA y/y %', 'growth', 'pct', all=growth('g_eb'))
    S('g_chk_eb', '  Check: segment build vs adjusted EBITDA bridge (should be 0)', 'check', 'm1', all=lambda: tie(V('g_eb'), V('r_adj')))
    S('cal_guid', '  Memo: FY26 operating revenue guidance (scenario end-point, $m)', 'memo', 'm1', e26=lambda: '=' + CH(SC['out_rev']), note=V0['rev_guid_note'])
    S('cal_pre', '  Revenue before calibration (Q4/26E helper)', 'line', 'm1', qe=lambda: '=' + '+'.join(f'{P(k)}*(1+{V(k + "_pre")})' for k in LINES))
    S('cal_sens', '  Revenue sensitivity to +1.00 of growth (Q4/26E helper)', 'line', 'm1', qe=lambda: '=' + '+'.join(P(k) for k in LINES))
    S('cal_g', '  Guidance calibration: Δ y/y growth applied to all revenue lines (Q4/26E)', 'driver', 'pct',
      qe=lambda: f'=({V("cal_guid", E26)}-{ACT("g_rev")}-{V("cal_pre")})/{V("cal_sens")}',
      note='Solves the uniform growth shift (vs 9M 2026 y/y rates) so that FY26 operating revenue = the guidance end-point for the active scenario.')
    S('cal_rev_chk', '  Check: FY26 operating revenue vs guidance end-point (should be 0)', 'check', 'm1', e26=lambda: f'=ROUND({V("g_rev")}-{V("cal_guid")},1)')
    S('cal_eps', '  Memo: FY26 adjusted EPS guidance (scenario end-point, $)', 'eps_memo', 'ps', e26=lambda: '=' + CH(SC['out_eps']), note=V0['eps_guid_note'])
    S('cal_ni', '  Adjusted net income required (FY26E diluted shares × EPS guidance)', 'memo_calc', 'm1', e26=lambda: f'={V("cal_eps")}*{V("e_sh")}')
    S('cal_eb', '  Q4/26E adjusted EBITDA required ((NI − 9M actual) ÷ (1 − adjusted tax rate) + adjusted D&A + interest expense − interest income)', 'memo_calc', 'm1',
      e26=lambda: f'=({V("cal_ni")}-{ACT("e_adjni")})/(1-{QEc("e_rate")})+{QEc("d_adjda")}+{QEc("is_int")}-{QEc("is_intinc")}')
    S('cal_eb_pre', '  Adjusted EBITDA before margin calibration (Q4/26E helper)', 'line', 'm1',
      qe=lambda: '=' + '+'.join(f'{V(s + "_rev")}*{V(s + "_m_pre")}' for s in SEGK) + f'+{V("corp")}')
    S('cal_segrev', '  Segment revenue (Q4/26E helper)', 'line', 'm1', qe=lambda: '=' + '+'.join(V(s + '_rev') for s in SEGK))
    S('cal_m', '  Guidance calibration: Δ segment margin (Q4/26E)', 'driver', 'pct',
      qe=lambda: f'=({V("cal_eb", E26)}-{V("cal_eb_pre")})/{V("cal_segrev")}',
      note='Solves the uniform segment-margin shift so that FY26 adjusted EPS = the guidance end-point for the active scenario.')
    S('cal_eps_chk', '  Check: FY26 adjusted EPS vs guidance end-point (should be 0.00)', 'check', 'ps', e26=lambda: f'=ROUND({V("e_eps")}-{V("cal_eps")},2)')
    S('cal_ebg', '  Memo: FY26 adjusted EBITDA — February 2026 guidance midpoint ($m; information, not forced)', 'memo', 'm1', e26=lambda: f'={PT("pt_ebg")}')
    S('cal_ebg_d', '    Model FY26 adjusted EBITDA − February guidance midpoint', 'memo_calc', 'm1', e26=lambda: f'={V("g_eb")}-{V("cal_ebg")}')
    blank()

    # ------------------------------------------------------------------ cost drivers
    S('d_hdr', 'Cost drivers, D&A & adjusting items', 'block', note='COST DRIVERS — inputs that drive forecast cost lines (Q4/26E: point estimates; 2027E+: % of revenue or schedules)')
    S('d_cos', '  Cost of services % of operating revenue', 'pct', 'pct', all=ratio('is_cos', 'is_rev'),
      qe=lambda: f'=IFERROR({ACT("is_cos")}/{ACT("is_rev")},"")', ae_in=V0['cos_pct'],
      note='Q4/26E: 9M 2026 ratio. 2027E+ input. SG&A is implied: operating income (from the adjusted EBITDA build) fixes total operating expenses.')
    S('d_amort', '  Acquisition-related amortization of purchased intangibles (pre-tax; excluded from adjusted results)', 'line', 'm1', data='amort_pre', flow=True,
      qe=lambda: f'={PT("pt_amort")}', ae=lambda: f'={V("d_amort_sch")}+N({V("m_amort")})',
      note=('History: reconciliation of net income to adjusted EPS, pre-tax from Q2/16 (net of tax before, shown in the adjusted-EPS bridge only). Q4/26E: 10-Q schedule. '
            '2027E+: schedule of intangibles held at 30-Sep-2026 + M&A-lever amortization (Círculo de Crédito and bolt-ons).'))
    S('d_amort_sch', '  Amortization schedule — purchased intangibles held at 30-Sep-2026 (Q3-26 10-Q, input)', 'driver', 'm1', ae_in=V0['amort_sched'], note=V0['amort_note'])
    S('d_adjda', '  Adjusted D&A (depreciation and amortization excl. acquisition-related amortization)', 'line', 'm1', flow=True,
      hist=lambda: f'=IF(AND(ISNUMBER({V("is_da")}),ISNUMBER({V("d_amort")})),{V("is_da")}-{V("d_amort")},"")',
      qe=lambda: f'={PT("pt_adjda")}', ae=lambda: f'={V("is_rev")}*{V("d_adjda_pct")}',
      note='Depreciation of property and equipment and amortization of capitalized internal-use software (the cloud technology transformation). 2027E+: % of revenue.')
    S('d_adjda_pct', '  Adjusted D&A % of operating revenue', 'pct', 'pct', all=ratio('d_adjda', 'is_rev'), ae_in=V0['adjda_pct'],
      note='2025 7.7%, 9M 2026 7.6%; easing as capex falls below D&A after the technology transformation (assumption).')
    S('d_sbc', '  Stock-based compensation (cash-flow statement)', 'line', 'm1', data='cf_sbc', flow=True,
      qe=lambda: f'={P("d_sbc")}', ae=lambda: f'={V("is_rev")}*{V("d_sbc_pct")}',
      note='Q4/26E: prior-year quarter; 2027E+: % of revenue. Equifax does not adjust out stock-based compensation.')
    S('d_sbc_pct', '  Stock-based compensation % of operating revenue', 'pct', 'pct', all=ratio('d_sbc', 'is_rev'), ae_in=V0['sbc_pct'])
    S('d_oth', '  Other income, net excl. interest income — input', 'line', 'm1', qe=lambda: f'={PT("pt_oth")}-{PT("pt_intinc")}', ae_in=V0['oth'],
      note='Equity-method income, pension non-service items, foreign exchange. 2025 $2.1m, 9M 2026 $4.7m. Input (assumption).')
    S('d_items', '  Adjusting items in operating income excl. acquisition amortization (pre-tax; acquisition, integration, legal and other) — forecast input', 'line', 'm1',
      qe=lambda: f'={PT("pt_items")}', ae_in=V0['items'], note=V0['items_note'])
    blank()

    # ------------------------------------------------------------------ INCOME STATEMENT
    S('sec_is', 'CONSOLIDATED STATEMENT OF INCOME (US GAAP)', 'section',
      note='CONSOLIDATED IS — forecast logic (operating income = adjusted EBITDA − D&A − other income excl. interest income + noncontrolling interests − adjusting items; SG&A implied)')
    S('is_rev', 'Operating revenue', 'total', 'm1', data='rev', flow=True, fc=lambda: f'={V("g_rev")}', note='Forecast linked to the segment build.')
    S('is_cos', 'Cost of services (exclusive of depreciation and amortization)', 'line', 'm1', data='cos', flow=True, fc=lambda: f'={V("is_rev")}*{V("d_cos")}')
    S('is_sga', 'Selling, general and administrative expenses', 'line', 'm1', data='sga', flow=True, fc=lambda: f'={V("is_rev")}-{V("is_cos")}-{V("is_da")}-{V("is_oi")}',
      note='Forecast = revenue − cost of services − D&A − operating income (implied by the adjusted EBITDA build; includes the forecast adjusting items).')
    S('is_da', 'Depreciation and amortization', 'line', 'm1', data='da', flow=True, fc=lambda: f'={V("d_adjda")}+{V("d_amort")}')
    S('is_oi', 'Operating income', 'total', 'm1', flow=True,
      hist=lambda: f'=IF(ISNUMBER({V("is_cos")}),{V("is_rev")}-{V("is_cos")}-{V("is_sga")}-{V("is_da")},"")',
      fc=lambda: f'={V("g_eb")}-{V("is_da")}-({V("is_oth")}-{V("is_intinc")})+{V("is_nci")}-{V("d_items")}',
      note=('Forecast = adjusted EBITDA − D&A − other income excl. interest income + net income attributable to noncontrolling interests − adjusting items '
            '(the company\'s adjusted EBITDA starts from net income attributable to Equifax, so it is after noncontrolling interests and includes other income).'))
    S('is_oi_m', '  Operating margin %', 'pct', 'pct', all=ratio('is_oi', 'is_rev'))
    S('is_oi_chk', '  Check: operating income vs reported (should be 0; ±0.2 rounding)', 'check', 'm1', hist=lambda: tie(V('is_oi'), V('is_oi_pub')))
    S('is_oi_pub', '  Memo: operating income as reported', 'memo', 'm1', data='oi_rep', flow=True)
    S('is_int', 'Interest expense', 'line', 'm1', data='int', flow=True, qe=lambda: f'={PT("pt_int")}',
      ae=lambda: f'={P("ds_notes")}*{V("ds_r_notes")}+{P("ds_cp")}*{V("ds_r_cp")}+{V("ds_fees")}',
      note='Q4/26E point estimate. 2027E+ = rate × opening senior notes + rate × opening commercial paper + fees (no circularity).')
    S('is_oth', 'Other income (expense), net (incl. interest income)', 'line', 'm1', data='oth', flow=True, qe=lambda: f'={PT("pt_oth")}',
      ae=lambda: f'={V("d_oth")}+{V("is_intinc")}')
    S('is_ebt', 'Consolidated income before income taxes', 'line_b', 'm1', all=lambda: f'=IF(ISNUMBER({V("is_oi")}),{V("is_oi")}-{V("is_int")}+N({V("is_oth")}),"")')
    S('is_tax', 'Provision for income taxes', 'line', 'm1', data='tax', flow=True, fc=lambda: f'={V("is_ebt")}*{V("is_etr")}')
    S('is_etr', '  Effective tax rate', 'pct', 'pct', all=ratio('is_tax', 'is_ebt'), qe=lambda: f'={PT("pt_etr")}', ae_in=V0['etr'],
      note='2025 25.8%; 9M 2026 27.6%. Q4/26E point estimate; 2027E+ input (no tax-rate guidance in the filings).')
    S('is_cont', 'Consolidated income from continuing operations', 'line_b', 'm1', all=lambda: f'=IF(ISNUMBER({V("is_ebt")}),{V("is_ebt")}-{V("is_tax")},"")')
    S('is_disc', 'Discontinued operations, net of tax', 'line', 'm1', data='disc', flow=True, fc=lambda: '=0')
    S('is_nci', 'Less: net income attributable to noncontrolling interests (minority interests to 2008)', 'line', 'm1', data='nci', flow=True,
      qe=lambda: f'={PT("pt_nci")}', ae_in=V0['nci'])
    S('is_ni', 'Net income attributable to Equifax', 'total', 'm1', all=lambda: f'=IF(ISNUMBER({V("is_cont")}),{V("is_cont")}+N({V("is_disc")})-N({V("is_nci")}),"")')
    S('is_ni_chk', '  Check: net income vs reported (should be 0; ±0.2 rounding)', 'check', 'm1', hist=lambda: tie(V('is_ni'), V('is_ni_pub')))
    S('is_ni_pub', '  Memo: net income attributable to Equifax as reported', 'memo', 'm1', data='ni_rep', flow=True)
    S('is_intinc', '  Memo: interest income (inside other income; excluded from adjusted EBITDA)', 'memo', 'm1', data='intinc', flow=True,
      qe=lambda: f'={PT("pt_intinc")}', ae=lambda: f'={P("cf_end")}*{V("ds_r_cash")}',
      note='History (from 2016): interest expense (income statement) − "interest expense, net of interest income" (adjusted EBITDA reconciliation). Not published before 2016.')
    S('is_sbc', '  Memo: stock-based compensation', 'memo_calc', 'm1', all=lambda: f'={V("d_sbc")}')
    S('eps_hdr', '(Earnings per share — Equifax common stock)', 'sub', 'gen')
    S('sh_basic', '  Weighted-average basic shares (m)', 'line', 'm1', data='sh_basic', avg=True,
      qe=lambda: f'={B1("bs_shares")}-${E26}${R["bb_sh"]}*0.5+${E26}${R["bb_iss"]}*0.5',
      ae=lambda: f'=AVERAGE({V("bb_beg")},{V("bb_end")})',
      note='Q4/26E: shares outstanding at 30-Sep-2026 − Q4 buybacks (mid-quarter) + equity-plan issuance. 2027E+: average of beginning and ending shares.')
    S('sh_dil', '  Weighted-average diluted shares (m)', 'line', 'm1', data='sh_dil', avg=True,
      qe=lambda: f'={V("sh_basic")}+({Q3}{R["sh_dil"]}-{Q3}{R["sh_basic"]})', ae=lambda: f'={V("sh_basic")}+{V("ds_dil")}')
    S('eps_dil', 'EPS – diluted ($)', 'eps_total', 'ps', all=lambda: f'=IF(ISNUMBER({V("sh_dil")}),IFERROR({V("is_ni")}/{V("sh_dil")},""),"")',
      note='Net income attributable to Equifax / weighted diluted shares (±$0.01 vs reported).')
    S('eps_dil_g', '  EPS – diluted y/y %', 'growth', 'pct', all=growth('eps_dil'))
    S('eps_pub', '  Memo: EPS – diluted as reported ($)', 'eps_memo', 'ps', data='eps')
    S('eps_chk', '  Check: model vs reported diluted EPS (should be 0.00; ±0.01 rounding)', 'check', 'ps',
      hist=lambda: tie(V('eps_dil'), V('eps_pub'), 0.011, 2, '"n/p"'))
    S('dps', '  Dividends per common share ($)', 'line', 'ps', data='dps', flow=True, qe_in=V0['dps_q'],
      ae=lambda: f'={P("dps")}*(1+{V("dps_g")})', note='Quarterly dividend $0.56 from Q1/26 ($0.50 Q2–Q4/25; $0.39 2017–Q1/25). 2027E+: prior year × (1 + growth).')
    S('dps_g', '  Dividend per share growth %', 'driver', 'pct', all=growth('dps'), ae_in=V0['dps_g'])
    blank()

    # ------------------------------------------------------------------ RECON 1: net income -> EBITDA -> adjusted EBITDA
    S('sec_r1', 'RECONCILIATION: NET INCOME → EBITDA → ADJUSTED EBITDA (company definition, as published from Q1/16)', 'section',
      note=('ADJUSTED EBITDA — net income attributable to Equifax + income taxes + interest expense net of interest income + D&A + adjusting items '
            '(release reconciliation of net income to adjusted EBITDA; the items of each period are in the cell comments)'))
    S('r_ni', 'Net income attributable to Equifax (GAAP)', 'line_b', 'm1', all=lambda: f'={V("is_ni")}')
    S('r_disc', '  (−) Discontinued operations, net of tax', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("is_ni")}),-N({V("is_disc")}),"")')
    S('r_tax', '  (+) Income taxes', 'line', 'm1', all=lambda: f'={V("is_tax")}')
    S('r_int', '  (+) Interest expense, net of interest income', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("is_int")}),{V("is_int")}-N({V("is_intinc")}),"")',
      note='Interest income is published from 2016 only; before, interest expense is added back gross (model, flagged in the definition row).')
    S('r_da', '  (+) Depreciation and amortization', 'line', 'm1', all=lambda: f'={V("is_da")}')
    S('r_ebitda', '  = EBITDA', 'total', 'm1', all=lambda: f'=IF(AND(ISNUMBER({V("r_ni")}),ISNUMBER({V("r_da")})),{V("r_ni")}+{V("r_disc")}+{V("r_tax")}+{V("r_int")}+{V("r_da")},"")')
    S('r_items', '  (+) Adjusting items (pre-tax, as published in the adjusted EBITDA reconciliation)', 'line', 'm1', data='b_items', flow=True, labkey='b_labels',
      hist=lambda: f'=IF(ISNUMBER({V("r_adj_pub")}),{V("r_adj_pub")}-{V("r_ebitda")},IF(ISNUMBER({V("r_ebitda")}),0,""))', fc=lambda: f'={V("d_items")}',
      note=('History: Σ adjusting items of the release reconciliation (cell comment lists them). 2015: implied (published segment adjusted EBITDA − EBITDA). '
            '2006–2014: none — adjusted EBITDA was not published and EBITDA is shown unadjusted (flag).'))
    S('r_adj', '  = Adjusted EBITDA', 'total', 'm1', all=lambda: f'=IF(AND(ISNUMBER({V("r_ebitda")}),ISNUMBER({V("r_items")})),{V("r_ebitda")}+{V("r_items")},"")',
      note='Company definition. Headline profit measure: used for the consensus comparison, leverage (net debt / adjusted EBITDA) and EV / EBITDA.')
    S('r_adj_m', '  Adjusted EBITDA margin %', 'pct', 'pct', all=ratio('r_adj', 'is_rev'))
    S('r_adj_pub', '  Company-published adjusted EBITDA', 'memo', 'm1', data='ebitda_pub', flow=True)
    S('r_chk', '  Check: model vs company-published adjusted EBITDA (should be 0)', 'check', 'm1', hist=lambda: tie(V('r_adj'), V('r_adj_pub'), 0.25, 1, '"n/p"'))
    S('r_def', '  Definition / basis (company adjusted EBITDA definition in force)', 'text', 'gen',
      note='Basis changes are flagged in the column where they take effect (cell comment gives the detail).')
    S('r_adj_g', '  Adjusted EBITDA y/y %', 'growth', 'pct', all=growth('r_adj'))
    S('r_inc', '  Incremental adjusted EBITDA margin (Δ adjusted EBITDA / Δ revenue)', 'pct', 'pct', all=incr('r_adj', 'is_rev'))
    S('r_ebit_h', 'To adjusted EBITA less cash adjusting items (for NOPAT, ROIC and the DCF):', 'sub', 'gen')
    S('r_ddan', '  (−) Adjusted D&A (excl. acquisition-related amortization from 2016; total D&A before)', 'line', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("is_da")}),-IF(ISNUMBER({V("d_adjda")}),{V("d_adjda")},{V("is_da")}),"")')
    S('r_ebit', '  = Adjusted EBITA (adjusted EBITDA − adjusted D&A)', 'total', 'm1',
      all=lambda: f'=IF(AND(ISNUMBER({V("r_adj")}),ISNUMBER({V("r_ddan")})),{V("r_adj")}+{V("r_ddan")},"")',
      note=('Standard NOPAT basis: before acquisition-related amortization (pre-tax amounts published from Q2/16; before that total D&A is deducted — conservative, flagged), '
            'after depreciation, software amortization and stock-based compensation.'))
    S('r_ebit_m', '  Adjusted EBITA margin %', 'pct', 'pct', all=ratio('r_ebit', 'is_rev'))
    S('r_cash', '  Memo: adjusting items excl. acquisition amortization (cash costs adjusted out by the company; deducted in the DCF)', 'memo_calc', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("r_items")}),{V("r_items")},"")')
    blank()

    # ------------------------------------------------------------------ RECON 2: adjusted EPS
    S('sec_r3', 'RECONCILIATION: NET INCOME → ADJUSTED NET INCOME → ADJUSTED EPS (company definition)', 'section',
      note=('ADJUSTED EPS — net income attributable to Equifax (from continuing operations) + acquisition-related amortization + other adjusting items − tax impact. '
            'Items are net of tax to Q1/16 and pre-tax with a separate tax line from Q2/16 (cell comments list the company captions).'))
    S('e_ni', 'Net income attributable to Equifax (GAAP)', 'line_b', 'm1', all=lambda: f'={V("is_ni")}')
    S('e_disc', '  (−) Discontinued operations, net of tax', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("is_ni")}),-N({V("is_disc")}),"")')
    for c, lab in CATS:
        kw = dict(data=f'a_{c}', flow=True)
        if c == 'amort':
            kw.update(labkey='a_labels', fc=lambda: f'={V("d_amort")}')
        elif c == 'acq':
            kw.update(fc=lambda: f'={V("d_items")}')
        elif c == 'taximp':
            kw.update(fc=lambda: f'={V("e_adjni")}-{V("e_ni")}-{V("e_amort")}-{V("e_acq")}')
        else:
            kw.update(fc=lambda: '=0')
        S(f'e_{c}', f'  (+) {lab}' if c != 'taximp' else f'  (−) {lab}', 'line', 'm1', **kw)
    S('e_adjni', '  = Adjusted net income attributable to Equifax (model bridge)', 'total', 'm1', flow=True,
      hist=lambda: f'=IF(ISNUMBER({V("e_pubni")}),{V("e_ni")}+{V("e_disc")}+{nsum(["e_" + c for c, _ in CATS])},"")',
      fc=lambda: f'=({V("r_adj")}-{V("d_adjda")}-{V("is_int")}+{V("is_intinc")})*(1-{V("e_rate")})',
      note=('History: rebuilt from the published items. Forecast: (adjusted EBITDA − adjusted D&A − interest expense + interest income) × (1 − adjusted tax rate); '
            'the tax impact row is the balancing figure.'))
    S('e_pubni', '  Company-published adjusted net income', 'memo', 'm1', data='a_ni', flow=True)
    S('e_nichk', '  Check: model bridge vs company-published adjusted net income (should be 0)', 'check', 'm1', hist=lambda: tie(V('e_adjni'), V('e_pubni'), 0.25, 1, '"n/p"'))
    S('e_sh', '  Weighted-average diluted shares (m)', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("sh_dil")}),{V("sh_dil")},"")')
    S('e_eps', 'Adjusted EPS – diluted ($) (model bridge)', 'eps_total', 'ps', all=ratio('e_adjni', 'e_sh'))
    S('e_pub', '  Company-published adjusted EPS ($)', 'eps_memo', 'ps', data='a_eps')
    S('e_chk', '  Check: model vs company-published (should be 0.00; ±0.01 rounding)', 'check', 'ps', hist=lambda: tie(V('e_eps'), V('e_pub'), 0.011, 2, '"n/p"'))
    S('e_eps_g', '  Adjusted EPS y/y %', 'growth', 'pct', all=growth('e_eps'))
    S('e_adjebt', '  Adjusted pre-tax income attributable to Equifax (adjusted EBITDA − adjusted D&A − interest expense, net)', 'line', 'm1',
      all=lambda: f'=IF(AND(ISNUMBER({V("r_adj")}),ISNUMBER({V("d_adjda")})),{V("r_adj")}-{V("d_adjda")}-{V("is_int")}+N({V("is_intinc")}),"")')
    S('e_rate', '  Adjusted effective tax rate (1 − adjusted net income / adjusted pre-tax income)', 'pct', 'pct',
      hist=lambda: f'=IF(AND(ISNUMBER({V("e_adjni")}),ISNUMBER({V("e_adjebt")})),IFERROR(1-{V("e_adjni")}/{V("e_adjebt")},""),"")',
      qe=lambda: f'={PT("pt_arate")}', e26=lambda: f'=IFERROR(1-{V("e_adjni")}/{V("e_adjebt")},"")', ae_in=V0['arate'],
      note='9M 2026 26.3% (model definition; available from Q2/16 when pre-tax amortization is published). Q4/26E point estimate; 2027E+ input.')
    S('e_def', '  Definition / basis (company adjusted EPS definition)', 'text', 'gen')
    blank()

    # ------------------------------------------------------------------ MODEL vs CONSENSUS
    def arr(txt): return ('ARRAY', txt)
    PCODE, PTYPE, PREF = 'c_per', 'c_type', 'c_ref'
    S('sec_cons', 'MODEL vs. CONSENSUS — Bloomberg consensus mean vs this model (active scenario); Δ = model − consensus', 'section')
    S(PCODE, 'Bloomberg period — consolidated (BEST_FPERIOD_OVERRIDE)', 'c_hdr', 'gen', qe_in=f'{FYC}Q4', e26_in=f'{FYC}Y',
      ae_in={y: f'{y}Y' for y in range(FYC + 1, FYL + 1)}, textdata=True)
    S(PTYPE, 'Bloomberg Query Language (BQL) period type (Q = quarter, A = annual)', 'c_hdr', 'gen', fc=lambda: f'=IF(RIGHT({V(PCODE)},1)="Y","A","Q")', textdata=True)
    S(PREF, 'BQL period reference', 'c_hdr', 'gen', fc=lambda: f'=IF({V(PTYPE)}="A",LEFT({V(PCODE)},4)&"A",{V(PCODE)})', textdata=True)
    S('c_sec', 'Bloomberg security — consolidated', 'c_hdr', 'gen', note='EFX US Equity')
    blank()
    S('c_cons_h', 'Consolidated', 'c_sub', 'gen')
    def block(pfx, lab, model, field, nf, unit, margin=None, note=None):
        """model / consensus / Δ / Δ % (+ y/y view for revenue and EPS, margin view for profit)."""
        m, c = f'{pfx}_m', f'{pfx}_c'
        S(m, f'{lab} ({unit}) — model', 'c_line', nf, fc=lambda: f'={V(model)}')
        S(c, f'{lab} ({unit}) — consensus', 'c_line', nf,
          fc=lambda: arr(f'=IFERROR(_xll.BDP(${NOTE}${R["c_sec"]},"{field}","BEST_FPERIOD_OVERRIDE",{CTX.col.c}${R[PCODE]})*1,"n/a")'), note=note)
        S(f'{pfx}_d', '  Δ model − consensus', 'c_delta', nf, fc=lambda: f'=IF(AND(ISNUMBER({V(m)}),ISNUMBER({V(c)})),{V(m)}-{V(c)},"")')
        S(f'{pfx}_dp', '  Δ %', 'c_delta', 'pct', fc=lambda: f'=IF(AND(ISNUMBER({V(m)}),ISNUMBER({V(c)})),IF({V(c)}<>0,{V(m)}/{V(c)}-1,""),"")')
        if margin is None:
            S(f'{pfx}_gm', f'{lab} y/y % — model', 'c_line', 'pct', fc=lambda: f'=IF(AND(ISNUMBER({V(m)}),ISNUMBER({P(model)})),IF({P(model)}<>0,{V(m)}/{P(model)}-1,""),"")')
            def cg():
                prior = P(model) if CTX.col.kind in ('QE', 'E26') or CTX.col.year == FYC + 1 and False else P(c)
                if CTX.col.kind in ('QE', 'E26'): prior = P(model)
                return f'=IF(AND(ISNUMBER({V(c)}),ISNUMBER({prior})),IF({prior}<>0,{V(c)}/{prior}-1,""),"")'
            S(f'{pfx}_gc', f'{lab} y/y % — consensus', 'c_line', 'pct', fc=cg,
              note='Q4/26E and FY2026E vs the model\'s actuals for the prior-year period; FY2027+ vs prior-year consensus.' if pfx == 'c_rev' else None)
            S(f'{pfx}_gd', '  Δ (pp)', 'c_delta', 'pct', fc=lambda: f'=IF(AND(ISNUMBER({V(pfx + "_gm")}),ISNUMBER({V(pfx + "_gc")})),{V(pfx + "_gm")}-{V(pfx + "_gc")},"")')
        else:
            rm, rc = margin
            S(f'{pfx}_mm', f'{lab} margin % — model', 'c_line', 'pct', fc=lambda: f'=IF(AND(ISNUMBER({V(m)}),ISNUMBER({V(rm)})),IF({V(rm)}<>0,{V(m)}/{V(rm)},""),"")')
            S(f'{pfx}_mc', f'{lab} margin % — consensus', 'c_line', 'pct', fc=lambda: f'=IF(AND(ISNUMBER({V(c)}),ISNUMBER({V(rc)})),IF({V(rc)}<>0,{V(c)}/{V(rc)},""),"")')
            S(f'{pfx}_md', '  Δ (pp)', 'c_delta', 'pct', fc=lambda: f'=IF(AND(ISNUMBER({V(pfx + "_mm")}),ISNUMBER({V(pfx + "_mc")})),{V(pfx + "_mm")}-{V(pfx + "_mc")},"")')
    block('c_rev', 'Operating revenue', 'is_rev', 'BEST_SALES', 'm', '$m', note='Bloomberg BEST_SALES (consensus mean).')
    block('c_eb', 'Adjusted EBITDA', 'r_adj', 'BEST_EBITDA', 'm', '$m', margin=('c_rev_m', 'c_rev_c'),
          note=('Bloomberg BEST_EBITDA (consensus mean). Equifax guides revenue and adjusted EPS and reports adjusted EBITDA and its margin (total and by segment): '
                'adjusted EBITDA is the headline profit measure of this section, the Historical Valuation tab and the Comps tab.'))
    block('c_eps', 'Adjusted EPS — diluted', 'e_eps', 'BEST_EPS', 'ps', '$', note='Bloomberg BEST_EPS (consensus mean, adjusted basis).')
    for s, title, code, types, legacy in SEG:
        blank()
        S(f'cs_{s}_id', f'{title} — Bloomberg segment ID', 'c_seg', 'gen', note=MAN.get('bloomberg_segment_ids', {}).get(s, 'SEG_ID_PENDING Segment'))
        for part, lab, model, fld in (('r', 'operating revenue', f'{s}_rev', "sales_rev_turn(fpt=\"&{t}&\",fpr='\"&{r}&\"',fa_act_est_data=E)"),
                                      ('e', 'adjusted EBITDA', f'{s}_eb', "ebitda(fpt=\"&{t}&\",fpr='\"&{r}&\"',fa_act_est_data=E)")):
            m, c = f'cs_{s}_{part}m', f'cs_{s}_{part}c'
            S(m, f'  {title} — {lab} ($m) — model', 'c_line', 'm', fc=lambda model=model: f'={V(model)}')
            S(c, f'  {title} — {lab} ($m) — consensus', 'c_line', 'm',
              fc=lambda s=s, fld=fld: arr(f'=IFERROR(_xll.BQL(${NOTE}${R[f"cs_{s}_id"]},"' + fld.format(t=f'{CTX.col.c}${R[PTYPE]}', r=f'{CTX.col.c}${R[PREF]}') + '")/10^6,"n/a")'),
              note=('Segment profit field: BQL "ebitda" on the segment ID (segment adjusted EBITDA is the company\'s segment measure). Field and coverage to be confirmed in the '
                    'Bloomberg refresh; if Bloomberg carries no segment EBITDA consensus the row stays "n/a".') if (part == 'e' and s == 'ws') else None)
            S(f'cs_{s}_{part}d', '    Δ model − consensus', 'c_delta', 'm1', fc=lambda m=m, c=c: f'=IF(AND(ISNUMBER({V(m)}),ISNUMBER({V(c)})),{V(m)}-{V(c)},"")')
            S(f'cs_{s}_{part}p', '    Δ %', 'c_delta', 'pct', fc=lambda m=m, c=c: f'=IF(AND(ISNUMBER({V(m)}),ISNUMBER({V(c)})),IF({V(c)}<>0,{V(m)}/{V(c)}-1,""),"")')
        S(f'cs_{s}_mm', f'  {title} — adjusted EBITDA margin % — model', 'c_line', 'pct',
          fc=lambda s=s: f'=IF(AND(ISNUMBER({V(f"cs_{s}_em")}),ISNUMBER({V(f"cs_{s}_rm")})),IF({V(f"cs_{s}_rm")}<>0,{V(f"cs_{s}_em")}/{V(f"cs_{s}_rm")},""),"")')
        S(f'cs_{s}_mc', f'  {title} — adjusted EBITDA margin % — consensus', 'c_line', 'pct',
          fc=lambda s=s: f'=IF(AND(ISNUMBER({V(f"cs_{s}_ec")}),ISNUMBER({V(f"cs_{s}_rc")})),IF({V(f"cs_{s}_rc")}<>0,{V(f"cs_{s}_ec")}/{V(f"cs_{s}_rc")},""),"")')
        S(f'cs_{s}_md', '    Δ (pp)', 'c_delta', 'pct',
          fc=lambda s=s: f'=IF(AND(ISNUMBER({V(f"cs_{s}_mm")}),ISNUMBER({V(f"cs_{s}_mc")})),{V(f"cs_{s}_mm")}-{V(f"cs_{s}_mc")},"")')
    blank()

    # ------------------------------------------------------------------ growth & margins
    S('sec_gm', 'GROWTH & MARGINS', 'section', note='GROWTH & MARGINS (consolidated) — forecast outputs')
    S('gm_rev', '  Operating revenue y/y %', 'growth', 'pct', all=growth('is_rev'))
    S('gm_ws', '  Workforce Solutions revenue y/y %', 'growth', 'pct', all=growth('ws_rev'))
    S('gm_us', '  U.S. Information Solutions revenue y/y %', 'growth', 'pct', all=growth('us_rev'))
    S('gm_in', '  International revenue y/y %', 'growth', 'pct', all=growth('in_rev'))
    S('gm_ebitda', '  Adjusted EBITDA y/y %', 'growth', 'pct', all=growth('r_adj'))
    S('gm_ebita', '  Adjusted EBITA y/y %', 'growth', 'pct', all=growth('r_ebit'))
    S('gm_op', '  Operating income (GAAP) y/y %', 'growth', 'pct', all=growth('is_oi'))
    S('gm_ni', '  Net income y/y %', 'growth', 'pct', all=growth('is_ni'))
    S('gm_eps', '  Adjusted EPS y/y %', 'growth', 'pct', all=growth('e_eps'))
    S('gm_ebitda_m', '  Adjusted EBITDA margin %', 'pct', 'pct', all=ratio('r_adj', 'is_rev'))
    S('gm_inc', '  Incremental adjusted EBITDA margin (Δ adjusted EBITDA / Δ revenue)', 'pct', 'pct', all=incr('r_adj', 'is_rev'))
    S('gm_ebita_m', '  Adjusted EBITA margin %', 'pct', 'pct', all=ratio('r_ebit', 'is_rev'))
    S('gm_op_m', '  Operating margin (GAAP) %', 'pct', 'pct', all=ratio('is_oi', 'is_rev'))
    S('gm_net_m', '  Net margin %', 'pct', 'pct', all=ratio('is_ni', 'is_rev'))
    S('gm_cos', '  Cost of services % of revenue', 'pct', 'pct', all=ratio('is_cos', 'is_rev'))
    S('gm_sga', '  SG&A % of revenue', 'pct', 'pct', all=ratio('is_sga', 'is_rev'))
    S('gm_da', '  D&A % of revenue', 'pct', 'pct', all=ratio('is_da', 'is_rev'))
    blank()
