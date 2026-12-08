# EFX model build kit

`models/EFX_Model.xlsx` is the Equifax Inc. (NYSE: EFX) three-statement model. It is built on the ESE template (`ESE_Model.xlsx`, included here, 5-Dec-2026 version) with the standard process in `models/MODEL_BUILD_PLAYBOOK.md`:
- **Formatting and rows:** the template's archetype rows and colour conventions:
  - blue = input / published data;
  - black = formula;
  - grey = historical growth;
  - green = cross-sheet link.

  It also keeps the template's check rows and notes column. The view is frozen at C8 with quarterly columns grouped.
- **Scenarios:** Bull / Base / Bear switch in `Model!CG2`, scenario table in `Model!CO:CS`.
- **Tabs:** Model (with the Model vs. Consensus section), Bull-Base-Bear (live panel plus Bull / Bear value snapshots), DCF, CAP DCF, Historical Valuation, Comps, Charts, Data Sources, Source Audit.
- **Bloomberg (Stage 1):** every Bloomberg cell is the template's live `BDP` / `BDH` / `BQL` formula, the template's cached Bloomberg values are cleared, segment ID cells hold `SEG_ID_PENDING`, and each pull is logged on Data Sources. No Bloomberg figure feeds a historical cell. Stage 2 runs in Excel with `models/prompts/BLOOMBERG_REFRESH_PROMPT.md`.
- **Calculated values stored**, so the workbook reads correctly in any viewer (the Bloomberg cells show errors until Stage 2).

## Columns (fiscal year ends 31 December)
- **C–I FY2006–2012:** annual.
- **J–BV Q1/13–Q4/25 with FY subtotals:** grouped and collapsed like the template.
- **BW–BY Q1/26–Q3/26:** actual. **BZ Q4/26E, CA 2026E:** forecast, calibrated to the October-2026 outlook.
- **CB–CF 2027E–2031E:** scenario forecast.
- **Right of the forecast** (template column − 4): CG notes, CI–CL CAGRs, CO–CS scenario table. The annual and quarterly columns up to CA have the same letters as the template, so cross-tab references to actual years need no shift.

## Basis
- **Policy:** as originally reported in each period's earnings release, with the Form 10-Q / 10-K figure where a filing statement differs from the release (Q3 2013 income statement, FY2016 cash flow, FY2023 balance sheet; cell comments).
- **Recasts and discontinued operations:** the 2009 and 2012 income statements are the following year's re-presented comparatives (discontinued operations). Q1–Q3 2020 are revised for the change to mark-to-market pension accounting (Q4-20 release).
- **Segments as reported per year:** 2006–2013 U.S. Consumer Information Solutions, International, TALX / Workforce Solutions, North America Personal Solutions, North America Commercial Solutions; 2014–2020 USIS, International, Workforce Solutions, Global Consumer Solutions; from 2021 Workforce Solutions, USIS, International. A year is put on the following year's structure only when the company re-presented every quarter of it (2014, 2015, 2021, 2024, Q4 / FY2020). Q1–Q3 2014 are on the Q1-15 structure and FY2014 on the Q4-15 structure, so they do not add up (documented check exception). Series breaks: 2008/09 and 2011/12.
- **Per-share data:** as published; no stock splits since 2006.
- **Cash flow:** quarters derived from year-to-date (Q4 = FY − 9M).

## Model structure (Model tab)
- **Operating build:** revenue by segment and business line — Workforce Solutions (Verification Services, Employer Services), USIS (Online Information Solutions incl. Mortgage Solutions, Financial Marketing Services), International (regions). Forecast growth is a scenario input per line. Reported, local-currency and organic local-currency growth of total revenue are shown as published. Segment adjusted EBITDA and margin are the company's measure (Reconciliation C, from 2016); general corporate expense is a % of revenue. Earlier segment structures are kept as memo rows.
- **Acquisition block:** Círculo de Crédito (Mexico; definitive agreement July 2026, enterprise value $750m, purchase price $825m less about $75m cash; expected to close in Q4 2026). It is modelled as closing at 31-Dec-2026, funded with commercial paper. Its revenue is not disclosed: the model uses 6.0x EV / sales for this deal (assumption, flagged in the notes column).
- **Future M&A lever:** $300m a year in Base ÷ 5.0x EV / sales, 30% EBITDA margin, 30% of the price to amortizing intangibles.
- **FY26 outlook calibration:** the Q4/26E revenue Δ solves FY revenue to the guidance end-point for the scenario ($6.676bn / $6.661bn / $6.646bn); the Q4/26E segment-margin Δ solves adjusted EPS to $8.55 / $8.50 / $8.45. The February-2026 adjusted EBITDA midpoint ($2.12bn) is an information row.
- **GAAP P&L from the build:** GAAP operating income = adjusted EBITDA − D&A − items excluded from adjusted EBITDA; interest from the debt schedule; tax at an effective rate.
- **GAAP → adjusted bridges** (checks against the published figures in every reported period):
  1. **Net income → EBITDA → adjusted EBITDA:** the company's Reconciliation B; published from 2015 (2015 from the segment table).
  2. **Segment operating income → segment adjusted EBITDA:** Reconciliation C.
  3. **GAAP net income → adjusted net income → adjusted EPS:** Reconciliation A, with acquisition-related amortization added back pre-tax and a separate tax line from 2017; the definition in force is flagged per period.
- **Model vs. Consensus:** revenue, adjusted EBITDA and adjusted EPS, plus revenue and adjusted EBITDA for the three reportable segments (segment IDs pending).
- **Other schedules:** cash flow; buybacks; balance sheet; working capital; purchased-intangible amortization (10-Q schedule); debt (senior-note maturities refinanced, commercial paper to $200m minimum cash); leverage-target buybacks; ratios and valuation.
- **DCF basis:** NOPAT from adjusted EBITDA less depreciation and amortization excluding acquisition amortization; redeemable and other noncontrolling interests and the pension liability are deducted from EV.

## Key forecast assumptions (Base)
- **Growth:** Verification Services 8–9%, Employer Services 0–2%, Online Information Solutions 6–7%, Financial Marketing Services 4%, International 6–7% (assumptions against a 7–10% long-term framework stated by the company).
- **Segment adjusted EBITDA margins:** Workforce Solutions 52.2% → 53.0%, USIS 33.5% → 35.0%, International 29% → 31%; corporate expense −7.9% → −7.5% of revenue (assumptions).
- **Scenarios:** growth +2 pts / −4 pts, margins +1 pt / −2 pts, M&A +$200m / −$300m.
- **Below EBITDA:** adjusted D&A 7.5% → 6.7% of revenue; purchased-intangible amortization per the Q3-26 10-Q schedule ($228.8m 2027 … $142.0m 2030; $130m assumed for 2031); effective tax rate 26.5%; capex 7.0% → 6.6% of revenue.
- **Capital:** dividend $0.56 a quarter (declared), +10% a year (assumption); buybacks $150m in 2026 then to a leverage target of 2.5x → 2.0x net debt / adjusted EBITDA; notes refinanced at about 5%.
- **Valuation:** share price $182.00 (user-provided, 8-Dec-2026). WACC 8.7% (risk-free 4.25%, equity risk premium 5%, beta 1.15, pre-tax cost of debt 5%), terminal growth 3.5%; exit P/E 20x (Bull 24x, Bear 16x).

## Data corrections
None: no published figure is overridden. Three layout cases are handled in `normalize.py` / `manual_items.json` and documented in the ledger:
- **Q4 2013 / FY2013 segment revenue:** the release's Q&A table shows adjusted revenue; GAAP revenue adds back the $7.2m "Collection of certain reserved 2012 billings" printed in Reconciliation B. Segment operating income for FY2013 is from the 10-K, and Q4 = FY − three quarters.
- **Q3 2013:** the 10-Q added $7.7m of amortization to the released figures; the 10-Q income statement is used.
- **2006:** the adjusted-EPS reconciliation has a different layout (pre-tax / net of tax / per share columns) and is entered in `manual_items.json`.

## Sources
SEC EDGAR only (CIK 0000033185):
- Forms 10-K FY2006–FY2025 and 10-Q Q1 2013–Q3 2026.
- Form 8-K earnings releases (Ex. 99.1): fourth-quarter releases FY2006–FY2012 and every quarter Q1 2013–Q3 2026.
- Proxy statements 2024–2026 (peer group, long-term framework) and recent financing 8-Ks.
- XBRL company facts as a cross-check.

The investor-relations site is blocked from the build environment; its releases are the same documents as filed on EDGAR. `filings.csv` indexes the filings, and each `data/<period>.json` carries its source URL. `manual_items.json` holds the layout exceptions, the debt-note figures, check exceptions and the share price.

The share price ($182.00, user-provided, as of 8-Dec-2026) is an input in the valuation block of the Model tab; update it to market.

## Source verification
`audit/source_ledger.csv` has one row for each of the 6,841 hard-coded historical cells, generated from the provenance kept by `normalize.py`. `audit/pass_log.md` records the verification passes and `audit/tier2_results.csv` the blind re-extraction of every filing figure. The Source Audit tab is written from these files.

## Rebuild
1. Install the tools: `pip install openpyxl beautifulsoup4 lxml`, plus LibreOffice Calc for recalculation.
2. Refresh the data (only needed for new filings; `data/` is committed):
   1. `export EFX_SRC=/path/to/src SEC_UA="name email"`.
   2. Run `python3 make_index.py && python3 fetch.py && python3 extract.py && python3 filing_check.py`.
   3. `python3 check_data.py` and `python3 xbrl_check.py`. Known exceptions: Σ quarters ≠ FY for the 2014 segment lines (two structures) and for adjusted net income in 2021 and 2023 (±0.5, company rounding).
3. Build: `python3 build.py --snap --recalc` writes `../EFX_Model.xlsx`, reruns with the switch on Bull and Bear to fill the snapshot panels, and stores calculated values. Set `XLSX_RECALC` to a LibreOffice recalculation script (default: the xlsx skill's `recalc.py`).
4. Ledger: `python3 make_ledger.py` (after `python3 audit_run.py --pass N --answers <dir>` when a verification pass was run), then build again so the Source Audit tab matches.
5. Validate from `models/`:
   - `python3 tools/inspect_model.py EFX_Model.xlsx`: 0 error cells and 0 non-zero check rows (`BBG-PENDING` on Historical Valuation and Comps until Stage 2).
   - `python3 tools/cyc.py EFX_Model.xlsx`: 0 cycles. `python3 tools/residue_scan.py EFX_Model.xlsx`: 0 hits. `python3 tools/xref_check.py EFX_Model.xlsx`: 0 EMPTY.
   - `python3 tools/source_audit.py EFX_Model.xlsx efx_build/audit/source_ledger.csv`: exit 0.

## Files
- `fw.py`: column map, style cloning from the ESE template archetype rows, row registry.
- `spec.py`, `spec2.py`: Model row specification.
- `build.py`: inputs, compute engine, scenario table, definition flags, column layout; writes `audit/_hist_cells.json` (the cell map for the ledger).
- `other_sheets.py`: rewires Bull-Base-Bear, DCF, CAP DCF, Historical Valuation, Comps, Charts, Data Sources and writes the Source Audit tab; re-injects the template chart XML.
- `h2t.py`, `make_index.py`, `fetch.py`, `parse_release.py`, `extract.py`: EDGAR HTML → text, filings index, downloads, release parser, per-period extraction.
- `filing_check.py`: release statements against the 10-Q / 10-K (the filing wins).
- `xbrl.py`, `xbrl_check.py`: XBRL company-facts helper and comparison.
- `normalize.py`: basis rules, flat model keys, discrete quarterly cash flow, provenance of every value.
- `check_data.py`: data consistency checks.
- `make_ledger.py`, `audit_run.py`: source ledger, blind task files, tier checks.
- `EXTRACTION_SCHEMA.md`: record layout and basis rules.
