# MRO (Melrose Industries PLC) data extraction: schema and rules

Give this file, unchanged, to every extraction agent.

## Sources
- **Melrose is not an SEC registrant.** EDGAR holds only ADR registration forms (F-6, CIK 1516535) and two tender-offer
  schedules; none contains Melrose financial statements. Per the user's instruction, the source is the UK equivalent of EDGAR:
  the **FCA National Storage Mechanism (NSM)**, `https://data.fca.org.uk/#/nsm/nationalstoragemechanism`
  (LEI 213800RGNXXZY2M7TR85). The company website, the LSE site and Companies House are blocked.
- **Text versions** of every document are in `$MRO_SRC/txt`: one table row per line, cells joined by ` | `. File names are
  `<filing date>_<NSM type>_<id>.txt`. `models/mro_build/filings.csv` maps each file to its NSM URL
  (`https://data.fca.org.uk/artefacts/<download_link>`). Record those URLs in `sources`.
- **Documents:** "Final Results" (preliminary announcement, full year) and "Half-year Financial Report" (interim). The Annual
  Financial Report PDFs carry the same statements and may be used for anything the announcement omits.
- **Text quirks:**
  - A table cell that held several lines is flattened to one cell: `Revenue Cost of sales | 3 | 3,350 (2,696) | 2,954 (2,533)`
    means Revenue 3,350 / 2,954 and Cost of sales (2,696) / (2,533). Values follow the label order. Count labels and values;
    if they do not match one-to-one, open the Annual Financial Report text or flag the line in `notes` and leave it null.
  - The second cell of a statement row is often the **note number**, not a value.
  - `-` means zero. Numbers in brackets are negative. `p` = pence.
  - Columns of a half-year report: six months current | six months prior year | prior full year.
- **Requests to the NSM:** send a User-Agent; stay under 5 per second. (The text files are already downloaded.)

## Basis rules
- **Periods:** half years (`H1-22` … `H1-26`) and full years (`2022` … `2025`). Second halves are derived later (FY − H1) by
  `normalize.py`; do not write H2 files.
- **As originally reported:** each period from its own announcement, current-period columns.
- **Exception, the 2023 re-basing:** Dowlais (GKN Automotive, Powder Metallurgy, Hydrogen) was demerged on 20-Apr-2023 and is
  a discontinued operation. `2022` comes from the **restated** comparative columns of the FY2023 Final Results (7-Mar-2024) and
  `H1-22` from the restated comparative columns of the 2023 Half-year report (7-Sep-2023). Set `basis` accordingly.
- **Prior-year comparatives (`py`):** the prior-period column as presented in this document, for the keys listed under `py`.
  Set `py.restated` true (with the reason in `py.note`) if the document labels the column restated or re-presented.
- **Units:** GBP millions as published (whole millions); shares in millions (as published, one decimal if given); per-share
  figures in **pence** as published; ratios as published (1.8 = 1.8x).
- **Signs:**
  - income-statement costs positive (`cos`, `opex`, `fin_cost`); `tax` positive = charge, negative = credit;
  - profit lines signed (loss negative);
  - adjusting items signed by the amount **added back** to the statutory figure to reach the adjusted figure (as in note 4:
    a charge is positive, a gain / credit negative);
  - cash-flow lines as presented (outflow negative);
  - balance-sheet lines positive (liabilities positive; `other_reserves` etc. signed as shown).
- **Null vs zero:** a line shown as "-" = 0. A line not presented = null. **Never estimate.** Anything computed (a sum, a
  difference) is stated in `notes`.
- **Share consolidation:** Melrose consolidated its shares 1-for-3 on 20-Apr-2023. Record shares, EPS and DPS **exactly as
  published in the source document** and set `is.per_share_basis` to `post_consolidation` or `pre_consolidation`.

## Output
One JSON file per period in `models/mro_build/data/<period_key>.json`. Valid JSON: no comments, no trailing commas.

```json
{
  "period": "2025", "period_end": "2025-12-31", "months": 12,
  "sources": {"results": "https://data.fca.org.uk/artefacts/...", "other": "..."},
  "basis": "as originally reported | restated comparatives of <document>",
  "is": {
    "rev": null, "cos": "positive", "gp": null, "opex": "positive = net operating expenses", "op": "operating profit, signed",
    "fin_cost": "positive", "fin_inc": "positive", "pbt": null, "tax": "positive = charge", "pat_cont": null,
    "disc": "signed, null if no discontinued line", "pat": "total after discontinued", "nci": "share of NCI, signed",
    "pat_parent": null,
    "eps_b": "continuing, basic, pence", "eps_d": "continuing, diluted, pence",
    "eps_b_total": "continuing + discontinued, basic (null if not shown)",
    "sh_b": "weighted basic shares (EPS note, m)", "sh_d": "weighted diluted shares for statutory diluted EPS (m)",
    "sh_d_adj": "weighted diluted shares for adjusted diluted EPS (m), if shown separately, else same as sh_d",
    "adj_op": null, "adj_pbt": null, "adj_pat": null, "adj_eps_b": null, "adj_eps_d": null,
    "dps_interim": "pence, declared for this year", "dps_final": "pence, proposed for this year (full-year files only)",
    "per_share_basis": "post_consolidation | pre_consolidation"
  },
  "seg": {
    "engines": {"rev": null, "adj_op": null, "op": "statutory segment operating profit", "capex": null,
                "dep_owned": null, "dep_leased": null, "assets": null, "liabilities": null},
    "airframes": {"name": "Structures | Airframes as labelled", "rev": null, "adj_op": null, "op": null, "capex": null,
                  "dep_owned": null, "dep_leased": null, "assets": null, "liabilities": null},
    "corporate": {"adj_op": "signed", "op": "signed"},
    "rev_point_in_time": null, "rev_over_time": null,
    "geo_rev": {"uk": null, "rest_of_europe": null, "north_america": null, "other": null},
    "kpis": {"engines_oe_growth": "text as stated", "engines_aftermarket_growth": "text", "variable_consideration": "GBP m if stated",
             "civil_pct": null, "defence_pct": null, "other": "any stated split of segment revenue, with labels"},
    "seg_note": "segment names in force / recasts"
  },
  "adj": {
    "items": [["exact label (note 4a)", "amount added back to operating profit"]],
    "total_op": "total adjustments to operating profit",
    "fin_items": [["exact label of adjusting items in finance costs / income", "amount added back"]],
    "total_pbt": "total adjustments to profit before tax",
    "tax_items": [["exact label (note 4c: tax effect of adjustments, significant restructuring, other)", "signed as shown"]],
    "total_pat": "total adjustments to profit after tax",
    "cash_note": "sentence on the cash spend of adjusting items, with amounts"
  },
  "ngaap": {
    "adj_ebitda": "glossary: adjusted operating profit + depreciation + software/development amortisation (12 months; null in H1 files unless a six-month figure is shown)",
    "adj_ebitda_covenant": "adjusted EBITDA for banking covenant leverage purposes (12 months / LTM as shown)",
    "da": "depreciation and amortisation used in that reconciliation",
    "fcf": "free cash flow (after interest and tax)", "fcf_pre_int_tax": null,
    "fcf_table": [["exact label of the 'analysis of free cash flow' table in the finance review", "amount"]],
    "fcf_recon": [["exact label of the glossary reconciliation from the net change in cash to free cash flow", "amount"]],
    "net_debt": "positive = net debt, closing rates", "net_debt_covenant": "average-rate net debt for covenants, if shown",
    "leverage": "x", "interest_cover": "x",
    "net_debt_bridge": [["exact label of the movement-in-net-debt table", "amount"]]
  },
  "cf": {
    "adj_op": null, "dep_ppe": null, "amort_sw": "amortisation of computer software and development costs",
    "restr_prov": "restructuring costs paid and movements in provisions", "pension": "defined benefit pension contributions paid",
    "inv": "change in inventories", "rec": "change in receivables", "pay": "change in payables",
    "tax_paid": null, "int_loans": "interest paid on loans and borrowings", "int_lease": "interest paid on lease obligations",
    "other_op_lines": [["exact label of every other line of the operating reconciliation", "amount"]],
    "cfo_cont": "net cash from operating activities, continuing", "cfo_disc": "discontinued (null if none)", "cfo": "total",
    "capex_ppe": null, "ppe_proceeds": null, "sw_dev": "purchase of computer software and capitalised development costs",
    "acq": "acquisition of subsidiaries, net of cash acquired", "disp_bus": "disposal of businesses, net of cash disposed",
    "interest_received": null,
    "other_inv_lines": [["exact label of every other investing line", "amount"]],
    "cfi_cont": null, "cfi_disc": null, "cfi": null,
    "repay": "repayment of borrowings", "draw": "drawings on borrowing facilities", "debt_costs": "costs of raising debt finance",
    "lease_principal": null, "own_shares": "purchase of own shares incl. costs", "dividends": "dividends paid to owners of the parent",
    "other_fin_lines": [["exact label", "amount"]],
    "cff_cont": null, "cff_disc": null, "cff": null,
    "net_change": null, "beg": "cash net of overdrafts, start", "fx": null, "end": "cash net of overdrafts, end"
  },
  "bs": {
    "gw_int": "goodwill and other intangible assets", "ppe": null, "investments": null, "eai": "interests in equity accounted investments",
    "dta": null, "deriv_a_nc": null, "other_rec_nc": null, "pension_surplus": null, "tnca": "total non-current assets",
    "inv": null, "rec": "trade and other receivables (current)", "deriv_a_c": null, "tax_a": "current tax assets", "cash": null,
    "hfs_a": "assets held for sale (0 if none)", "tca": null, "ta": null,
    "pay": "trade and other payables (current)", "debt_c": "interest-bearing loans and borrowings, current", "lease_c": null,
    "deriv_l_c": null, "tax_l": null, "prov_c": null, "hfs_l": 0, "tcl": null,
    "other_pay_nc": null, "debt_nc": null, "lease_nc": null, "deriv_l_nc": null, "dtl": null, "pension_l": null, "prov_nc": null,
    "tncl": null, "tl": null, "net_assets": null,
    "share_capital": null, "share_premium": null, "merger_reserve": null, "capital_redemption": null, "other_reserves": null,
    "translation_hedging": null, "retained": null, "eq_parent": null, "nci": null, "teq": null,
    "scope": "continuing group | includes Dowlais (pre-demerger)"
  },
  "x": {
    "overdraft": "bank overdrafts within current borrowings (cash reconciliation)",
    "unbilled": "unbilled work done / variable consideration contract asset, if stated (GBP m)",
    "unbilled_increase": "increase in unbilled work done in the period, if stated",
    "factoring": "receivables factored / factoring facility utilisation, if stated",
    "shares_out": "ordinary shares in issue excluding treasury shares at period end (m), with the sentence in notes",
    "treasury": "treasury shares (m)", "buyback_shares": "shares bought back in the period (m)", "buyback_cost": "GBP m",
    "buyback_avg_px": "pence",
    "gtf_pmi": "GTF powder-metal payments in the period", "restructuring_cash": null,
    "fx_usd_avg": null, "fx_eur_avg": null, "fx_usd_close": null, "fx_eur_close": null,
    "facilities": "sentence(s) on bank facilities: size, drawn, headroom, maturity, margin",
    "hedged_rates": "sentence on fixed / hedged interest rates",
    "guidance": "guidance sentences given in this document for the then-current year (verbatim, with ranges)"
  },
  "py": {
    "restated": false, "note": "",
    "rev": null, "op": null, "adj_op": null, "pbt": null, "pat_cont": null, "adj_pat": null, "adj_eps_d": null,
    "eng_rev": null, "eng_adj_op": null, "air_rev": null, "air_adj_op": null, "corp_adj_op": null,
    "cfo": null, "fcf": null, "net_debt": null, "ta": null, "teq": null
  },
  "notes": ["anything computed, any label / value mismatch, any restatement, where each block was found (heading / note number)"]
}
```

## Self-checks (run them before writing the file; report failures in `notes`, do not force a number)
- `rev − cos = gp`; `gp − opex = op`; `op − fin_cost + fin_inc = pbt`; `pbt − tax = pat_cont` (± 1 for rounding).
- Segment revenue sums to `rev`; segment + corporate `adj_op` sums to `adj_op`; segment + corporate `op` sums to `op`.
- `op + Σ adj.items = adj_op`; `pbt + total_pbt = adj_pbt`; `pat_cont + total_pat = adj_pat`.
- `adj_pat / sh_d_adj × 100 ≈ adj_eps_d` (± 0.1p) (NCI is nil after 2023).
- Cash flow: `adj_op + dep_ppe + amort_sw + … + Σ other_op_lines = cfo_cont`; investing and financing lines sum to their totals;
  `beg + net_change + fx = end`.
- Balance sheet: `tnca + tca = ta`; `ta − tl = net_assets = teq`; every sub-total equals the sum of its lines.
- `cash − overdraft = cf.end`; `debt_c + debt_nc − cash = net_debt`.
- Free cash flow: the glossary reconciliation (`fcf_recon`) starts at `cf.net_change` and ends at `fcf`.
