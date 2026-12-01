"""Row specification of the HXL Model sheet, part 1 (MLM template layout and process):
segment x market sales build (Composite Materials / Engineered Products x Commercial Aerospace / Defense, Space & Other) ->
adjusted segment operating income at the segment margin -> + adjusted corporate & other = adjusted operating income -> M&A lever
-> group total & FY26 guidance calibration -> cost drivers -> income statement -> GAAP-to-adjusted bridges -> growth & margins."""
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
def chk(a, b, tol=0.15, nd=1, np_='""'):
    return lambda: f'=IF(AND(ISNUMBER({V(a)}),ISNUMBER({V(b)})),IF(ABS({V(a)}-{V(b)})<={tol},0,ROUND({V(a)}-{V(b)},{nd})),{np_})'

SEG = [('cm', 'Composite Materials', 'CM', [('ca', 'Commercial Aerospace'), ('dso', 'Defense, Space & Other')]),
       ('ep', 'Engineered Products', 'EP', [('ca', 'Commercial Aerospace'), ('dso', 'Defense, Space & Other')])]
LINES = [f'{s}_{t}' for s, _, _, ts in SEG for t, _ in ts]
SEGK = [s for s, *_ in SEG]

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
    S('sec_seg', 'SEGMENT P&L — COMPOSITE MATERIALS · ENGINEERED PRODUCTS (sales by market × adjusted segment operating margin)', 'section',
      note='SEGMENT BUILD — modelling logic (sales by segment and market → segment sales → adjusted segment operating income at the segment margin → + adjusted corporate & other = adjusted operating income → GAAP P&L)')
    blank()
    descr = {'cm': 'Composite Materials (carbon fibers, woven reinforcements, prepregs and other fiber-reinforced matrix materials, structural adhesives, honeycomb, molding compounds, tooling materials)',
             'ep': 'Engineered Products (lightweight composite structures, engineered core and honeycomb, RF / EMI and microwave absorbing materials, machined and thermoplastic parts)'}
    for s, title, code, types in SEG:
        S(f'{s}_hdr', descr[s], 'block', note=f'{title.upper()} — modelling logic')
        for t, tl in types:
            key = f'{s}_{t}'
            S(key, f'  {tl} sales', 'line', 'm1', data=key, flow=True,
              qe=lambda key=key: f'={P(key)}*(1+{V(key + "_g")})', ae=lambda key=key: f'={P(key)}*(1+{V(key + "_g")})',
              note=('Net sales by segment and market (8-K Ex. 99.2, published each quarter). "Defense, Space & Other" = Space & Defense + Industrial before Q1/25 (legacy split in the memo rows). '
                    'Q4/26E: prior-year quarter × (1 + growth). 2027E+: prior year × (1 + scenario lever).') if key == 'cm_ca' else None)
            S(key + '_g', '    y/y %', 'growth', 'pct', all=growth(key),
              qe=lambda key=key: f'={V(key + "_pre")}+{QEa("cal_g")}',
              ae=lambda key=key, code=code, t=t: '=' + CH(SC[f'{code}_{t.upper()}'][CTX.col.year]),
              note='Q4/26E: 9M 2026 y/y growth of the line + sales-guidance calibration Δ (Group block). 2027E–2030E: scenario lever (Bull/Base/Bear table →).' if key == 'cm_ca' else None)
            S(key + '_pre', '    Q4/26E growth before sales calibration (9M 2026 y/y)', 'driver', 'pct',
              qe=lambda key=key: f'=IFERROR({ACT(key)}/{ACT0(key)}-1,0)')
        first = f'{s}_ca'
        S(f'{s}_rev', f'  {title} — net sales to external customers', 'line_b', 'm1',
          hist=lambda s=s, first=first: f'=IF(ISNUMBER({V(first)}),{V(s + "_ca")}+{V(s + "_dso")},{V(s + "_pub")})',
          fc=lambda s=s: f'={V(s + "_ca")}+{V(s + "_dso")}')
        S(f'{s}_rev_g', '  Segment sales y/y %', 'growth', 'pct', all=growth(f'{s}_rev'))
        S(f'{s}_mix', '  % of total net sales', 'pct', 'pct', all=ratio(f'{s}_rev', 'g_rev'))
        S(f'{s}_pub', f'  Memo: {title} net sales to external customers as reported (segment table)', 'memo', 'm1', data=f'sr_{s}', flow=True)
        S(f'{s}_chk', '  Check: markets vs segment net sales (should be 0)', 'check', 'm1', hist=chk(f'{s}_rev', f'{s}_pub'))
        S(f'{s}_oi', f'  {title} adjusted operating income (segment operating income + other operating expense)', 'line', 'm1', data=f'sa_{s}', flow=True,
          qe=lambda s=s: f'={V(s + "_rev")}*{V(s + "_m")}', ae=lambda s=s: f'={V(s + "_rev")}*{V(s + "_m")}',
          note=('Segment operating income as reported + the segment\'s other operating expense (and business consolidation & restructuring expenses to 2009), both from the release segment table. '
                'Forecast = external segment sales × adjusted segment margin.') if s == 'cm' else None)
        S(f'{s}_m', '  Adjusted segment operating margin % (on external sales)', 'pct', 'pct', all=ratio(f'{s}_oi', f'{s}_rev'),
          qe=lambda s=s: f'={V(s + "_m_pre")}+{QEa("cal_m")}', ae=lambda s=s, code=code: '=' + CH(SC[f'{code}_M'][CTX.col.year]),
          note=('Margin on sales to external customers (Hexcel\'s own "% operating margin" is on total sales incl. intersegment sales and before the adjustment). '
                'Q4/26E: 9M 2026 margin + adjusted-EPS-guidance calibration Δ (Group block). 2027E+: scenario lever.') if s == 'cm' else None)
        S(f'{s}_m_pre', '  Q4/26E margin before EPS calibration (9M 2026 actual margin)', 'driver', 'pct',
          qe=lambda s=s: f'=IFERROR({ACT(s + "_oi")}/{ACT(s + "_rev")},0)')
        S(f'{s}_inc', '  Incremental adjusted segment margin (Δ operating income / Δ sales)', 'pct', 'pct', all=incr(f'{s}_oi', f'{s}_rev'))
        S(f'{s}_gaap', f'  Memo: {title} segment operating income as reported (GAAP)', 'memo', 'm1', data=f'so_{s}', flow=True)
        S(f'{s}_sx', f'  Memo: {title} other operating expense (incl. restructuring) inside segment operating income', 'memo', 'm1', data=f'sx_{s}', flow=True)
        S(f'{s}_leg_h', '  Legacy market split (as reported to Q4/24; merged into "Defense, Space & Other" from Q1/25):', 'sub', 'gen')
        S(f'{s}_sd', '    Space & Defense', 'memo', 'm1', data=f'{s}_sd', flow=True)
        S(f'{s}_ind', '    Industrial', 'memo', 'm1', data=f'{s}_ind', flow=True)
        S(f'{s}_leg_chk', '    Check: Space & Defense + Industrial vs Defense, Space & Other (should be 0)', 'check', 'm1',
          hist=lambda s=s: f'=IF(ISNUMBER({V(s + "_sd")}),IF(ABS({V(s + "_sd")}+{V(s + "_ind")}-{V(s + "_dso")})<=0.15,0,ROUND({V(s + "_sd")}+{V(s + "_ind")}-{V(s + "_dso")},1)),"")')
        blank()
    S('co_hdr', 'Corporate & Other (corporate expenses are not allocated to the operating segments)', 'block',
      note='CORPORATE — unallocated corporate expenses; adjusting items not recorded in the segments sit here')
    S('co_gaap', '  Corporate & Other operating loss, as reported', 'line', 'm1', data='so_corp', flow=True, fc=lambda: f'={V("corp")}-{V("o_tot")}',
      note='Forecast: adjusted corporate & other − adjusting items (forecast items are booked in corporate).')
    S('corp', '  Adjusted corporate & other (model: adjusted operating income − adjusted segment operating income)', 'line', 'm1', data='sa_corp', flow=True,
      qe=lambda: f'={ACT("corp")}/3', ae=lambda: f'={V("is_rev")}*{V("corp_pct")}',
      note=('Equals company adjusted operating income − Σ adjusted segment operating income; equals reported corporate & other + corporate other operating expense, and also carries '
            'adjusting items not shown by segment (FY2006: environmental and secondary-offering costs). Q4/26E: average of Q1–Q3/26 (Q4/25 was distorted by year-end items). 2027E+: % of net sales.'))
    S('corp_g', '  Adjusted corporate & other y/y %', 'growth', 'pct', all=growth('corp'))
    S('corp_pct', '  Adjusted corporate & other % of net sales', 'pct', 'pct', all=ratio('corp', 'is_rev'), ae_in=V0['corp_pct'])
    blank()
    S('mx_hdr', 'Net sales by market (consolidated; Table A of the releases) and constant-currency growth', 'block',
      note='MARKETS — outputs of the segment build; constant-currency growth and FX effect as published by Hexcel (history only)')
    S('mk_ca', '  Commercial Aerospace', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("cm_ca")}),{V("cm_ca")}+{V("ep_ca")},"")')
    S('mk_dso', '  Defense, Space & Other (Space & Defense + Industrial to Q4/24)', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("cm_dso")}),{V("cm_dso")}+{V("ep_dso")},"")')
    S('mk_ca_p', '  Commercial Aerospace % of total sales', 'pct', 'pct', all=lambda: f'=IF(ISNUMBER({V("mk_ca")}),IFERROR({V("mk_ca")}/{V("g_rev")},""),"")')
    S('mk_ca_g', '  Commercial Aerospace y/y %', 'growth', 'pct', all=growth('mk_ca'))
    S('mk_dso_g', '  Defense, Space & Other y/y %', 'growth', 'pct', all=growth('mk_dso'))
    S('mk_ca_pub', '  Memo: Commercial Aerospace as reported (Table A)', 'memo', 'm1', data='mk_ca', flow=True)
    S('mk_dso_pub', '  Memo: Defense, Space & Other as reported (Table A; Space & Defense + Industrial to Q4/24)', 'memo', 'm1', data='mk_dso', flow=True)
    S('mk_chk', '  Check: segment × market build vs Table A markets (should be 0; ±0.2 rounding)', 'check', 'm1',
      hist=lambda: f'=IF(AND(ISNUMBER({V("mk_ca")}),ISNUMBER({V("mk_ca_pub")})),IF(ABS({V("mk_ca")}-{V("mk_ca_pub")})+ABS({V("mk_dso")}-{V("mk_dso_pub")})<=0.25,0,ROUND({V("mk_ca")}-{V("mk_ca_pub")},1)),"")')
    S('mk_ca_cc', '  Commercial Aerospace — constant-currency growth % (company)', 'memo', 'pct', data='mk_ca_cc')
    S('mk_sd_cc', '  Space & Defense — constant-currency growth % (company, to Q4/24)', 'memo', 'pct', data='mk_sd_cc')
    S('mk_ind_cc', '  Industrial — constant-currency growth % (company, to Q4/24)', 'memo', 'pct', data='mk_ind_cc')
    S('mk_dso_cc', '  Defense, Space & Other — constant-currency growth % (company, from Q1/25)', 'memo', 'pct', data='mk_dso_cc')
    S('mk_tot_cc', '  Total net sales — constant-currency growth % (company)', 'memo', 'pct', data='mk_tot_cc')
    S('mk_fx', '  FX effect on net sales vs prior-year period (company estimate, USDm)', 'memo', 'm1', data='mk_tot_fx', flow=True,
      note='Company: "FX effect is the estimated impact on as-reported net sales due to changes in foreign currency exchange rates" (prior-year sales restated at current rates − as reported). Forecast growth levers are in reported USD (FX held at current rates).')
    S('gc_cm', '  Contribution to total sales growth — Composite Materials (pp)', 'growth', 'pct',
      all=lambda: (f'=IFERROR(({V("cm_rev")}-{P("cm_rev")})/{P("g_rev")},"")' if CTX.col.prior else None))
    S('gc_ep', '  Contribution to total sales growth — Engineered Products (pp)', 'growth', 'pct',
      all=lambda: (f'=IFERROR(({V("ep_rev")}-{P("ep_rev")})/{P("g_rev")},"")' if CTX.col.prior else None))
    blank()

    # ------------------------------------------------------------------ future M&A lever
    S('m_hdr', 'Future acquisitions (M&A lever — bolt-ons, unallocated; deals closed from 2027E)', 'block',
      note='M&A LEVER — acquired revenue = spend ÷ EV/sales; mid-year convention')
    S('m_spend', '  Acquisition spend (USDm, scenario)', 'line', 'm', e26_in=0.0, ae=lambda: f'=MAX(0,{CH(SC["MNA"][CTX.col.year])})', note=V0['mna_note'])
    S('m_mult', '  Purchase multiple — EV / sales (x)', 'driver', 'x2', ae_in=2.5, e26_in=0.0,
      note='ARC Technologies (Jan-2019) ~$160m; no acquisitions since. 2.5x input (assumption).')
    S('m_acq_sales', '  Annualised revenue acquired in the year', 'line', 'm', e26_in=0.0, ae=lambda: f'=IFERROR({V("m_spend")}/{V("m_mult")},0)')
    S('m_g', '  Growth of acquired businesses after acquisition %', 'driver', 'pct', e26_in=0.0, ae_in=0.05)
    S('m_run', '  Run-rate revenue of businesses acquired (year end)', 'line', 'm', e26_in=0.0, ae=lambda: f'={P("m_run")}*(1+{V("m_g")})+{V("m_acq_sales")}')
    S('m_rev', '  Revenue from future acquisitions', 'line_b', 'm', e26_in=0.0, ae=lambda: f'={P("m_run")}*(1+{V("m_g")})+0.5*{V("m_acq_sales")}',
      note='Mid-year convention.')
    S('m_m', '  Operating margin of acquired businesses (after amortization) %', 'driver', 'pct', e26_in=0.0, ae_in=0.14)
    S('m_oi', '  Operating income from future acquisitions', 'line', 'm', e26_in=0.0, ae=lambda: f'={V("m_rev")}*{V("m_m")}')
    S('m_ppe', '  PP&E % of spend', 'driver', 'pct', e26_in=0.0, ae_in=0.15)
    S('m_intp', '  Acquired goodwill & intangibles % of spend', 'driver', 'pct', e26_in=0.0, ae_in=0.75, note='Remainder = net working capital. Assumption.')
    blank()

    # ------------------------------------------------------------------ group total & guidance calibration
    S('g_hdr', 'Group Total — net sales & adjusted operating income (segment build) → FY26 guidance calibration', 'block',
      note='GROUP TOTAL (CONSOLIDATED) — modelling logic')
    S('g_rev', 'Net sales (segment build)', 'total', 'm1',
      hist=lambda: f'=IF(ISNUMBER({V("cm_rev")}),{V("cm_rev")}+{V("ep_rev")},{V("is_rev")})',
      fc=lambda: f'={V("cm_rev")}+{V("ep_rev")}+N({V("m_rev")})', note='Σ segment sales to external customers (+ future acquisitions from 2027E).')
    S('g_rev_g', '  Net sales y/y %', 'growth', 'pct', all=growth('g_rev'))
    S('g_chk_rev', '  Check: segment build vs consolidated net sales (should be 0)', 'check', 'm1', all=chk('g_rev', 'is_rev'))
    S('g_adj', 'Adjusted operating income (segment build)', 'total', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("cm_oi")}),{V("cm_oi")}+{V("ep_oi")}+{V("corp")}+N({V("m_oi")}),"")',
      note="Σ adjusted segment operating income + adjusted corporate & other (+ future acquisitions). Hexcel's adjusted (non-GAAP) operating income; drives the GAAP P&L below.")
    S('g_adjm', '  Adjusted operating margin %', 'pct', 'pct', all=ratio('g_adj', 'is_rev'))
    S('g_adj_g', '  Adjusted operating income y/y %', 'growth', 'pct', all=growth('g_adj'))
    S('g_chk_adj', '  Check: segment build vs adjusted operating income bridge (should be 0)', 'check', 'm1', all=chk('g_adj', 'o_adj'))
    S('cal_guid', '  Memo: FY26 net sales guidance (scenario end-point, USDm)', 'memo', 'm1', e26=lambda: '=' + CH(SC['out_rev']), note=V0['rev_guid_note'])
    S('cal_pre', '  Net sales before calibration (Q4/26E helper)', 'line', 'm1', qe=lambda: '=' + '+'.join(f'{P(k)}*(1+{V(k + "_pre")})' for k in LINES))
    S('cal_sens', '  Net sales sensitivity to +1.00 of growth (Q4/26E helper)', 'line', 'm1', qe=lambda: '=' + '+'.join(P(k) for k in LINES))
    S('cal_g', '  Guidance calibration: Δ y/y growth applied to all segment × market lines (Q4/26E)', 'driver', 'pct',
      qe=lambda: f'=({V("cal_guid", E26)}-{ACT("g_rev")}-{V("cal_pre")})/{V("cal_sens")}',
      note='Solves the uniform growth shift (vs 9M 2026 y/y rates) so that FY26 net sales = the guidance end-point for the active scenario (closed form; no goal-seek).')
    S('cal_rev_chk', '  Check: FY26 net sales vs guidance end-point (should be 0)', 'check', 'm1', e26=lambda: f'=ROUND({V("g_rev")}-{V("cal_guid")},1)')
    S('cal_eps', '  Memo: FY26 adjusted diluted EPS guidance (scenario end-point, $)', 'eps_memo', 'ps', e26=lambda: '=' + CH(SC['out_eps']), note=V0['eps_guid_note'])
    S('cal_ni', '  Adjusted net income required (FY26E diluted shares × EPS guidance)', 'memo_calc', 'm1', e26=lambda: f'={V("cal_eps")}*{V("e_sh")}')
    S('cal_oi', '  Q4/26E adjusted operating income required ((NI − 9M actual) ÷ (1 − Q4 tax rate) + Q4 net interest expense)', 'memo_calc', 'm1',
      e26=lambda: f'=({V("cal_ni")}-{ACT("e_adjni")})/(1-{PT("pt_etr")})+{QEc("is_int")}+{QEc("is_nonop")}')
    S('cal_oi_pre', '  Adjusted operating income before margin calibration (Q4/26E helper)', 'line', 'm1',
      qe=lambda: '=' + '+'.join(f'{V(s + "_rev")}*{V(s + "_m_pre")}' for s in SEGK) + f'+{V("corp")}')
    S('cal_segrev', '  Segment sales (Q4/26E helper)', 'line', 'm1', qe=lambda: '=' + '+'.join(V(s + '_rev') for s in SEGK))
    S('cal_m', '  Guidance calibration: Δ adjusted segment margin (Q4/26E)', 'driver', 'pct',
      qe=lambda: f'=({V("cal_oi", E26)}-{V("cal_oi_pre")})/{V("cal_segrev")}',
      note='Solves the uniform segment-margin shift so that FY26 adjusted diluted EPS = the guidance end-point for the active scenario.')
    S('cal_eps_chk', '  Check: FY26 adjusted EPS vs guidance end-point (should be 0.00)', 'check', 'ps', e26=lambda: f'=ROUND({V("e_eps")}-{V("cal_eps")},2)')
    S('cal_fcf', '  Memo: FY26 free cash flow guidance — greater than (USDm; information, not forced)', 'memo', 'm1', e26=lambda: f'={PT("pt_fcf")}')
    S('cal_fcf_d', '  Model FY26 free cash flow − guidance floor (information)', 'memo_calc', 'm1', e26=lambda: f'={V("fcf")}-{V("cal_fcf")}')
    S('cal_cx', '  Memo: FY26 capital expenditures guidance — less than (USDm; information)', 'memo', 'm1', e26=lambda: f'={PT("pt_capex_g")}')
    S('cal_cx_d', '  Model FY26 capital expenditures − guidance ceiling (information)', 'memo_calc', 'm1', e26=lambda: f'=-{V("cf_capex")}-{V("cal_cx")}')
    blank()

    # ------------------------------------------------------------------ cost drivers
    S('d_hdr', 'Cost drivers, D&A & adjusting items', 'block', note='COST DRIVERS — inputs that drive forecast cost lines (Q4/26E: point estimates; 2027E+: % of sales)')
    S('d_dda', '  Depreciation & amortization (total; cash-flow statement)', 'line', 'm1', data='d_dda', flow=True,
      qe=lambda: f'={PT("pt_dda")}', ae=lambda: f'={V("is_rev")}*{V("d_dda_pct")}',
      note='Release cash-flow statements (year to date; quarters derived). Hexcel does not adjust out amortization of intangibles (small). Q4/26E point estimate; 2027E+: % of net sales.')
    S('d_dda_pct', '  D&A % of net sales', 'pct', 'pct', all=ratio('d_dda', 'is_rev'), ae_in=V0['dda_pct'],
      note='Capacity for the commercial-aerospace ramp is largely installed (2015–19 capex); D&A grows slowly, so the ratio falls as sales recover. Input (assumption).')
    S('d_sga', '  SG&A % of net sales', 'pct', 'pct', all=ratio('is_sga', 'is_rev'),
      qe=lambda: f'={P("d_sga")}+IFERROR({ACT("is_sga")}/{ACT("is_rev")}-{ACT0("is_sga")}/{ACT0("is_rev")},0)', ae_in=V0['sga_pct'],
      note='Q4/26E: prior-year quarter ratio + 9M 2026 y/y drift; 2027E+ input. Gross margin is implied: operating income (from the adjusted build) + operating costs.')
    S('d_rd', '  R&D (research & technology) % of net sales', 'pct', 'pct', all=ratio('is_rd', 'is_rev'), qe=lambda: f'=IFERROR({ACT("is_rd")}/{ACT("is_rev")},"")', ae_in=V0['rd_pct'])
    S('d_sbc', '  Stock-based compensation (cash-flow statement)', 'line', 'm1', data='cf_sbc', flow=True,
      qe=lambda: f'={P("d_sbc")}*(1+IFERROR({ACT("d_sbc")}/{ACT0("d_sbc")}-1,0))', ae=lambda: f'={V("is_rev")}*{V("d_sbc_pct")}',
      note='Q4/26E: prior-year quarter × 9M 2026 y/y; 2027E+: % of net sales. Expensed inside adjusted operating income (not adjusted out).')
    S('d_sbc_pct', '  Stock-based compensation % of net sales', 'pct', 'pct', all=ratio('d_sbc', 'is_rev'), ae_in=V0['sbc_pct'])
    S('d_adj_h', '  Adjusting items (pre-tax, adjusted out by the company; forecast inputs):', 'sub', 'gen')
    S('d_oop', '  Other operating expense (income) and other operating items excluded by the company', 'line', 'm1', data='oa_op', flow=True, labkey='oa_op_lab',
      qe=lambda: f'={PT("pt_restr")}', ae_in=V0['ae_restr'],
      note=('Equals company adjusted operating income − GAAP operating income (restructuring, impairments, pension settlements, insurance / legal settlements, gains on sales, merger costs; '
            'the company wording for each period is in the cell comment). Forecast: nil unless announced (input).'))
    blank()

    # ------------------------------------------------------------------ INCOME STATEMENT
    S('sec_is', 'CONSOLIDATED STATEMENT OF OPERATIONS (US GAAP)', 'section',
      note='CONSOLIDATED IS — forecast logic (operating income = adjusted operating income − adjusting items; gross margin implied)')
    S('is_rev', 'Net sales', 'total', 'm1', data='rev', flow=True, fc=lambda: f'={V("g_rev")}', note='Forecast linked to the segment build.')
    S('is_cogs', 'Cost of sales', 'line', 'm1', data='cogs', flow=True, fc=lambda: f'={V("is_rev")}-{V("is_gp")}')
    S('is_gp', 'Gross margin', 'line_b', 'm1', data='gp', flow=True,
      fc=lambda: f'={V("is_op")}+{V("is_sga")}+{V("is_rd")}+{V("is_othop")}',
      note='Forecast = operating income + operating costs (implied by the adjusted operating income build).')
    S('is_gm', '  Gross margin %', 'pct', 'pct', all=ratio('is_gp', 'is_rev'))
    S('is_sga', 'Selling, general & administrative expenses', 'line', 'm1', data='sga', flow=True, fc=lambda: f'={V("is_rev")}*{V("d_sga")}')
    S('is_rd', 'Research & development (technology) expenses', 'line', 'm1', data='rd', flow=True, fc=lambda: f'={V("is_rev")}*{V("d_rd")}')
    S('is_othop', 'Other operating expense (income), incl. business consolidation & restructuring expenses to 2009', 'line', 'm1', data='othop', flow=True, fc=lambda: f'={V("d_oop")}')
    S('is_op', 'Operating income', 'total', 'm1', data='op', flow=True, fc=lambda: f'={V("g_adj")}-{V("o_tot")}',
      note='Forecast = adjusted operating income − adjusting items.')
    S('is_op_chk', '  Check: gross margin − operating costs vs operating income (should be 0)', 'check', 'm1',
      hist=lambda: f'=IF(ISNUMBER({V("is_gp")}),IF(ABS({V("is_gp")}-{V("is_sga")}-{V("is_rd")}-{V("is_othop")}-{V("is_op")})<=0.15,0,ROUND({V("is_gp")}-{V("is_sga")}-{V("is_rd")}-{V("is_othop")}-{V("is_op")},1)),"")')
    S('is_op_m', '  Operating margin %', 'pct', 'pct', all=ratio('is_op', 'is_rev'))
    S('is_int', 'Interest expense, net', 'line', 'm1', data='int_exp', flow=True, qe=lambda: f'={PT("pt_int")}',
      ae=lambda: f'={P("ds_notes")}*{V("ds_r_notes")}+{P("ds_rev")}*{V("ds_r_rev")}+{V("ds_fees")}-{P("cf_end")}*{V("ds_r_cash")}',
      note='Reported net of interest income. Q4/26E point estimate. 2027E+ = rate × opening senior notes + rate × opening credit facility + fees − yield × opening cash (no circularity).')
    S('is_nonop', 'Non-operating / other expense (income), net', 'line', 'm1', data='nonop', flow=True, labkey='nonop_lab', fc=lambda: '=0',
      note='Debt-extinguishment costs, pension settlements (2023: $71.6m, mainly the UK pension buy-out charge), gains on sales of investments and similar items as presented below operating income. Forecast nil.')
    S('is_ebt', 'Income before income taxes', 'line_b', 'm1', all=lambda: f'=IF(ISNUMBER({V("is_op")}),{V("is_op")}-{V("is_int")}-{V("is_nonop")},"")')
    S('is_tax', 'Income tax expense (benefit)', 'line', 'm1', data='tax', flow=True, fc=lambda: f'={V("is_ebt")}*{V("is_etr")}')
    S('is_etr', '  Effective tax rate', 'pct', 'pct', all=ratio('is_tax', 'is_ebt'), qe=lambda: f'={PT("pt_etr")}', ae_in=V0['etr'],
      note='Q4/26E: point estimate (assumption; Hexcel gives no tax-rate guidance in the release). 2027E+: input (assumption).')
    S('is_eq', 'Equity in earnings of affiliated companies (and gains on sales of affiliates 2006–07)', 'line', 'm1', data='eq', flow=True, fc=lambda: '=0')
    S('is_disc', 'Discontinued operations, net of tax (2006–07 divestitures)', 'line', 'm1', data='disc', flow=True, fc=lambda: '=0')
    S('is_ni', 'Net income', 'total', 'm1', all=lambda: f'=IF(ISNUMBER({V("is_ebt")}),{V("is_ebt")}-{V("is_tax")}+{V("is_eq")}+{V("is_disc")},"")')
    S('is_ni_chk', '  Check: net income vs reported (should be 0; ±0.1 rounding)', 'check', 'm1', hist=chk('is_ni', 'is_ni_pub'))
    S('is_ni_pub', '  Memo: net income as reported', 'memo', 'm1', data='ni', flow=True)
    S('is_dda', '  Memo: depreciation & amortization (total)', 'memo_calc', 'm1', all=lambda: f'={V("d_dda")}')
    S('is_sbc', '  Memo: stock-based compensation', 'memo_calc', 'm1', all=lambda: f'={V("d_sbc")}')
    S('eps_hdr', '(Earnings per share — Hexcel common stock)', 'sub', 'gen')
    S('sh_basic', '  Weighted-average basic shares (m)', 'line', 'm1', data='sh_b', avg=True,
      qe=lambda: f'={B1("bs_shares")}-${E26}${R["bb_sh"]}*0.5+${E26}${R["bb_iss"]}*0.5',
      ae=lambda: f'=AVERAGE({V("bb_beg")},{V("bb_end")})',
      note='Q4/26E: shares outstanding at 30-Sep-2026 − Q4 buybacks (mid-quarter) + stock-plan issuance. 2027E+: average of beginning and ending shares.')
    S('sh_dil', '  Weighted-average diluted shares (m)', 'line', 'm1', data='sh_d', avg=True,
      qe=lambda: f'={V("sh_basic")}+({Q3}{R["sh_dil"]}-{Q3}{R["sh_basic"]})', ae=lambda: f'={V("sh_basic")}+{V("ds_dil")}')
    S('eps_dil', 'EPS – diluted ($)', 'eps_total', 'ps', all=lambda: f'=IF(ISNUMBER({V("sh_dil")}),IFERROR({V("is_ni")}/{V("sh_dil")},""),"")',
      note='Net income / weighted diluted shares (±$0.01 vs reported).')
    S('eps_dil_g', '  EPS – diluted y/y %', 'growth', 'pct', all=growth('eps_dil'))
    S('eps_pub', '  Memo: EPS – diluted as reported ($)', 'eps_memo', 'ps', data='eps_d')
    S('eps_chk', '  Check: model vs reported diluted EPS (should be 0.00; ±0.01 rounding)', 'check', 'ps', hist=chk('eps_dil', 'eps_pub', 0.0101, 2, '"n/p"'))
    S('dps', '  Cash dividends paid per share ($; cash dividends paid ÷ weighted basic shares — computed)', 'line', 'ps', data='dps', flow=True, qe_in=V0['dps_q'],
      ae=lambda: f'={P("dps")}*(1+{V("dps_g")})', note=MAN['dividend'] + ' History computed from the cash-flow statement (the releases do not tabulate dividends per share). 2027E+: prior year × (1 + growth).')
    S('dps_g', '  Dividend per share growth %', 'driver', 'pct', all=growth('dps'), ae_in=V0['dps_g'])
    blank()

    # ------------------------------------------------------------------ RECON 1
    S('sec_r1', 'RECONCILIATION: OPERATING INCOME → ADJUSTED (NON-GAAP) OPERATING INCOME (company definition, as published)', 'section',
      note='ADJUSTED OPERATING INCOME — per the release reconciliations (Table C / F); the company wording of each period\'s items is in the cell comments of the cost-driver row')
    S('o_op', 'Operating income (GAAP)', 'line_b', 'm1', all=lambda: f'={V("is_op")}')
    S('o_oth', '  (+) Other operating expense (income) and other items excluded by the company', 'line', 'm1', all=lambda: f'={V("d_oop")}')
    S('o_tot', '  Total adjusting items (pre-tax)', 'line_b', 'm1', all=lambda: f'=IF(ISNUMBER({V("o_oth")}),{V("o_oth")},"")')
    S('o_adj', '  = Adjusted operating income (model bridge)', 'total', 'm1', all=lambda: f'=IF(ISNUMBER({V("o_op")}),{V("o_op")}+N({V("o_tot")}),"")',
      note='Forecast = operating income + forecast adjusting items (equals the segment build — check in the Group block).')
    S('o_adj_m', '  Adjusted operating margin %', 'pct', 'pct', all=ratio('o_adj', 'is_rev'))
    S('o_pub', '  Company-published adjusted operating income', 'memo', 'm1', data='adj_op_pub', flow=True)
    S('o_chk', '  Check: model bridge vs company-published (should be 0)', 'check', 'm1', hist=chk('o_adj', 'o_pub', np_='"n/p"'))
    S('o_def', '  Definition / basis (company adjusted definition in force)', 'text', 'gen',
      note='Basis changes are flagged in the column where they take effect (cell comment gives the detail).')
    S('o_adj_g', '  Adjusted operating income y/y %', 'growth', 'pct', all=growth('o_adj'))
    S('o_inc', '  Incremental adjusted operating margin (Δ adjusted operating income / Δ net sales)', 'pct', 'pct', all=incr('o_adj', 'is_rev'))
    blank()

    # ------------------------------------------------------------------ RECON 2
    S('sec_r2', 'RECONCILIATION: NET INCOME → EBITDA → ADJUSTED EBITDA (model definition; company "Adjusted EBITDA" 2011–17 shown as memo)', 'section',
      note='EBITDA — model definition: net income − discontinued operations − equity earnings + taxes + net interest + non-operating expense = operating income; + D&A = EBITDA; + adjusting items = adjusted EBITDA')
    S('r_ni', 'Net income (GAAP)', 'line_b', 'm1', all=lambda: f'={V("is_ni")}')
    S('r_disc', '  (−) Discontinued operations and equity in earnings of affiliates', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("is_ni")}),-{V("is_disc")}-{V("is_eq")},"")')
    S('r_tax', '  (+) Income tax expense', 'line', 'm1', all=lambda: f'={V("is_tax")}')
    S('r_int', '  (+) Interest expense, net', 'line', 'm1', all=lambda: f'={V("is_int")}')
    S('r_nonop', '  (+) Non-operating / other expense, net', 'line', 'm1', all=lambda: f'={V("is_nonop")}')
    S('r_gebit', '  = Operating income', 'line_b', 'm1', all=lambda: f'=IF(ISNUMBER({V("r_ni")}),{V("r_ni")}+{V("r_disc")}+{V("r_tax")}+{V("r_int")}+{V("r_nonop")},"")')
    S('r_gebit_chk', '  Check: bridge vs reported operating income (should be 0)', 'check', 'm1', hist=chk('r_gebit', 'is_op'))
    S('r_dda', '  (+) Depreciation & amortization', 'line', 'm1', all=lambda: f'={V("d_dda")}')
    S('r_ebitda', '  = EBITDA (model)', 'total', 'm1', all=lambda: f'=IF(AND(ISNUMBER({V("r_gebit")}),ISNUMBER({V("r_dda")})),{V("r_gebit")}+{V("r_dda")},"")')
    S('r_adjx', '  (+) Adjusting items (bridge above)', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("o_tot")}),{V("o_tot")},"")')
    S('r_adj', '  = Adjusted EBITDA (model definition: adjusted operating income + D&A)', 'total', 'm1',
      all=lambda: f'=IF(AND(ISNUMBER({V("r_ebitda")}),ISNUMBER({V("r_adjx")})),{V("r_ebitda")}+{V("r_adjx")},"")',
      note='Model definition (stock-based compensation NOT added back). Used for leverage (net debt / adjusted EBITDA) and EV / EBITDA. Hexcel published its own "Adjusted EBITDA" only in 2011–2017 (memo below).')
    S('r_adj_m', '  Adjusted EBITDA margin %', 'pct', 'pct', all=ratio('r_adj', 'is_rev'))
    S('r_co', '  Memo: company-defined Adjusted EBITDA = adjusted operating income + D&A + stock-based compensation', 'memo_calc', 'm1',
      hist=lambda: f'=IF(ISNUMBER({V("r_adj_pub")}),{V("r_adj")}+{V("d_sbc")},"")')
    S('r_adj_pub', '  Company-published Adjusted EBITDA ("EBITDA" in 2016; published FY2011–Q3/17)', 'memo', 'm1', data='ebitda_pub', flow=True)
    S('r_chk', '  Check: company-defined vs company-published Adjusted EBITDA (should be 0; ±0.2 rounding)', 'check', 'm1', hist=chk('r_co', 'r_adj_pub', 0.25, 1, '"n/p"'))
    S('r_def', '  Definition / basis (EBITDA)', 'text', 'gen')
    S('r_ebit_h', 'To adjusted EBIT, full-cost (for NOPAT, ROIC and the DCF):', 'sub', 'gen')
    S('r_ddan', '  (−) Depreciation & amortization (total)', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("d_dda")}),-{V("d_dda")},"")')
    S('r_ebit', '  = Adjusted EBIT, full-cost (adjusted EBITDA − total D&A = adjusted operating income)', 'total', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("r_adj")}),{V("r_adj")}+{V("r_ddan")},"")',
      note='Hexcel adjusts out neither amortization of intangibles nor stock-based compensation, so adjusted operating income is already full-cost.')
    S('r_ebit_m', '  Adjusted EBIT (full-cost) margin %', 'pct', 'pct', all=ratio('r_ebit', 'is_rev'))
    S('r_cash', '  Memo: restructuring & other adjusting items (treated as cash costs; deducted in the DCF)', 'memo_calc', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("o_tot")}),{V("o_tot")},"")')
    blank()

    # ------------------------------------------------------------------ RECON 3
    S('sec_r3', 'RECONCILIATION: NET INCOME / DILUTED EPS → ADJUSTED NET INCOME → ADJUSTED DILUTED EPS (company definition)', 'section',
      note='ADJUSTED EPS — net income + pre-tax operating adjusting items + (non-operating items, discontinued operations, tax effect of the items and discrete tax items, derived from the published figure)')
    S('e_ni', 'Net income (GAAP)', 'line_b', 'm1', all=lambda: f'={V("is_ni")}')
    S('e_op', '  (+) Operating adjusting items (pre-tax; bridge above)', 'line', 'm1', all=lambda: f'={V("o_tot")}')
    S('e_tax', '  (+) Non-operating items, tax effect of the adjustments & discrete tax items (2006–08: also discontinued operations)', 'line', 'm1', flow=True,
      hist=lambda: f'=IF(ISNUMBER({V("e_pubni")}),{V("e_pubni")}-{V("e_ni")}-{V("e_op")},IF(ISNUMBER({V("e_ni")}),0,""))',
      fc=lambda: f'=-{V("e_op")}*{V("is_etr")}',
      note=('Historical: published adjusted net income − net income − pre-tax operating items (Hexcel publishes its items net of tax; the items and after-tax amounts of each period are in the cell '
            'comment). Forecast: − adjusting items × effective tax rate.'))
    S('e_adjni', '  = Adjusted net income (model bridge)', 'total', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("e_tax")}),{V("e_ni")}+{V("e_op")}+{V("e_tax")},"")')
    S('e_pubni', '  Company-published adjusted net income', 'memo', 'm1', data='adj_ni_pub', flow=True, labkey='oa_ni_lab')
    S('e_sh', '  Weighted-average diluted shares (m)', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("sh_dil")}),{V("sh_dil")},"")')
    S('e_eps', 'Adjusted EPS – diluted ($) (model bridge)', 'eps_total', 'ps', all=ratio('e_adjni', 'e_sh'))
    S('e_pub', '  Company-published adjusted diluted EPS ($)', 'eps_memo', 'ps', data='e_pub')
    S('e_chk', '  Check: model vs company-published (should be 0.00; ±0.01 rounding)', 'check', 'ps', hist=chk('e_eps', 'e_pub', 0.0101, 2, '"n/p"'))
    S('e_eps_g', '  Adjusted EPS y/y %', 'growth', 'pct', all=growth('e_eps'))
    S('e_adjebt', '  Adjusted income before tax (adjusted operating income − net interest expense)', 'line', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("o_adj")}),{V("o_adj")}-N({V("is_int")}),"")')
    S('e_adjtax', '  Adjusted income tax (adjusted income before tax + equity earnings − adjusted net income)', 'line', 'm1', flow=True,
      all=lambda: f'=IF(AND(ISNUMBER({V("e_adjni")}),ISNUMBER({V("e_adjebt")})),{V("e_adjebt")}+N({V("is_eq")})-{V("e_adjni")},"")')
    S('e_rate', '  Adjusted effective tax rate', 'pct', 'pct', all=ratio('e_adjtax', 'e_adjebt'))
    S('e_def', '  Definition / basis (company adjusted EPS definition)', 'text', 'gen')
    blank()

    # ------------------------------------------------------------------ growth & margins
    S('sec_gm', 'GROWTH & MARGINS', 'section', note='GROWTH & MARGINS (consolidated) — forecast outputs')
    S('gm_rev', '  Net sales y/y %', 'growth', 'pct', all=growth('is_rev'))
    S('gm_cm', '  Composite Materials sales y/y %', 'growth', 'pct', all=growth('cm_rev'))
    S('gm_ep', '  Engineered Products sales y/y %', 'growth', 'pct', all=growth('ep_rev'))
    S('gm_ca', '  Commercial Aerospace sales y/y %', 'growth', 'pct', all=growth('mk_ca'))
    S('gm_adjop', '  Adjusted operating income y/y %', 'growth', 'pct', all=growth('o_adj'))
    S('gm_ebitda', '  Adjusted EBITDA y/y %', 'growth', 'pct', all=growth('r_adj'))
    S('gm_op', '  Operating income (GAAP) y/y %', 'growth', 'pct', all=growth('is_op'))
    S('gm_ni', '  Net income y/y %', 'growth', 'pct', all=growth('is_ni'))
    S('gm_eps', '  Adjusted EPS y/y %', 'growth', 'pct', all=growth('e_eps'))
    S('gm_gm', '  Gross margin %', 'pct', 'pct', all=ratio('is_gp', 'is_rev'))
    S('gm_adjop_m', '  Adjusted operating margin %', 'pct', 'pct', all=ratio('o_adj', 'is_rev'))
    S('gm_inc', '  Incremental adjusted operating margin (Δ adjusted operating income / Δ net sales)', 'pct', 'pct', all=incr('o_adj', 'is_rev'))
    S('gm_ebitda_m', '  Adjusted EBITDA margin %', 'pct', 'pct', all=ratio('r_adj', 'is_rev'))
    S('gm_op_m', '  Operating margin (GAAP) %', 'pct', 'pct', all=ratio('is_op', 'is_rev'))
    S('gm_net_m', '  Net margin %', 'pct', 'pct', all=ratio('is_ni', 'is_rev'))
    S('gm_sga', '  SG&A % of net sales', 'pct', 'pct', all=ratio('is_sga', 'is_rev'))
    S('gm_rd', '  R&D % of net sales', 'pct', 'pct', all=ratio('is_rd', 'is_rev'))
    blank()
