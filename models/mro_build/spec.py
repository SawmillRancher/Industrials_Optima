"""Row specification of the MRO Model sheet, part 1 (MLM template layout and process):
segment build (Engines, Airframes: revenue x adjusted operating margin; corporate costs; Garden Grove incident overlay) ->
group adjusted operating profit and FY26 guidance calibration (H2/26E = guidance end-point - H1 actual) -> cost drivers and
adjusting items -> IFRS income statement -> statutory-to-adjusted bridges -> growth & margins."""
from fw import *

def CH(r):
    return f'CHOOSE(MATCH({SW},{{"Bull","Base","Bear"}},0),${SBULL}${r},${SBASE}${r},${SBEAR}${r})'
def PT(name): return f'${SBASE}${SC[name]}'
SC = {}

def growth(key):
    def f():
        if CTX.col.prior is None or CTX.col.year - 1 in MEMO_YEARS: return None
        return f'=IF(AND(ISNUMBER({V(key)}),ISNUMBER({P(key)})),IFERROR({V(key)}/{P(key)}-1,""),"")'
    return f
def ratio(n, d): return lambda: f'=IF(AND(ISNUMBER({V(n)}),ISNUMBER({V(d)})),IFERROR({V(n)}/{V(d)},""),"")'
def incr(n, d):
    def f():
        if CTX.col.prior is None or CTX.col.year - 1 in MEMO_YEARS: return None
        return f'=IF(AND(ISNUMBER({V(n)}),ISNUMBER({P(n)})),IFERROR(({V(n)}-{P(n)})/({V(d)}-{P(d)}),""),"")'
    return f
def nsum(keys): return '+'.join(f'N({V(k)})' for k in keys)
def link(key): return lambda: f'=IF(ISNUMBER({V(key)}),{V(key)},"")'
def QEa(key): return f'${QE}${R[key]}'                    # H2/26E (absolute)
def QEc(key): return f'{QE}{R[key]}'                      # H2/26E
def ACT(key): return f'{H1}{R[key]}'                      # H1/26 actual
def ACT0(key): return f'{PH1}{R[key]}'                    # H1/25 actual
def B1(key): return f'{LQ}{R[key]}'                       # 30-Jun-2026 balance
def E(key): return f'{E26}{R[key]}'                       # 2026E

SEG = [('eng', 'Engines', 'ENG'), ('air', 'Airframes', 'AIR')]
ADJ = ['d_amort', 'd_restr', 'd_deriv', 'd_acqd', 'd_impair', 'd_eqs', 'd_gg', 'd_oadj']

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
    SCEN_ROWS.append((r, 'pt_hdr', 'H2/26E and FY26 point estimates (all cases)', None, None, None, None)); r += 1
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
    S('sec_seg', 'SEGMENT P&L — ENGINES · AIRFRAMES (revenue × adjusted operating margin) + CORPORATE', 'section',
      note='SEGMENT BUILD — modelling logic (segment revenue → adjusted operating profit at the segment margin → + corporate costs = group adjusted operating profit → IFRS income statement)')
    blank()
    descr = {'eng': 'Engines (GKN Aerospace: tier-one engine structures and components; risk and revenue sharing partnerships (RRSPs) on 19 engine programmes; parts repair; governmental)',
             'air': 'Airframes ("Structures" until 2025: civil and defence aerostructures, wiring (EWIS), transparencies; Airbus, Boeing, Lockheed Martin, business jets)'}
    for s, title, code in SEG:
        S(f'{s}_hdr', descr[s], 'block', note=f'{title.upper()} — modelling logic')
        if s == 'eng':
            S('eng_rev', '  Engines — revenue', 'line_b', 'm', data='eng_rev', flow=True,
              qe=lambda: f'={CH(SC["out_erev"])}-{ACT("eng_rev")}', ae=lambda: f'={P("eng_rev")}*(1+{V("eng_g")})',
              note='H2/26E = FY26 Engines revenue guidance end-point (scenario: high / mid / low) − H1 actual. 2027E+: prior year × (1 + scenario growth lever).')
        else:
            S('air_rev', '  Airframes — revenue', 'line_b', 'm', data='air_rev', flow=True,
              qe=lambda: f'={CH(SC["out_arev"])}+{E("gg_rev")}-{ACT("air_rev")}',
              ae=lambda: f'=({P("air_rev")}-{P("gg_rev")})*(1+{V("air_g")})+{V("gg_rev")}',
              note=('H2/26E = FY26 Airframes revenue guidance end-point (excludes Garden Grove) + FY26 Garden Grove revenue impact − H1 actual. '
                    '2027E+: (prior year excluding the Garden Grove impact) × (1 + scenario growth lever) + Garden Grove impact of the year.'))
        S(f'{s}_g', '  Revenue y/y % (reported, GBP)', 'growth', 'pct', all=growth(f'{s}_rev'),
          ae=lambda code=code: '=' + CH(SC[f'{code}_G'][CTX.col.year]),
          note='2027E–2031E: scenario lever (Bull/Base/Bear table →). Airframes lever applies to revenue excluding the Garden Grove impact.' if s == 'eng' else None)
        S(f'{s}_mix', '  % of group revenue', 'pct', 'pct', all=ratio(f'{s}_rev', 'g_rev'))
        if s == 'eng':
            S('eng_oi', '  Engines — adjusted operating profit', 'line', 'm', data='eng_oi', flow=True,
              qe=lambda: f'={CH(SC["out_eop"])}-{ACT("eng_oi")}', ae=lambda: f'={V("eng_rev")}*{V("eng_m")}',
              note='Company measure (before amortisation of acquired intangibles and other adjusting items). H2/26E = FY26 Engines guidance end-point − H1 actual. 2027E+: revenue × margin lever.')
            S('eng_m', '  Engines adjusted operating margin %', 'pct', 'pct', all=ratio('eng_oi', 'eng_rev'), ae=lambda: '=' + CH(SC['ENG_M'][CTX.col.year]))
        else:
            S('air_oi', '  Airframes — adjusted operating profit', 'line', 'm', data='air_oi', flow=True,
              qe=lambda: f'={CH(SC["out_aop"])}+{E("gg_op")}-{ACT("air_oi")}',
              ae=lambda: f'=({V("air_rev")}-{V("gg_rev")})*{V("air_mx")}+{V("gg_op")}',
              note='H2/26E = FY26 Airframes guidance end-point (excludes Garden Grove) + FY26 Garden Grove profit impact − H1 actual. 2027E+: revenue excl. Garden Grove × margin lever + Garden Grove impact.')
            S('air_m', '  Airframes adjusted operating margin % (reported)', 'pct', 'pct', all=ratio('air_oi', 'air_rev'))
            S('air_mx', '  Airframes adjusted operating margin % excluding the Garden Grove impact', 'pct', 'pct',
              all=lambda: f'=IF(ISNUMBER({V("air_oi")}),IFERROR(({V("air_oi")}-N({V("gg_op")}))/({V("air_rev")}-N({V("gg_rev")})),""),"")',
              ae=lambda: '=' + CH(SC['AIR_M'][CTX.col.year]),
              note='H1/26: 7.2% as stated by the company (6.3% reported). 2027E+: scenario lever.')
        S(f'{s}_inc', '  Incremental adjusted operating margin (Δ profit / Δ revenue)', 'pct', 'pct', all=incr(f'{s}_oi', f'{s}_rev'))
        S(f'{s}_op', f'  Memo: {title} statutory operating profit / (loss) (after adjusting items)', 'memo', 'm', data=f'{s}_op', flow=True)
        S(f'{s}_capex', f'  Memo: {title} capital expenditure (PP&E, software & development; segment note)', 'memo', 'm', data=f'{s}_capex', flow=True)
        S(f'{s}_dep', f'  Memo: {title} depreciation of owned assets (segment note)', 'memo', 'm', data=f'{s}_dep', flow=True)
        if s == 'eng':
            S('vc', '  Memo: variable consideration / unbilled work done recognised in the period (RRSP aftermarket revenue billed in later years)', 'memo', 'm',
              data='vc', flow=True, e26=lambda: '=' + CH(SC['out_vc']), ae_in=V0['vc'], note=V0['vc_note'])
            S('vc_pct', '    % of Engines revenue', 'pct', 'pct', all=ratio('vc', 'eng_rev'))
        blank()
    S('gg_hdr', 'Garden Grove incident (Airframes transparencies site, California; May-2026) — impact versus the pre-incident plan', 'block',
      note='GARDEN GROVE — company-stated impact (trading update 18-Nov-2026, appendix); guidance excludes it, the model layers it on top')
    S('gg_rev', '  Revenue impact (GBPm, negative = lost revenue)', 'line', 'm', data='gg_rev', flow=True, noh2=True,
      qe=lambda: f'={E("gg_rev")}-{ACT("gg_rev")}', e26=lambda: '=' + CH(SC['gg_rev']), ae_in=V0['gg_rev'], note=V0['gg_note'])
    S('gg_op', '  Adjusted operating profit impact (GBPm)', 'line', 'm', data='gg_op', flow=True, noh2=True,
      qe=lambda: f'={E("gg_op")}-{ACT("gg_op")}', e26=lambda: '=' + CH(SC['gg_op']), ae_in=V0['gg_op'],
      note='H1/26 actual −9 (company); FY26E −40 to −45 (scenario). 2027E: residual impact during the phased return to normal output (assumption); 0 thereafter.')
    blank()
    S('co_hdr', 'Corporate (head office costs, incl. the Performance Share Plan charge)', 'block', note='CORPORATE — adjusted operating loss of the corporate cost centre')
    S('corp', '  Corporate — adjusted operating loss', 'line', 'm', data='corp', flow=True,
      qe=lambda: f'={PT("pt_corp")}-{ACT("corp")}', ae=lambda: f'={P("corp")}*(1+{V("corp_g")})',
      note='FY26 guidance: PLC costs c.£(35)m. H2/26E = guidance − H1 actual. 2027E+: prior year × (1 + growth input).')
    S('corp_g', '  Corporate costs y/y %', 'growth', 'pct', all=growth('corp'), ae_in=0.03)
    S('corp_op', '  Memo: Corporate statutory operating profit / (loss) (incl. derivative fair-value movements)', 'memo', 'm', data='corp_op', flow=True)
    blank()
    S('mx_hdr', 'Memo: pre-demerger history and revenue by destination', 'block', note='MEMO — context rows; FY2019–21 are not comparable with the continuing group')
    S('aero_rev_memo', '  Aerospace segment adjusted revenue, pre-demerger Melrose group, as originally reported (FY2019–21)', 'memo', 'm', data='aero_rev_memo', memo19=True,
      note=('Not comparable: the pre-demerger "Aerospace" segment as reported in each year\'s Final Results (adjusted revenue incl. the share of equity-accounted investments); '
            'it included businesses since sold or closed. Shown for the COVID trough only; not used in any calculation.'))
    S('aero_oi_memo', '  Aerospace segment adjusted operating profit, as originally reported (FY2019–21)', 'memo', 'm', data='aero_oi_memo', memo19=True)
    S('aero_m_memo', '    Adjusted operating margin %', 'pct', 'pct', memo19=True,
      hist=lambda: (f'=IFERROR({V("aero_oi_memo")}/{V("aero_rev_memo")},"")' if CTX.col.year in MEMO_YEARS else None))
    for k, lab in (('geo_uk', 'UK'), ('geo_eu', 'Rest of Europe'), ('geo_na', 'North America'), ('geo_oth', 'Other')):
        S(k, f'  Revenue by destination — {lab}', 'memo', 'm', data=k, flow=True)
    S('geo_chk', '  Check: revenue by destination vs revenue (should be 0)', 'check', 'm',
      hist=lambda: f'=IF(ISNUMBER({V("geo_uk")}),IF(ABS({V("geo_uk")}+{V("geo_eu")}+{V("geo_na")}+{V("geo_oth")}-{V("is_rev")})<=1.01,0,ROUND({V("geo_uk")}+{V("geo_eu")}+{V("geo_na")}+{V("geo_oth")}-{V("is_rev")},0)),"")')
    S('geo_na_p', '  North America % of revenue', 'pct', 'pct', all=ratio('geo_na', 'is_rev'))
    S('gc_eng', '  Contribution to group revenue growth — Engines (pp)', 'growth', 'pct',
      all=lambda: (f'=IF(AND(ISNUMBER({V("eng_rev")}),ISNUMBER({P("eng_rev")})),IFERROR(({V("eng_rev")}-{P("eng_rev")})/{P("g_rev")},""),"")' if CTX.col.prior else None))
    S('gc_air', '  Contribution to group revenue growth — Airframes (pp)', 'growth', 'pct',
      all=lambda: (f'=IF(AND(ISNUMBER({V("air_rev")}),ISNUMBER({P("air_rev")})),IFERROR(({V("air_rev")}-{P("air_rev")})/{P("g_rev")},""),"")' if CTX.col.prior else None))
    blank()

    # ------------------------------------------------------------------ group total & guidance
    S('g_hdr', 'Group Total — revenue & adjusted operating profit (segment build) → FY26 guidance', 'block', note='GROUP TOTAL (CONSOLIDATED) — modelling logic')
    S('g_rev', 'Revenue (segment build)', 'total', 'm', all=lambda: f'=IF(ISNUMBER({V("eng_rev")}),{V("eng_rev")}+{V("air_rev")},"")', note='Σ segment revenue.')
    S('g_rev_g', '  Revenue y/y %', 'growth', 'pct', all=growth('g_rev'))
    S('g_chk_rev', '  Check: segment build vs consolidated revenue (should be 0)', 'check', 'm',
      all=lambda: f'=IF(ISNUMBER({V("g_rev")}),IF(ABS({V("g_rev")}-{V("is_rev")})<=1.01,0,ROUND({V("g_rev")}-{V("is_rev")},0)),"")')
    S('g_adj', 'Adjusted operating profit (segment build)', 'total', 'm',
      all=lambda: f'=IF(ISNUMBER({V("eng_oi")}),{V("eng_oi")}+{V("air_oi")}+{V("corp")},"")',
      note="Σ segment adjusted operating profit + corporate. Melrose's headline profit measure (company definition); drives the IFRS income statement below.")
    S('g_adjm', '  Adjusted operating margin %', 'pct', 'pct', all=ratio('g_adj', 'is_rev'))
    S('g_adj_g', '  Adjusted operating profit y/y %', 'growth', 'pct', all=growth('g_adj'))
    S('g_chk_adj', '  Check: segment build vs adjusted operating profit bridge (should be 0)', 'check', 'm',
      all=lambda: f'=IF(AND(ISNUMBER({V("g_adj")}),ISNUMBER({V("o_adj")})),IF(ABS({V("g_adj")}-{V("o_adj")})<=1.01,0,ROUND({V("g_adj")}-{V("o_adj")},0)),"")')
    S('cal_rev', '  Memo: FY26 revenue guidance, excluding Garden Grove (scenario end-point; company RNS — not on EDGAR, unverified)', 'memo', 'm',
      e26=lambda: '=' + CH(SC['out_rev']), note=V0['rev_guid_note'])
    S('cal_rev_chk', '  Check: FY26 revenue excluding the Garden Grove impact vs guidance end-point (should be 0)', 'check', 'm',
      e26=lambda: f'=ROUND({V("g_rev")}-{V("gg_rev")}-{V("cal_rev")},0)')
    S('cal_op', '  Memo: FY26 adjusted operating profit guidance, excluding Garden Grove (scenario end-point; not on EDGAR, unverified)', 'memo', 'm',
      e26=lambda: '=' + CH(SC['out_op']), note=V0['op_guid_note'])
    S('cal_op_chk', '  Check: FY26 adjusted operating profit excluding the Garden Grove impact vs guidance end-point (should be 0)', 'check', 'm',
      e26=lambda: f'=ROUND({V("g_adj")}-{V("gg_op")}-{V("cal_op")},0)')
    S('cal_fcf', '  Memo: FY26 free cash flow guidance, excluding Garden Grove (scenario end-point) — information, not forced', 'memo', 'm', e26=lambda: '=' + CH(SC['out_fcf']),
      note='Guided £150–200m after interest and tax (incl. a factoring inflow of £30–50m), excluding Garden Grove (FY26E cash impact £(70)–(80)m). Company RNS; not on EDGAR — unverified.')
    S('cal_fcf_d', '  Model FY26 free cash flow − (guidance + Garden Grove cash impact) (information)', 'memo_calc', 'm',
      e26=lambda: f'={V("fcf")}-({V("cal_fcf")}+{PT("pt_gg_tot")})')
    blank()

    # ------------------------------------------------------------------ cost drivers
    S('d_hdr', 'Cost drivers, D&A & adjusting items', 'block', note='COST DRIVERS — inputs that drive forecast cost lines (H2/26E: point estimates; 2027E+: % of revenue or inputs)')
    S('d_dda', '  Depreciation & amortisation in adjusted operating profit (PP&E, right-of-use assets, software & development costs)', 'line', 'm', flow=True,
      all=lambda: f'=IF(AND(ISNUMBER({V("d_dep")}),ISNUMBER({V("d_sw")})),{V("d_dep")}+{V("d_sw")},"")',
      note='Cash-flow note: depreciation of property, plant and equipment + amortisation of computer software and development costs (= the D&A of company adjusted EBITDA).')
    S('d_dep', '  Depreciation of property, plant and equipment (owned and leased)', 'line', 'm', data='cf_dep', flow=True,
      qe=lambda: f'={PT("pt_dep")}', ae=lambda: f'={V("is_rev")}*{V("d_dep_pct")}')
    S('d_dep_pct', '  Depreciation % of revenue', 'pct', 'pct', all=ratio('d_dep', 'is_rev'), ae_in=V0['dep_pct'])
    S('d_sw', '  Amortisation of computer software and development costs', 'line', 'm', data='cf_sw', flow=True,
      qe=lambda: f'={PT("pt_sw")}', ae=lambda: f'={V("is_rev")}*{V("d_sw_pct")}')
    S('d_sw_pct', '  Software & development amortisation % of revenue', 'pct', 'pct', all=ratio('d_sw', 'is_rev'), ae_in=V0['sw_pct'])
    S('d_opx', '  Operating expenses before adjusting items % of revenue (derived: gross profit − adjusted operating profit)', 'pct', 'pct',
      all=lambda: f'=IF(AND(ISNUMBER({V("is_gp")}),ISNUMBER({V("o_adj")})),IFERROR(({V("is_gp")}-{V("o_adj")})/{V("is_rev")},""),"")',
      qe=lambda: f'={ACT("d_opx")}', ae_in=V0['opx_pct'],
      note=('Presentation driver only: gross profit less adjusted operating profit (treats all adjusting items as operating expenses). Forecast gross profit = adjusted operating profit + this ratio × revenue; '
            'H2/26E = H1/26 ratio; 2027E+ input.'))
    S('d_adj_h', '  Adjusting items (pre-tax; excluded from adjusted operating profit by the company; forecast inputs):', 'sub', 'gen')
    S('d_amort', '  Amortisation of intangible assets acquired in business combinations', 'line', 'm', data='oa_amort', flow=True, labkey='oa_amort_lab',
      qe=lambda: f'={PT("pt_amort")}', ae_in=V0['amort'], note=V0['amort_note'])
    S('d_restr', '  Restructuring costs', 'line', 'm', data='oa_restr', flow=True, labkey='oa_restr_lab', qe=lambda: f'={PT("pt_restr")}', ae_in=V0['restr'],
      note='Multi-year restructuring programme completed in 2025 (cumulative charge £313m). Forecast input: nil.')
    S('d_deriv', '  (Gains) / losses on derivatives and associated financial assets and liabilities', 'line', 'm', data='oa_deriv', flow=True, labkey='oa_deriv_lab', fc=lambda: '=0',
      note='Fair-value movements on forward FX contracts not hedge-accounted. Not forecast (0).')
    S('d_acqd', '  Acquisition and disposal related (gains) / losses', 'line', 'm', data='oa_acqd', flow=True, labkey='oa_acqd_lab', fc=lambda: '=0')
    S('d_impair', '  Impairment of assets', 'line', 'm', data='oa_impair', flow=True, labkey='oa_impair_lab', fc=lambda: '=0')
    S('d_eqs', '  Melrose equity-settled compensation scheme charges', 'line', 'm', data='oa_eqs', flow=True, labkey='oa_eqs_lab', fc=lambda: '=0')
    S('d_gg', '  Garden Grove incident costs (claims programme, legal and other costs, fines)', 'line', 'm', data='oa_gg', flow=True, labkey='oa_gg_lab',
      qe=lambda: f'={PT("pt_gg_pl")}', ae_in=0.0, note=V0['gg_exc_note'])
    S('d_oadj', '  Other adjusting items (net changes in fair value items, other)', 'line', 'm', data='oa_oth', flow=True, labkey='oa_oth_lab', fc=lambda: '=0')
    S('d_cash', '  Cash paid on restructuring, Garden Grove and other provisions (forecast input, positive = outflow)', 'driver', 'm',
      qe=lambda: f'={PT("pt_prov_cash")}', ae_in=V0['prov_cash'], note=V0['prov_cash_note'])
    blank()

    # ------------------------------------------------------------------ INCOME STATEMENT
    S('sec_is', 'CONSOLIDATED INCOME STATEMENT (IFRS, continuing operations)', 'section',
      note='CONSOLIDATED IS — forecast logic (operating profit = adjusted operating profit − adjusting items; gross profit via the operating-expense ratio)')
    S('is_rev', 'Revenue', 'total', 'm', data='rev', flow=True, fc=lambda: f'={V("g_rev")}', note='Forecast linked to the segment build.')
    S('is_cos', 'Cost of sales', 'line', 'm', data='cos', flow=True, fc=lambda: f'={V("is_rev")}-{V("is_gp")}')
    S('is_gp', 'Gross profit', 'line_b', 'm', hist=lambda: f'=IF(ISNUMBER({V("is_cos")}),{V("is_rev")}-{V("is_cos")},"")',
      qe=lambda: f'={V("g_adj")}+{V("is_rev")}*{V("d_opx")}', e26=lambda: f'={H1}{R["is_gp"]}+{QE}{R["is_gp"]}', ae=lambda: f'={V("g_adj")}+{V("is_rev")}*{V("d_opx")}', note='Forecast = adjusted operating profit + operating expenses before adjusting items (ratio in the cost drivers).')
    S('is_gm', '  Gross margin %', 'pct', 'pct', all=ratio('is_gp', 'is_rev'))
    S('is_opex', 'Operating expenses (net; incl. adjusting items)', 'line', 'm', data='opex', flow=True, fc=lambda: f'={V("is_gp")}-{V("is_op")}')
    S('is_op', 'Operating profit / (loss)', 'total', 'm', hist=lambda: f'=IF(ISNUMBER({V("is_gp")}),{V("is_gp")}-{V("is_opex")},"")',
      fc=lambda: f'={V("g_adj")}-{V("o_tot")}', note='Forecast = adjusted operating profit − adjusting items.')
    S('is_op_m', '  Operating margin %', 'pct', 'pct', all=ratio('is_op', 'is_rev'))
    S('is_fc', 'Finance costs', 'line', 'm', data='fin_cost', flow=True, qe=lambda: f'={PT("pt_fin")}', ae=lambda: f'={V("fin_debt")}+{V("fin_lease")}+{V("fin_oth")}',
      note='H2/26E point estimate. 2027E+ = interest on borrowings (incl. factoring charges) + interest on lease obligations + other finance costs (schedules; opening balances, no circularity).')
    S('is_fi', 'Finance income', 'line', 'm', data='fin_inc', flow=True, qe=lambda: '=0', ae=lambda: f'={P("cf_end")}*{V("ds_r_cash")}')
    S('is_pbt', 'Profit / (loss) before tax', 'line_b', 'm', all=lambda: f'=IF(ISNUMBER({V("is_op")}),{V("is_op")}-{V("is_fc")}+{V("is_fi")},"")')
    S('is_tax', 'Tax charge / (credit)', 'line', 'm', data='tax', flow=True, fc=lambda: f'={V("e_adjtax")}+{V("e_tax")}',
      note='Forecast = tax on adjusted profit before tax (adjusted rate) less the tax effect of adjusting items.')
    S('is_etr', '  Effective tax rate (statutory)', 'pct', 'pct', all=ratio('is_tax', 'is_pbt'))
    S('is_pat', 'Profit / (loss) after tax from continuing operations', 'total', 'm', all=lambda: f'=IF(ISNUMBER({V("is_pbt")}),{V("is_pbt")}-{V("is_tax")},"")')
    S('is_pat_chk', '  Check: profit after tax vs reported (should be 0; ±1 rounding)', 'check', 'm',
      hist=lambda: f'=IF(ISNUMBER({V("is_pat_pub")}),IF(ABS({V("is_pat")}-{V("is_pat_pub")})<=1.01,0,ROUND({V("is_pat")}-{V("is_pat_pub")},0)),"")')
    S('is_pat_pub', '  Memo: profit / (loss) after tax from continuing operations, as reported', 'memo', 'm', data='pat', flow=True)
    S('is_disc', '  Memo: loss from discontinued operations (Dowlais, demerged 20-Apr-2023; other disposals in 2022)', 'memo', 'm', data='disc', flow=True, fc=lambda: '=0')
    S('is_nci', '  Memo: profit attributable to non-controlling interests (within discontinued operations; none since the demerger)', 'memo', 'm', data='nci', flow=True, fc=lambda: '=0')
    S('is_dda', '  Memo: total depreciation & amortisation (incl. amortisation of acquired intangibles)', 'memo_calc', 'm',
      all=lambda: f'=IF(ISNUMBER({V("d_dda")}),{V("d_dda")}+{V("d_amort")},"")')
    S('eps_hdr', '(Earnings per share — continuing operations; pence)', 'sub', 'gen')
    S('sh_basic', '  Weighted-average basic shares (m)', 'line', 'm1', data='sh_b', avg=True,
      qe=lambda: f'={B1("bs_shares")}-${E26}${R["bb_sh"]}*0.5', ae=lambda: f'=AVERAGE({V("bb_beg")},{V("bb_end")})',
      note=('1-for-3 share consolidation on 20-Apr-2023 (with the Dowlais demerger): FY2022 and H1/22 are the restated, post-consolidation comparatives. H2 history = 2 × FY − H1 (time-weighted). '
            'H2/26E: shares in issue at 30-Jun-2026 − H2 buybacks (mid-period). 2027E+: average of beginning and ending shares.'))
    S('sh_dil', '  Weighted-average diluted shares (m)', 'line', 'm1', data='sh_d', avg=True,
      qe=lambda: f'={V("sh_basic")}+({H1}{R["sh_dil"]}-{H1}{R["sh_basic"]})', ae=lambda: f'={V("sh_basic")}+{V("ds_dil")}')
    S('eps_dil', 'EPS – diluted, continuing operations (pence)', 'eps_total', 'ps',
      all=lambda: f'=IF(ISNUMBER({V("sh_dil")}),IFERROR({V("is_pat")}/IF({V("is_pat")}<0,{V("sh_basic")},{V("sh_dil")})*100,""),"")',
      note='Profit after tax (continuing) / weighted diluted shares × 100; basic shares in loss-making periods (anti-dilutive), as reported.')
    S('eps_dil_g', '  EPS – diluted y/y %', 'growth', 'pct', all=growth('eps_dil'))
    S('eps_pub', '  Memo: EPS – diluted, continuing operations, as reported (pence)', 'eps_memo', 'ps', data='eps_d')
    S('eps_chk', '  Check: model vs reported diluted EPS (should be 0.0; ±0.1p rounding)', 'check', 'ps',
      hist=lambda: f'=IF(AND(ISNUMBER({V("eps_pub")}),ISNUMBER({V("eps_dil")})),IF(ABS({V("eps_dil")}-{V("eps_pub")})<=0.151,0,ROUND({V("eps_dil")}-{V("eps_pub")},1)),"n/p")')
    S('dps', '  Dividend per share declared for the period (pence; H1 = interim, H2 = final)', 'line', 'ps', data='dps', flow=True,
      qe_in=V0['dps_fin26'], ae=lambda: f'={P("dps")}*(1+{V("dps_g")})', note=V0['dps_note'])
    S('dps_g', '  Dividend per share growth %', 'driver', 'pct', all=growth('dps'), ae_in=V0['dps_g'])
    blank()

    # ------------------------------------------------------------------ RECON 1
    S('sec_r1', 'RECONCILIATION: OPERATING PROFIT → ADJUSTED OPERATING PROFIT (company definition, results note 4a)', 'section',
      note='ADJUSTED OPERATING PROFIT — per note 4 "Reconciliation of adjusted profit measures"; the items of each period are in the cell comments of the cost-driver rows')
    S('o_op', 'Operating profit / (loss) (IFRS)', 'line_b', 'm', all=lambda: f'={V("is_op")}')
    for k, lab, d in (('o_amort', '  (+) Amortisation of intangible assets acquired in business combinations', 'd_amort'), ('o_restr', '  (+) Restructuring costs', 'd_restr'),
                      ('o_deriv', '  (+) (Gains) / losses on derivatives and associated financial assets and liabilities', 'd_deriv'),
                      ('o_acqd', '  (+) Acquisition and disposal related (gains) / losses', 'd_acqd'), ('o_impair', '  (+) Impairment of assets', 'd_impair'),
                      ('o_eqs', '  (+) Melrose equity-settled compensation scheme charges', 'd_eqs'), ('o_gg', '  (+) Garden Grove incident costs', 'd_gg'),
                      ('o_oth', '  (+) Other adjusting items', 'd_oadj')):
        S(k, lab, 'line', 'm', all=lambda d=d: f'={V(d)}')
    S('o_tot', '  Total adjusting items (pre-tax)', 'line_b', 'm',
      all=lambda: f'=IF(ISNUMBER({V("o_amort")}),{nsum(["o_amort", "o_restr", "o_deriv", "o_acqd", "o_impair", "o_eqs", "o_gg", "o_oth"])},"")')
    S('o_adj', '  = Adjusted operating profit (model bridge)', 'total', 'm', all=lambda: f'=IF(ISNUMBER({V("o_op")}),{V("o_op")}+{V("o_tot")},"")',
      note='Rebuilt from the published reconciliation items; forecast = operating profit + forecast adjusting items (equals the segment build — check in the Group block).')
    S('o_adj_m', '  Adjusted operating margin %', 'pct', 'pct', all=ratio('o_adj', 'is_rev'))
    S('o_pub', '  Company-published adjusted operating profit', 'memo', 'm', data='adj_op_pub', flow=True)
    S('o_chk', '  Check: model bridge vs company-published (should be 0)', 'check', 'm',
      hist=lambda: f'=IF(ISNUMBER({V("o_pub")}),IF(ABS({V("o_adj")}-{V("o_pub")})<=1.01,0,ROUND({V("o_adj")}-{V("o_pub")},0)),"n/p")')
    S('o_def', '  Definition / basis (company adjusted definition in force)', 'text', 'gen',
      note='Basis changes are flagged in the column where they take effect (cell comment gives the detail).')
    S('o_adj_g', '  Adjusted operating profit y/y %', 'growth', 'pct', all=growth('o_adj'))
    S('o_inc', '  Incremental adjusted operating margin (Δ adjusted operating profit / Δ revenue)', 'pct', 'pct', all=incr('o_adj', 'is_rev'))
    blank()

    # ------------------------------------------------------------------ RECON 2
    S('sec_r2', 'RECONCILIATION: ADJUSTED OPERATING PROFIT → ADJUSTED EBITDA (company definition, results glossary)', 'section',
      note='ADJUSTED EBITDA — adjusted operating profit + depreciation of PP&E + amortisation of computer software and development costs (glossary; published for full years)')
    S('r_op', 'Adjusted operating profit', 'line_b', 'm', all=lambda: f'={V("o_adj")}')
    S('r_dep', '  (+) Depreciation of property, plant and equipment', 'line', 'm', all=lambda: f'={V("d_dep")}')
    S('r_sw', '  (+) Amortisation of computer software and development costs', 'line', 'm', all=lambda: f'={V("d_sw")}')
    S('r_adj', '  = Adjusted EBITDA', 'total', 'm', all=lambda: f'=IF(AND(ISNUMBER({V("r_op")}),ISNUMBER({V("r_dep")})),{V("r_op")}+{V("r_dep")}+{V("r_sw")},"")',
      note='Company definition. Used for leverage (net debt / adjusted EBITDA) and EV / EBITDA. The banking-covenant measure deducts an imputed lease charge (memo row).')
    S('r_adj_m', '  Adjusted EBITDA margin %', 'pct', 'pct', all=ratio('r_adj', 'is_rev'))
    S('r_adj_pub', '  Company-published adjusted EBITDA (full years, from FY2024)', 'memo', 'm', data='ebitda_pub', noh2=True)
    S('r_chk', '  Check: model vs company-published adjusted EBITDA (should be 0)', 'check', 'm',
      hist=lambda: f'=IF(AND(ISNUMBER({V("r_adj_pub")}),ISNUMBER({V("r_adj")})),IF(ABS({V("r_adj")}-{V("r_adj_pub")})<=1.01,0,ROUND({V("r_adj")}-{V("r_adj_pub")},0)),"n/p")')
    S('r_cov', '  Memo: adjusted EBITDA for banking-covenant leverage purposes, last twelve months (as published)', 'memo', 'm', data='ebitda_cov', noh2=True,
      note='After an imputed lease charge and other covenant adjustments; twelve months to the period end. 31-Dec-2022 and 30-Jun-2022 figures in the source include Dowlais and are not shown.')
    S('r_ebit_h', 'To adjusted operating profit, full-cost (for NOPAT, ROIC and the DCF):', 'sub', 'gen')
    S('r_ddan', '  (−) Total depreciation & amortisation (incl. amortisation of acquired intangibles)', 'line', 'm', all=lambda: f'=IF(ISNUMBER({V("is_dda")}),-{V("is_dda")},"")')
    S('r_ebit', '  = Adjusted operating profit, full-cost (adjusted EBITDA − total D&A; = adjusted operating profit − amortisation of acquired intangibles)', 'total', 'm',
      all=lambda: f'=IF(ISNUMBER({V("r_adj")}),{V("r_adj")}+{V("r_ddan")},"")',
      note='Charges the amortisation of the intangibles acquired with GKN (2018), which the company adjusts out; consistent with invested capital that includes those intangibles.')
    S('r_ebit_m', '  Adjusted operating profit (full-cost) margin %', 'pct', 'pct', all=ratio('r_ebit', 'is_rev'))
    S('r_cash', '  Memo: cash paid on restructuring and provisions (cash-flow statement; adjusting items in cash; deducted in the DCF)', 'memo_calc', 'm',
      all=lambda: f'=IF(ISNUMBER({V("cf_restr")}),-{V("cf_restr")},"")')
    blank()

    # ------------------------------------------------------------------ RECON 3
    S('sec_r3', 'RECONCILIATION: PROFIT AFTER TAX → ADJUSTED PROFIT AFTER TAX → ADJUSTED DILUTED EPS (company definition, note 4)', 'section',
      note='ADJUSTED EPS — profit after tax (continuing) + adjusting items to operating profit and finance costs − tax effect of the adjustments (note 4b / 4c)')
    S('e_ni', 'Profit / (loss) after tax, continuing operations (IFRS)', 'line_b', 'm', all=lambda: f'={V("is_pat")}')
    S('e_op', '  (+) Adjusting items to operating profit (pre-tax; bridge above)', 'line', 'm', all=lambda: f'={V("o_tot")}')
    S('e_fin', '  (+) Adjusting items within finance costs and income (2022–23: bond settlement gains, fair-value changes)', 'line', 'm', data='oa_fin', flow=True,
      labkey='oa_fin_lab', fc=lambda: '=0')
    S('e_tax', '  (−) Tax effect of the adjustments & adjusting tax items', 'line', 'm', data='oa_tax', flow=True, labkey='oa_tax_lab',
      fc=lambda: f'=-({V("o_tot")}-{V("d_gg")}*{V("e_gg_nd")})*{V("e_txr")}',
      note='Historical: note 4c. Forecast: −(adjusting items less the non-deductible share of Garden Grove costs) × tax-effect rate.')
    S('e_txr', '  Tax-effect rate on adjusting items (forecast input)', 'driver', 'pct', qe_in=0.24, ae_in=0.24,
      note='H1/26: 46 / 193 = 23.8%; FY2024: 145 / 544 = 26.7%. Input 24% (blend of UK 25%, US and Swedish rates on amortisation of acquired intangibles).')
    S('e_gg_nd', '  Share of Garden Grove costs assumed not tax-deductible (fines and penalties; input)', 'driver', 'pct', qe_in=round(18 / 125.5, 3), ae_in=0.0,
      note='Fines and penalties c.£18m of the H2/26E Garden Grove charge are assumed non-deductible (assumption).')
    S('e_adjni', '  = Adjusted profit after tax (model bridge)', 'total', 'm',
      all=lambda: f'=IF(ISNUMBER({V("e_tax")}),{V("e_ni")}+{V("e_op")}+N({V("e_fin")})+{V("e_tax")},"")')
    S('e_pubni', '  Company-published adjusted profit after tax', 'memo', 'm', data='adj_pat_pub', flow=True)
    S('e_ni_chk', '  Check: model vs company-published adjusted profit after tax (should be 0)', 'check', 'm',
      hist=lambda: f'=IF(AND(ISNUMBER({V("e_pubni")}),ISNUMBER({V("e_adjni")})),IF(ABS({V("e_adjni")}-{V("e_pubni")})<=1.01,0,ROUND({V("e_adjni")}-{V("e_pubni")},0)),"n/p")')
    S('e_sh', '  Weighted-average diluted shares for adjusted EPS (m)', 'line', 'm1', data='sh_da', avg=True, qe=lambda: f'={V("sh_dil")}', ae=lambda: f'={V("sh_dil")}',
      note='As published in the EPS note (in 2023 the adjusted measure used more dilutive shares than the statutory one).')
    S('e_eps', 'Adjusted EPS – diluted (pence) (model bridge)', 'eps_total', 'ps',
      all=lambda: f'=IF(AND(ISNUMBER({V("e_adjni")}),ISNUMBER({V("e_sh")})),IFERROR({V("e_adjni")}/{V("e_sh")}*100,""),"")')
    S('e_pub', '  Company-published adjusted diluted EPS (pence)', 'eps_memo', 'ps', data='e_pub')
    S('e_chk', '  Check: model vs company-published (should be 0.0; ±0.1p rounding)', 'check', 'ps',
      hist=lambda: f'=IF(AND(ISNUMBER({V("e_pub")}),ISNUMBER({V("e_eps")})),IF(ABS({V("e_eps")}-{V("e_pub")})<=0.151,0,ROUND({V("e_eps")}-{V("e_pub")},1)),"n/p")')
    S('e_eps_g', '  Adjusted EPS y/y %', 'growth', 'pct', all=growth('e_eps'))
    S('e_adjebt', '  Adjusted profit before tax (adjusted operating profit − finance costs + finance income + finance adjusting items)', 'line', 'm',
      all=lambda: f'=IF(ISNUMBER({V("o_adj")}),{V("o_adj")}-N({V("is_fc")})+N({V("is_fi")})+N({V("e_fin")}),"")')
    S('e_pbt_pub', '  Company-published adjusted profit before tax', 'memo', 'm', data='adj_pbt_pub', flow=True)
    S('e_pbt_chk', '  Check: model vs company-published adjusted profit before tax (should be 0)', 'check', 'm',
      hist=lambda: f'=IF(AND(ISNUMBER({V("e_pbt_pub")}),ISNUMBER({V("e_adjebt")})),IF(ABS({V("e_adjebt")}-{V("e_pbt_pub")})<=1.01,0,ROUND({V("e_adjebt")}-{V("e_pbt_pub")},0)),"n/p")')
    S('e_adjtax', '  Adjusted tax charge (adjusted profit before tax − adjusted profit after tax)', 'line', 'm', flow=True,
      hist=lambda: f'=IF(AND(ISNUMBER({V("e_adjni")}),ISNUMBER({V("e_adjebt")})),{V("e_adjebt")}-{V("e_adjni")},"")',
      fc=lambda: f'={V("e_adjebt")}*{V("e_rate")}')
    S('e_rate', '  Adjusted effective tax rate', 'pct', 'pct', all=ratio('e_adjtax', 'e_adjebt'), qe=lambda: f'={PT("pt_etr")}', ae_in=V0['etr'],
      note='H1/26 21.3%, FY2025 20.4%. H2/26E point estimate; 2027E+ input.')
    S('e_def', '  Definition / basis (company adjusted EPS definition)', 'text', 'gen')
    blank()

    # ------------------------------------------------------------------ growth & margins
    S('sec_gm', 'GROWTH & MARGINS', 'section', note='GROWTH & MARGINS (consolidated) — forecast outputs')
    S('gm_rev', '  Revenue y/y %', 'growth', 'pct', all=growth('is_rev'))
    S('gm_eng', '  Engines revenue y/y %', 'growth', 'pct', all=growth('eng_rev'))
    S('gm_air', '  Airframes revenue y/y %', 'growth', 'pct', all=growth('air_rev'))
    S('gm_adjop', '  Adjusted operating profit y/y %', 'growth', 'pct', all=growth('o_adj'))
    S('gm_ebitda', '  Adjusted EBITDA y/y %', 'growth', 'pct', all=growth('r_adj'))
    S('gm_op', '  Operating profit (IFRS) y/y %', 'growth', 'pct', all=growth('is_op'))
    S('gm_ni', '  Adjusted profit after tax y/y %', 'growth', 'pct', all=growth('e_adjni'))
    S('gm_eps', '  Adjusted EPS y/y %', 'growth', 'pct', all=growth('e_eps'))
    S('gm_gm', '  Gross margin %', 'pct', 'pct', all=ratio('is_gp', 'is_rev'))
    S('gm_adjop_m', '  Adjusted operating margin %', 'pct', 'pct', all=ratio('o_adj', 'is_rev'))
    S('gm_inc', '  Incremental adjusted operating margin (Δ adjusted operating profit / Δ revenue)', 'pct', 'pct', all=incr('o_adj', 'is_rev'))
    S('gm_ebitda_m', '  Adjusted EBITDA margin %', 'pct', 'pct', all=ratio('r_adj', 'is_rev'))
    S('gm_op_m', '  Operating margin (IFRS) %', 'pct', 'pct', all=ratio('is_op', 'is_rev'))
    S('gm_net_m', '  Adjusted net margin %', 'pct', 'pct', all=ratio('e_adjni', 'is_rev'))
    blank()
