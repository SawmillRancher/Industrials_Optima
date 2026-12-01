# FLS extraction schema

One JSON per period in `data/`: `2006` … `2025` (fiscal years) and `Q1-13` … `Q3-26` (quarters). Written by `extract.py`; read by `normalize.py`. Amounts are USD millions to three decimals (USD thousands as filed); MD&A and release tables in USD millions to one decimal as published. Shares in millions; per-share data as filed (the 2013 split is applied in `normalize.py`).

## Record
| Key | Content |
|---|---|
| `period`, `year`, `quarter` | Period key; `quarter` is absent for fiscal years |
| `filed` | Filing date of the source document (drives the split adjustment) |
| `ytd_months` | Months covered by the cash-flow figures (3 / 6 / 9 / 12) |
| `is` | Income statement: `rev`, `cogs`, `gp`, `sga`, `gain_sale`, `aff`, `oi`, `int_exp`, `int_inc`, `oth`, `debt_ext`, `tax`, `ni_incl`, `nci`, `ni`, `disc`, `eps_b`, `eps_d`, `sh_b`, `sh_d`, `dps` |
| `cf` | Cash flow, year to date, as presented: `cf_ni`, `cf_dep`, `cf_amort`, `cf_sbc`, `cf_def`, `cf_ar`, `cf_inv`, `cf_ap`, `cf_cfo`, `cf_capex`, `cf_acq`, `cf_ppe_sale`, `cf_cfi`, `cf_bb`, `cf_div`, `cf_cff`, `cf_fx`, `cf_net` (FY2006–08 also `cf_beg`, `cf_end`) |
| `bs` | Balance sheet at period end: `bs_cash`, `bs_ar`, `bs_ca`, `bs_inv`, `bs_tca`, `bs_ppe`, `bs_rou`, `bs_gw`, `bs_int`, `bs_ta`, `bs_ap`, `bs_accr`, `bs_cl`, `bs_std`, `bs_tcl`, `bs_ltd`, `bs_eq`, `bs_nci`, `bs_teq`, `bs_tle`, `shares_out` |
| `seg` | Per segment as reported in the period (`FPD`, `FCD`; `EPD`, `IPD` 2010–18; `FSD` 2006–09): `book`, `sales`, `gp`, `sga`, `gain`, `oi`, `backlog` |
| `cons` | Consolidated `book`, `backlog`, `book_oe`, `book_am`, `organic_sales_pct`, `organic_book_pct` |
| `oeam` | Sales to external customers by revenue type: `FPD_oe`, `FPD_am`, `FCD_oe`, `FCD_am` (2019+) |
| `ngaap` | Published reconciliation: `adj_oi`, `rep_oi`, `adj_ni`, `adj_eps`, `rep_eps`, `adj_gp`, `adj_tax`, `items` {`realign`, `acq`, `amort`, `disc`}, `below` (pre-tax items below operating income), `seg_adj` / `seg_rep`, `labels` (company wording and amounts), `layout` (A / B), `source_release` |
| `original` / `restated` | Memo figures on the other basis (sales, operating income, net earnings, diluted EPS) |
| `sources`, `notes` | URLs of every document used; derivations and basis remarks |

## Rules
- **Signs:** costs positive; `gain_sale`, `oth`, `aff` signed by their effect on income; cash flow as presented (outflows negative); adjusted items positive = cost added back.
- **Null vs zero:** a line not presented is omitted; "—" is 0.0. Nothing is estimated.
- **Basis:** earliest-filed fact (as originally reported). 2016, Q1-2017 and 2020 use filing-date windows that select the revised figures (see README). Non-GAAP tables: first publication wins, except 2020 (2021 release comparatives).
- **Quarters:** three-month facts for Q1–Q3; Q4 = fiscal year − nine months (income statement, segments, bookings, revenue types). Q4 weighted shares = 4 × FY − 3 × nine-month average. Cash flow stays year to date.
- **Categories of adjusted items:** `realign` (realignment charges, net of related gains), `acq` (acquisition, divestiture and merger costs), `amort` (purchase-accounting step-up and acquired-intangible amortization), `disc` (discrete and other items, including the asbestos divestiture loss). Layout A releases give only "Realignment" and "Other items" columns; other items go to `disc` with the footnotes in `labels`.

## Self-checks (`check_data.py`)
- Sales − cost of sales = gross profit; gross profit − SG&A + gains + affiliates = operating income; pre-tax − tax − NCI = net earnings; net earnings ÷ diluted shares = EPS (±0.015).
- Σ segment sales within 5% of consolidated (inter-segment eliminations); original equipment + aftermarket = sales.
- Operating income + basis difference + items = published adjusted operating income; adjusted net earnings ÷ diluted shares = adjusted EPS.
- Assets = components; CFO + CFI + CFF + FX = net change; beginning cash + net change = ending cash.
- Σ quarters = fiscal year for sales, gross profit, operating income, net earnings, CFO, capex, segment sales and adjusted operating income. Bookings are exempt (cancellations within the year-to-date period are removed).
