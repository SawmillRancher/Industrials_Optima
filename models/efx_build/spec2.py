"""Row specification part 2: cash flow, share schedule, balance sheet, working capital, schedules, ratios, valuation."""
from fw import *
from spec import CH, PT, SC, ratio, growth, nsum, ACT, QEc, B1, tie

def build_spec2(V0):
    S = add
    def e26f(key, q4):          # 2026E flow = 9M actual (Q1-Q3/26) + Q4/26E estimate
        return lambda: f'={ACT(key)}+{q4()}'
    WCL = ['bs_ar', 'bs_prepaid']                      # operating current assets that scale with revenue
    WCR = ['bs_ap', 'bs_accr', 'bs_sal', 'bs_defrev', 'bs_ocl']
    def dq4(key): return f'({V(key)}-{ACT(key)})'      # Q4/26E flow inside the FY2026E column
    # ------------------------------------------------------------------ CASH FLOW
    S('sec_cf', 'CONSOLIDATED STATEMENT OF CASH FLOWS', 'section',
      note='CASH FLOW — forecast logic (annual; 2026E = 9M 2026 actual + Q4 estimate; quarters = discrete, derived from the year-to-date statements)')
    S('cf_ni', 'Consolidated net income', 'line', 'm1', data='cf_cni', flow=True, fc=lambda: f'={V("is_ni")}+{V("is_nci")}',
      e26=e26f('cf_ni', lambda: f'{QEc("is_ni")}+{QEc("is_nci")}'))
    S('cf_adj', 'Non-cash items:', 'sub', 'gen')
    S('cf_dda', '  Depreciation and amortization', 'line', 'm1', data='cf_da', flow=True, fc=lambda: f'={V("is_da")}', e26=e26f('cf_dda', lambda: QEc('is_da')),
      note='Cash-flow statement D&A is slightly above the income-statement line (it includes amortization recorded in other captions).')
    S('cf_sbc', '  Stock-based compensation expense', 'line', 'm1', data='cf_sbc', flow=True, fc=lambda: f'={V("is_sbc")}', e26=e26f('cf_sbc', lambda: QEc('is_sbc')))
    S('cf_def', '  Deferred income taxes', 'line', 'm1', data='cf_deftax', flow=True, e26=lambda: f'={ACT("cf_def")}+{V0["def_q4"]}', ae_in=V0['def_ae'])
    S('cf_wc', '  Working capital & other operating items, net (derived)', 'line', 'm1', flow=True,
      hist=lambda: f'=IF(ISNUMBER({V("cf_cfo")}),{V("cf_cfo")}-{V("cf_ni")}-{V("cf_dda")}-N({V("cf_sbc")})-N({V("cf_def")}),"")',
      e26=lambda: f'={ACT("cf_wc")}' + ''.join(f'-({V(k)}-{B1(k)})' for k in WCL) + ''.join(f'+({V(k)}-{B1(k)})' for k in WCR),
      ae=lambda: '=' + ''.join(f'-({V(k)}-{P(k)})' for k in WCL) + ''.join(f'+({V(k)}-{P(k)})' for k in WCR),
      note=('History: cash provided by operating activities − consolidated net income − D&A − stock-based compensation − deferred taxes. '
            'Forecast linked to the balance sheet: −Δ(receivables, prepaid expenses) + Δ(payables, accrued expenses, salaries, deferred revenue, other current liabilities).'))
    S('cf_cfo', 'Cash provided by operating activities', 'line_b', 'm1', data='cf_cfo', flow=True, fc=lambda: f'=SUM({V("cf_ni")}:{V("cf_wc")})')
    S('cf_capex', 'Capital expenditures', 'line', 'm1', data='cf_capex', flow=True,
      e26=lambda: f'={ACT("cf_capex")}-{PT("pt_capex")}', ae=lambda: f'=-{V("is_rev")}*{V("capex_pct")}',
      note='Includes capitalized internal-use software (Equifax reports one capital-expenditure line). 2026E: 9M actual + Q4 point estimate. 2027E+: revenue × capex %.')
    S('cf_capsw', '  Memo: capitalized software shown separately (none — inside capital expenditures)', 'memo_calc', 'm1', ann=True, all=lambda: '=0')
    S('cf_acq', 'Acquisitions, net of cash acquired', 'line', 'm1', data='cf_acq', flow=True,
      e26=lambda: f'={ACT("cf_acq")}-{V("m_spend")}', ae=lambda: f'=-{V("m_spend")}',
      note='2026E: Círculo de Crédito ($825m purchase price less ~$75m cash acquired; expected to close in Q4/26). 2027E+: M&A lever.')
    S('cf_oinv', 'Other investing activities, net (derived)', 'line', 'm1', flow=True,
      hist=lambda: f'=IF(ISNUMBER({V("cf_cfi")}),{V("cf_cfi")}-{V("cf_capex")}-N({V("cf_acq")}),"")', e26=lambda: f'={ACT("cf_oinv")}', ae_in=0.0)
    S('cf_cfi', 'Cash used in investing activities', 'line_b', 'm1', data='cf_cfi', flow=True, fc=lambda: f'={V("cf_capex")}+{V("cf_acq")}+{V("cf_oinv")}')
    S('cf_std', 'Net short-term borrowings (repayments) — commercial paper', 'line', 'm1', data='cf_std', flow=True, e26=lambda: f'={ACT("cf_std")}', ae=lambda: '=0')
    S('cf_ltdi', 'Proceeds from issuance of long-term debt', 'line', 'm1', data='cf_ltd_iss', flow=True, e26=lambda: f'={ACT("cf_ltdi")}', ae=lambda: '=0')
    S('cf_ltdr', 'Payments on long-term debt', 'line', 'm1', data='cf_ltd_rep', flow=True, e26=lambda: f'={ACT("cf_ltdr")}', ae=lambda: '=0')
    S('cf_lrev', 'Net borrowings (repayments) under long-term revolving credit facilities (2006–2011)', 'line', 'm1', data='cf_rev', flow=True, fc=lambda: '=0')
    S('cf_debt', 'Net debt issuance / (repayment) — forecast (debt schedule)', 'line', 'm1',
      e26=lambda: f'={V("ds_total")}-{B1("ds_total")}', ae=lambda: f'={V("ds_net")}',
      note='2026E = Q4 change in total debt (commercial paper drawn for Círculo de Crédito); the three lines above carry the 9M actuals. 2027E+: debt schedule.')
    S('cf_bb', 'Treasury stock purchases', 'line', 'm1', data='cf_tsy', flow=True, e26=lambda: f'={ACT("cf_bb")}-{CH(SC["bb26"])}', ae=lambda: f'=-{V("lev_bb")}',
      note='2026E: 9M actual + Q4 scenario input (~$1.42bn left on the $3bn authorization of Apr-2025 at 30-Sep-2026). 2027E+ = leverage plug.')
    S('cf_div', 'Dividends paid to Equifax shareholders', 'line', 'm1', data='cf_div', flow=True,
      e26=lambda: f'={ACT("cf_div")}-{QEc("dps")}*{QEc("sh_basic")}', ae=lambda: f'=-{V("dps")}*{V("bb_beg")}')
    S('cf_eq', 'Proceeds from exercise of stock options and employee stock purchase plan', 'line', 'm1', data='cf_opt', flow=True,
      e26=lambda: f'={ACT("cf_eq")}+{V0["eq_q4"]}', ae_in=V0['eq_ae'])
    S('cf_ofin', 'Other financing activities, net (dividends to noncontrolling interests, debt costs, other; derived)', 'line', 'm1', flow=True,
      hist=lambda: (f'=IF(ISNUMBER({V("cf_cff")}),{V("cf_cff")}-N({V("cf_std")})-N({V("cf_ltdi")})-N({V("cf_ltdr")})-N({V("cf_lrev")})-N({V("cf_bb")})-N({V("cf_div")})-N({V("cf_eq")}),"")'),
      e26=lambda: f'={ACT("cf_ofin")}-{QEc("is_nci")}', ae=lambda: f'=-{V("is_nci")}',
      note='Forecast: net income attributable to noncontrolling interests is assumed distributed (noncontrolling interests held flat).')
    S('cf_cff', 'Cash (used in) provided by financing activities', 'line_b', 'm1', data='cf_cff', flow=True, fc=lambda: f'=SUM({V("cf_std")}:{V("cf_ofin")})')
    S('cf_fx', 'Effect of foreign currency exchange rates on cash', 'line', 'm1', data='cf_fx', flow=True, e26=lambda: f'={ACT("cf_fx")}', ae_in=0.0)
    S('cf_net', 'Increase (decrease) in cash and cash equivalents', 'line', 'm1', flow=True,
      all=lambda: f'=IF(ISNUMBER({V("cf_cfo")}),{V("cf_cfo")}+{V("cf_cfi")}+{V("cf_cff")}+N({V("cf_fx")}),"")')
    S('cf_beg', 'Cash and cash equivalents — beginning of period', 'line', 'm1', data='cf_beg', e26=lambda: f'={P("cf_end")}', ae=lambda: f'={P("cf_end")}')
    S('cf_end', 'Cash and cash equivalents — end of period', 'line_b', 'm1', data='cf_end', fc=lambda: f'={V("cf_beg")}+{V("cf_net")}')
    S('cf_chk1', '  Check: CFO + CFI + CFF + FX = change in cash (should be 0)', 'check', 'm1',
      all=lambda: f'=IF(AND(ISNUMBER({V("cf_beg")}),ISNUMBER({V("cf_cfo")})),IF(ABS({V("cf_beg")}+{V("cf_net")}-{V("cf_end")})<=0.25,0,ROUND({V("cf_beg")}+{V("cf_net")}-{V("cf_end")},1)),"")')
    S('cf_memo', '(Memo)', 'sub', 'gen')
    S('fcf', 'Free cash flow (company definition: cash provided by operating activities − capital expenditures)', 'total', 'm1',
      all=lambda: f'=IF(AND(ISNUMBER({V("cf_cfo")}),ISNUMBER({V("cf_capex")})),{V("cf_cfo")}+{V("cf_capex")},"")')
    S('fcf_g', '  FCF y/y %', 'growth', 'pct', all=growth('fcf'))
    S('fcf_m', '  FCF % of revenue', 'pct', 'pct', all=ratio('fcf', 'is_rev'))
    S('fcf_conv', '  FCF / adjusted net income (cash conversion) %', 'pct', 'pct', all=ratio('fcf', 'e_adjni'))
    S('fcf_ps', '  FCF per diluted share ($)', 'line', 'ps', all=ratio('fcf', 'sh_dil'))
    S('fcf_eb', '  FCF / adjusted EBITDA %', 'pct', 'pct', all=ratio('fcf', 'r_adj'))
    S('capex_h', 'Capex ratios', 'sub', 'gen')
    S('capex_pct', '  Capex % of revenue', 'pct', 'pct', all=lambda: f'=IF(ISNUMBER({V("cf_capex")}),IFERROR(-{V("cf_capex")}/{V("is_rev")},""),"")',
      ae_in=V0['capex_pct'], note='2023 11.4%, 2024 9.0%, 2025 7.9%, 9M 2026 7.5%: falling with the completion of the cloud technology transformation. 2027E+ input (assumption).')
    S('capex_dep', '  Capex / adjusted D&A (x)', 'line', 'x2', all=lambda: f'=IF(ISNUMBER({V("cf_capex")}),IFERROR(-{V("cf_capex")}/{V("d_adjda")},""),"")')
    blank()

    # ------------------------------------------------------------------ SHARES
    S('sec_bb', 'SHARE BUYBACK SCHEDULE', 'section', note='SHARES — 2026E = Q4 from shares outstanding at 30-Sep-2026; 2027E+ buybacks via the leverage plug')
    S('bb_px', '  Avg buyback price ($)', 'line', 'm2', e26=lambda: f'={V("v_px")}', ae=lambda: f'={P("bb_px")}*(1+{V("ds_pxg")})')
    S('bb_cash', '  Buyback cash deployed (USDm; 2026E = Q4)', 'line', 'm', e26=lambda: f'={CH(SC["bb26"])}', ae=lambda: f'=-{V("cf_bb")}')
    S('bb_sh', '  Implied shares repurchased (m)', 'line', 'm2', e26=lambda: f'=IFERROR({V("bb_cash")}/{V("bb_px")},0)', ae=lambda: f'=IFERROR({V("bb_cash")}/{V("bb_px")},0)')
    S('bb_iss', '  Shares issued under equity plans (m)', 'driver', 'm2', e26_in=V0['iss_q4'], ae_in=V0['iss_ae'])
    S('bb_beg', '  Beginning shares outstanding (m)', 'line', 'm1', e26=lambda: f'={B1("bs_shares")}', ae=lambda: f'={P("bb_end")}',
      note='2026E begins from shares outstanding at 30-Sep-2026 (balance-sheet caption; 117.0m on the 10-Q cover at 9-Oct-2026).')
    S('bb_end', '  Ending shares outstanding (m)', 'line', 'm1', e26=lambda: f'={V("bb_beg")}-{V("bb_sh")}+{V("bb_iss")}', ae=lambda: f'={V("bb_beg")}-{V("bb_sh")}+{V("bb_iss")}')
    S('bb_pct', '  % of shares repurchased', 'pct', 'pct', e26=ratio('bb_sh', 'bb_beg'), ae=ratio('bb_sh', 'bb_beg'))
    S('bb_cum', '  Memo: cumulative shares repurchased since Q4/26 (m)', 'memo', 'm1', e26=lambda: f'={V("bb_sh")}', ae=lambda: f'={P("bb_cum")}+{V("bb_sh")}')
    blank()

    # ------------------------------------------------------------------ BALANCE SHEET
    S('sec_bs', 'CONSOLIDATED BALANCE SHEET', 'section',
      note='BS FORECAST — 2026E rolled forward from the 30-Sep-2026 balance sheet + Q4 flows; 2027E+ from prior year end')
    def scale(key): return lambda: f'=IFERROR({P(key)}/{P("is_rev")}*{V("is_rev")},{P(key)})'
    def flat(key): return dict(e26=lambda: f'=N({B1(key)})', ae=lambda: f'={P(key)}')
    S('bs_a', 'ASSETS', 'sub', 'gen')
    S('bs_cash', '  Cash and cash equivalents', 'line', 'm1', data='bs_cash', bs=True, fc=lambda: f'={V("cf_end")}')
    S('bs_ar', '  Trade accounts receivable, net', 'line', 'm1', data='bs_ar', bs=True, fc=scale('bs_ar'),
      note='Forecast: working-capital lines keep their prior-year-end ratio to operating revenue (year ends compared with year ends).')
    S('bs_prepaid', '  Prepaid expenses', 'line', 'm1', data='bs_prepaid', bs=True, fc=scale('bs_prepaid'))
    S('bs_oca', '  Other current assets', 'line', 'm1', data='bs_oca', bs=True, **flat('bs_oca'))
    S('bs_tca', 'Total current assets', 'line_b', 'm1', all=lambda: f'=IF(ISNUMBER({V("bs_cash")}),SUM({V("bs_cash")}:{V("bs_oca")}),"")')
    S('bs_ppe', '  Property and equipment, net (incl. capitalized internal-use software)', 'line', 'm1', data='bs_ppe', bs=True,
      e26=lambda: f'={B1("bs_ppe")}-{dq4("cf_capex")}-{QEc("d_adjda")}', ae=lambda: f'={P("bs_ppe")}-{V("cf_capex")}-{V("d_adjda")}',
      note='Roll-forward: prior − capex (negative cash flow) − adjusted D&A.')
    S('bs_gw', '  Goodwill', 'line', 'm1', data='bs_gw', bs=True, e26=lambda: f'={B1("bs_gw")}+{V("m_spend")}*(1-{V("m_intp")})',
      ae=lambda: f'={P("bs_gw")}+{V("m_spend")}*(1-{V("m_intp")})')
    S('bs_indef', '  Indefinite-lived intangible assets', 'line', 'm1', data='bs_indef', bs=True, **flat('bs_indef'))
    S('bs_pia', '  Purchased intangible assets, net', 'line', 'm1', data='bs_pia', bs=True,
      e26=lambda: f'={B1("bs_pia")}-{QEc("d_amort")}+{V("m_spend")}*{V("m_intp")}', ae=lambda: f'={P("bs_pia")}-{V("d_amort")}+{V("m_spend")}*{V("m_intp")}',
      note='Roll-forward: prior − acquisition-related amortization + acquired intangibles (M&A lever).')
    S('bs_gwi', '  Goodwill and other intangibles, net (combined caption in the Q3/13 10-Q and the Q1/14 release)', 'line', 'm1', data='bs_gwi', bs=True, fc=lambda: '=0')
    S('bs_ppa', '  Prepaid pension asset (to 2008)', 'line', 'm1', data='bs_ppa', bs=True, fc=lambda: '=0')
    S('bs_oa', '  Other assets, net', 'line', 'm1', data='bs_oa', bs=True, **flat('bs_oa'))
    S('bs_ta', 'TOTAL ASSETS', 'total', 'm1', all=lambda: f'=IF(ISNUMBER({V("bs_cash")}),{V("bs_tca")}+SUM({V("bs_ppe")}:{V("bs_oa")}),"")')
    S('bs_l', "LIABILITIES AND EQUITY", 'sub', 'gen')
    S('bs_std', '  Short-term debt and current maturities of long-term debt', 'line', 'm1', data='bs_std', bs=True, fc=lambda: f'={V("ds_cp")}+MIN({V("ds_notes")},{V("ds_mat")})',
      note='Commercial paper + senior notes maturing in the next fiscal year.')
    S('bs_ap', '  Accounts payable', 'line', 'm1', data='bs_ap', bs=True, fc=scale('bs_ap'))
    S('bs_accr', '  Accrued expenses', 'line', 'm1', data='bs_accr', bs=True, fc=scale('bs_accr'))
    S('bs_sal', '  Accrued salaries and bonuses', 'line', 'm1', data='bs_sal', bs=True, fc=scale('bs_sal'))
    S('bs_defrev', '  Deferred revenue', 'line', 'm1', data='bs_defrev', bs=True, fc=scale('bs_defrev'))
    S('bs_ocl', '  Other current liabilities', 'line', 'm1', data='bs_ocl', bs=True, fc=scale('bs_ocl'))
    S('bs_tcl', 'Total current liabilities', 'line_b', 'm1', all=lambda: f'=IF(ISNUMBER({V("bs_ap")}),SUM({V("bs_std")}:{V("bs_ocl")}),"")')
    S('bs_ltd', '  Long-term debt', 'line', 'm1', data='bs_ltd', bs=True, fc=lambda: f'={V("ds_total")}-{V("bs_std")}')
    S('bs_dtl', '  Deferred income tax liabilities, net', 'line', 'm1', data='bs_dtl', bs=True,
      e26=lambda: f'={B1("bs_dtl")}+{dq4("cf_def")}', ae=lambda: f'={P("bs_dtl")}+{V("cf_def")}')
    S('bs_pen', '  Long-term pension and other postretirement benefit liabilities', 'line', 'm1', data='bs_pen', bs=True, **flat('bs_pen'))
    S('bs_oltl', '  Other long-term liabilities', 'line', 'm1', data='bs_oltl', bs=True, **flat('bs_oltl'))
    S('bs_cap', '  Capital lease obligation (where shown separately)', 'line', 'm1', data='bs_cap', bs=True, fc=lambda: '=0')
    S('bs_tl', 'Total liabilities', 'line_b', 'm1', all=lambda: f'=IF(ISNUMBER({V("bs_ap")}),{V("bs_tcl")}+SUM({V("bs_ltd")}:{V("bs_cap")}),"")')
    S('bs_rnci', '  Redeemable noncontrolling interests (Brazil; and noncontrolling interests incl. redeemable in 2017–2022)', 'line', 'm1', data='bs_rnci', bs=True, **flat('bs_rnci'))
    S('bs_eq', "  Total Equifax shareholders' equity", 'line', 'm1', data='bs_eq', bs=True,
      e26=lambda: f'={B1("bs_eq")}+{QEc("is_ni")}+{dq4("cf_div")}+{dq4("cf_bb")}+{QEc("d_sbc")}+{dq4("cf_eq")}',
      ae=lambda: f'={P("bs_eq")}+{V("is_ni")}+{V("cf_div")}+{V("cf_bb")}+{V("cf_sbc")}+{V("cf_eq")}',
      note='+ net income − dividends − repurchases + stock-based compensation + option proceeds (other comprehensive income / FX translation held flat).')
    S('bs_nci', '  Noncontrolling interests', 'line', 'm1', data='bs_nci', bs=True, **flat('bs_nci'))
    S('bs_teq', 'Total equity (incl. redeemable noncontrolling interests)', 'line_b', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("bs_eq")}),N({V("bs_rnci")})+{V("bs_eq")}+N({V("bs_nci")}),"")')
    S('bs_tle', "TOTAL LIABILITIES AND EQUITY", 'total', 'm1', all=lambda: f'=IF(ISNUMBER({V("bs_tl")}),{V("bs_tl")}+{V("bs_teq")},"")')
    S('bs_chk', 'BS tie-out check (TA − TL&E)', 'check', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("bs_ta")}),IF(ABS({V("bs_ta")}-{V("bs_tle")})<=0.25,0,ROUND({V("bs_ta")}-{V("bs_tle")},1)),"")')
    S('bs_chk_ta', '  Check: model total assets vs reported (should be 0)', 'check', 'm1', hist=lambda: tie(V('bs_ta'), V('bs_ta_pub')))
    S('bs_ta_pub', '  Memo: total assets as reported', 'memo', 'm1', data='bs_ta_rep', bs=True)
    S('bs_chk_tl', '  Check: model total liabilities vs reported (should be 0)', 'check', 'm1', hist=lambda: tie(V('bs_tl'), V('bs_tl_pub')))
    S('bs_tl_pub', '  Memo: total liabilities as reported', 'memo', 'm1', data='bs_tl_rep', bs=True)
    S('bs_chk_cash', '  Check: BS cash vs cash-flow ending cash (should be 0)', 'check', 'm1', all=lambda: tie(V('bs_cash'), V('cf_end'), 0.15))
    S('bs_shares', '  Memo: shares outstanding at period end (balance-sheet caption, m)', 'memo', 'm1', data='sh_out', bs=True, e26=lambda: f'={V("bb_end")}', ae=lambda: f'={V("bb_end")}')
    blank()

    # ------------------------------------------------------------------ WORKING CAPITAL
    S('sec_wc', 'WORKING CAPITAL & CASH CONVERSION', 'section', note='WORKING CAPITAL — outputs (forecast lines keep the prior-year-end ratio to revenue)')
    S('wc_rev', '  Operating revenue — annualised (quarters × 4)', 'line', 'm1', all=lambda: f'=IF(ISNUMBER({V("is_rev")}),{V("is_rev")}*{4 if CTX.col.q else 1},"")')
    S('wc_dso', '  DSO — receivables / revenue × 365', 'line', 'd', all=lambda: f'=IFERROR({V("bs_ar")}/{V("wc_rev")}*365,"")')
    S('wc_nwc', '  Operating NWC (receivables + prepaid expenses − payables, accruals, salaries, deferred revenue, other current liabilities)', 'line', 'm1',
      all=lambda: f'=IF(ISNUMBER({V("bs_ar")}),{V("bs_ar")}+N({V("bs_prepaid")})-N({V("bs_ap")})-N({V("bs_accr")})-N({V("bs_sal")})-N({V("bs_defrev")})-N({V("bs_ocl")}),"")')
    S('wc_nwc_p', '  NWC % of revenue', 'pct', 'pct', all=lambda: f'=IF(ISNUMBER({V("wc_nwc")}),IFERROR({V("wc_nwc")}/{V("wc_rev")},""),"")')
    S('wc_dnwc', '  ΔNWC (y/y)', 'line', 'm1', all=lambda: (f'=IF(AND(ISNUMBER({V("wc_nwc")}),ISNUMBER({P("wc_nwc")})),{V("wc_nwc")}-{P("wc_nwc")},"")' if CTX.col.prior else None))
    blank()

    # ------------------------------------------------------------------ SCHEDULES
    S('sec_sch', 'BALANCE SHEET FORECAST SCHEDULES', 'section', note='BS FORECAST SCHEDULES — explicit driver assumptions')
    S('rf_h', 'Share count & pricing', 'sub', 'gen')
    S('ds_dil', '  Dilutive securities (m shares; options & RSUs)', 'sched', 'm1', ae_in=V0['dil'], note='Q3/26: diluted 118.1m − basic 117.3m.')
    S('ds_pxg', '  Share-price appreciation % (buyback pricing)', 'sched', 'pct', ae_in=0.08)
    S('ds_h', 'Debt schedule (senior notes refinanced at maturity; commercial paper drawn or repaid to a minimum cash balance)', 'sub', 'gen')
    S('ds_total', '  Total debt (short-term debt and current maturities + long-term debt)', 'sched', 'm1',
      hist=lambda: f'=IF(ISNUMBER({V("bs_ltd")}),N({V("bs_std")})+{V("bs_ltd")},"")', fc=lambda: f'={V("ds_notes")}+{V("ds_cp")}', note=V0['debt_note'])
    S('ds_notes', '  Senior notes, debentures and other (carrying amount)', 'sched', 'm1',
      hist=lambda: f'=IF(ISNUMBER({V("ds_cp")}),{V("ds_total")}-{V("ds_cp")},"")',
      e26=lambda: f'={B1("ds_notes")}-{V("ds_repay")}+{V("ds_iss")}', ae=lambda: f'={P("ds_notes")}-{V("ds_repay")}+{V("ds_iss")}')
    S('ds_iss', '  New senior notes issued (input)', 'sched', 'm1', e26_in=0.0, ae_in=V0['iss_notes'], note='2026E = Q4 (the $1.0bn of notes issued on 29-Jul-2026 is in the Q3 actuals). 2027E+: maturities refinanced (assumption).')
    S('ds_repay', '  Senior notes repaid at maturity (input)', 'sched', 'm1', e26_in=0.0, ae_in=V0['repay'], note=V0['repay_note'])
    S('ds_mat', '  Maturities in the following fiscal year (current portion)', 'sched', 'm1', e26_in=V0['mat'][FYC], ae_in={y: V0['mat'][y] for y in range(FYC + 1, FYL + 1)})
    S('ds_pre', '  Cash before commercial-paper draws / repayments (opening cash + CFO + CFI + buybacks, dividends, options, other financing + FX − notes repaid + issued)', 'sched', 'm1',
      e26=lambda: (f'={B1("bs_cash")}+{dq4("cf_cfo")}+{dq4("cf_cfi")}+{dq4("cf_bb")}+{dq4("cf_div")}+{dq4("cf_eq")}+{dq4("cf_ofin")}+{dq4("cf_fx")}-{V("ds_repay")}+{V("ds_iss")}'),
      ae=lambda: f'={V("cf_beg")}+{V("cf_cfo")}+{V("cf_cfi")}+{V("cf_bb")}+{V("cf_div")}+{V("cf_eq")}+{V("cf_ofin")}+{V("cf_fx")}-{V("ds_repay")}+{V("ds_iss")}')
    S('ds_min', '  Minimum cash balance', 'sched', 'm1', e26_in=V0['min_cash'], ae_in=V0['min_cash'])
    S('ds_cp', '  Commercial paper (year end)', 'sched', 'm1', data='ds_cp',
      e26=lambda: f'=MAX(0,{B1("ds_cp")}+{V("ds_min")}-{V("ds_pre")})', ae=lambda: f'=MAX(0,{P("ds_cp")}+{V("ds_min")}-{V("ds_pre")})',
      note=V0['cp_note'])
    S('ds_head', '  Memo: headroom vs the $2.0bn revolver / commercial-paper program (negative = would need other financing)', 'memo_calc', 'm1',
      e26=lambda: f'=2000-{V("ds_cp")}', ae=lambda: f'=2000-{V("ds_cp")}')
    S('ds_net', '  Net issuance / (repayment)', 'sched', 'm1', e26=lambda: f'=IFERROR({V("ds_total")}-{P("ds_total")},"")', ae=lambda: f'=IFERROR({V("ds_total")}-{P("ds_total")},"")')
    S('ds_r_notes', '  Interest rate on opening senior notes %', 'sched', 'pct', ae_in=V0['r_notes'], note=V0['r_notes_note'])
    S('ds_r_cp', '  Interest rate on opening commercial paper %', 'sched', 'pct', ae_in=V0['r_cp'], note='Commercial paper at 4.08–4.18% at 30-Sep-2026 (Q3-26 10-Q).')
    S('ds_fees', '  Facility fees, financing-cost amortization & interest on intra-year commercial paper ($m)', 'sched', 'm1', ae_in=V0['fees'])
    S('ds_r_cash', '  Interest income yield on opening cash %', 'sched', 'pct', ae_in=V0['r_cash'], note='9M 2026 interest income $5.4m on ~$185m average cash (~3.9% annualised).')
    S('lev_h', 'Leverage-targeted buybacks (repurchases plug to a target net debt / adjusted EBITDA, 2027E+)', 'sub', 'gen')
    S('lev_min', '  Target net debt / adjusted EBITDA (x) (scenario)', 'sched', 'x', ae=lambda: '=' + CH(SC['LEV']), note=V0['lev_note'])
    S('lev_pre', '  Net debt before buybacks (year end)', 'sched', 'm1',
      ae=lambda: f'={P("ds_total")}-{P("cf_end")}-{V("cf_cfo")}-{V("cf_cfi")}-{V("cf_div")}-{V("cf_eq")}-{V("cf_ofin")}-{V("cf_fx")}')
    S('lev_tgt', '  Target net debt = target leverage × adjusted EBITDA', 'sched', 'm1', ae=lambda: f'={V("lev_min")}*{V("r_adj")}')
    S('lev_bb', '  Share repurchases: plug to target leverage', 'sched', 'm1', ae=lambda: f'=MAX(0,{V("lev_tgt")}-{V("lev_pre")})',
      note='Surplus cash beyond the leverage target is returned via buybacks; feeds the cash-flow repurchase line.')
    S('hr_h', 'Historical reference (driver context)', 'sub', 'gen')
    S('hr_amort', '  Acquisition-related amortization % of revenue', 'pct', 'pct', all=ratio('d_amort', 'is_rev'))
    S('hr_int', '  Interest expense ÷ average total debt %', 'pct', 'pct',
      all=lambda: (f'=IFERROR({V("is_int")}*{4 if CTX.col.q else 1}/AVERAGE({V("ds_total")},{(CTX.col.prevq if CTX.col.q else CTX.col.prior)}{R["ds_total"]}),"")'
                   if (CTX.col.prevq if CTX.col.q else CTX.col.prior) else None))
    blank()

    # ------------------------------------------------------------------ RATIOS
    S('sec_ra', 'RATIO ANALYSIS', 'section', note='RETURNS — annual columns (NOPAT on adjusted EBITA less cash adjusting items)')
    S('ra_h', 'DuPont decomposition of ROIC', 'sub', 'gen')
    S('ra_ebit', 'Adjusted EBITA less cash adjusting items', 'line', 'm1', ann=True, all=lambda: f'=IF(ISNUMBER({V("r_ebit")}),{V("r_ebit")}-N({V("r_cash")}),"n/a")')
    S('ra_t', 'Effective tax rate (adjusted; GAAP rate before Q2/16)', 'line', 'pct', ann=True, all=lambda: f'=IFERROR({V("e_rate")}+0,IFERROR({V("is_etr")}+0,0.26))')
    S('ra_nopat', 'NOPAT = Adjusted EBITA less cash adjusting items × (1 − tax rate)', 'line', 'm1', ann=True, all=lambda: f'=IFERROR({V("ra_ebit")}*(1-{V("ra_t")}),"n/a")')
    S('ra_ic', 'Invested capital (IC) = Equity + Net debt', 'line', 'm1', ann=True, all=lambda: f'=IFERROR({V("ra_eq")}+{V("ra_nd")},"n/a")')
    S('ra_eq', '  Total equity (incl. noncontrolling and redeemable noncontrolling interests)', 'line', 'm1', ann=True, all=lambda: f'=IF(ISNUMBER({V("bs_teq")}),{V("bs_teq")},"n/a")')
    S('ra_nd', '  Net debt = Total debt − Cash', 'line', 'm1', ann=True, all=lambda: f'=IFERROR({V("ds_total")}-{V("bs_cash")},"n/a")')
    S('ra_roic', 'ROIC = NOPAT / IC', 'total', 'pct', ann=True, all=lambda: f'=IFERROR({V("ra_nopat")}/{V("ra_ic")},"n/a")')
    S('ra_mg', '  Margin = Adjusted EBITA less cash adjusting items / Revenue', 'line', 'pct', ann=True, all=lambda: f'=IFERROR({V("ra_ebit")}/{V("is_rev")},"n/a")')
    S('ra_to', '  Capital turnover = Revenue / IC', 'line', 'x2', ann=True, all=lambda: f'=IFERROR({V("is_rev")}/{V("ra_ic")},"n/a")')
    S('ra_tb', '  Tax burden = (1 − tax rate)', 'line', 'pct', ann=True, all=lambda: f'=IFERROR(1-{V("ra_t")},"n/a")')
    S('ra_chk', '  Check: Margin × Turnover × Tax burden − ROIC (should be 0)', 'check', 'pct', ann=True, all=lambda: f'=IFERROR(ROUND({V("ra_mg")}*{V("ra_to")}*{V("ra_tb")}-{V("ra_roic")},6),"")')
    S('rn_h', 'RONTA decomposition', 'sub', 'gen')
    S('rn_nopat', 'NOPAT', 'line', 'm1', ann=True, all=lambda: f'={V("ra_nopat")}')
    S('rn_ta', '  Total assets', 'line', 'm1', ann=True, all=lambda: f'={V("bs_ta")}')
    S('rn_gw', '  − Goodwill & intangible assets', 'line', 'm1', ann=True, all=lambda: f'=IFERROR(-(N({V("bs_gw")})+N({V("bs_indef")})+N({V("bs_pia")})+N({V("bs_gwi")})),"n/a")')
    S('rn_nibcl', '  − Non-interest-bearing current liabilities (total CL excl. short-term debt)', 'line', 'm1', ann=True, all=lambda: f'=IFERROR(-({V("bs_tcl")}-N({V("bs_std")})),"n/a")')
    S('rn_nta', '  = Net tangible assets', 'line', 'm1', ann=True, all=lambda: f'=IFERROR(SUM({V("rn_ta")}:{V("rn_nibcl")}),"n/a")')
    S('rn_ronta', 'RONTA = NOPAT / NTA', 'total', 'pct', ann=True, all=lambda: f'=IFERROR({V("rn_nopat")}/{V("rn_nta")},"n/a")')
    S('roe_h', 'Return on Equity (ROE)', 'sub', 'gen')
    S('roe_ni', 'Net income attributable to Equifax', 'line', 'm1', ann=True, all=lambda: f'={V("is_ni")}')
    S('roe_eq', "Equifax shareholders' equity", 'line', 'm1', ann=True, all=lambda: f'={V("bs_eq")}')
    S('roe', 'ROE = Net income / Equity', 'line', 'pct', ann=True, all=lambda: f'=IFERROR({V("roe_ni")}/{V("roe_eq")},"n/a")')
    S('lv_h', 'Leverage', 'sub', 'gen')
    S('lv_nd', 'Net debt = Total debt − cash', 'line', 'm1', ann=True, all=lambda: f'={V("ra_nd")}')
    S('lv_eb', 'Adjusted EBITDA', 'line', 'm1', ann=True, all=lambda: f'={V("r_adj")}')
    S('lv_x', 'Net debt / adjusted EBITDA (x)', 'total', 'x2', ann=True, all=lambda: f'=IFERROR({V("lv_nd")}/{V("lv_eb")},"n/a")')
    S('lv_gx', 'Total debt / adjusted EBITDA (x) — covenant basis (maximum 3.75x; 4.25x after a material acquisition)', 'line', 'x2', ann=True, all=lambda: f'=IFERROR({V("ds_total")}/{V("r_adj")},"n/a")')
    blank()

    # ------------------------------------------------------------------ VALUATION
    S('sec_val', 'VALUATION', 'section', note=V0['px_note'])
    S('v_px', 'Share price ($) — current', 'sched', 'm2', e26_in=V0['px'], ae=lambda: f'={P("v_px")}')
    S('v_sh', 'Diluted shares at period end (m)', 'line', 'm1', e26=lambda: f'={V("bb_end")}+({Q3}{R["sh_dil"]}-{Q3}{R["sh_basic"]})', ae=lambda: f'={V("bb_end")}+N({V("ds_dil")})')
    S('v_mc', 'Market capitalisation (USDm)', 'line', 'm', e26=lambda: f'=IFERROR({V("v_px")}*{V("v_sh")},"n/a")', ae=lambda: f'=IFERROR({V("v_px")}*{V("v_sh")},"n/a")')
    S('v_nd', 'Net debt (USDm)', 'line', 'm', e26=lambda: f'={V("lv_nd")}', ae=lambda: f'={V("lv_nd")}')
    S('v_nci', 'Noncontrolling interests incl. redeemable (USDm)', 'line', 'm', e26=lambda: f'={V("bs_nci")}+{V("bs_rnci")}', ae=lambda: f'={V("bs_nci")}+{V("bs_rnci")}')
    S('v_ev', 'Enterprise value (USDm)', 'line_b', 'm', e26=lambda: f'=IFERROR({V("v_mc")}+{V("v_nd")}+{V("v_nci")},"n/a")', ae=lambda: f'=IFERROR({V("v_mc")}+{V("v_nd")}+{V("v_nci")},"n/a")')
    S('v_mh', 'Multiples', 'sub', 'gen')
    for k, lab, f in [('v_evs', '  EV / Revenue', lambda: f'=IFERROR({V("v_ev")}/{V("is_rev")},"n/a")'),
                      ('v_eveb', '  EV / Adjusted EBITDA', lambda: f'=IFERROR({V("v_ev")}/{V("r_adj")},"n/a")'),
                      ('v_evop', '  EV / Adjusted EBITA', lambda: f'=IFERROR({V("v_ev")}/{V("r_ebit")},"n/a")'),
                      ('v_evic', '  EV / IC', lambda: f'=IFERROR({V("v_ev")}/{V("ra_ic")},"n/a")'),
                      ('v_pe', '  P / E (GAAP diluted)', lambda: f'=IFERROR({V("v_px")}/{V("eps_dil")},"n/a")'),
                      ('v_pea', '  P / E (adjusted EPS)', lambda: f'=IFERROR({V("v_px")}/{V("e_eps")},"n/a")'),
                      ('v_fcfy', '  FCF yield', lambda: f'=IFERROR({V("fcf")}/{V("v_mc")},"n/a")'),
                      ('v_dy', '  Dividend yield', lambda: f'=IFERROR({V("dps")}/{V("v_px")},"n/a")')]:
        S(k, lab, 'line', 'pct' if k in ('v_fcfy', 'v_dy') else 'x', e26=f, ae=f)
