# HXL data extraction: schema and rules

`extract.py` writes one JSON per period to `data/<period>.json` from the EDGAR sources. It is scripted, not transcribed: `parse_release.py` reads the release tables. The rules follow `templates/EXTRACTION_SCHEMA_TEMPLATE.md`.

## Sources
- **SEC EDGAR only** (Hexcel Corporation, CIK 717605). The IR site is blocked; its releases are the 8-K Ex. 99.1 exhibits.
- **Raw files** live in `$HXL_SRC/docs`, with text versions in `$HXL_SRC/txt` (one table row per line, cells joined by ` | `). Document URLs are recorded in each record's `sources`.
- **Release used:** the first full release for each quarter (statement of operations + balance sheet), plus its Ex. 99.2 sales matrix. That makes each period as originally reported.

## Periods and columns
- **Quarters Q1/13 – Q3/26:** the release's three-month column.
- **Annual FY2007 – FY2025:** the Q4 release's twelve-month column; balance sheet at 31 December; cash flow for twelve months.
- **FY2006:** the prior-year column of the Q4-2007 release (continuing operations; noted in the record).
- **Cash flow:** year to date (`cf.ytd_months`); `normalize.py` derives discrete quarters.

## Units and signs
- USD millions as published (one decimal); per share as published; shares in millions.
- Costs positive. `nonop` is expense-positive, as presented.
- Adjusting items are signed as added back (charges +, gains −).
- "—" or "-" = 0. A line not presented is omitted. Nothing is estimated.
- Text quirk: a dropped ")" means "(25.4" is negative.

## Record keys
```
period, fy, q, sources{release, release_date, sales_matrix}, notes[]
is:    rev, cogs, gp, sga, rd, bcr (business consolidation & restructuring, to 2009), othop, op, int (net), nonop, nonop_lab[], ebt, tax, eq,
       ni_cont, disc, ni, eps_b, eps_d, sh_b, sh_d, lines_raw
bs:    cash, ar, inv, contract, prepaid, tca, ppe, gwi, aff, dta, oth_a, ta, std, ap, acc_comp, acc, tcl, ltd, retire, oncl, tl, eq, tle,
       sh_issued, sh_treasury (from the captions), lines_raw
cf:    ytd_months, ni, dda, def, sbc, cfo, capex, acq, divest, cfi, bb, div, stock, cff, fx, disc, net, beg, end, fcf, capex_accr, lines_raw
seg:   sales, inter, op, dda, sbc, othop, bcr, capex — each {cm, ep, corp, tot}
mk:    ca, sd, ind (to Q4/24) or ca, dso (from Q1/25), tot; *_g (reported %), *_fx (FX effect $m), *_cc (constant-currency %)
mx:    cm_ca, cm_sd, cm_ind | cm_dso, cm_tot, ep_...   (Ex. 99.2 segment × market)
ngaap: gaap_op, items[[label, amount]], adj_op, sbc, dda, ebitda_pub, ebitda_label, footnotes,
       adj{gaap_ni, gaap_eps, items[[label, after-tax amount, per share]], adj_ni, adj_eps, src},
       sum_adj_op, sum_adj_ni, sum_adj_eps (release summary table), adj_op_src
debt:  [[label, amount]] (Schedule of Total Debt, Net of Cash)
```

## Rules for adjusted measures
- Adjusted operating income, net income and EPS are taken from the reconciliation table. If the release has no table, the summary table at the top of the release is used; if that is absent too, adjusted = GAAP (`src` says which).
- Hexcel shows net-income items after tax only. Pre-tax operating items = adjusted operating income − GAAP operating income; the rest (non-operating items, tax effect, discrete tax) is derived in the model from the published adjusted net income.

## Self-checks (`check_data.py`, 1,754 checks)
- **Statement arithmetic:** gross margin; operating income; net income.
- **Segments and markets:** segment sales and operating income sum to consolidated; the Ex. 99.2 matrix sums to segment sales and to the Table A markets.
- **Non-GAAP:** adjusted EPS = adjusted net income ÷ diluted shares (±0.01); company Adjusted EBITDA = adjusted operating income + D&A + stock compensation (where published).
- **Cash flow:** beginning cash + change = ending cash = balance-sheet cash; CFO + capex = published free cash flow.
- **Balance sheet:** total assets = total liabilities and equity; debt split sums to reported debt.
- **Quarters vs years:** Σ quarters = year (FY2013–25).
- **XBRL:** sales, operating income, net income and total assets vs company facts as first filed.
