# HXL model build kit

`models/HXL_Model.xlsx` is the Hexcel Corporation (NYSE: HXL) three-statement model. It is built on the MLM template (`MLM_Model.xlsx`, included here, 6-Oct-2026 version) with the standard process in `models/MODEL_BUILD_PLAYBOOK.md`, adapted from the WWD build kit:
- **Formatting and rows:** the template's archetype rows and colour conventions:
  - blue = input / published data;
  - black = formula;
  - grey = historical growth;
  - green = cross-sheet link.

  It also keeps the template's check rows and notes column. The view is frozen at C8 with quarterly columns grouped.
- **Scenarios:** Bull / Base / Bear switch in `Model!CF2`, scenario table in `Model!CN:CR`.
- **Other tabs:**
  - Bull-Base-Bear: live panel plus Bull / Bear value snapshots, including the buyback rows.
  - DCF: current layout (live valuation date, fade, implied ROIC, target-IRR entry price, WACC × g, reverse DCF, Mauboussin EV/NOPAT). 2026E is shown but excluded from the valuation (inclusion flag, row 28), because net debt is taken at the 2026E year end.
  - Charts: segment contribution to sales growth, adjusted EBITDA / operating income, returns.
  - The template's `DCF_old` tab is dropped.
- **Calculated values stored**, so the workbook reads correctly in any viewer (`fullCalcOnLoad` stays set).

## Columns (calendar fiscal year; identical to the template, no re-basing)
- **C–I FY2006–FY2012:** annual.
- **J–BV Q1/13–Q4/25 with FY subtotals; BW–BY Q1/26–Q3/26:** grouped and collapsed like the template.
- **BZ Q4/26E, CA 2026E:** forecast, calibrated to the FY26 guidance (Q3 2026 release, 21-Oct-2026).
- **CB–CE 2027E–2030E:** scenario forecast.
- **Right of the forecast:** CF notes, CH–CK CAGRs (5Y fwd '25–'30, 5Y, 10Y, 19Y), CN–CR scenario table.

## Basis
- **Policy:** as originally reported, each period from its own earnings release.
- **FY2006 exception:** the prior-year column of the Q4-2007 release (8-K 25-Jan-2008): continuing operations after the 2007 divestitures (European architectural business; U.S. electronics, ballistics and general industrial businesses) and the two-segment structure. The Q4-2006 release still included those businesses and the former three segments. The FY2006 cells carry a comment. FY2006–08 net income includes discontinued operations (own row).
- **Segments:** Composite Materials and Engineered Products throughout; Corporate & Other is not allocated.
- **Markets:** Commercial Aerospace / Space & Defense / Industrial to Q4/24. From Q1/25 Hexcel reports Commercial Aerospace / Defense, Space & Other. The model line "Defense, Space & Other" = Space & Defense + Industrial for the earlier periods (a sum of published figures; Commercial Aerospace is unchanged), with the old split kept as legacy memo rows and a Σ check.
- **Adjusted measures:** adjusted (non-GAAP) operating income, net income and diluted EPS as published in every period. Where a release has no reconciliation table (Q1/13, Q1/14, Q1/19: no items) adjusted = GAAP; FY2017–Q3/19 adjusted operating income comes from the release summary table. Flagged in the definition rows.
- **Per-share data:** no stock splits in the period. Shares outstanding = shares issued − treasury shares (balance-sheet captions). Dividends per share = cash dividends paid ÷ weighted basic shares (computed; the releases do not tabulate it).
- **Cash flow:** quarters derived from year to date (Q4 = FY − 9M). "Working capital & other operating items" = operating cash flow − net income − D&A − stock-based compensation − deferred taxes. FY2006–08 cash flows of discontinued operations sit in the FX line (labelled).

## Model structure (Model tab)
- **Segment × market build:** four lines (Composite Materials and Engineered Products × Commercial Aerospace and Defense, Space & Other) from the 8-K Ex. 99.2 matrix. Adjusted segment operating income = segment operating income + the segment's other operating expense (and business consolidation & restructuring to 2009); margins are on external sales. Adjusted corporate & other = company adjusted operating income − Σ segments.
- **Markets memo:** Table A sales by market, company constant-currency growth and FX effect (history only), with a check of the matrix against Table A.
- **Future M&A lever:** spend ÷ EV/sales (2.5x), 14% margin; Base $0, Bull $100m a year (assumption).
- **FY26 guidance calibration (Q4/26E):**
  - Sales: one uniform Δ on the 9M 2026 y/y growth of all four lines, solved so FY26 net sales = $2,125m / $2,075m / $2,025m (closed form, sensitivity helper row).
  - Margins: one uniform Δ on the 9M 2026 adjusted segment margins, solved so FY26 adjusted diluted EPS = $2.40 / $2.35 / $2.30. Required Q4 adjusted operating income = (adjusted net income target − 9M actual) ÷ (1 − tax rate) + net interest.
  - Information rows, not forced: free cash flow (> $195m) and capital expenditures (< $100m).
  - Base result: Q4/26E net sales $547.8m (+11.5%), adjusted operating margin 12.7%, FY26 free cash flow $206m.
- **GAAP P&L from the build:** operating income = adjusted operating income − adjusting items; gross margin is implied. Net interest on opening balances; tax 20% in Q4/26E, then 21% (assumptions — no tax guidance in the release).
- **GAAP → adjusted bridges** (checks vs published in every reported period):
  1. **Operating income → adjusted operating income:** one line (other operating expense and other items excluded by the company); the company wording per period is stored as cell comments.
  2. **Net income → EBITDA → adjusted EBITDA:** model definition (adjusted operating income + D&A; stock-based compensation not added back). Hexcel's own "Adjusted EBITDA" (adds back stock compensation) was published FY2011–Q3/17 and is rebuilt and checked in memo rows.
  3. **Net income → adjusted net income → adjusted EPS:** Hexcel publishes its items net of tax, so the non-operating items, tax effect and discrete tax items are derived as published adjusted net income − net income − pre-tax operating items. The after-tax items are stored as comments.
- **Other schedules:** cash flow; buybacks; balance sheet; working capital; debt (senior notes due 2031 / 2035 held; $750m credit facility drawn or repaid to a $75m minimum cash, with a headroom memo); leverage-target buybacks 2027E+ (net debt / adjusted EBITDA 2.0x / 1.75x / 1.5x); ratios; valuation.
- **DCF basis:** NOPAT on adjusted operating income (full-cost: after amortization and stock-based compensation) less restructuring and other adjusting items; total D&A added back. Market inputs (risk-free 4.25%, ERP 5%, beta 1.15) are assumptions marked unverified.

## Guidance and items from outside EDGAR
- **From EDGAR:** FY26 guidance (sales, adjusted EPS, free cash flow, capex), dividend, buyback authorization, debt terms.
- **Marked UNVERIFIED in the workbook:** the 1.5–2.0x targeted leverage range (the release only says "targeted leverage range"); airframer production-rate plans behind the Commercial Aerospace growth levers; DCF market inputs.

## Key forecast assumptions (Base)
- **Growth 2027E–30E:** Composite Materials — Commercial Aerospace 12% → 7%, Defense, Space & Other 4% → 3%; Engineered Products — Commercial Aerospace 12% → 6%, Defense, Space & Other 4% → 3%.
- **Adjusted segment margins:** Composite Materials 18.5% → 21.0%; Engineered Products 14.5% → 15.5%; corporate 3.6% of sales.
- **Other drivers:** capex 5.0% → 4.5% of sales; D&A 5.5% → 4.6%; SG&A 9.0% → 8.5%; R&D 3.3%; dividend +6% a year.
- **Share price $80.00:** provided by the user (20-Nov-2026). Update it at `Model!CA` in the valuation block.

## Data corrections
- None.
- **Source quirk (not used):** the Q3 2026 Ex. 99.2 repeats the Q2 2025 figures under its "Third Quarter 2025" heading. The model takes Q3/25 from the Q3 2025 exhibit.

## Sources
SEC EDGAR only (CIK 717605):
- Form 8-K Item 2.02 earnings releases (Ex. 99.1) and "Net Sales by Segment and Market" (Ex. 99.2), Q4 2007 – Q3 2026.
- Forms 10-K / 10-Q (Q3 2026 10-Q for the credit facility, notes and buyback authorization).
- XBRL company facts: cross-check of sales, operating income, net income and total assets (228 checks).

The investor-relations site is blocked from the build environment; its releases are the same documents as filed on EDGAR.
- `filings.csv` indexes the filings.
- Each `data/<period>.json` lists its source URLs; `data/_releases.json` indexes the releases and `data/_xbrl.json` holds the XBRL subset.
- `manual_items.json` holds the FY26 guidance history, debt facts, buyback authorization, dividend, portfolio changes and the share price, each with its source.

## Rebuild
1. Install the tools: `pip install openpyxl beautifulsoup4 lxml`, plus LibreOffice Calc for recalculation.
2. Refresh the data (only needed for new filings; `data/` is committed):
   1. `export HXL_SRC=/path/to/src SEC_UA="name email"`.
   2. Run `python3 make_index.py && python3 fetch.py && python3 extract.py`.
   3. `python3 check_data.py` runs 1,754 checks (statement arithmetic, segment and market sums, adjusted measures vs published, EPS, cash and balance-sheet tie-outs, quarters vs years, XBRL). All pass.
3. Build: `python3 build.py --snap --recalc` writes `../HXL_Model.xlsx`. It reruns with the switch on Bull and Bear to fill the snapshot panels, then stores calculated values. Set `XLSX_RECALC` to a LibreOffice recalculation script (default: the xlsx skill's `recalc.py`).
4. Validate:
   - `python3 ../tools/inspect_model.py ../HXL_Model.xlsx` → 0 error cells, 0 non-zero check rows.
   - `python3 ../tools/cyc.py ../HXL_Model.xlsx` → 0 cycles.
   - `python3 ../tools/residue_scan.py ../HXL_Model.xlsx --allow 'Model!CF2' --extra WWD 382.17` → 0 residue hits. `Model!CF2` is allowed because Hexcel's switch really is CF2 (template columns unchanged). "Woodward" is not added as an extra token: the terminated 2020 Woodward merger is part of Hexcel's own history.
   - `python3 review.py ../HXL_Model.xlsx` prints the key forecast rows.

## Files
- `fw.py`: column map, style cloning from the MLM template archetype rows, row registry.
- `spec.py`, `spec2.py`: Model row specification.
- `build.py`: inputs (V0), compute engine, scenario table, definition flags, column layout, Bull / Bear snapshots, cached-value injection.
- `other_sheets.py`: rewires Bull-Base-Bear / DCF / Charts and re-injects the template chart XML.
- `make_index.py`, `fetch.py`, `h2t.py`: EDGAR filings index, downloads, HTML → text.
- `parse_release.py`: release parser (sections by heading; statements, market table, segment table, reconciliations, debt schedule, Ex. 99.2 matrix).
- `extract.py`: per-period extraction.
- `xbrl.py`: XBRL company-facts helper.
- `normalize.py`: basis rules, flat model keys, discrete quarterly cash flow.
- `check_data.py`: data consistency checks.
- `review.py`, `inspect_model.py`, `cyc.py`: QA tools (the last two copied from `models/tools`).
- `EXTRACTION_SCHEMA.md`: per-period JSON schema and rules.
