"""Row specification part 2: cash flow, share schedule, balance sheet, working capital, schedules (Megger PPA, debt, leverage-target
buybacks), ratios, valuation. Forecast columns: FY2027E (rolled from the 30-Sep-2026 balance sheet + FY27 flows + Megger at
1-Oct-2026) and FY2028E-FY2031E; the FY27 quarterly columns carry the P&L only."""
from fw import *
from spec import CH, PT, SC, ratio, growth, nsum, B1, Y26

def build_spec2(V0):
    S = add
    A = lambda: CTX.col.c == A26          # FY2026 column (valuation base)
    # ------------------------------------------------------------------ CASH FLOW
    S('sec_cf', 'CONSOLIDATED STATEMENT OF CASH FLOWS (as originally reported; incl. discontinued operations)', 'section',
      note='CASH FLOW — forecast logic (annual; quarters = discrete, derived from year-to-date statements)')
    S('cf_ni', 'Net earnings (incl. discontinued operations)', 'line', 'm1', data='cf_ni', flow=True, fc=lambda: f'={V("is_ni")}')
    S('cf_adj', 'Non-cash items:', 'sub', 'gen')
    S('cf_dda', '  Depreciation & amortization', 'line', 'm1', data='cf_dda', flow=True, fc=lambda: f'={V("is_dda")}')
    S('cf_sbc', '  Stock compensation expense', 'line', 'm1', data='cf_sbc', flow=True, fc=lambda: f'={V("is_sbc")}')
    S('cf_def', '  Effect of deferred taxes', 'line', 'm1', data='cf_deftax', flow=True, fc=lambda: f'=-{V("d_amort")}*{V0["dtl_unwind"]}',
      note='Forecast: unwind of the deferred tax liability on acquired intangibles (amortization × 25%; assumption).')
    S('cf_wc', '  Changes in assets & liabilities and other operating items, net (derived)', 'line', 'm1', data='cf_wc', flow=True,
      e26=lambda: (f'=-({V("wc_nwc")}-{B1("wc_nwc")})+{V("ppa_nwc")}'),
      ae=lambda: f'=-({V("wc_nwc")}-{P("wc_nwc")})',
      note=('History: net cash from operating activities − net earnings − D&A − stock compensation − deferred taxes (includes discontinued operations, pension '
            'contributions and other items). Forecast: −Δ operating working capital (balance sheet); FY27 excludes the working capital acquired with Megger.'))
    S('cf_cfo', 'Net cash provided by operating activities (total)', 'line_b', 'm1', data='cf_cfo', flow=True, fc=lambda: f'=SUM({V("cf_ni")}:{V("cf_wc")})')
    S('cf_cfo_disc', '  Memo: of which discontinued operations', 'memo', 'm1', data='cf_cfo_disc', flow=True, fc=lambda: '=0')
    S('cf_capex', 'Capital expenditures', 'line', 'm1', data='cf_capex', flow=True, fc=lambda: f'=-{V("is_rev")}*{V("capex_pct")}')
    S('cf_capsw', 'Additions to capitalized software and other', 'line', 'm1', data='cf_capsw', flow=True, fc=lambda: f'=-{V("is_rev")}*{V("capsw_pct")}')
    S('cf_acq', 'Acquisition of businesses, net of cash acquired', 'line', 'm1', data='cf_acq', flow=True,
      e26=lambda: f'=-{V("ppa_cash")}', ae=lambda: f'=-{V("m_spend")}',
      note='FY2027E: Megger cash consideration ($922m, 1-Oct-2026; post-closing adjustment not yet known). 2028E+: M&A lever.')
    S('cf_oinv', 'Other investing activities, net (divestiture proceeds, disc. ops; derived)', 'line', 'm1', data='cf_oinv', flow=True, fc=lambda: '=0')
    S('cf_cfi', 'Net cash used by investing activities', 'line_b', 'm1', data='cf_cfi', flow=True, fc=lambda: f'=SUM({V("cf_capex")}:{V("cf_oinv")})')
    S('cf_bb', 'Purchases of common stock into treasury', 'line', 'm1', data='cf_bb', flow=True, e26=lambda: f'=-{V("bb_cash")}', ae=lambda: f'=-{V("lev_bb")}',
      note='FY2027E: scenario input (deleveraging after Megger; $200m programme to 30-Sep-2027 unused in FY25-26). 2028E+ = leverage plug.')
    S('cf_div', 'Dividends paid', 'line', 'm1', data='cf_div', flow=True, fc=lambda: f'=-{V("dps")}*{V("bb_beg")}')
    S('cf_debt', 'Net borrowings / (repayments) of debt', 'line', 'm1', data='cf_debt', flow=True, fc=lambda: f'={V("ds_net")}',
      note='Proceeds from debt less principal payments. Forecast per the debt schedule (FY27: ~$1.0bn borrowed at the Megger close, former revolver repaid; surplus cash swept to prepay the facilities).')
    S('cf_ofin', 'Other financing activities, net (option proceeds, debt costs, withholding; derived)', 'line', 'm1', data='cf_ofin', flow=True, fc=lambda: f'=-{V("ds_cost")}')
    S('cf_cff', 'Net cash provided by (used by) financing activities', 'line_b', 'm1', data='cf_cff', flow=True, fc=lambda: f'=SUM({V("cf_bb")}:{V("cf_ofin")})')
    S('cf_fx', 'Effect of exchange rate changes on cash', 'line', 'm1', data='cf_fx', flow=True, fc=lambda: '=0')
    S('cf_net', 'Net change in cash and cash equivalents', 'line', 'm1', data='cf_net', flow=True,
      hist=lambda: f'=IF(ISNUMBER({V("cf_cfo")}),{V("cf_cfo")}+{V("cf_cfi")}+{V("cf_cff")}+N({V("cf_fx")}),"")',
      fc=lambda: f'={V("cf_cfo")}+{V("cf_cfi")}+{V("cf_cff")}+{V("cf_fx")}')
    S('cf_beg', 'Cash — beginning of period', 'line', 'm1', data='cf_beg', fc=lambda: f'={P("cf_end")}')
    S('cf_end', 'Cash — end of period', 'line_b', 'm1', data='cf_end', fc=lambda: f'={V("cf_beg")}+{V("cf_net")}')
    S('cf_chk1', '  Check: beginning cash + CFO + CFI + CFF + FX = ending cash (should be 0)', 'check', 'm1',
      all=lambda: f'=IF(AND(ISNUMBER({V("cf_beg")}),ISNUMBER({V("cf_cfo")})),IF(ABS({V("cf_beg")}+{V("cf_net")}-{V("cf_end")})<=0.15,0,ROUND({V("cf_beg")}+{V("cf_net")}-{V("cf_end")},1)),"")')
    S('cf_chk2', '  Check: CFO = sum of operating lines (should be 0)', 'check', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("cf_ni")}),IF(ABS(SUM({V("cf_ni")}:{V("cf_wc")})-{V("cf_cfo")})<=0.15,0,ROUND(SUM({V("cf_ni")}:{V("cf_wc")})-{V("cf_cfo")},1)),"")')
    S('cf_memo', '(Memo)', 'sub', 'gen')
    S('capx_tot', 'Capital expenditures incl. capitalized software', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("cf_capex")}),{V("cf_capex")}+N({V("cf_capsw")}),"")')
    S('fcf', 'Free cash flow (model definition: CFO − capital expenditures − capitalized software)', 'total', 'm1',
      all=lambda: f'=IF(AND(ISNUMBER({V("cf_cfo")}),ISNUMBER({V("cf_capex")})),{V("cf_cfo")}+{V("capx_tot")},"")',
      note='ESCO publishes no free-cash-flow reconciliation table; model definition, including discontinued-operations cash flows as reported.')
    S('fcf_g', '  FCF y/y %', 'growth', 'pct', all=growth('fcf'))
    S('fcf_m', '  FCF % of net sales', 'pct', 'pct', all=ratio('fcf', 'is_rev'))
    S('fcf_conv', '  FCF / adjusted net earnings conversion %', 'pct', 'pct', all=ratio('fcf', 'e_adjni'))
    S('fcf_ps', '  FCF per diluted share ($)', 'line', 'ps', all=ratio('fcf', 'sh_dil'))
    S('fcf_eb', '  FCF / adjusted EBITDA %', 'pct', 'pct', all=ratio('fcf', 'r_adj'))
    S('capex_h', 'Capex ratios', 'sub', 'gen')
    S('capex_pct', '  Capital expenditures % of net sales', 'pct', 'pct', all=lambda: f'=IF(ISNUMBER({V("cf_capex")}),IFERROR(-{V("cf_capex")}/{V("is_rev")},""),"")',
      e26_in=V0['capex_pct'], ae_in=V0['capex_pct'], note='Input: FY2024-26 2.6-3.6% of sales (assumption, incl. Megger).')
    S('capsw_pct', '  Capitalized software & other % of net sales', 'pct', 'pct', all=lambda: f'=IF(ISNUMBER({V("cf_capsw")}),IFERROR(-{V("cf_capsw")}/{V("is_rev")},""),"")',
      e26_in=V0['capsw_pct'], ae_in=V0['capsw_pct'])
    S('capex_dep', '  Capex incl. software / adjusted D&A (x)', 'line', 'x2', all=lambda: f'=IF(ISNUMBER({V("capx_tot")}),IFERROR(-{V("capx_tot")}/{V("d_adjda")},""),"")')
    blank()

    # ------------------------------------------------------------------ SHARES
    S('sec_bb', 'SHARE BUYBACK SCHEDULE', 'section', note='SHARES — 2027E begins from shares outstanding at 30-Sep-2026 + 5.10m Megger consideration shares; 2028E+ buybacks via the leverage plug')
    S('bb_px', '  Avg buyback price ($)', 'line', 'm2', e26=lambda: f'={Y26("v_px")}', ae=lambda: f'={P("bb_px")}*(1+{V("ds_pxg")})')
    S('bb_cash', '  Buyback cash deployed (USDm)', 'line', 'm', e26=lambda: f'={CH(SC["bb27"])}', ae=lambda: f'=-{V("cf_bb")}')
    S('bb_sh', '  Implied shares repurchased (m)', 'line', 'm2', e26=lambda: f'=IFERROR({V("bb_cash")}/{V("bb_px")},0)', ae=lambda: f'=IFERROR({V("bb_cash")}/{V("bb_px")},0)')
    S('bb_iss', '  Shares issued under equity plans (m)', 'driver', 'm2', e26_in=V0['iss_ae'], ae_in=V0['iss_ae'])
    S('bb_meg', '  Shares issued as Megger consideration (m)', 'driver', 'm2', e26=lambda: f'={V("ppa_sh")}', ae_in=0.0)
    S('bb_beg', '  Beginning shares outstanding (m)', 'line', 'm1', e26=lambda: f'={B1("bs_shares")}', ae=lambda: f'={P("bb_end")}',
      note='2027E begins from shares outstanding at 30-Sep-2026 (30,968,909 issued − 5,056,771 treasury; FY26 10-K Note 8).')
    S('bb_end', '  Ending shares outstanding (m)', 'line', 'm1', e26=lambda: f'={V("bb_beg")}-{V("bb_sh")}+{V("bb_iss")}+{V("bb_meg")}', ae=lambda: f'={V("bb_beg")}-{V("bb_sh")}+{V("bb_iss")}+{V("bb_meg")}')
    S('bb_pct', '  % of shares repurchased', 'pct', 'pct', e26=ratio('bb_sh', 'bb_beg'), ae=ratio('bb_sh', 'bb_beg'))
    S('bb_cum', '  Memo: cumulative shares repurchased from FY2027 (m)', 'memo', 'm1', e26=lambda: f'={V("bb_sh")}', ae=lambda: f'={P("bb_cum")}+{V("bb_sh")}')
    S('bb_cover', '  Memo: shares outstanding at 15-Nov-2026 (FY26 10-K cover, after the Megger shares)', 'memo', 'm1', e26_in=MAN['shares']['cover_2026_11_15'])
    blank()

    # ------------------------------------------------------------------ BALANCE SHEET
    S('sec_bs', 'CONSOLIDATED BALANCE SHEET (condensed, as in the releases)', 'section',
      note='BS FORECAST — 2027E rolled forward from the 30-Sep-2026 balance sheet + FY27 flows + Megger (PPA schedule); 2028E+ from prior year end')
    S('bs_a', 'ASSETS', 'sub', 'gen')
    S('bs_cash', '  Cash and cash equivalents', 'line', 'm1', data='bs_cash', bs=True, fc=lambda: f'={V("cf_end")}')
    S('bs_ar', '  Accounts receivable, net', 'line', 'm1', data='bs_ar', bs=True, fc=lambda: f'={V("wc_rev")}*{V("wc_dso")}/365')
    S('bs_ltc', '  Contract assets (costs & estimated earnings on long-term contracts)', 'line', 'm1', data='bs_ltc', bs=True, fc=lambda: f'={V("wc_rev")}*{V("wc_cap")}')
    S('bs_inv', '  Inventories', 'line', 'm1', data='bs_inv', bs=True, fc=lambda: f'={V("wc_cogs")}*{V("wc_dio")}/365')
    S('bs_oca', '  Other current assets (incl. deferred taxes, held for sale)', 'line', 'm1', data='bs_oca', bs=True, fc=lambda: f'={V("wc_rev")}*{V("wc_ocap")}')
    S('bs_tca', 'Total current assets', 'line_b', 'm1', all=lambda: f'=IF(ISNUMBER({V("bs_cash")}),SUM({V("bs_cash")}:{V("bs_oca")}),"")')
    S('bs_ppe', '  Property, plant & equipment, net (forecast incl. capitalized software)', 'line', 'm1', data='bs_ppe', bs=True,
      fc=lambda: f'={P("bs_ppe")}-{V("capx_tot")}-{V("d_adjda")}+N({V("ppa_ppe")})+{V("m_spend")}*{V("m_ppe")}',
      note='Roll-forward: prior + capex + capitalized software − adjusted D&A (depreciation and software / other amortization) + acquired PP&E.')
    S('bs_int', '  Intangible assets, net', 'line', 'm1', data='bs_int', bs=True,
      fc=lambda: f'={P("bs_int")}-{V("d_amort")}+N({V("ppa_intang")})+{V("m_spend")}*{V("m_intp")}', note='Roll-forward: prior − acquisition amortization + acquired intangibles.')
    S('bs_gw', '  Goodwill', 'line', 'm1', data='bs_gw', bs=True, fc=lambda: f'={P("bs_gw")}+N({V("ppa_gw")})+{V("m_spend")}*(1-{V("m_ppe")}-{V("m_intp")})')
    S('bs_rou', '  Operating lease assets (from FY2020)', 'line', 'm1', data='bs_rou', bs=True, fc=lambda: f'={P("bs_rou")}')
    S('bs_onca', '  Other assets (incl. held for sale, derived)', 'line', 'm1', data='bs_onca', bs=True, fc=lambda: f'={P("bs_onca")}')
    S('bs_ta', 'TOTAL ASSETS', 'total', 'm1', all=lambda: f'=IF(ISNUMBER({V("bs_cash")}),{V("bs_tca")}+SUM({V("bs_ppe")}:{V("bs_onca")}),"")')
    S('bs_l', "LIABILITIES AND SHAREHOLDERS' EQUITY", 'sub', 'gen')
    S('bs_std', '  Current maturities of long-term debt & short-term borrowings', 'line', 'm1', data='bs_std', bs=True, fc=lambda: f'=MIN({V("ds_total")},{V("ds_mat")})')
    S('bs_ap', '  Accounts payable', 'line', 'm1', data='bs_ap', bs=True, fc=lambda: f'={V("wc_cogs")}*{V("wc_dpo")}/365')
    S('bs_defrev', '  Contract liabilities (current portion of deferred revenue to FY2018)', 'line', 'm1', data='bs_defrev', bs=True, fc=lambda: f'={V("wc_rev")}*{V("wc_clp")}')
    S('bs_ocl', '  Other current liabilities (incl. income tax payable, held for sale)', 'line', 'm1', data='bs_ocl', bs=True, fc=lambda: f'={V("wc_rev")}*{V("wc_oclp")}')
    S('bs_tcl', 'Total current liabilities', 'line_b', 'm1', all=lambda: f'=IF(ISNUMBER({V("bs_ap")}),SUM({V("bs_std")}:{V("bs_ocl")}),"")')
    S('bs_ltd', '  Long-term debt', 'line', 'm1', data='bs_ltd', bs=True, fc=lambda: f'={V("ds_total")}-{V("bs_std")}')
    S('bs_ol', '  Deferred tax, lease & other liabilities (derived)', 'line', 'm1', data='bs_ol', bs=True,
      fc=lambda: f'={P("bs_ol")}+{V("cf_def")}+N({V("ppa_dtl")})', note='+ deferred-tax movement + DTL recognised in the Megger PPA (assumption).')
    S('bs_tl', 'Total liabilities', 'line_b', 'm1', all=lambda: f'=IF(ISNUMBER({V("bs_ap")}),{V("bs_tcl")}+{V("bs_ltd")}+{V("bs_ol")},"")')
    S('bs_eq', "  Shareholders' equity", 'line', 'm1', data='bs_eq', bs=True,
      fc=lambda: f'={P("bs_eq")}+{V("is_ni")}+{V("cf_div")}+{V("cf_bb")}+{V("cf_sbc")}+N({V("ppa_equity")})',
      note='+ net earnings − dividends − repurchases + stock compensation + shares issued for Megger (FY27; OCI / FX translation held flat).')
    S('bs_nci', '  Noncontrolling interests (none)', 'line', 'm1', all=lambda: '=0' if CTX.col.q is None and CTX.col.year >= 2026 else None)
    S('bs_tle', "TOTAL LIABILITIES AND SHAREHOLDERS' EQUITY", 'total', 'm1', all=lambda: f'=IF(ISNUMBER({V("bs_tl")}),{V("bs_tl")}+{V("bs_eq")}+N({V("bs_nci")}),"")')
    S('bs_chk', 'BS tie-out check (TA − TL&E)', 'check', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("bs_ta")}),IF(ABS({V("bs_ta")}-{V("bs_tle")})<=0.15,0,ROUND({V("bs_ta")}-{V("bs_tle")},1)),"")')
    S('bs_chk_ta', '  Check: model total assets vs reported (should be 0)', 'check', 'm1',
      hist=lambda: f'=IF(ISNUMBER({V("bs_ta_pub")}),IF(ABS({V("bs_ta")}-{V("bs_ta_pub")})<=0.15,0,ROUND({V("bs_ta")}-{V("bs_ta_pub")},1)),"")')
    S('bs_ta_pub', '  Memo: total assets as reported', 'memo', 'm1', data='bs_ta', bs=True)
    S('bs_chk_cash', '  Check: BS cash vs cash-flow ending cash (should be 0)', 'check', 'm1',
      all=lambda: f'=IF(AND(ISNUMBER({V("bs_cash")}),ISNUMBER({V("cf_end")})),IF(ABS({V("bs_cash")}-{V("cf_end")})<=0.15,0,ROUND({V("bs_cash")}-{V("cf_end")},1)),"")')
    S('bs_shares', '  Memo: shares outstanding at period end (issued less treasury, m; XBRL)', 'memo', 'm1', data='bs_shares', bs=True, fc=lambda: f'={V("bb_end")}')
    blank()

    # ------------------------------------------------------------------ WORKING CAPITAL
    S('sec_wc', 'WORKING CAPITAL & CASH CONVERSION', 'section', note='WORKING CAPITAL — forecast drivers (blue = input; fiscal-year-end levels)')
    S('wc_rev', '  Net sales — annualised (quarters × 4)', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("is_rev")}),{V("is_rev")}*{4 if CTX.col.q else 1},"")')
    S('wc_cogs', '  Cost of sales — annualised', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("is_cogs")}),{V("is_cogs")}*{4 if CTX.col.q else 1},"")')
    for k, lab, num_, den, nf, key in (('wc_dso', 'DSO — receivables / net sales × 365', 'bs_ar', 'wc_rev', 'd', 'dso'),
                                       ('wc_dio', 'Inventory days — inventories / cost of sales × 365', 'bs_inv', 'wc_cogs', 'd', 'dio'),
                                       ('wc_dpo', 'Payable days — payables / cost of sales × 365', 'bs_ap', 'wc_cogs', 'd', 'dpo')):
        S(k, f'  {lab}', 'line', nf, hist=lambda num_=num_, den=den: f'=IFERROR({V(num_)}/{V(den)}*365,"")', e26_in=V0['wc'][key], ae_in=V0['wc'][key])
    for k, lab, num_, key in (('wc_cap', 'Contract assets % of net sales', 'bs_ltc', 'cap'), ('wc_ocap', 'Other current assets % of net sales', 'bs_oca', 'ocap'),
                              ('wc_clp', 'Contract liabilities % of net sales', 'bs_defrev', 'clp'), ('wc_oclp', 'Other current liabilities % of net sales', 'bs_ocl', 'oclp')):
        S(k, f'  {lab}', 'pct', 'pct', hist=lambda num_=num_: f'=IFERROR({V(num_)}/{V("wc_rev")},"")', e26_in=V0['wc'][key], ae_in=V0['wc'][key],
          note=V0['wc']['note'] if k == 'wc_oclp' else None)
    S('wc_nwc', '  Operating NWC (receivables + contract assets + inventories + other CA − payables − contract liabilities − other CL)', 'line', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("bs_ar")}),{V("bs_ar")}+{V("bs_ltc")}+{V("bs_inv")}+{V("bs_oca")}-{V("bs_ap")}-{V("bs_defrev")}-{V("bs_ocl")},"")')
    S('wc_nwc_p', '  NWC % of net sales', 'pct', 'pct', all=lambda: f'=IF(ISNUMBER({V("wc_nwc")}),IFERROR({V("wc_nwc")}/{V("wc_rev")},""),"")')
    S('wc_dnwc', '  ΔNWC (y/y)', 'line', 'm1', all=lambda: (f'=IF(AND(ISNUMBER({V("wc_nwc")}),ISNUMBER({P("wc_nwc")})),{V("wc_nwc")}-{P("wc_nwc")},"")' if CTX.col.prior else None))
    blank()

    # ------------------------------------------------------------------ SCHEDULES
    S('sec_sch', 'BALANCE SHEET FORECAST SCHEDULES', 'section', note='BS FORECAST SCHEDULES — explicit driver assumptions')
    S('ppa_h', 'Megger acquisition (closed 1-Oct-2026) — consideration & ILLUSTRATIVE purchase-price allocation (FY2027E column; assumption, replace with the Q1 FY27 10-Q)', 'sub', 'gen')
    S('ppa_cons', '  Total consideration ($m; ~$2.3bn, 8-K 2-Oct-2026)', 'sched', 'm1', e26=lambda: f'={V("ppa_cash")}+{V("ppa_equity")}')
    S('ppa_cash', '  Cash consideration ($922m)', 'sched', 'm1', e26_in=MAN['megger']['cash'])
    S('ppa_sh', '  Consideration shares issued (m)', 'sched', 'm2', e26_in=MAN['megger']['shares_m'])
    S('ppa_equity', '  Equity consideration ($m; ~$2.3bn − $922m cash ≈ $1.4bn per the FY26 10-K)', 'sched', 'm1', e26_in=MAN['megger']['equity_value'])
    S('ppa_nwc', '  Operating working capital acquired (assumption: FY27 Megger revenue × FY2026 ESCO NWC % of sales)', 'sched', 'm1',
      e26=lambda: f'={V("mg_rev")}*{Y26("wc_nwc_p")}')
    S('ppa_ppe', '  Property, plant & equipment (assumption: 10% of Megger revenue)', 'sched', 'm1', e26=lambda: f'={V("mg_rev")}*0.10')
    S('ppa_intang', '  Intangible assets (assumption: 45% of consideration)', 'sched', 'm1', e26=lambda: f'={V("ppa_cons")}*{PT("pt_mg_intp")}',
      note=MAN['megger']['ppa_note'])
    S('ppa_dtl', '  Deferred tax liabilities on intangibles (assumption: 25%)', 'sched', 'm1', e26=lambda: f'={V("ppa_intang")}*{V0["dtl_unwind"]}')
    S('ppa_gw', '  Goodwill (residual)', 'sched', 'm1', e26=lambda: f'={V("ppa_cons")}-{V("ppa_nwc")}-{V("ppa_ppe")}-{V("ppa_intang")}+{V("ppa_dtl")}')
    S('ppa_chk', '  Check: assets acquired − liabilities assumed − consideration (should be 0)', 'check', 'm1',
      e26=lambda: f'=ROUND({V("ppa_nwc")}+{V("ppa_ppe")}+{V("ppa_intang")}+{V("ppa_gw")}-{V("ppa_dtl")}-{V("ppa_cons")},1)')
    S('ppa_ev', '  Memo: EV / FY27 Megger revenue (x)', 'memo_calc', 'x2', e26=lambda: f'=IFERROR({V("ppa_cons")}/{V("mg_rev")},"")')
    S('rf_h', 'Share count & pricing', 'sub', 'gen')
    S('ds_dil', '  Dilutive securities (m shares; PSUs & RSUs)', 'sched', 'm1', ae_in=V0['dil'])
    S('ds_pxg', '  Share-price appreciation % (buyback pricing)', 'sched', 'pct', ae_in=0.08)
    S('ds_h', 'Debt schedule (senior secured credit facilities from 1-Oct-2026: $500m revolver, $500m TLA, $500m TLB; surplus cash prepays the facilities)', 'sub', 'gen')
    S('ds_total', '  Total debt (current maturities + long-term debt)', 'sched', 'm1',
      hist=lambda: f'=IF(ISNUMBER({V("bs_ltd")}),N({V("bs_std")})+{V("bs_ltd")},"")', fc=lambda: f'={V("ds_fac")}', note=MAN['debt']['at_2026_09_30'])
    S('ds_old', '  Former credit facility repaid at the Megger close', 'sched', 'm1', e26=lambda: f'={B1("ds_total")}', ae_in=0.0)
    S('ds_draw', '  New borrowing at the Megger close (TLA, TLB and revolver; ~$1.0bn)', 'sched', 'm1', e26_in=MAN['debt']['borrowed_at_close'], ae_in=0.0,
      note=MAN['debt']['new_facility'])
    S('ds_cost', '  Debt issuance costs paid (input)', 'sched', 'm1', e26_in=V0['ds_cost'], ae_in=0.0)
    S('ds_pre', '  Cash before facility prepayments / draws (opening cash + CFO + CFI + buybacks + dividends + other financing + FX + new borrowing − former facility)', 'sched', 'm1',
      fc=lambda: f'={V("cf_beg")}+{V("cf_cfo")}+{V("cf_cfi")}+{V("cf_bb")}+{V("cf_div")}+{V("cf_ofin")}+{V("cf_fx")}+{V("ds_draw")}-{V("ds_old")}')
    S('ds_min', '  Minimum cash balance', 'sched', 'm1', e26_in=V0['min_cash'], ae_in=V0['min_cash'])
    S('ds_fac', '  Senior secured facilities outstanding (year end)', 'sched', 'm1',
      e26=lambda: f'=MAX(0,{V("ds_draw")}+{V("ds_min")}-{V("ds_pre")})', ae=lambda: f'=MAX(0,{P("ds_fac")}+{V("ds_min")}-{V("ds_pre")})',
      note='New borrowing at close; surplus cash above the minimum balance prepays the facilities (prepayable at par — assumption; amortization schedule not disclosed), shortfalls are drawn.')
    S('ds_head', '  Memo: headroom vs the $1.5bn facilities ($500m revolver + $500m TLA + $500m TLB)', 'memo_calc', 'm1', fc=lambda: f'=1500-{V("ds_fac")}')
    S('ds_mat', '  Current maturities (input; term-loan amortization not disclosed)', 'sched', 'm1', e26_in=0.0, ae_in=0.0)
    S('ds_net', '  Net issuance / (repayment)', 'sched', 'm1', fc=lambda: f'=IFERROR({V("ds_total")}-{P("ds_total")},"")')
    S('ds_r', '  Interest rate on opening debt %', 'sched', 'pct', ae_in=V0['r_debt'], note=V0['r_note'])
    S('ds_fees', '  Commitment / facility fees & debt-cost amortization ($m)', 'sched', 'm1', ae_in=V0['fees'])
    S('ds_r_cash', '  Interest income yield on opening cash %', 'sched', 'pct', ae_in=0.02)
    S('lev_h', 'Leverage-targeted buybacks (repurchases plug to a target net debt / adjusted EBITDA, 2028E+)', 'sub', 'gen')
    S('lev_min', '  Target net debt / adjusted EBITDA (x) (scenario)', 'sched', 'x', ae=lambda: '=' + CH(SC['LEV']), note=V0['lev_note'])
    S('lev_pre', '  Net debt before buybacks (year end)', 'sched', 'm1',
      ae=lambda: f'={P("ds_total")}-{P("cf_end")}-{V("cf_cfo")}-{V("cf_cfi")}-{V("cf_div")}-{V("cf_ofin")}-{V("cf_fx")}')
    S('lev_tgt', '  Target net debt = target leverage × adjusted EBITDA', 'sched', 'm1', ae=lambda: f'={V("lev_min")}*{V("r_adj")}')
    S('lev_bb', '  Share repurchases: plug to target leverage', 'sched', 'm1', ae=lambda: f'=MAX(0,{V("lev_tgt")}-{V("lev_pre")})',
      note='Cash beyond the leverage target is returned via buybacks; below it, free cash flow prepays the facilities.')
    S('hr_h', 'Historical reference (driver context)', 'sub', 'gen')
    S('hr_dda', '  Total D&A % of net sales', 'pct', 'pct', all=ratio('is_dda', 'is_rev'))
    S('hr_amort', '  Acquisition-related amortization % of net sales', 'pct', 'pct', all=ratio('d_amort', 'is_rev'))
    S('hr_int', '  Interest expense ÷ average total debt %', 'pct', 'pct',
      all=lambda: (f'=IFERROR({V("is_int")}*{4 if CTX.col.q else 1}/AVERAGE({V("ds_total")},{(CTX.col.prevq if CTX.col.q else CTX.col.prior)}{R["ds_total"]}),"")'
                   if (CTX.col.prevq if CTX.col.q else CTX.col.prior) and CTX.col.kind != 'QE' else None))
    blank()

    # ------------------------------------------------------------------ RATIOS
    S('sec_ra', 'RATIO ANALYSIS', 'section', note='RETURNS — annual columns (NOPAT on adjusted EBIT before acquisition amortization, less cash adjusting items)')
    S('ra_h', 'DuPont decomposition of ROIC', 'sub', 'gen')
    S('ra_ebit', 'Adjusted EBIT less cash adjusting items', 'line', 'm1', ann=True, all=lambda: f'=IF(ISNUMBER({V("r_ebit")}),{V("r_ebit")}-N({V("r_cash")}),"")')
    S('ra_t', 'Effective tax rate (adjusted)', 'line', 'pct', ann=True, all=lambda: f'=IFERROR({V("e_rate")}+0,0.25)')
    S('ra_nopat', 'NOPAT = Adjusted EBIT × (1 − tax rate)', 'line', 'm1', ann=True, all=lambda: f'=IFERROR({V("ra_ebit")}*(1-{V("ra_t")}),"n/a")')
    S('ra_ic', 'Invested capital (IC) = Equity + Net debt', 'line', 'm1', ann=True, all=lambda: f'=IFERROR({V("ra_eq")}+{V("ra_nd")},"n/a")')
    S('ra_eq', '  Total equity', 'line', 'm1', ann=True, all=lambda: f'=IF(ISNUMBER({V("bs_eq")}),{V("bs_eq")}+N({V("bs_nci")}),"n/a")')
    S('ra_nd', '  Net debt = Total debt − Cash', 'line', 'm1', ann=True, all=lambda: f'=IFERROR({V("ds_total")}-{V("bs_cash")},"n/a")')
    S('ra_roic', 'ROIC = NOPAT / IC', 'total', 'pct', ann=True, all=lambda: f'=IFERROR({V("ra_nopat")}/{V("ra_ic")},"n/a")')
    S('ra_mg', '  Margin = Adjusted EBIT / Net sales', 'line', 'pct', ann=True, all=lambda: f'=IFERROR({V("ra_ebit")}/{V("is_rev")},"n/a")')
    S('ra_to', '  Capital turnover = Net sales / IC', 'line', 'x2', ann=True, all=lambda: f'=IFERROR({V("is_rev")}/{V("ra_ic")},"n/a")')
    S('ra_tb', '  Tax burden = (1 − tax rate)', 'line', 'pct', ann=True, all=lambda: f'=IFERROR(1-{V("ra_t")},"n/a")')
    S('ra_chk', '  Check: Margin × Turnover × Tax burden = ROIC', 'line', 'pct', ann=True, all=lambda: f'=IFERROR({V("ra_mg")}*{V("ra_to")}*{V("ra_tb")},"n/a")')
    S('rn_h', 'RONTA decomposition', 'sub', 'gen')
    S('rn_nopat', 'NOPAT = Adjusted EBIT × (1 − tax rate)', 'line', 'm1', ann=True, all=lambda: f'={V("ra_nopat")}')
    S('rn_ta', '  Total assets', 'line', 'm1', ann=True, all=lambda: f'={V("bs_ta")}')
    S('rn_gw', '  − Goodwill & intangible assets', 'line', 'm1', ann=True, all=lambda: f'=IFERROR(-({V("bs_gw")}+{V("bs_int")}),"n/a")')
    S('rn_nibcl', '  − Non-interest-bearing current liabilities (total CL excl. current debt)', 'line', 'm1', ann=True, all=lambda: f'=IFERROR(-({V("bs_tcl")}-N({V("bs_std")})),"n/a")')
    S('rn_nta', '  = Net tangible assets', 'line', 'm1', ann=True, all=lambda: f'=IFERROR(SUM({V("rn_ta")}:{V("rn_nibcl")}),"n/a")')
    S('rn_ronta', 'RONTA = NOPAT / NTA', 'total', 'pct', ann=True, all=lambda: f'=IFERROR({V("rn_nopat")}/{V("rn_nta")},"n/a")')
    S('roe_h', 'Return on Equity (ROE)', 'sub', 'gen')
    S('roe_ni', 'Earnings from continuing operations', 'line', 'm1', ann=True, all=lambda: f'={V("is_cont")}')
    S('roe_eq', "Shareholders' equity", 'line', 'm1', ann=True, all=lambda: f'={V("bs_eq")}')
    S('roe', 'ROE = Earnings / Equity', 'line', 'pct', ann=True, all=lambda: f'=IFERROR({V("roe_ni")}/{V("roe_eq")},"n/a")')
    S('lv_h', 'Leverage', 'sub', 'gen')
    S('lv_nd', 'Net debt = Total debt − cash', 'line', 'm1', ann=True, all=lambda: f'={V("ra_nd")}')
    S('lv_eb', 'Adjusted EBITDA', 'line', 'm1', ann=True, all=lambda: f'={V("r_adj")}')
    S('lv_x', 'Net debt / adjusted EBITDA (x)', 'total', 'x2', ann=True, all=lambda: f'=IFERROR({V("lv_nd")}/{V("lv_eb")},"n/a")')
    S('lv_pf', 'Memo: pro forma net debt / adjusted EBITDA at the Megger close (FY2026: net debt + $922m cash consideration; FY26 adjusted EBITDA + Megger, assumption)', 'memo_calc', 'x2',
      all=lambda: (f'=IFERROR(({V("lv_nd")}+{V("ppa_cash", E27)})/({V("lv_eb")}+{V("mg_rev", E27)}*({PT("pt_mg_m")}+{PT("pt_adjda")})),"")' if CTX.col.c == A26 else None))
    blank()

    # ------------------------------------------------------------------ VALUATION
    S('sec_val', 'VALUATION', 'section', note=V0['px_note'])
    S('v_px', 'Share price ($) — current', 'sched', 'm2', hist=lambda: V0['px'] if A() else None, e26=lambda: f'={Y26("v_px")}', ae=lambda: f'={P("v_px")}',
      note=V0['px_cell'])
    S('v_sh', 'Diluted shares (m; FY2026 column = post-Megger shares at 15-Nov-2026 + dilutive awards)', 'line', 'm1',
      hist=lambda: f'={V("bb_cover", E27)}+{PT("pt_dil")}' if A() else None, e26=lambda: f'={V("bb_end")}+{PT("pt_dil")}', ae=lambda: f'={V("bb_end")}+N({V("ds_dil")})')
    S('v_mc', 'Market capitalisation (USDm)', 'line', 'm', hist=lambda: f'=IFERROR({V("v_px")}*{V("v_sh")},"n/a")' if A() else None,
      e26=lambda: f'=IFERROR({V("v_px")}*{V("v_sh")},"n/a")', ae=lambda: f'=IFERROR({V("v_px")}*{V("v_sh")},"n/a")')
    S('v_nd', 'Net debt (USDm; FY2026 column pro forma for the $922m Megger cash consideration)', 'line', 'm',
      hist=lambda: f'={V("lv_nd")}+{V("ppa_cash", E27)}' if A() else None, e26=lambda: f'={V("lv_nd")}', ae=lambda: f'={V("lv_nd")}')
    S('v_nci', 'Noncontrolling interests (USDm)', 'line', 'm', hist=lambda: '=0' if A() else None, e26=lambda: f'={V("bs_nci")}', ae=lambda: f'={V("bs_nci")}')
    S('v_ev', 'Enterprise value (USDm)', 'line_b', 'm', hist=lambda: f'=IFERROR({V("v_mc")}+{V("v_nd")}+{V("v_nci")},"n/a")' if A() else None,
      e26=lambda: f'=IFERROR({V("v_mc")}+{V("v_nd")}+{V("v_nci")},"n/a")', ae=lambda: f'=IFERROR({V("v_mc")}+{V("v_nd")}+{V("v_nci")},"n/a")')
    S('v_mh', 'Multiples (FY2026 column: EV incl. Megger on FY2027E figures)', 'sub', 'gen')
    def mult(num_, den):
        def f():
            if A(): return f'=IFERROR({V(num_)}/{V(den, E27)},"n/a")'
            return f'=IFERROR({V(num_)}/{V(den)},"n/a")'
        return f
    for k, lab, f in [('v_evs', '  EV / Net sales', mult('v_ev', 'is_rev')),
                      ('v_eveb', '  EV / Adjusted EBITDA', mult('v_ev', 'r_adj')),
                      ('v_evop', '  EV / Adjusted EBIT', mult('v_ev', 'o_adj')),
                      ('v_evic', '  EV / IC', lambda: f'=IFERROR({V("v_ev")}/{V("ra_ic")},"n/a")' if not A() else None),
                      ('v_pe', '  P / E (GAAP diluted, continuing)', mult('v_px', 'eps_cont')),
                      ('v_pea', '  P / E (adjusted EPS)', mult('v_px', 'e_eps')),
                      ('v_fcfy', '  FCF yield', lambda: f'=IFERROR({V("fcf", E27) if A() else V("fcf")}/{V("v_mc")},"n/a")'),
                      ('v_dy', '  Dividend yield', lambda: f'=IFERROR({V("dps", E27) if A() else V("dps")}/{V("v_px")},"n/a")')]:
        S(k, lab, 'line', 'pct' if k in ('v_fcfy', 'v_dy') else 'x', hist=(lambda f=f: f() if A() else None), e26=f, ae=f)
