"""Row specification part 2: cash flow (IFRS layout from adjusted operating profit), company free cash flow, share schedule,
balance sheet, working capital, schedules (leases, borrowings, leverage-targeted buybacks), ratios, valuation."""
from fw import *
from spec import CH, PT, SC, ratio, growth, nsum, ACT, QEc, B1, E

def build_spec2(V0):
    S = add
    def e26f(key, h2):          # FY2026E flow = H1 actual + H2 estimate
        return lambda: f'={ACT(key)}+{h2()}'
    def roll(key):              # H2 part of an FY2026E flow row
        return f'({V(key)}-{ACT(key)})'
    # ------------------------------------------------------------------ CASH FLOW
    S('sec_cf', 'CONSOLIDATED STATEMENT OF CASH FLOWS (operating section per the cash-flow note: from adjusted operating profit)', 'section',
      note='CASH FLOW — forecast logic (annual; 2026E = H1 actual + H2 estimate; H2 history = FY − H1)')
    S('cf_adjop', 'Adjusted operating profit', 'line', 'm', data='cf_adjop', flow=True, fc=lambda: f'={V("g_adj")}')
    S('cf_adj', 'Adjustments for:', 'sub', 'gen')
    S('cf_dep', '  Depreciation of property, plant and equipment', 'line', 'm', data='cf_dep', flow=True, fc=lambda: f'={V("d_dep")}')
    S('cf_sw', '  Amortisation of computer software and development costs', 'line', 'm', data='cf_sw', flow=True, fc=lambda: f'={V("d_sw")}')
    S('cf_restr', '  Restructuring costs paid and movements in provisions', 'line', 'm', data='cf_restr', flow=True,
      e26=lambda: f'={ACT("cf_restr")}-{QEc("d_cash")}', ae=lambda: f'=-{V("d_cash")}',
      note='Forecast = cash paid on restructuring, Garden Grove and other provisions (cost-driver input); the charges reach the balance sheet through provisions.')
    S('cf_pens', '  Defined benefit pension contributions paid', 'line', 'm', data='cf_pens', flow=True,
      e26=lambda: f'={ACT("cf_pens")}-{PT("pt_pens")}', ae_in=V0['pens'], note='Company expects c.£20m of contributions in 2026 (FY2025 results). Forecast input; increases the net pension surplus.')
    S('cf_inv', '  Change in inventories', 'line', 'm', data='cf_inv', flow=True,
      e26=lambda: f'={ACT("cf_inv")}-({V("bs_inv")}-{B1("bs_inv")})', ae=lambda: f'=-({V("bs_inv")}-{P("bs_inv")})')
    S('cf_rec', '  Change in receivables (incl. unbilled work done)', 'line', 'm', data='cf_rec', flow=True,
      e26=lambda: f'={ACT("cf_rec")}-({V("bs_rec")}-{B1("bs_rec")})-({V("bs_orec")}-{B1("bs_orec")})',
      ae=lambda: f'=-({V("bs_rec")}-{P("bs_rec")})-({V("bs_orec")}-{P("bs_orec")})',
      note='Forecast linked to the balance sheet: −Δ current trade and other receivables (days of revenue; factoring held at the current utilisation) − Δ non-current other receivables (variable consideration).')
    S('cf_pay', '  Change in payables', 'line', 'm', data='cf_pay', flow=True,
      e26=lambda: f'={ACT("cf_pay")}+({V("bs_pay")}-{B1("bs_pay")})+({V("bs_opay")}-{B1("bs_opay")})',
      ae=lambda: f'=({V("bs_pay")}-{P("bs_pay")})+({V("bs_opay")}-{P("bs_opay")})')
    S('cf_tax', '  Tax paid', 'line', 'm', data='cf_tax', flow=True, e26=lambda: f'={ACT("cf_tax")}-{PT("pt_tax")}', ae=lambda: f'=-{V("e_adjebt")}*{V("tx_cash")}',
      note='Cash tax is far below the charge (UK tax losses and deferred tax on acquired intangibles). Forecast = adjusted profit before tax × cash tax rate (schedule input).')
    S('cf_intl', '  Interest paid on loans and borrowings (incl. factoring charges)', 'line', 'm', data='cf_intl', flow=True,
      e26=lambda: f'={ACT("cf_intl")}-({QEc("is_fc")}-{V("fin_lease")}-{V("fin_oth")})', ae=lambda: f'=-{V("fin_debt")}')
    S('cf_intlease', '  Interest paid on lease obligations', 'line', 'm', data='cf_intlease', flow=True,
      e26=lambda: f'={ACT("cf_intlease")}-{V("fin_lease")}', ae=lambda: f'=-{V("fin_lease")}')
    S('cf_oop', '  Other operating items (acquisition and disposal costs, incentive and equity-scheme payments)', 'line', 'm', data='cf_oop', flow=True, labkey='cf_oop_lab',
      e26=lambda: f'={ACT("cf_oop")}', ae_in=0.0)
    S('cf_cfo', 'Net cash from / (used in) operating activities (continuing operations)', 'line_b', 'm', data='cf_cfo', flow=True, fc=lambda: f'=SUM({V("cf_adjop")}:{V("cf_oop")})')
    S('cf_capex', 'Purchase of property, plant and equipment', 'line', 'm', data='cf_capex', flow=True,
      e26=lambda: f'={ACT("cf_capex")}-{PT("pt_capex")}', ae=lambda: f'=-{V("is_rev")}*{V("capex_pct")}')
    S('cf_ppeproc', 'Proceeds from disposal of property, plant and equipment', 'line', 'm', data='cf_ppeproc', flow=True, e26=lambda: f'={ACT("cf_ppeproc")}', ae_in=0.0)
    S('cf_swdev', 'Purchase of computer software and capitalised development costs', 'line', 'm', data='cf_swdev', flow=True,
      e26=lambda: f'={ACT("cf_swdev")}-{PT("pt_swdev")}', ae=lambda: f'=-{V("is_rev")}*{V("swdev_pct")}')
    S('cf_acq', 'Acquisition of subsidiaries, net of cash acquired', 'line', 'm', data='cf_acq', flow=True, e26=lambda: f'={ACT("cf_acq")}', ae_in=0.0)
    S('cf_disp', 'Disposal of businesses, net of cash disposed', 'line', 'm', data='cf_disp', flow=True, e26=lambda: f'={ACT("cf_disp")}', ae_in=0.0)
    S('cf_oinv', 'Other investing activities (interest received, investments, loans settled by demerged entities; derived)', 'line', 'm', data='cf_oinv', flow=True, labkey='cf_oinv_lab',
      e26=lambda: f'={ACT("cf_oinv")}', ae=lambda: f'={V("is_fi")}', note='History: investing total − the lines above. 2023: £1,205m settlement of loans held with demerged entities (Dowlais). Forecast = finance income received.')
    S('cf_cfi', 'Net cash from / (used in) investing activities (continuing operations)', 'line_b', 'm', data='cf_cfi', flow=True, fc=lambda: f'=SUM({V("cf_capex")}:{V("cf_oinv")})')
    S('cf_debt', 'Drawings on / (repayment of) borrowings, net', 'line', 'm', data='cf_debt', flow=True,
      e26=lambda: f'={ACT("cf_debt")}+{V("ds_total")}-{B1("ds_total")}-{roll("cf_dcost")}', ae=lambda: f'={V("ds_net")}',
      note='Per the debt schedule: bank facilities drawn or repaid to the minimum cash balance.')
    S('cf_dcost', 'Costs of raising debt finance', 'line', 'm', data='cf_dcost', flow=True, e26=lambda: f'={ACT("cf_dcost")}-{PT("pt_dcost")}', ae_in=0.0)
    S('cf_lease', 'Repayment of principal under lease obligations', 'line', 'm', data='cf_lease', flow=True,
      e26=lambda: f'={ACT("cf_lease")}-{PT("pt_lease")}', ae=lambda: f'=-{V("ls_pay")}')
    S('cf_bb', 'Purchase of own shares, including associated costs', 'line', 'm', data='cf_bb', flow=True, e26=lambda: f'={ACT("cf_bb")}-{PT("pt_bb")}', ae=lambda: f'=-{V("lev_bb")}',
      note=('2026E: H1 actual (£250m programme completed 31-Mar-2026; £12m of the £175m programme before it was paused) + H2 input (nil while paused). '
            '2027E+ = leverage plug (surplus cash returned until net debt / adjusted EBITDA reaches the scenario target).'))
    S('cf_div', 'Dividends paid to owners of the parent', 'line', 'm', data='cf_div', flow=True,
      e26=lambda: f'={ACT("cf_div")}-{ACT("dps")}/100*{B1("bs_shares")}', ae=lambda: f'=-({P("dps")}*{V("dps_fs")}+{V("dps")}*(1-{V("dps_fs")}))/100*{V("bb_beg")}',
      note='Paid in the year = prior-year final + current-year interim. 2026E: H1 actual (FY2025 final 4.8p) + interim 2.7p × shares in issue.')
    S('cf_ofin', 'Other financing activities (derived)', 'line', 'm', data='cf_ofin', flow=True, labkey='cf_ofin_lab', e26=lambda: f'={ACT("cf_ofin")}', ae_in=0.0)
    S('cf_cff', 'Net cash from / (used in) financing activities (continuing operations)', 'line_b', 'm', data='cf_cff', flow=True, fc=lambda: f'=SUM({V("cf_debt")}:{V("cf_ofin")})')
    S('cf_disc', 'Net cash flows of discontinued operations (operating + investing + financing; Dowlais to 20-Apr-2023)', 'line', 'm', data='cf_disc', flow=True, fc=lambda: '=0')
    S('cf_net', 'Net increase / (decrease) in cash and cash equivalents, net of bank overdrafts', 'line', 'm', data='cf_net', flow=True,
      fc=lambda: f'={V("cf_cfo")}+{V("cf_cfi")}+{V("cf_cff")}+{V("cf_disc")}')
    S('cf_fx', 'Effect of foreign exchange rate changes', 'line', 'm', data='cf_fx', flow=True, e26=lambda: f'={ACT("cf_fx")}', ae_in=0.0)
    S('cf_beg', 'Cash and cash equivalents, net of bank overdrafts — beginning of period', 'line', 'm', data='cf_beg', e26=lambda: f'={P("cf_end")}', ae=lambda: f'={P("cf_end")}')
    S('cf_end', 'Cash and cash equivalents, net of bank overdrafts — end of period', 'line_b', 'm', data='cf_end', bs=True, fc=lambda: f'={V("cf_beg")}+{V("cf_net")}+{V("cf_fx")}')
    S('cf_chk1', '  Check: opening cash + net change + FX = closing cash (should be 0)', 'check', 'm',
      all=lambda: f'=IF(AND(ISNUMBER({V("cf_beg")}),ISNUMBER({V("cf_net")})),IF(ABS({V("cf_beg")}+{V("cf_net")}+{V("cf_fx")}-{V("cf_end")})<=1.01,0,ROUND({V("cf_beg")}+{V("cf_net")}+{V("cf_fx")}-{V("cf_end")},0)),"")')
    S('cf_chk2', '  Check: operating, investing, financing and discontinued cash flows = net change (should be 0)', 'check', 'm',
      all=lambda: (f'=IF(ISNUMBER({V("cf_cfo")}),IF(ABS(SUM({V("cf_adjop")}:{V("cf_oop")})-{V("cf_cfo")})+ABS({V("cf_cfo")}+{V("cf_cfi")}+{V("cf_cff")}+{V("cf_disc")}-{V("cf_net")})<=1.01,0,'
                   f'ROUND(SUM({V("cf_adjop")}:{V("cf_oop")})-{V("cf_cfo")}+{V("cf_cfo")}+{V("cf_cfi")}+{V("cf_cff")}+{V("cf_disc")}-{V("cf_net")},0)),"")'))
    S('cf_wc', '  Memo: working capital, pension and other operating movements (inventories, receivables, payables, pensions, other)', 'memo_calc', 'm',
      all=lambda: f'=IF(ISNUMBER({V("cf_inv")}),{V("cf_pens")}+{V("cf_inv")}+{V("cf_rec")}+{V("cf_pay")}+{V("cf_oop")},"")')
    S('cf_memo', '(Memo: company free cash flow — glossary reconciliation from the net change in cash)', 'sub', 'gen')
    S('fr_debt', '  (+) Debt related: (drawings) / repayments of borrowings and costs of raising debt finance', 'line', 'm', data='fr_debt', flow=True, labkey='fr_debt_lab',
      fc=lambda: f'=-{V("cf_debt")}-{V("cf_dcost")}')
    S('fr_eq', '  (+) Equity related: dividends, purchase of own shares, equity-settled scheme payments', 'line', 'm', data='fr_eq', flow=True, labkey='fr_eq_lab',
      fc=lambda: f'=-{V("cf_div")}-{V("cf_bb")}')
    S('fr_ad', '  (+) Acquisition and disposal related, discontinued operations and other', 'line', 'm', data='fr_ad', flow=True, labkey='fr_ad_lab',
      e26=lambda: f'={ACT("fr_ad")}', ae=lambda: f'=-{V("cf_acq")}-{V("cf_disp")}')
    S('fcf', 'Free cash flow (company definition: after interest, tax, lease payments, restructuring and pension contributions)', 'total', 'm',
      all=lambda: f'=IF(AND(ISNUMBER({V("cf_net")}),ISNUMBER({V("fr_debt")})),{V("cf_net")}+{V("fr_debt")}+{V("fr_eq")}+{V("fr_ad")},"")',
      note='Net change in cash excluding debt, shareholder and acquisition / disposal cash flows (glossary). Forecast: equals CFO + investing cash flows − lease principal.')
    S('fcf_pub', '  Company-published free cash flow', 'memo', 'm', data='fcf_pub', flow=True)
    S('fcf_chk', '  Check: model vs company-published free cash flow (should be 0)', 'check', 'm',
      hist=lambda: f'=IF(AND(ISNUMBER({V("fcf_pub")}),ISNUMBER({V("fcf")})),IF(ABS({V("fcf")}-{V("fcf_pub")})<=1.01,0,ROUND({V("fcf")}-{V("fcf_pub")},0)),"n/p")')
    S('fcf_g', '  FCF y/y %', 'growth', 'pct', all=growth('fcf'))
    S('fcf_m', '  FCF % of revenue', 'pct', 'pct', all=ratio('fcf', 'is_rev'))
    S('fcf_conv', '  FCF / adjusted profit after tax conversion %', 'pct', 'pct', all=ratio('fcf', 'e_adjni'))
    S('fcf_ps', '  FCF per diluted share (pence)', 'line', 'ps', all=lambda: f'=IF(AND(ISNUMBER({V("fcf")}),ISNUMBER({V("sh_dil")})),IFERROR({V("fcf")}/{V("sh_dil")}*100,""),"")')
    S('fcf_eb', '  FCF / adjusted EBITDA %', 'pct', 'pct', all=ratio('fcf', 'r_adj'))
    S('capex_h', 'Capex ratios and cash-flow memo items', 'sub', 'gen')
    S('capex_pct', '  Capex (PP&E) % of revenue', 'pct', 'pct', all=lambda: f'=IF(ISNUMBER({V("cf_capex")}),IFERROR(-{V("cf_capex")}/{V("is_rev")},""),"")', ae_in=V0['capex_pct'],
      note='FY2025 2.4%, H1/26 2.5%; capacity for the engine and airframe ramp-ups (North Charlestown, additive fabrication). 2027E+ input.')
    S('swdev_pct', '  Software & development spend % of revenue', 'pct', 'pct', all=lambda: f'=IF(ISNUMBER({V("cf_swdev")}),IFERROR(-{V("cf_swdev")}/{V("is_rev")},""),"")', ae_in=V0['swdev_pct'])
    S('capex_dep', '  Capex (PP&E + software & development) / depreciation & amortisation (x)', 'line', 'x2',
      all=lambda: f'=IF(ISNUMBER({V("cf_capex")}),IFERROR(-({V("cf_capex")}+{V("cf_swdev")})/{V("d_dda")},""),"")')
    S('m_unb', '  Memo: unbilled work done contract asset, year end (within non-current other receivables)', 'memo', 'm', data='unbilled', bs=True)
    S('m_fact', '  Memo: receivables factored at period end (off balance sheet)', 'memo', 'm', data='factoring', bs=True)
    S('m_gtf', '  Memo: GTF powder-metal (PW1100G) payments in the period (within working capital)', 'memo', 'm', data='gtf_pmi', flow=True,
      e26=lambda: f'={ACT("m_gtf")}+{PT("pt_gtf")}', ae_in=V0['gtf'], note=V0['gtf_note'])
    S('m_rcash', '  Memo: restructuring cash spend in the period (finance review)', 'memo', 'm', data='restr_cash', flow=True)
    blank()

    # ------------------------------------------------------------------ SHARES
    S('sec_bb', 'SHARE BUYBACK SCHEDULE', 'section', note='SHARES — 2026E = H2 from shares in issue (excluding treasury) at 30-Jun-2026; 2027E+ buybacks via the leverage plug')
    S('bb_px', '  Avg buyback price (pence)', 'line', 'm', e26=lambda: f'={V("v_px")}', ae=lambda: f'={P("bb_px")}*(1+{V("ds_pxg")})')
    S('bb_cash', '  Buyback cash deployed (GBPm; 2026E = H2)', 'line', 'm', e26=lambda: f'={PT("pt_bb")}', ae=lambda: f'=-{V("cf_bb")}')
    S('bb_sh', '  Implied shares repurchased (m)', 'line', 'm2', e26=lambda: f'=IFERROR({V("bb_cash")}/{V("bb_px")}*100,0)', ae=lambda: f'=IFERROR({V("bb_cash")}/{V("bb_px")}*100,0)')
    S('bb_iss', '  Shares issued / released from treasury for share plans (m)', 'driver', 'm2', e26_in=0.0, ae_in=0.0)
    S('bb_beg', '  Beginning shares in issue, excluding treasury (m)', 'line', 'm1', e26=lambda: f'={B1("bs_shares")}', ae=lambda: f'={P("bb_end")}',
      note='2026E begins from 1,246m shares in issue excluding treasury at 30-Jun-2026 (half-year report).')
    S('bb_end', '  Ending shares in issue, excluding treasury (m)', 'line', 'm1', e26=lambda: f'={V("bb_beg")}-{V("bb_sh")}+{V("bb_iss")}', ae=lambda: f'={V("bb_beg")}-{V("bb_sh")}+{V("bb_iss")}')
    S('bb_pct', '  % of shares repurchased', 'pct', 'pct', e26=ratio('bb_sh', 'bb_beg'), ae=ratio('bb_sh', 'bb_beg'))
    S('bb_cum', '  Memo: cumulative shares repurchased since H2/26 (m)', 'memo', 'm1', e26=lambda: f'={V("bb_sh")}', ae=lambda: f'={P("bb_cum")}+{V("bb_sh")}')
    blank()

    # ------------------------------------------------------------------ BALANCE SHEET
    S('sec_bs', 'CONSOLIDATED BALANCE SHEET (IFRS; continuing group from 30-Jun-2023)', 'section',
      note='BS FORECAST — 2026E rolled forward from the 30-Jun-2026 balance sheet + H2 flows; 2027E+ from prior year end')
    S('bs_a', 'NON-CURRENT ASSETS', 'sub', 'gen')
    S('bs_gwint', '  Goodwill and other intangible assets', 'line', 'm', data='bs_gwint', bs=True,
      e26=lambda: f'={B1("bs_gwint")}-{QEc("d_amort")}-{QEc("d_sw")}-{roll("cf_swdev")}', ae=lambda: f'={P("bs_gwint")}-{V("d_amort")}-{V("d_sw")}-{V("cf_swdev")}',
      note='Roll-forward: prior − amortisation of acquired intangibles − software & development amortisation + software & development spend (FX held flat).')
    S('bs_ppe', '  Property, plant and equipment (incl. right-of-use assets)', 'line', 'm', data='bs_ppe', bs=True,
      e26=lambda: f'={B1("bs_ppe")}-{roll("cf_capex")}-{QEc("d_dep")}+{V("ls_add")}', ae=lambda: f'={P("bs_ppe")}-{V("cf_capex")}-{V("d_dep")}+{V("ls_add")}',
      note='Roll-forward: prior + capex − depreciation + lease additions.')
    S('bs_invt', '  Investments and interests in equity accounted investments', 'line', 'm', data='bs_invt', bs=True, e26=lambda: f'={B1("bs_invt")}', ae=lambda: f'={P("bs_invt")}')
    S('bs_dta', '  Deferred tax assets', 'line', 'm', data='bs_dta', bs=True, e26=lambda: f'={B1("bs_dta")}', ae=lambda: f'={P("bs_dta")}')
    S('bs_deriv_anc', '  Derivative financial assets (non-current)', 'line', 'm', data='bs_deriv_anc', bs=True, e26=lambda: f'={B1("bs_deriv_anc")}', ae=lambda: f'={P("bs_deriv_anc")}')
    S('bs_orec', '  Other receivables (non-current; mainly unbilled work done on RRSP contracts)', 'line', 'm', data='bs_orec', bs=True,
      e26=lambda: f'={B1("bs_orec")}+{V("vc")}-{ACT("vc")}', ae=lambda: f'={P("bs_orec")}+{V("vc")}',
      note='Roll-forward: prior + variable consideration recognised in the year (net increase in unbilled work done; Engines block).')
    S('bs_pens_a', '  Retirement benefit surplus', 'line', 'm', data='bs_pens_a', bs=True,
      e26=lambda: f'={B1("bs_pens_a")}-{roll("cf_pens")}', ae=lambda: f'={P("bs_pens_a")}-{V("cf_pens")}',
      note='Forecast: prior + contributions paid (the net pension position improves by the contributions; remeasurements not forecast).')
    S('bs_tnca', 'Total non-current assets', 'line_b', 'm', all=lambda: f'=IF(ISNUMBER({V("bs_gwint")}),SUM({V("bs_gwint")}:{V("bs_pens_a")}),"")')
    S('bs_ca', 'CURRENT ASSETS', 'sub', 'gen')
    S('bs_inv', '  Inventories', 'line', 'm', data='bs_inv', bs=True, fc=lambda: f'={V("wc_cos")}*{V("wc_dio")}/365')
    S('bs_rec', '  Trade and other receivables', 'line', 'm', data='bs_rec', bs=True, fc=lambda: f'={V("wc_rev")}*{V("wc_dso")}/365')
    S('bs_deriv_ac', '  Derivative financial assets (current)', 'line', 'm', data='bs_deriv_ac', bs=True, e26=lambda: f'={B1("bs_deriv_ac")}', ae=lambda: f'={P("bs_deriv_ac")}')
    S('bs_oca', '  Current tax assets and assets held for sale', 'line', 'm', data='bs_oca', bs=True, e26=lambda: f'={B1("bs_oca")}', ae=lambda: f'={P("bs_oca")}')
    S('bs_cash', '  Cash and cash equivalents', 'line', 'm', data='bs_cash', bs=True, fc=lambda: f'={V("cf_end")}+{V("bs_od")}')
    S('bs_tca', 'Total current assets', 'line_b', 'm', all=lambda: f'=IF(ISNUMBER({V("bs_cash")}),SUM({V("bs_inv")}:{V("bs_cash")}),"")')
    S('bs_ta', 'TOTAL ASSETS', 'total', 'm', all=lambda: f'=IF(ISNUMBER({V("bs_cash")}),{V("bs_tnca")}+{V("bs_tca")},"")')
    S('bs_l', 'CURRENT LIABILITIES', 'sub', 'gen')
    S('bs_pay', '  Trade and other payables', 'line', 'm', data='bs_pay', bs=True, fc=lambda: f'={V("wc_cos")}*{V("wc_dpo")}/365')
    S('bs_debt_c', '  Interest-bearing loans and borrowings (current; incl. bank overdrafts)', 'line', 'm', data='bs_debt_c', bs=True, e26=lambda: f'={B1("bs_debt_c")}', ae=lambda: f'={P("bs_debt_c")}')
    S('bs_lease_c', '  Lease obligations (current)', 'line', 'm', data='bs_lease_c', bs=True,
      e26=lambda: f'={V("ls_tot")}*{B1("bs_lease_c")}/{B1("ls_tot")}', ae=lambda: f'={V("ls_tot")}*{P("bs_lease_c")}/{P("ls_tot")}')
    S('bs_deriv_lc', '  Derivative financial liabilities (current)', 'line', 'm', data='bs_deriv_lc', bs=True, e26=lambda: f'={B1("bs_deriv_lc")}', ae=lambda: f'={P("bs_deriv_lc")}')
    S('bs_tax_l', '  Current tax liabilities and liabilities held for sale', 'line', 'm', data='bs_tax_l', bs=True, e26=lambda: f'={B1("bs_tax_l")}', ae=lambda: f'={P("bs_tax_l")}')
    S('bs_prov_c', '  Provisions (current)', 'line', 'm', data='bs_prov_c', bs=True,
      e26=lambda: f'={B1("bs_prov_c")}+{QEc("d_restr")}+{QEc("d_gg")}-{QEc("d_cash")}', ae=lambda: f'={P("bs_prov_c")}+{V("d_restr")}+{V("d_gg")}-{V("d_cash")}',
      note='Roll-forward: prior + restructuring and Garden Grove charges − cash paid (the Garden Grove claims programme and fines accrued in H2/26E are paid in 2027E).')
    S('bs_tcl', 'Total current liabilities', 'line_b', 'm', all=lambda: f'=IF(ISNUMBER({V("bs_pay")}),SUM({V("bs_pay")}:{V("bs_prov_c")}),"")')
    S('bs_ncl', 'NON-CURRENT LIABILITIES', 'sub', 'gen')
    S('bs_opay', '  Other payables (non-current; incl. RRSP and GTF powder-metal obligations)', 'line', 'm', data='bs_opay', bs=True,
      e26=lambda: f'={B1("bs_opay")}-{PT("pt_gtf")}', ae=lambda: f'={P("bs_opay")}-{V("m_gtf")}', note='Forecast: prior − GTF powder-metal payments (memo row in the cash-flow block).')
    S('bs_debt_nc', '  Interest-bearing loans and borrowings (non-current)', 'line', 'm', data='bs_debt_nc', bs=True, fc=lambda: f'={V("ds_total")}-{V("bs_debt_c")}')
    S('bs_lease_nc', '  Lease obligations (non-current)', 'line', 'm', data='bs_lease_nc', bs=True, fc=lambda: f'={V("ls_tot")}-{V("bs_lease_c")}')
    S('bs_deriv_lnc', '  Derivative financial liabilities (non-current)', 'line', 'm', data='bs_deriv_lnc', bs=True, e26=lambda: f'={B1("bs_deriv_lnc")}', ae=lambda: f'={P("bs_deriv_lnc")}')
    S('bs_dtl', '  Deferred tax liabilities (forecast: + tax charge − tax paid)', 'line', 'm', data='bs_dtl', bs=True,
      e26=lambda: f'={B1("bs_dtl")}+{QEc("is_tax")}+{roll("cf_tax")}', ae=lambda: f'={P("bs_dtl")}+{V("is_tax")}+{V("cf_tax")}',
      note='The gap between the tax charge and tax paid (use of tax losses, deferred tax on acquired intangibles) accumulates here; deferred tax assets held flat.')
    S('bs_pens_l', '  Retirement benefit obligations', 'line', 'm', data='bs_pens_l', bs=True, e26=lambda: f'={B1("bs_pens_l")}', ae=lambda: f'={P("bs_pens_l")}')
    S('bs_prov_nc', '  Provisions (non-current)', 'line', 'm', data='bs_prov_nc', bs=True, e26=lambda: f'={B1("bs_prov_nc")}+{V("fin_oth")}', ae=lambda: f'={P("bs_prov_nc")}+{V("fin_oth")}',
      note='Forecast: prior + other (non-cash) finance costs (discount unwind, pension interest, fee amortisation).')
    S('bs_tncl', 'Total non-current liabilities', 'line_b', 'm', all=lambda: f'=IF(ISNUMBER({V("bs_opay")}),SUM({V("bs_opay")}:{V("bs_prov_nc")}),"")')
    S('bs_tl', 'Total liabilities', 'line_b', 'm', all=lambda: f'=IF(ISNUMBER({V("bs_pay")}),{V("bs_tcl")}+{V("bs_tncl")},"")')
    S('bs_eq', '  Equity attributable to owners of the parent', 'line', 'm', data='bs_eq', bs=True,
      e26=lambda: f'={B1("bs_eq")}+{QEc("is_pat")}+{roll("cf_div")}+{roll("cf_bb")}', ae=lambda: f'={P("bs_eq")}+{V("is_pat")}+{V("cf_div")}+{V("cf_bb")}',
      note='+ profit after tax − dividends paid − purchase of own shares (other comprehensive income, FX translation and share-plan charges held flat).')
    S('bs_nci', '  Non-controlling interests (none since the demerger)', 'line', 'm', data='bs_nci', bs=True, e26=lambda: '=0', ae=lambda: '=0')
    S('bs_teq', 'Total equity', 'line_b', 'm', all=lambda: f'=IF(ISNUMBER({V("bs_eq")}),{V("bs_eq")}+N({V("bs_nci")}),"")')
    S('bs_tle', 'TOTAL LIABILITIES AND EQUITY', 'total', 'm', all=lambda: f'=IF(ISNUMBER({V("bs_tl")}),{V("bs_tl")}+{V("bs_teq")},"")')
    S('bs_chk', 'BS tie-out check (total assets − total liabilities and equity)', 'check', 'm',
      all=lambda: f'=IF(ISNUMBER({V("bs_ta")}),IF(ABS({V("bs_ta")}-{V("bs_tle")})<=1.01,0,ROUND({V("bs_ta")}-{V("bs_tle")},0)),"")')
    S('bs_chk_ta', '  Check: model total assets and total liabilities vs reported (should be 0)', 'check', 'm',
      hist=lambda: (f'=IF(ISNUMBER({V("bs_ta_pub")}),IF(ABS({V("bs_ta")}-{V("bs_ta_pub")})+ABS({V("bs_tl")}-{V("bs_tl_pub")})<=1.01,0,'
                    f'ROUND(ABS({V("bs_ta")}-{V("bs_ta_pub")})+ABS({V("bs_tl")}-{V("bs_tl_pub")}),0)),"")'))
    S('bs_ta_pub', '  Memo: total assets as reported', 'memo', 'm', data='bs_ta', bs=True)
    S('bs_tl_pub', '  Memo: total liabilities as reported', 'memo', 'm', data='bs_tl', bs=True)
    S('bs_od', '  Memo: bank overdrafts (within current borrowings; deducted from cash in the cash-flow statement)', 'memo', 'm', data='overdraft', bs=True,
      e26=lambda: f'={B1("bs_od")}', ae=lambda: f'={P("bs_od")}')
    S('bs_chk_cash', '  Check: balance-sheet cash − overdrafts vs cash-flow closing cash (should be 0)', 'check', 'm',
      all=lambda: f'=IF(AND(ISNUMBER({V("bs_cash")}),ISNUMBER({V("cf_end")})),IF(ABS({V("bs_cash")}-N({V("bs_od")})-{V("cf_end")})<=1.01,0,ROUND({V("bs_cash")}-N({V("bs_od")})-{V("cf_end")},0)),"")')
    S('bs_shares', '  Memo: ordinary shares in issue excluding treasury shares at period end (m)', 'memo', 'm1', data='bs_shares', bs=True, e26=lambda: f'={V("bb_end")}', ae=lambda: f'={V("bb_end")}',
      note='As stated in the results (not stated at 30-Jun-2024 and 30-Jun-2025).')
    blank()

    # ------------------------------------------------------------------ WORKING CAPITAL
    S('sec_wc', 'WORKING CAPITAL & CASH CONVERSION', 'section', note='WORKING CAPITAL — forecast drivers (blue = input)')
    S('wc_rev', '  Revenue — annualised (half years × 2)', 'line', 'm', all=lambda: f'=IF(ISNUMBER({V("is_rev")}),{V("is_rev")}*{2 if CTX.col.q else 1},"")')
    S('wc_cos', '  Cost of sales — annualised', 'line', 'm', all=lambda: f'=IF(ISNUMBER({V("is_cos")}),{V("is_cos")}*{2 if CTX.col.q else 1},"")')
    S('wc_dso', '  Receivable days — current trade and other receivables / revenue × 365', 'line', 'd', hist=lambda: f'=IFERROR({V("bs_rec")}/{V("wc_rev")}*365,"")', e26_in=V0['wc']['dso'], ae_in=V0['wc']['dso'])
    S('wc_dio', '  Inventory days — inventories / cost of sales × 365', 'line', 'd', hist=lambda: f'=IFERROR({V("bs_inv")}/{V("wc_cos")}*365,"")', e26_in=V0['wc']['dio'], ae_in=V0['wc']['dio'])
    S('wc_dpo', '  Payable days — current trade and other payables / cost of sales × 365', 'line', 'd', hist=lambda: f'=IFERROR({V("bs_pay")}/{V("wc_cos")}*365,"")',
      e26_in=V0['wc']['dpo'], ae_in=V0['wc']['dpo'], note=V0['wc']['note'])
    S('wc_nwc', '  Operating NWC (inventories + current receivables − current payables)', 'line', 'm',
      all=lambda: f'=IF(ISNUMBER({V("bs_rec")}),{V("bs_rec")}+{V("bs_inv")}-{V("bs_pay")},"")')
    S('wc_nwc_p', '  NWC % of revenue', 'pct', 'pct', all=lambda: f'=IF(ISNUMBER({V("wc_nwc")}),IFERROR({V("wc_nwc")}/{V("wc_rev")},""),"")')
    S('wc_orec_p', '  Non-current other receivables (unbilled work done) % of revenue', 'pct', 'pct', all=lambda: f'=IF(ISNUMBER({V("bs_orec")}),IFERROR({V("bs_orec")}/{V("wc_rev")},""),"")')
    S('wc_dnwc', '  ΔNWC (y/y)', 'line', 'm', ann=True, all=lambda: (f'=IF(AND(ISNUMBER({V("wc_nwc")}),ISNUMBER({P("wc_nwc")})),{V("wc_nwc")}-{P("wc_nwc")},"")' if CTX.col.prior else None))
    blank()

    # ------------------------------------------------------------------ SCHEDULES
    S('sec_sch', 'BALANCE SHEET FORECAST SCHEDULES', 'section', note='BS FORECAST SCHEDULES — explicit driver assumptions')
    S('rf_h', 'Share count, dividends & tax', 'sub', 'gen')
    S('ds_dil', '  Dilutive securities (m shares; share plans)', 'sched', 'm1', ae_in=V0['dil'])
    S('ds_pxg', '  Share-price appreciation % (buyback pricing)', 'sched', 'pct', ae_in=0.08)
    S('dps_fs', '  Final dividend share of the annual dividend (cash timing: final paid the following year)', 'sched', 'pct', ae_in=V0['dps_fs'],
      note='FY2025: final 4.8p of 7.2p (two thirds).')
    S('tx_cash', '  Cash tax paid % of adjusted profit before tax', 'sched', 'pct',
      hist=lambda: f'=IF(AND(ISNUMBER({V("cf_tax")}),ISNUMBER({V("e_adjebt")})),IFERROR(-{V("cf_tax")}/{V("e_adjebt")},""),"")', ae_in=V0['tx_cash'], note=V0['tx_cash_note'])
    S('ls_h', 'Lease obligations', 'sub', 'gen')
    S('ls_tot', '  Lease obligations (current + non-current)', 'sched', 'm', hist=lambda: f'=IF(ISNUMBER({V("bs_lease_nc")}),{V("bs_lease_c")}+{V("bs_lease_nc")},"")',
      e26=lambda: f'={B1("ls_tot")}+{V("ls_add")}+{roll("cf_lease")}', ae=lambda: f'={P("ls_tot")}+{V("ls_add")}+{V("cf_lease")}')
    S('ls_add', '  Lease additions and remeasurements (input; 2026E = H2)', 'sched', 'm', e26_in=V0['ls_add26'], ae_in=V0['ls_add'])
    S('ls_pay', '  Lease principal repaid (input)', 'sched', 'm', ae_in=V0['ls_pay'])
    S('ls_r', '  Interest rate on opening lease obligations %', 'sched', 'pct', e26_in=V0['ls_r'], ae_in=V0['ls_r'], note='FY2025: £12m on ~£285m average obligations; H1/26 £7m.')
    S('fin_lease', '  Interest on lease obligations (2026E = H2)', 'sched', 'm', e26=lambda: f'={B1("ls_tot")}*{V("ls_r")}/2', ae=lambda: f'={P("ls_tot")}*{V("ls_r")}')
    S('ds_h', 'Borrowings (bank term loan and revolving credit facilities: drawn or repaid to a minimum cash balance)', 'sub', 'gen')
    S('ds_total', '  Interest-bearing loans and borrowings (current + non-current; carrying amount, net of capitalised debt-raising costs)', 'sched', 'm',
      hist=lambda: f'=IF(ISNUMBER({V("bs_debt_nc")}),{V("bs_debt_c")}+{V("bs_debt_nc")},"")',
      e26=lambda: f'=MAX(0,{B1("ds_total")}+{V("ds_min")}-{V("ds_pre")})+{roll("cf_dcost")}', ae=lambda: f'=MAX(0,{P("ds_total")}+{V("ds_min")}-{V("ds_pre")})+{V("cf_dcost")}', note=V0['debt_note'])
    S('ds_pre', '  Cash before drawings / repayments (opening cash + operating, investing and other financing cash flows)', 'sched', 'm',
      e26=lambda: (f'={B1("cf_end")}+{roll("cf_cfo")}+{roll("cf_cfi")}+{roll("cf_dcost")}+{roll("cf_lease")}+{roll("cf_bb")}+{roll("cf_div")}+{roll("cf_ofin")}+{roll("cf_fx")}'),
      ae=lambda: f'={V("cf_beg")}+{V("cf_cfo")}+{V("cf_cfi")}+{V("cf_dcost")}+{V("cf_lease")}+{V("cf_bb")}+{V("cf_div")}+{V("cf_ofin")}+{V("cf_fx")}')
    S('ds_min', '  Minimum cash balance, net of overdrafts', 'sched', 'm', e26_in=V0['min_cash'], ae_in=V0['min_cash'])
    S('ds_head', '  Memo: headroom vs c.£2.4bn committed facilities (refinanced 4-Nov-2026; negative = would need other financing)', 'memo_calc', 'm',
      e26=lambda: f'=2400-{V("ds_total")}', ae=lambda: f'=2400-{V("ds_total")}', note=MAN['debt']['refinancing'])
    S('ds_net', '  Net drawings / (repayments)', 'sched', 'm', e26=lambda: f'={V("ds_total")}-{B1("ds_total")}-{roll("cf_dcost")}', ae=lambda: f'=IFERROR({V("ds_total")}-{P("ds_total")}-{V("cf_dcost")},"")')
    S('ds_r', '  Interest rate on opening borrowings % (incl. factoring charges and fees)', 'sched', 'pct', ae_in=V0['ds_r'], note=V0['ds_r_note'])
    S('fin_debt', '  Interest on borrowings (cash)', 'sched', 'm', ae=lambda: f'={P("ds_total")}*{V("ds_r")}')
    S('fin_oth', '  Other finance costs, non-cash (discount unwind, pension interest, fee amortisation; 2026E = H2)', 'sched', 'm', e26_in=V0['fin_oth26'], ae_in=V0['fin_oth'])
    S('ds_r_cash', '  Interest income yield on opening cash %', 'sched', 'pct', ae_in=0.0, note='Finance income nil in FY2025 and H1/26 (cash pooled against drawings). Input 0%.')
    S('lev_h', 'Leverage-targeted buybacks (repurchases plug to a target net debt / adjusted EBITDA, 2027E+)', 'sub', 'gen')
    S('lev_min', '  Target net debt / adjusted EBITDA (x) (scenario)', 'sched', 'x', ae=lambda: '=' + CH(SC['LEV']), note=V0['lev_note'])
    S('lev_pre', '  Net debt before buybacks (year end)', 'sched', 'm',
      ae=lambda: f'={P("lv_nd")}-{V("cf_cfo")}-{V("cf_cfi")}-{V("cf_lease")}-{V("cf_div")}-{V("cf_ofin")}-{V("cf_fx")}')
    S('lev_tgt', '  Target net debt = target leverage × adjusted EBITDA', 'sched', 'm', ae=lambda: f'={V("lev_min")}*{V("r_adj")}')
    S('lev_bb', '  Share repurchases: plug to target leverage', 'sched', 'm', ae=lambda: f'=MAX(0,{V("lev_tgt")}-{V("lev_pre")})',
      note='Surplus cash beyond the leverage target is returned via buybacks; feeds the cash-flow line.')
    S('hr_h', 'Historical reference (driver context)', 'sub', 'gen')
    S('hr_dda', '  Total D&A % of revenue', 'pct', 'pct', all=ratio('is_dda', 'is_rev'))
    S('hr_int', '  Interest paid on loans ÷ average borrowings %', 'pct', 'pct', ann=True,
      all=lambda: (f'=IF(AND(ISNUMBER({V("cf_intl")}),ISNUMBER({V("ds_total")}),ISNUMBER({P("ds_total")})),IFERROR(-{V("cf_intl")}/AVERAGE({V("ds_total")},{P("ds_total")}),""),"")' if CTX.col.prior else None))
    blank()

    # ------------------------------------------------------------------ RATIOS
    A0 = dict(ann=True)
    S('sec_ra', 'RATIO ANALYSIS', 'section', note='RETURNS — annual columns (NOPAT on adjusted operating profit, full-cost)')
    S('ra_h', 'DuPont decomposition of ROIC', 'sub', 'gen')
    S('ra_ebit', 'Adjusted operating profit, full-cost (after amortisation of acquired intangibles)', 'line', 'm', all=lambda: f'={V("r_ebit")}', **A0)
    S('ra_t', 'Effective tax rate (adjusted)', 'line', 'pct', all=lambda: f'=IFERROR({V("e_rate")}+0,0.22)', **A0)
    S('ra_nopat', 'NOPAT = Adjusted operating profit (full-cost) × (1 − tax rate)', 'line', 'm', all=lambda: f'=IFERROR({V("ra_ebit")}*(1-{V("ra_t")}),"n/a")', **A0)
    S('ra_ic', 'Invested capital (IC) = Equity + Net debt', 'line', 'm', all=lambda: f'=IFERROR({V("ra_eq")}+{V("ra_nd")},"n/a")', **A0)
    S('ra_eq', '  Total equity', 'line', 'm', all=lambda: f'=IF(ISNUMBER({V("bs_teq")}),{V("bs_teq")},"n/a")', **A0)
    S('ra_nd', '  Net debt = Borrowings − Cash (company definition; excludes lease obligations)', 'line', 'm', all=lambda: f'=IF(ISNUMBER({V("bs_cash")}),{V("ds_total")}-{V("bs_cash")},"n/a")', **A0)
    S('ra_roic', 'ROIC = NOPAT / IC', 'total', 'pct', all=lambda: f'=IFERROR({V("ra_nopat")}/{V("ra_ic")},"n/a")', **A0)
    S('ra_mg', '  Margin = Adjusted operating profit (full-cost) / Revenue', 'line', 'pct', all=lambda: f'=IFERROR({V("ra_ebit")}/{V("is_rev")},"n/a")', **A0)
    S('ra_to', '  Capital turnover = Revenue / IC', 'line', 'x2', all=lambda: f'=IFERROR({V("is_rev")}/{V("ra_ic")},"n/a")', **A0)
    S('ra_tb', '  Tax burden = (1 − tax rate)', 'line', 'pct', all=lambda: f'=IFERROR(1-{V("ra_t")},"n/a")', **A0)
    S('ra_chk', '  Check: Margin × Turnover × Tax burden = ROIC', 'line', 'pct', all=lambda: f'=IFERROR({V("ra_mg")}*{V("ra_to")}*{V("ra_tb")},"n/a")', **A0)
    S('rn_h', 'RONTA decomposition', 'sub', 'gen')
    S('rn_nopat', 'NOPAT', 'line', 'm', all=lambda: f'={V("ra_nopat")}', **A0)
    S('rn_ta', '  Total assets', 'line', 'm', all=lambda: f'=IF(ISNUMBER({V("bs_ta")}),{V("bs_ta")},"n/a")', **A0)
    S('rn_gw', '  − Goodwill & other intangible assets', 'line', 'm', all=lambda: f'=IFERROR(-{V("bs_gwint")}-0,"n/a")', **A0)
    S('rn_nibcl', '  − Non-interest-bearing current liabilities (total current liabilities excl. borrowings and leases)', 'line', 'm',
      all=lambda: f'=IFERROR(-({V("bs_tcl")}-{V("bs_debt_c")}-{V("bs_lease_c")}),"n/a")', **A0)
    S('rn_nta', '  = Net tangible assets', 'line', 'm', all=lambda: f'=IFERROR({V("rn_ta")}+{V("rn_gw")}+{V("rn_nibcl")},"n/a")', **A0)
    S('rn_ronta', 'RONTA = NOPAT / NTA', 'total', 'pct', all=lambda: f'=IFERROR({V("rn_nopat")}/{V("rn_nta")},"n/a")', **A0)
    S('roe_h', 'Return on Equity (ROE)', 'sub', 'gen')
    S('roe_ni', 'Adjusted profit after tax', 'line', 'm', all=lambda: f'={V("e_adjni")}', **A0)
    S('roe_eq', 'Equity attributable to owners of the parent', 'line', 'm', all=lambda: f'=IF(ISNUMBER({V("bs_eq")}),{V("bs_eq")},"n/a")', **A0)
    S('roe', 'ROE = Adjusted profit after tax / Equity', 'line', 'pct', all=lambda: f'=IFERROR({V("roe_ni")}/{V("roe_eq")},"n/a")', **A0)
    S('lv_h', 'Leverage', 'sub', 'gen')
    S('lv_nd', 'Net debt = Borrowings − cash (closing exchange rates)', 'line', 'm', all=lambda: f'={V("ra_nd")}', **A0)
    S('lv_nd_pub', '  Memo: company-published net debt (excludes a non-cash acquisition fair-value adjustment on borrowings where relevant)', 'memo', 'm', data='nd_pub', bs=True, **A0)
    S('lv_nd_chk', '  Check: model vs company-published net debt (should be 0; ±2 fair-value adjustment)', 'check', 'm',
      hist=lambda: f'=IF(AND(ISNUMBER({V("lv_nd_pub")}),ISNUMBER({V("lv_nd")})),IF(ABS({V("lv_nd")}-{V("lv_nd_pub")})<=2.01,0,ROUND({V("lv_nd")}-{V("lv_nd_pub")},0)),"")', **A0)
    S('lv_eb', 'Adjusted EBITDA', 'line', 'm', all=lambda: f'={V("r_adj")}', **A0)
    S('lv_x', 'Net debt / adjusted EBITDA (x)', 'total', 'x2', all=lambda: f'=IFERROR({V("lv_nd")}/{V("lv_eb")},"n/a")', **A0)
    S('lv_pub', '  Memo: company-published leverage (x; net debt at average rates / adjusted EBITDA as defined in the year)', 'memo', 'x2', data='lev_pub', bs=True, **A0)
    S('lv_ld', 'Net debt + lease obligations / adjusted EBITDA (x)', 'line', 'x2', all=lambda: f'=IFERROR(({V("lv_nd")}+{V("ls_tot")})/{V("lv_eb")},"n/a")', **A0)
    blank()

    # ------------------------------------------------------------------ VALUATION
    S('sec_val', 'VALUATION', 'section', note=V0['px_note'])
    f = lambda s: dict(e26=s, ae=s)
    S('v_px', 'Share price (pence) — current', 'sched', 'm1', e26_in=V0['px'], ae=lambda: f'={P("v_px")}')
    S('v_sh', 'Diluted shares at period end (m)', 'line', 'm1', e26=lambda: f'={V("bb_end")}+({H1}{R["sh_dil"]}-{H1}{R["sh_basic"]})', ae=lambda: f'={V("bb_end")}+N({V("ds_dil")})')
    S('v_mc', 'Market capitalisation (GBPm)', 'line', 'm', **f(lambda: f'=IFERROR({V("v_px")}/100*{V("v_sh")},"n/a")'))
    S('v_nd', 'Net debt (GBPm; excludes lease obligations)', 'line', 'm', **f(lambda: f'={V("lv_nd")}'))
    S('v_nci', 'Non-controlling interests (GBPm)', 'line', 'm', **f(lambda: f'={V("bs_nci")}'))
    S('v_ev', 'Enterprise value (GBPm)', 'line_b', 'm', **f(lambda: f'=IFERROR({V("v_mc")}+{V("v_nd")}+{V("v_nci")},"n/a")'))
    S('v_mh', 'Multiples', 'sub', 'gen')
    for k, lab, fn in [('v_evs', '  EV / Revenue', lambda: f'=IFERROR({V("v_ev")}/{V("is_rev")},"n/a")'),
                       ('v_eveb', '  EV / Adjusted EBITDA', lambda: f'=IFERROR({V("v_ev")}/{V("r_adj")},"n/a")'),
                       ('v_evop', '  EV / Adjusted operating profit', lambda: f'=IFERROR({V("v_ev")}/{V("o_adj")},"n/a")'),
                       ('v_evic', '  EV / IC', lambda: f'=IFERROR({V("v_ev")}/{V("ra_ic")},"n/a")'),
                       ('v_pe', '  P / E (statutory diluted, continuing)', lambda: f'=IFERROR({V("v_px")}/{V("eps_dil")},"n/a")'),
                       ('v_pea', '  P / E (adjusted EPS)', lambda: f'=IFERROR({V("v_px")}/{V("e_eps")},"n/a")'),
                       ('v_fcfy', '  FCF yield', lambda: f'=IFERROR({V("fcf")}/{V("v_mc")},"n/a")'),
                       ('v_dy', '  Dividend yield', lambda: f'=IFERROR({V("dps")}/{V("v_px")},"n/a")')]:
        S(k, lab, 'line', 'pct' if k in ('v_fcfy', 'v_dy') else 'x', e26=fn, ae=fn)
