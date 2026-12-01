"""Row specification of the ESE Model sheet, part 1 (MLM template layout and process):
segment build (Aerospace & Defense / Utility Solutions Group / RF Test & Measurement: net sales, entered orders and backlog, adjusted
EBIT at the segment margin) -> Megger block (USG, acquired 1-Oct-2026) -> corporate -> future M&A lever -> group total & FY27
guidance calibration -> cost drivers -> income statement -> GAAP-to-adjusted bridges -> growth & margins."""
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
def E27a(key): return f'${E27}${R[key]}'                    # FY2027E (absolute)
def QEc(key): return f'{QE4}{R[key]}'                       # Q4/27E
def B1(key): return f'{A26}{R[key]}'                        # 30-Sep-2026 balance (FY2026 column)
def Y26(key): return f'{A26}{R[key]}'
def QS(key): return f'SUM({QE1}{R[key]}:{QE4}{R[key]})'
def SEAS(key):                                              # FY2026 quarter share of the year (seasonality)
    return f'{QC[(2026, CTX.col.q)].c}{R[key]}/{A26}{R[key]}'

SEG = [('ad', 'Aerospace & Defense', 'AD'), ('usg', 'Utility Solutions Group (legacy: Doble, NRG)', 'USG'), ('test', 'RF Test & Measurement', 'TEST')]
SEGK = [s for s, *_ in SEG]

# ====================================================================== scenario table
SCEN_ROWS = []
def scen_layout(V0):
    r = 9
    SCEN_ROWS.append((r, 'hdr', 'SCENARIO INPUT TABLE — driver assumptions per Bull / Base / Bear', 'Bull', 'Base', 'Bear',
                      'Bull / Bear = Base + Δ (Δ inputs on each block header). Outlook block = high / mid / low end of the FY27 guidance ranges.'))
    r = 11
    SCEN_ROWS.append((r, 'out_hdr', V0['out_hdr'], 'High', 'Mid', 'Low', V0['out_note'])); r += 1
    for key, lab, (hi, mid, lo), nf, note in V0['outlook']:
        SC[key] = r; SCEN_ROWS.append((r, 'out', lab, hi, mid, lo, note, nf)); r += 1
    r += 1
    SCEN_ROWS.append((r, 'pt_hdr', 'FY27 point estimates (all cases)', None, None, None, None)); r += 1
    for key, lab, vals, nf, note in V0['points']:
        SC[key] = r
        SCEN_ROWS.append((r, 'pt', lab, None, vals, None, note, nf)); r += 1
    r += 1
    SC['LEV'] = r
    SCEN_ROWS.append((r, 'lev', '  Maximum net debt / adjusted EBITDA before buybacks (x) — buyback floor 2028E+', *V0['lev'], V0['lev_note']))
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
    S('sec_seg', 'SEGMENT P&L — A&D · USG · TEST (net sales, entered orders & backlog, adjusted EBIT at the segment margin)', 'section',
      note='SEGMENT BUILD — modelling logic (segment net sales → adjusted EBIT at the segment margin (company "as adjusted" measure) → + Megger (USG) + corporate = adjusted EBIT → GAAP P&L)')
    blank()
    descr = {'ad': 'Aerospace & Defense ("Filtration" to FY2019; PTI, Crissair, Globe, Mayday, Maritime (Apr-2025); VACCO to FY2025, then discontinued)',
             'usg': 'Utility Solutions Group ("Communications" to FY2007; Aclara to FY2012 (discontinued FY2013); Doble from Nov-2010, NRG; Megger from 1-Oct-2026 in its own block below)',
             'test': 'RF Test & Measurement (ETS-Lindgren)'}
    for s, title, code in SEG:
        S(f'{s}_hdr', descr[s], 'block', note=f'{title.upper()} — modelling logic')
        S(f'{s}_rev', f'  {title} — net sales', 'line_b', 'm1', data=f'sr_{s}', flow=True,
          qe=lambda s=s: f'={P(s + "_rev")}*(1+{V(s + "_g")})', ae=lambda s=s: f'={P(s + "_rev")}*(1+{V(s + "_g")})',
          note=('Release segment schedules (prior-year quarters as re-presented in the following year\'s releases where recast). Q1-Q4/27E: prior-year quarter × '
                '(1 + FY27 guided growth + uniform calibration Δ). 2028E+: prior year × (1 + scenario lever).') if s == 'ad' else None)
        S(f'{s}_g', '    y/y %', 'growth', 'pct', all=growth(f'{s}_rev'),
          qe=lambda s=s, code=code: f'={CH(SC["out_" + s + "_g"])}+{E27a("cal_g")}',
          ae=lambda code=code: '=' + CH(SC[f'{code}_G'][CTX.col.year]),
          note='FY27: guided segment growth (scenario end-point: high / mid / low) + sales-calibration Δ (Group block). 2028E+: scenario lever.' if s == 'ad' else None)
        S(f'{s}_mix', '    % of total net sales', 'pct', 'pct', all=ratio(f'{s}_rev', 'g_rev'))
        S(f'{s}_ord', '    Entered orders', 'line', 'm1', data=f'ord_{s}', flow=True,
          qe=lambda s=s: f'={V(s + "_rev")}*{V(s + "_b2b")}', ae=lambda s=s: f'={V(s + "_rev")}*{V(s + "_b2b")}',
          note='Release "Backlog and Entered Orders" tables, as originally reported (Q1-Q2 FY13 include Aclara, Q1-Q2 FY25 VACCO). Forecast = net sales × book-to-bill.' if s == 'ad' else None)
        S(f'{s}_bks', '    Memo: net sales in the backlog table (as originally reported)', 'memo', 'm1', data=f'bks_{s}', flow=True)
        S(f'{s}_b2b', '    Book-to-bill (x)', 'driver', 'x2', all=lambda s=s: f'=IF(AND(ISNUMBER({V(s + "_ord")}),ISNUMBER({V(s + "_bks")})),IFERROR({V(s + "_ord")}/{V(s + "_bks")},""),"")',
          qe_in=V0['b2b'][s], ae_in=V0['b2b'][s], e26=lambda s=s: f'=IFERROR({V(s + "_ord")}/{V(s + "_rev")},"")',
          note='Forecast book-to-bill (input; FY2026: A&D 1.46x incl. large Navy awards, USG 1.15x, Test 1.19x).' if s == 'ad' else None)
        S(f'{s}_bkl', '    Ending backlog', 'line', 'm1', data=f'bkl_{s}',
          qe=lambda s=s: f'={PQ(s + "_bkl")}+{V(s + "_ord")}-{V(s + "_rev")}', e26=lambda s=s: f'={QEc(s + "_bkl")}',
          ae=lambda s=s: f'={P(s + "_bkl")}+{V(s + "_ord")}-{V(s + "_rev")}')
        S(f'{s}_oi', f'  {title} — adjusted EBIT', 'line', 'm1', data=f'sa_{s}', flow=True,
          qe=lambda s=s: f'={V(s + "_rev")}*{V(s + "_m")}', ae=lambda s=s: f'={V(s + "_rev")}*{V(s + "_m")}',
          note=('Segment EBIT "as adjusted" (company measure, from Q2 FY2014; = GAAP segment EBIT where no adjusted figure is published). '
                'Forecast = net sales × segment margin.') if s == 'ad' else None)
        S(f'{s}_m', '    Adjusted EBIT margin %', 'pct', 'pct', all=ratio(f'{s}_oi', f'{s}_rev'),
          qe=lambda s=s: f'={P(s + "_m")}+' + (V("cal_m1", QE1) if CTX.col.q == 1 else E27a("cal_m2")),
          ae=lambda code=code: '=' + CH(SC[f'{code}_M'][CTX.col.year]),
          note='FY27: prior-year quarter margin + EPS-guidance calibration Δ (Q1/27E solved to the Q1 guide; Q2-Q4/27E to the FY guide). 2028E+: scenario lever.' if s == 'ad' else None)
        S(f'{s}_inc', '    Incremental adjusted EBIT margin', 'pct', 'pct', all=incr(f'{s}_oi', f'{s}_rev'))
        S(f'{s}_gaap', f'    Memo: {title} — GAAP EBIT', 'memo', 'm1', data=f'se_{s}', flow=True)
        blank()
    S('bk_hdr', 'Entered orders & backlog — total (legacy businesses; Megger backlog not disclosed, so not included in the forecast roll-forward)', 'block')
    S('ord_tot', '  Entered orders — total', 'line', 'm1', data='ord_tot', flow=True, fc=lambda: '=' + '+'.join(V(s + '_ord') for s in SEGK))
    S('bks_tot', '  Memo: net sales in the backlog table (as originally reported)', 'memo', 'm1', data='bks_tot', flow=True, fc=lambda: '=' + '+'.join(V(s + '_rev') for s in SEGK))
    S('b2b_tot', '  Book-to-bill — total (x)', 'line', 'x2', all=lambda: f'=IF(AND(ISNUMBER({V("ord_tot")}),ISNUMBER({V("bks_tot")})),IFERROR({V("ord_tot")}/{V("bks_tot")},""),"")')
    S('bkl_tot', '  Ending backlog — total', 'line_b', 'm1', data='bkl_tot', fc=lambda: '=' + '+'.join(V(s + '_bkl') for s in SEGK))
    S('bkl_chk', '  Check: backlog roll-forward (beginning + orders − sales − ending; should be 0)', 'check', 'm1',
      hist=lambda: f'=IF(AND(ISNUMBER({V("bkb_tot")}),ISNUMBER({V("ord_tot")})),ROUND({V("bkb_tot")}+{V("ord_tot")}-{V("bks_tot")}-{V("bkl_tot")},1),"")')
    S('bkb_tot', '  Memo: beginning backlog — total (backlog table)', 'memo', 'm1', data='bkb_tot')
    blank()
    S('tp_hdr', 'Technical Packaging (segment FY2016-FY2018, incl. FY2015 recast; sold / discontinued in FY2019-20) — legacy, memo', 'block')
    S('tp_rev', '  Technical Packaging — net sales', 'line', 'm1', data='sr_tp', flow=True)
    S('tp_oi', '  Technical Packaging — adjusted EBIT', 'line', 'm1', data='sa_tp', flow=True)
    S('tp_m', '    Adjusted EBIT margin %', 'pct', 'pct', all=ratio('tp_oi', 'tp_rev'))
    blank()

    # ------------------------------------------------------------------ MEGGER
    S('mg_hdr', 'Megger Group (acquired 1-Oct-2026; part of USG) — FY27 revenue guided $640-660m; ~$60m cost synergies within three years', 'block',
      note='MEGGER — modelling logic (revenue from guidance; standalone margin + phased synergies; PPA amortization excluded from adjusted EBIT, like all acquisition amortization)')
    S('mg_rev', '  Megger — net sales', 'line_b', 'm1', flow=True,
      qe=lambda: f'={CH(SC["out_meg"])}*{SEAS("usg_rev")}', ae=lambda: f'={P("mg_rev")}*(1+{V("mg_g")})',
      note=('Q1-Q4/27E: FY27 guided Megger revenue (scenario end-point) phased on the FY2026 quarterly pattern of legacy USG (assumption; utility test equipment, same customers). '
            '2028E+: prior year × (1 + scenario lever). Company: ~$590m revenue expected in calendar 2026 (8-K 15-Apr-2026).'))
    S('mg_g', '    y/y %', 'growth', 'pct', ae=lambda: '=' + CH(SC['MEG_G'][CTX.col.year]))
    S('mg_m', '    Standalone adjusted EBIT margin % (before synergies)', 'driver', 'pct',
      qe=lambda: f'={PT("pt_mg_m")}+' + (V("cal_m1", QE1) if CTX.col.q == 1 else E27a("cal_m2")), e26=lambda: f'=IFERROR(({V("mg_oi")}-{V("mg_syn")})/{V("mg_rev")},"")',
      ae=lambda: '=' + CH(SC['MEG_M'][CTX.col.year]), note=V0['mg_m_note'])
    S('mg_syn', '  Cost synergies realised in adjusted EBIT', 'line', 'm1', flow=True, qe=lambda: f'={PT("pt_mg_syn")}/4',
      ae=lambda: '=' + CH(SC['MEG_SYN'][CTX.col.year]), note='Company target ~$60m within three years of closing (8-K 15-Apr-2026). Phasing is an assumption (scenario table).')
    S('mg_oi', '  Megger — adjusted EBIT', 'line', 'm1', flow=True, qe=lambda: f'={V("mg_rev")}*{V("mg_m")}+{V("mg_syn")}', ae=lambda: f'={V("mg_rev")}*{V("mg_m")}+{V("mg_syn")}')
    S('mg_om', '    Adjusted EBIT margin % (incl. synergies)', 'pct', 'pct', qe=ratio('mg_oi', 'mg_rev'), e26=ratio('mg_oi', 'mg_rev'), ae=ratio('mg_oi', 'mg_rev'))
    S('usgt_rev', '  Memo: USG incl. Megger — net sales (company segment from FY27)', 'memo_calc', 'm1', flow=True,
      all=lambda: f'=IF(ISNUMBER({V("usg_rev")}),{V("usg_rev")}+N({V("mg_rev")}),"")')
    S('usgt_g', '    USG incl. Megger y/y % (FY27 guided +170-175%)', 'growth', 'pct', all=growth('usgt_rev'))
    S('usgt_oi', '  Memo: USG incl. Megger — adjusted EBIT', 'memo_calc', 'm1', flow=True,
      all=lambda: f'=IF(ISNUMBER({V("usg_oi")}),{V("usg_oi")}+N({V("mg_oi")}),"")')
    blank()

    S('co_hdr', 'Corporate (unallocated costs; acquisition-related amortization and most adjusting items are recorded here)', 'block',
      note='CORPORATE — adjusted corporate expense (company "as adjusted" corporate EBIT)')
    S('corp', '  Corporate — adjusted EBIT (expense, negative)', 'line', 'm1', data='corp_adj', flow=True,
      qe=lambda: f'={P("corp")}*(1+{PT("pt_corp_g")})', ae=lambda: f'={V("is_rev")}*{V("corp_pct")}',
      note='Q1-Q4/27E: prior-year quarter × (1 + growth input: larger group after Megger). 2028E+: % of net sales.')
    S('corp_pct', '    % of net sales', 'pct', 'pct', all=ratio('corp', 'is_rev'), ae_in=V0['corp_pct'])
    S('corp_gaap', '    Memo: Corporate — GAAP EBIT (incl. acquisition amortization and adjusting items)', 'memo', 'm1', data='corp', flow=True)
    blank()

    # ------------------------------------------------------------------ future M&A lever
    S('m_hdr', 'Future acquisitions (M&A lever — bolt-ons from 2028E; unallocated)', 'block',
      note='M&A LEVER — acquired revenue = spend ÷ EV/sales; mid-year convention')
    S('m_spend', '  Acquisition spend (USDm, scenario)', 'line', 'm', e26_in=0.0, ae=lambda: f'=MAX(0,{CH(SC["MNA"][CTX.col.year])})', note=V0['mna_note'])
    S('m_mult', '  Purchase multiple — EV / sales (x)', 'driver', 'x2', ae_in=3.0, e26_in=0.0,
      note='Maritime (Apr-2025) ~$472m net of cash on ~$121m of FY26 revenue in its first year (~3.9x); Megger ~3.9x 2026 revenue ($2.3bn / ~$590m). 3.0x for bolt-ons (assumption).')
    S('m_acq_sales', '  Annualised revenue acquired in the year', 'line', 'm', e26_in=0.0, ae=lambda: f'=IFERROR({V("m_spend")}/{V("m_mult")},0)')
    S('m_g', '  Growth of acquired businesses after acquisition %', 'driver', 'pct', e26_in=0.0, ae_in=0.05)
    S('m_run', '  Run-rate revenue of businesses acquired (year end)', 'line', 'm', e26_in=0.0, ae=lambda: f'={P("m_run")}*(1+{V("m_g")})+{V("m_acq_sales")}')
    S('m_rev', '  Revenue from future acquisitions', 'line_b', 'm', e26_in=0.0, ae=lambda: f'={P("m_run")}*(1+{V("m_g")})+0.5*{V("m_acq_sales")}', note='Mid-year convention.')
    S('m_m', '  Adjusted EBIT margin of acquired businesses %', 'driver', 'pct', e26_in=0.0, ae_in=0.20)
    S('m_oi', '  Adjusted EBIT from future acquisitions', 'line', 'm', e26_in=0.0, ae=lambda: f'={V("m_rev")}*{V("m_m")}')
    S('m_ppe', '  PP&E % of spend', 'driver', 'pct', e26_in=0.0, ae_in=0.08)
    S('m_intp', '  Acquired intangibles % of spend', 'driver', 'pct', e26_in=0.0, ae_in=0.45,
      note='Maritime PPA (FY25 10-K Note 2): intangibles $351.8m (customer relationships $290.5m, backlog $61.3m) of ~$472m (74%). 45% for bolt-ons (assumption).')
    S('m_life', '  Intangible amortization life (years)', 'driver', 'gen', e26_in=0, ae_in=15)
    S('m_cum', '  Cumulative acquired intangibles (gross)', 'line', 'm', e26_in=0.0, ae=lambda: f'={P("m_cum")}+{V("m_spend")}*{V("m_intp")}')
    S('m_amort', '  Amortization of future-acquisition intangibles (excluded from adjusted EBIT)', 'line', 'm', e26_in=0.0,
      ae=lambda: f'=IFERROR(({P("m_cum")}+0.5*{V("m_spend")}*{V("m_intp")})/{V("m_life")},0)')
    blank()

    # ------------------------------------------------------------------ group total & guidance calibration
    S('g_hdr', 'Group Total — net sales & adjusted EBIT (segment build) → FY27 guidance calibration', 'block', note='GROUP TOTAL (CONSOLIDATED) — modelling logic')
    S('g_rev', 'Net sales (segment build)', 'total', 'm1',
      hist=lambda: f'=IF(ISNUMBER({V("ad_rev")}),{V("ad_rev")}+{V("usg_rev")}+{V("test_rev")}+N({V("tp_rev")}),{V("is_rev")})',
      fc=lambda: f'={V("ad_rev")}+{V("usg_rev")}+{V("test_rev")}+{V("mg_rev")}+N({V("m_rev")})',
      note='Σ segments (+ Megger from FY27, + future acquisitions from 2028E).')
    S('g_rev_g', '  Net sales y/y %', 'growth', 'pct', all=growth('g_rev'))
    S('g_chk_rev', '  Check: segment build vs consolidated net sales (should be 0; ±0.25 FY2006-12, segment note in $m to one decimal)', 'check', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("g_rev")}),IF(ABS({V("g_rev")}-{V("is_rev")})<={0.25 if (CTX.col.kind == "A" and CTX.col.year < 2013) else 0.15},0,ROUND({V("g_rev")}-{V("is_rev")},1)),"")')
    S('g_adj', 'Adjusted EBIT (segment build)', 'total', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("ad_oi")}),{V("ad_oi")}+{V("usg_oi")}+{V("test_oi")}+N({V("tp_oi")})+N({V("mg_oi")})+{V("corp")}+N({V("m_oi")}),"")',
      note='Σ segment adjusted EBIT + Megger + adjusted corporate (+ future acquisitions). Company adjusted EBIT; drives the GAAP P&L below.')
    S('g_adjm', '  Adjusted EBIT margin %', 'pct', 'pct', all=ratio('g_adj', 'is_rev'))
    S('g_adj_g', '  Adjusted EBIT y/y %', 'growth', 'pct', all=growth('g_adj'))
    S('g_chk_adj', '  Check: segment build vs adjusted EBIT bridge (should be 0; ±0.25 FY2006-12)', 'check', 'm1',
      all=lambda: f'=IF(AND(ISNUMBER({V("g_adj")}),ISNUMBER({V("o_adj")})),IF(ABS({V("g_adj")}-{V("o_adj")})<={0.25 if (CTX.col.kind == "A" and CTX.col.year < 2013) else 0.15},0,ROUND({V("g_adj")}-{V("o_adj")},1)),"")')
    # sales calibration (FY27)
    S('cal_guid', '  Memo: FY27 net sales guidance (scenario end-point)', 'memo', 'm1', e26=lambda: '=' + CH(SC['out_sales']), note=V0['rev_guid_note'])
    S('cal_pre', '  FY27 net sales before calibration (Σ FY2026 segment sales × (1 + guided growth) + Megger)', 'line', 'm1',
      e26=lambda: '=' + '+'.join(f'{Y26(s + "_rev")}*(1+{CH(SC["out_" + s + "_g"])})' for s in SEGK) + f'+{CH(SC["out_meg"])}')
    S('cal_sens', '  FY27 net sales sensitivity to +1.00 of growth (Σ FY2026 segment sales)', 'line', 'm1', e26=lambda: '=' + '+'.join(Y26(s + '_rev') for s in SEGK))
    S('cal_g', '  Guidance calibration: uniform Δ y/y growth on the legacy segments (FY27)', 'driver', 'pct',
      e26=lambda: f'=({V("cal_guid")}-{V("cal_pre")})/{V("cal_sens")}',
      note='Segments are driven from their own guided growth (A&D +7-9%, USG organic +7-9%, Test +5-7%) and Megger revenue ($640-660m); this Δ closes them to the total ($2.05-2.09bn).')
    S('cal_rev_chk', '  Check: FY27 net sales vs guidance end-point (should be 0)', 'check', 'm1', e26=lambda: f'=ROUND({V("g_rev")}-{V("cal_guid")},1)')
    # EPS calibration (Q1 guide + FY guide)
    S('cal_eps', '  Memo: adjusted EPS guidance (scenario end-point, $): Q1/27E = Q1 guide; 2027E = FY guide', 'eps_memo', 'ps',
      qe=lambda: ('=' + CH(SC['out_q1eps'])) if CTX.col.q == 1 else None, e26=lambda: '=' + CH(SC['out_eps']), note=V0['eps_guid_note'])
    S('cal_ni', '  Adjusted net earnings required (diluted shares × EPS guidance)', 'memo_calc', 'm1',
      qe=lambda: f'={V("cal_eps")}*{V("e_sh")}' if CTX.col.q == 1 else None, e26=lambda: f'={V("cal_eps")}*{V("e_sh")}')
    S('cal_oi', '  Adjusted EBIT required (NI ÷ (1 − tax rate) + interest expense)', 'memo_calc', 'm1',
      qe=lambda: f'={V("cal_ni")}/(1-{V("e_rate")})+{V("e_int_adj")}' if CTX.col.q == 1 else None,
      e26=lambda: f'={V("cal_ni")}/(1-{PT("pt_etr")})+{V("e_int_adj")}')
    S('cal_oi_pre', '  Adjusted EBIT before margin calibration (helper)', 'line', 'm1',
      qe=lambda: '=' + '+'.join(f'{V(s + "_rev")}*{P(s + "_m")}' for s in SEGK) + f'+{V("mg_rev")}*{PT("pt_mg_m")}+{V("mg_syn")}+{V("corp")}')
    S('cal_segrev', '  Segment + Megger net sales (helper)', 'line', 'm1', qe=lambda: '=' + '+'.join(V(s + '_rev') for s in SEGK) + f'+{V("mg_rev")}')
    S('cal_m1', '  Guidance calibration: Δ segment margin, Q1/27E (solves the Q1 adjusted-EPS guide)', 'driver', 'pct',
      qe=lambda: f'=({V("cal_oi")}-{V("cal_oi_pre")})/{V("cal_segrev")}' if CTX.col.q == 1 else None)
    S('cal_m2', '  Guidance calibration: Δ segment margin, Q2-Q4/27E (solves the FY adjusted-EPS guide)', 'driver', 'pct',
      e26=lambda: (f'=({V("cal_oi")}-{V("g_adj", QE1)}-SUM({QE2}{R["cal_oi_pre"]}:{QE4}{R["cal_oi_pre"]}))/SUM({QE2}{R["cal_segrev"]}:{QE4}{R["cal_segrev"]})'),
      note='Two anchors in one year (DHR / TDY practice): Q1 is solved to its own guide, Q2-Q4 to the full-year guide.')
    S('cal_eps_chk', '  Check: adjusted EPS vs guidance end-point (Q1/27E and FY27; should be 0.00)', 'check', 'ps',
      qe=lambda: f'=ROUND({V("e_eps")}-{V("cal_eps")},2)' if CTX.col.q == 1 else None, e26=lambda: f'=ROUND({V("e_eps")}-{V("cal_eps")},2)')
    S('cal_am', '  Memo: FY27 adjusted EBIT margin guidance (scenario end-point) — information, not forced', 'memo', 'pct', e26=lambda: '=' + CH(SC['out_ebitm']))
    S('cal_am_d', '    Model adjusted EBIT margin − guidance (pp)', 'memo_calc', 'pct', e26=lambda: f'={V("g_adjm")}-{V("cal_am")}')
    S('cal_em', '  Memo: FY27 adjusted EBITDA margin guidance (scenario end-point) — information', 'memo', 'pct', e26=lambda: '=' + CH(SC['out_ebitdam']))
    S('cal_em_d', '    Model adjusted EBITDA margin − guidance (pp)', 'memo_calc', 'pct', e26=lambda: f'={V("r_adj_m")}-{V("cal_em")}')
    blank()

    # ------------------------------------------------------------------ cost drivers
    S('d_hdr', 'Cost drivers, D&A & adjusting items', 'block', note='COST DRIVERS — inputs that drive forecast cost lines (FY27: point estimates; 2028E+: % of sales or schedules)')
    S('d_dda', '  Depreciation & amortization (total; continuing operations)', 'line', 'm1', data='dda_pl', flow=True,
      fc=lambda: f'={V("d_adjda")}+{V("d_amort")}',
      note='EBITDA reconciliation D&A (from Q2 FY2017); earlier: release / 10-K segment-note D&A for continuing operations ($m to one decimal).')
    S('d_amort', '  Acquisition-related amortization & purchase-accounting D&A (adjusted out)', 'line', 'm1', data='oa_amort', flow=True,
      qe=lambda: f'=({V("d_amort_sch", E27)}+{V("mg_ppa", E27)})/4', ae=lambda: f'={V("d_amort_sch")}+{V("mg_ppa")}+N({V("m_amort")})',
      note='History: D&A − adjusted D&A in the company EBITDA reconciliation (acquisition-related amortization added back from FY2025; step-up D&A earlier). Forecast: 10-K schedule + Megger PPA (assumption) + future M&A.')
    S('d_amort_sch', '  Amortization schedule — intangibles held at 30-Sep-2026, excl. Megger (FY26 10-K, input)', 'driver', 'm1', e26_in=V0['amort_sched'][2027],
      ae_in={y: V0['amort_sched'][y] for y in range(2028, 2032)}, note=V0['amort_note'])
    S('mg_ppa', '  Megger PPA amortization (assumption: intangibles × 1 / life; PPA in the schedules)', 'driver', 'm1',
      e26=lambda: f'={V("ppa_intang", E27)}/{PT("pt_mg_life")}', ae=lambda: f'={Y("ppa_intang", 2027)}/{PT("pt_mg_life")}')
    S('d_adjda', '  Adjusted D&A (depreciation, software & other amortization)', 'line', 'm1', flow=True,
      hist=lambda: f'=IF(ISNUMBER({V("d_dda")}),{V("d_dda")}-N({V("d_amort")}),"")',
      qe=lambda: f'={V("is_rev")}*{PT("pt_adjda")}', ae=lambda: f'={V("is_rev")}*{V("d_adjda_pct")}')
    S('d_adjda_pct', '  Adjusted D&A % of net sales', 'pct', 'pct', all=ratio('d_adjda', 'is_rev'), ae_in=V0['adjda_pct'],
      note='FY27: ~3.0% implied by the guided adjusted EBITDA (24.2-24.8%) vs adjusted EBIT (21.2-21.8%) margins. FY2026 2.7%.')
    S('d_sga', '  SG&A % of net sales', 'pct', 'pct', all=ratio('is_sga', 'is_rev'),
      qe=lambda: f'={P("d_sga")}', ae_in=V0['sga_pct'],
      note='Q1-Q4/27E: prior-year quarter ratio; 2028E+ input. Cost of sales is implied: net sales − EBIT (from the adjusted build) − SG&A − amortization − other.')
    S('d_oam', '  Other amortization in the amortization line (software etc.) % of net sales', 'pct', 'pct',
      all=lambda: f'=IF(ISNUMBER({V("is_amort")}),IFERROR(({V("is_amort")}-N({V("d_amort")}))/{V("is_rev")},""),"")', qe_in=V0['oam_pct'], ae_in=V0['oam_pct'])
    S('d_sbc', '  Share-based compensation (cash-flow statement)', 'line', 'm1', data='cf_sbc', flow=True,
      e26=lambda: f'={V("is_rev")}*{V("d_sbc_pct")}', ae=lambda: f'={V("is_rev")}*{V("d_sbc_pct")}',
      note='ESCO does not adjust out share-based compensation. Forecast: % of net sales.')
    S('d_sbc_pct', '  Share-based compensation % of net sales', 'pct', 'pct', all=ratio('d_sbc', 'is_rev'), e26_in=V0['sbc_pct'], ae_in=V0['sbc_pct'])
    S('d_items', '  Other adjusting items (pre-tax): restructuring, inventory step-up, acquisition / integration / financing costs, gains', 'line', 'm1',
      data='oa_other', flow=True, qe=lambda: f'={PT("pt_items")}/4', ae=lambda: f'={V("d_int_cost")}+{V("m_spend")}*{V("d_acq_pct")}',
      note=V0['items_note'])
    S('d_int_cost', '  Megger integration & restructuring costs (2028E+, input)', 'driver', 'm1', ae_in=V0['int_cost'])
    S('d_acq_pct', '  Acquisition & integration costs % of acquisition spend', 'pct', 'pct', ae_in=0.02)
    S('d_seg_items', '  Memo: adjusting items recorded in the segments (Σ segment adjusted − GAAP EBIT)', 'memo', 'm1', data='oa_seg', flow=True)
    S('d_corp_items', '  Memo: adjusting items recorded in Corporate (incl. acquisition amortization)', 'memo', 'm1', data='oa_corp', flow=True)
    blank()

    # ------------------------------------------------------------------ INCOME STATEMENT
    S('sec_is', 'CONSOLIDATED STATEMENT OF OPERATIONS (US GAAP; continuing operations)', 'section',
      note='CONSOLIDATED IS — forecast logic (EBIT = adjusted EBIT − adjusting items; cost of sales implied)')
    S('is_rev', 'Net sales', 'total', 'm1', data='rev', flow=True, fc=lambda: f'={V("g_rev")}', note='Forecast linked to the segment build.')
    S('is_cogs', 'Cost of sales', 'line', 'm1', data='cogs', flow=True,
      fc=lambda: f'={V("is_rev")}-{V("is_sga")}-{V("is_amort")}-{V("is_othop")}-{V("is_oth")}-{V("is_ebit")}')
    S('is_gp', 'Gross profit (net sales − cost of sales)', 'line_b', 'm1', all=lambda: f'=IF(ISNUMBER({V("is_cogs")}),{V("is_rev")}-{V("is_cogs")},"")')
    S('is_gm', '  Gross margin %', 'pct', 'pct', all=ratio('is_gp', 'is_rev'))
    S('is_sga', 'Selling, general & administrative expenses', 'line', 'm1', data='sga', flow=True, fc=lambda: f'={V("is_rev")}*{V("d_sga")}')
    S('is_amort', 'Amortization of intangible assets', 'line', 'm1', data='amort', flow=True, fc=lambda: f'={V("d_amort")}+{V("is_rev")}*{V("d_oam")}')
    S('is_othop', 'Other cost lines shown separately (FY2020: pension plan termination charge)', 'line', 'm1', data='oth_op', flow=True, fc=lambda: '=0', labkey='oth_op_lab')
    S('is_oth', 'Other expenses (income), net', 'line', 'm1', data='oth', flow=True, fc=lambda: '=0', note='Forecast nil (assumption).')
    S('is_ebit', 'EBIT (earnings before interest and taxes — company definition, continuing operations)', 'total', 'm1',
      hist=lambda: f'=IF(ISNUMBER({V("is_cogs")}),{V("is_rev")}-{V("is_cogs")}-{V("is_sga")}-{V("is_amort")}-N({V("is_othop")})-{V("is_oth")},"")',
      fc=lambda: f'={V("g_adj")}-{V("o_tot")}',
      note='ESCO presents no operating-income line; EBIT = earnings before income taxes + interest expense (= Σ segment EBIT + corporate). Forecast = adjusted EBIT − adjusting items.')
    S('is_ebit_m', '  EBIT margin %', 'pct', 'pct', all=ratio('is_ebit', 'is_rev'))
    S('is_int', 'Interest expense (net)', 'line', 'm1', data='int_exp', flow=True, qe=lambda: f'={CH(SC["out_int"])}/4',
      ae=lambda: f'={P("ds_total")}*{V("ds_r")}+{V("ds_fees")}-{P("cf_end")}*{V("ds_r_cash")}',
      note='FY27: guided $61-63m (Bull low / Base mid / Bear high), split evenly by quarter. 2028E+ = rate × opening debt + fees − yield on opening cash (no circularity).')
    S('is_ebt', 'Earnings before income taxes', 'line_b', 'm1', all=lambda: f'=IF(ISNUMBER({V("is_ebit")}),{V("is_ebit")}-{V("is_int")},"")')
    S('is_tax', 'Income tax expense', 'line', 'm1', data='tax', flow=True, fc=lambda: f'={V("is_ebt")}*{V("is_etr")}')
    S('is_etr', '  Effective tax rate', 'pct', 'pct', all=ratio('is_tax', 'is_ebt'), qe=lambda: f'={PT("pt_etr")}', ae_in=V0['etr'],
      note='FY27 guided ~22.5%; 2028E+ input.')
    S('is_cont', 'Earnings from continuing operations', 'line_b', 'm1', all=lambda: f'=IF(ISNUMBER({V("is_ebt")}),{V("is_ebt")}-{V("is_tax")},"")')
    S('is_disc', 'Net earnings (loss) from discontinued operations', 'line', 'm1', data='disc', flow=True, fc=lambda: '=0',
      note='Filtertek (FY2008), Aclara (FY2013-14), Technical Packaging (FY2019-20), VACCO (FY2025), other small disposals. Forecast nil.')
    S('is_ni', 'Net earnings', 'total', 'm1', all=lambda: f'=IF(ISNUMBER({V("is_cont")}),{V("is_cont")}+N({V("is_disc")}),"")')
    S('is_ni_chk', '  Check: net earnings vs reported (should be 0; ±0.15 rounding)', 'check', 'm1',
      hist=lambda: f'=IF(ISNUMBER({V("is_ni_pub")}),IF(ABS({V("is_ni")}-{V("is_ni_pub")})<=0.15,0,ROUND({V("is_ni")}-{V("is_ni_pub")},1)),"")')
    S('is_ni_pub', '  Memo: net earnings as reported', 'memo', 'm1', data='ni', flow=True)
    S('is_dda', '  Memo: depreciation & amortization (total)', 'memo_calc', 'm1', all=lambda: f'={V("d_dda")}')
    S('is_sbc', '  Memo: share-based compensation', 'memo_calc', 'm1', all=lambda: f'={V("d_sbc")}')
    S('eps_hdr', '(Earnings per share — diluted)', 'sub', 'gen')
    S('sh_dil', '  Weighted-average diluted shares (m)', 'line', 'm1', data='sh_d', avg=True,
      qe=lambda: f'={PT("pt_sh")}+{V0["iss_q"]}*({CTX.col.q}-0.5)',
      ae=lambda: f'=AVERAGE({V("bb_beg")},{V("bb_end")})+{V("ds_dil")}',
      note=V0['sh_note'])
    S('eps_cont', 'EPS – diluted, continuing operations ($)', 'eps_total', 'ps', all=lambda: f'=IF(ISNUMBER({V("sh_dil")}),IFERROR({V("is_cont")}/{V("sh_dil")},""),"")',
      note='Earnings from continuing operations / weighted diluted shares (±$0.01 vs reported).')
    S('eps_cont_g', '  EPS – diluted (continuing) y/y %', 'growth', 'pct', all=growth('eps_cont'))
    S('eps_pub', '  Memo: EPS – diluted, continuing operations, as reported ($)', 'eps_memo', 'ps', data='eps_cont')
    S('eps_chk', '  Check: model vs reported diluted EPS (should be 0.00; ±0.01 rounding)', 'check', 'ps',
      hist=lambda: f'=IF(AND(ISNUMBER({V("eps_pub")}),ISNUMBER({V("eps_cont")})),IF(ABS({V("eps_cont")}-{V("eps_pub")})<=0.0101,0,ROUND({V("eps_cont")}-{V("eps_pub")},2)),"n/p")')
    S('eps_ni', '  Memo: EPS – diluted, net earnings (incl. discontinued operations) as reported ($)', 'eps_memo', 'ps', data='eps_ni')
    S('dps', '  Cash dividends declared per share ($)', 'line', 'ps', data='dps', flow=True, qe_in=V0['dps_q'],
      ae=lambda: f'={P("dps")}*(1+{V("dps_g")})', note='$0.08 a quarter since FY2010 (XBRL; quarterly from the release announcements from FY2021). 2028E+: prior year × (1 + growth).')
    S('dps_g', '  Dividend per share growth %', 'driver', 'pct', all=growth('dps'), ae_in=V0['dps_g'])
    blank()

    # ------------------------------------------------------------------ RECON 1: EBIT -> adjusted EBIT
    S('sec_r1', 'RECONCILIATION: EBIT → ADJUSTED EBIT (company definition, segment schedules "GAAP" vs "As Adjusted")', 'section',
      note='ADJUSTED EBIT — per the release segment schedules (published by segment from Q2 FY2014); company item wording in the cell comments of the definition row')
    S('o_op', 'EBIT (GAAP, company definition)', 'line_b', 'm1', all=lambda: f'={V("is_ebit")}')
    S('o_amort', '  (+) Acquisition-related amortization & purchase-accounting D&A', 'line', 'm1', all=lambda: f'={V("d_amort")}')
    S('o_other', '  (+) Other adjusting items (restructuring, step-up, acquisition / integration costs, pension termination, gains)', 'line', 'm1', all=lambda: f'={V("d_items")}')
    S('o_tot', '  Total adjusting items (pre-tax, in EBIT)', 'line_b', 'm1', all=lambda: f'=IF(ISNUMBER({V("o_amort")}),{nsum(["o_amort", "o_other"])},"")')
    S('o_adj', '  = Adjusted EBIT (model bridge)', 'total', 'm1', all=lambda: f'=IF(ISNUMBER({V("o_op")}),{V("o_op")}+N({V("o_tot")}),"")',
      note='Rebuilt from the published items; forecast = EBIT + forecast adjusting items (equals the segment build — check in the Group block).')
    S('o_adj_m', '  Adjusted EBIT margin %', 'pct', 'pct', all=ratio('o_adj', 'is_rev'))
    S('o_pub', '  Company-published adjusted EBIT ("Consolidated EBIT" as adjusted)', 'memo', 'm1', data='adj_ebit_pub', flow=True)
    S('o_chk', '  Check: model bridge vs company-published (should be 0)', 'check', 'm1',
      hist=lambda: f'=IF(ISNUMBER({V("o_pub")}),IF(ABS({V("o_adj")}-{V("o_pub")})<=0.15,0,ROUND({V("o_adj")}-{V("o_pub")},1)),"n/p")')
    S('o_ebit_pub', '  Company-published EBIT (GAAP; segment schedule / 10-K segment note)', 'memo', 'm1', data='ebit_pub', flow=True)
    S('o_ebit_chk', '  Check: model EBIT vs company-published (should be 0; ±0.25 FY2006-12)', 'check', 'm1',
      hist=lambda: f'=IF(ISNUMBER({V("o_ebit_pub")}),IF(ABS({V("o_op")}-{V("o_ebit_pub")})<={0.25 if (CTX.col.kind == "A" and CTX.col.year < 2013) else 0.15},0,ROUND({V("o_op")}-{V("o_ebit_pub")},1)),"n/p")')
    S('o_def', '  Definition / basis (company adjusted definition in force)', 'text', 'gen',
      note='Basis changes are flagged in the column where they take effect (cell comment gives the detail).')
    S('o_adj_g', '  Adjusted EBIT y/y %', 'growth', 'pct', all=growth('o_adj'))
    S('o_inc', '  Incremental adjusted EBIT margin (Δ adjusted EBIT / Δ net sales)', 'pct', 'pct', all=incr('o_adj', 'is_rev'))
    blank()

    # ------------------------------------------------------------------ RECON 2: earnings -> EBIT -> EBITDA -> adjusted EBITDA
    S('sec_r2', 'RECONCILIATION: EARNINGS → EBIT → EBITDA → ADJUSTED EBITDA (company definitions, published from Q2 FY2017)', 'section',
      note='EBITDA — earnings from continuing operations + income taxes + interest = EBIT; + D&A = EBITDA; + adjusting items not in D&A = adjusted EBITDA (= adjusted EBIT + adjusted D&A)')
    S('r_ni', 'Earnings from continuing operations (GAAP)', 'line_b', 'm1', all=lambda: f'={V("is_cont")}')
    S('r_tax', '  (+) Income tax expense', 'line', 'm1', all=lambda: f'={V("is_tax")}')
    S('r_int', '  (+) Interest expense', 'line', 'm1', all=lambda: f'={V("is_int")}')
    S('r_gebit', '  = EBIT', 'line_b', 'm1', all=lambda: f'=IF(ISNUMBER({V("r_ni")}),{V("r_ni")}+{V("r_tax")}+{V("r_int")},"")')
    S('r_dep', '  (+) Depreciation & amortization', 'line', 'm1', all=lambda: f'={V("d_dda")}')
    S('r_ebitda', '  = EBITDA', 'total', 'm1', all=lambda: f'=IF(AND(ISNUMBER({V("r_gebit")}),ISNUMBER({V("r_dep")})),{V("r_gebit")}+{V("r_dep")},"")')
    S('r_ebitda_pub', '  Company-published EBITDA', 'memo', 'm1', data='ebitda_pub', flow=True)
    S('r_ebitda_chk', '  Check: model vs company-published EBITDA (should be 0)', 'check', 'm1',
      hist=lambda: f'=IF(AND(ISNUMBER({V("r_ebitda_pub")}),ISNUMBER({V("r_ebitda")})),IF(ABS({V("r_ebitda")}-{V("r_ebitda_pub")})<=0.15,0,ROUND({V("r_ebitda")}-{V("r_ebitda_pub")},1)),"n/p")')
    S('r_adjx', '  (+) Adjusting items not in D&A', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("o_other")}),{V("o_other")},"")')
    S('r_adj', '  = Adjusted EBITDA', 'total', 'm1', all=lambda: f'=IF(AND(ISNUMBER({V("r_ebitda")}),ISNUMBER({V("r_adjx")})),{V("r_ebitda")}+{V("r_adjx")},"")',
      note='Company definition (published from Q3 FY2017; = EBITDA before). Used for leverage (net debt / adjusted EBITDA) and EV / EBITDA.')
    S('r_adj_m', '  Adjusted EBITDA margin %', 'pct', 'pct', all=ratio('r_adj', 'is_rev'))
    S('r_adj_pub', '  Company-published adjusted EBITDA', 'memo', 'm1', data='ebitda_adj_pub', flow=True)
    S('r_chk', '  Check: model vs company-published adjusted EBITDA (should be 0)', 'check', 'm1',
      hist=lambda: f'=IF(AND(ISNUMBER({V("r_adj_pub")}),ISNUMBER({V("r_adj")})),IF(ABS({V("r_adj")}-{V("r_adj_pub")})<=0.15,0,ROUND({V("r_adj")}-{V("r_adj_pub")},1)),"n/p")')
    S('r_ebit_h', 'To adjusted EBITA less cash adjusting items (for NOPAT, ROIC and the DCF):', 'sub', 'gen')
    S('r_ddan', '  (−) Adjusted D&A (depreciation, software & other amortization)', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("d_adjda")}),-{V("d_adjda")},"")')
    S('r_ebit', '  = Adjusted EBIT (company; before acquisition-related amortization)', 'total', 'm1',
      all=lambda: f'=IF(AND(ISNUMBER({V("r_adj")}),ISNUMBER({V("r_ddan")})),{V("r_adj")}+{V("r_ddan")},"")',
      note='Equals adjusted EBIT (company definition). It excludes acquisition-related amortization (from FY2025) and expenses share-based compensation (not adjusted out).')
    S('r_ebit_m', '  Adjusted EBIT margin %', 'pct', 'pct', all=ratio('r_ebit', 'is_rev'))
    S('r_cash', '  Memo: restructuring, acquisition / integration & other cash adjusting items (deducted in the DCF)', 'memo_calc', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("o_other")}),{V("o_other")},"")')
    blank()

    # ------------------------------------------------------------------ RECON 3: adjusted EPS
    S('sec_r3', 'RECONCILIATION: EARNINGS FROM CONTINUING OPERATIONS → ADJUSTED NET EARNINGS → ADJUSTED EPS (company definition)', 'section',
      note='ADJUSTED EPS — earnings from continuing operations + pre-tax items (EBIT and interest) − tax effect (published adjusted tax where tabled)')
    S('e_ni', 'Earnings from continuing operations (GAAP)', 'line_b', 'm1', all=lambda: f'={V("is_cont")}')
    S('e_op', '  (+) Adjusting items in EBIT (pre-tax; bridge above)', 'line', 'm1', all=lambda: f'={V("o_tot")}')
    S('e_int', '  (+) Adjusting items in interest (FY2025-26 acquisition financing costs)', 'line', 'm1', data='oa_int', flow=True, fc=lambda: '=0')
    S('e_tax', '  (−) Tax effect of the adjustments (incl. discrete tax items)', 'line', 'm1', flow=True,
      hist=lambda: f'=IF(ISNUMBER({V("e_src")}),{V("e_src")}-{V("e_ni")}-N({V("e_op")})-N({V("e_int")}),"")',
      fc=lambda: f'={V("is_tax")}-{V("e_adjtax")}',
      note='Historical: adjusted net earnings − GAAP − pre-tax items (= published adjusted tax − GAAP tax where tabled). Forecast: GAAP tax − adjusted tax.')
    S('e_adjni', '  = Adjusted net earnings (model bridge)', 'total', 'm1', all=lambda: f'=IF(ISNUMBER({V("e_tax")}),{V("e_ni")}+N({V("e_op")})+N({V("e_int")})+{V("e_tax")},"")')
    S('e_src', '  Company adjusted net earnings (table; or adjusted EPS × diluted shares where only per-share figures are published; = GAAP where none)', 'memo', 'm1',
      data='adj_ni', flow=True)
    S('e_pubni', '  Company-published adjusted net earnings (segment / EBITDA schedule, from FY2015)', 'memo', 'm1', data='adj_ni_pub', flow=True)
    S('e_sh', '  Weighted-average diluted shares (m)', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("sh_dil")}),{V("sh_dil")},"")')
    S('e_eps', 'Adjusted EPS – diluted, continuing operations ($) (model bridge)', 'eps_total', 'ps', all=ratio('e_adjni', 'e_sh'))
    S('e_pub', '  Company-published adjusted EPS ($)', 'eps_memo', 'ps', data='adj_eps')
    S('e_chk', '  Check: model vs company-published (should be 0.00; ±0.015 rounding where adjusted net earnings are tabled)', 'check', 'ps',
      hist=lambda: f'=IF(AND(ISNUMBER({V("e_pub")}),ISNUMBER({V("e_eps")})),IF(ABS({V("e_eps")}-{V("e_pub")})<=0.0151,0,ROUND({V("e_eps")}-{V("e_pub")},2)),"n/p")')
    S('e_pub_nxt', '  Memo: adjusted EPS as re-presented in the following year\'s releases (years kept as originally reported; FY2024 on the FY2025 definition) ($)', 'eps_memo', 'ps',
      data='adj_eps_nxt')
    S('e_eps_g', '  Adjusted EPS y/y %', 'growth', 'pct', all=growth('e_eps'))
    S('e_int_adj', '  Adjusted interest expense (interest − adjusting items in interest)', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("is_int")}),{V("is_int")}-N({V("e_int")}),"")')
    S('e_adjebt', '  Adjusted earnings before tax (adjusted EBIT − adjusted interest)', 'line', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("o_adj")}),{V("o_adj")}-N({V("e_int_adj")}),"")')
    S('e_adjtax', '  Adjusted income tax (adjusted earnings before tax − adjusted net earnings)', 'line', 'm1', flow=True,
      hist=lambda: f'=IF(AND(ISNUMBER({V("e_adjni")}),ISNUMBER({V("e_adjebt")})),{V("e_adjebt")}-{V("e_adjni")},"")',
      fc=lambda: f'={V("e_adjebt")}*{V("e_rate")}')
    S('e_rate', '  Adjusted effective tax rate', 'pct', 'pct', all=ratio('e_adjtax', 'e_adjebt'), qe=lambda: f'={PT("pt_etr")}', ae=lambda: f'={V("is_etr")}',
      note='FY27 guided ~22.5% (GAAP and adjusted). Forecast = GAAP effective tax rate.')
    S('e_def', '  Definition / basis (company adjusted EPS definition)', 'text', 'gen')
    blank()

    # ------------------------------------------------------------------ growth & margins
    S('sec_gm', 'GROWTH & MARGINS', 'section', note='GROWTH & MARGINS (consolidated) — forecast outputs')
    S('gm_rev', '  Net sales y/y %', 'growth', 'pct', all=growth('is_rev'))
    S('gm_ad', '  A&D net sales y/y %', 'growth', 'pct', all=growth('ad_rev'))
    S('gm_usg', '  USG net sales y/y % (incl. Megger from FY27)', 'growth', 'pct', all=growth('usgt_rev'))
    S('gm_test', '  Test net sales y/y %', 'growth', 'pct', all=growth('test_rev'))
    S('gc_ad', '  Contribution to net-sales growth — A&D (pp)', 'growth', 'pct',
      all=lambda: (f'=IFERROR(({V("ad_rev")}-{P("ad_rev")})/{P("g_rev")},"")' if CTX.col.prior else None))
    S('gc_usg', '  Contribution to net-sales growth — USG incl. Megger (pp)', 'growth', 'pct',
      all=lambda: (f'=IFERROR(({V("usgt_rev")}-{P("usgt_rev")})/{P("g_rev")},"")' if CTX.col.prior else None))
    S('gm_adjop', '  Adjusted EBIT y/y %', 'growth', 'pct', all=growth('o_adj'))
    S('gm_ebitda', '  Adjusted EBITDA y/y %', 'growth', 'pct', all=growth('r_adj'))
    S('gm_op', '  EBIT (GAAP) y/y %', 'growth', 'pct', all=growth('is_ebit'))
    S('gm_ni', '  Earnings from continuing operations y/y %', 'growth', 'pct', all=growth('is_cont'))
    S('gm_eps', '  Adjusted EPS y/y %', 'growth', 'pct', all=growth('e_eps'))
    S('gm_gm', '  Gross margin %', 'pct', 'pct', all=ratio('is_gp', 'is_rev'))
    S('gm_adjop_m', '  Adjusted EBIT margin %', 'pct', 'pct', all=ratio('o_adj', 'is_rev'))
    S('gm_inc', '  Incremental adjusted EBIT margin (Δ adjusted EBIT / Δ net sales)', 'pct', 'pct', all=incr('o_adj', 'is_rev'))
    S('gm_ebitda_m', '  Adjusted EBITDA margin %', 'pct', 'pct', all=ratio('r_adj', 'is_rev'))
    S('gm_op_m', '  EBIT margin (GAAP) %', 'pct', 'pct', all=ratio('is_ebit', 'is_rev'))
    S('gm_net_m', '  Net margin (continuing operations) %', 'pct', 'pct', all=ratio('is_cont', 'is_rev'))
    S('gm_sga', '  SG&A % of net sales', 'pct', 'pct', all=ratio('is_sga', 'is_rev'))
    S('gm_bkl', '  Backlog / LTM net sales (x)', 'line', 'x2', all=lambda: (f'=IF(AND(ISNUMBER({V("bkl_tot")}),{1 if CTX.col.q is None else 0}=1),IFERROR({V("bkl_tot")}/{V("is_rev")},""),"")'))
    blank()
