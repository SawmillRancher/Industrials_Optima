# FLS model build kit

`models/FLS_Model.xlsx` is the Flowserve Corporation (NYSE: FLS) three-statement model. It is built on the MLM template (`MLM_Model.xlsx`, included here, 6-Oct-2026 version) with the standard process in `models/MODEL_BUILD_PLAYBOOK.md`, adapted from the WWD build kit:
- **Formatting and rows:** the template's archetype rows and colour conventions:
  - blue = input / published data;
  - black = formula;
  - grey = historical growth;
  - green = cross-sheet link.

  It also keeps the template's check rows and notes column. The view is frozen at C8 with quarterly columns grouped.
- **Scenarios:** Bull / Base / Bear switch in `Model!CF2`, scenario table in `Model!CN:CR`.
- **Other tabs:**
  - Bull-Base-Bear: live panel plus Bull / Bear value snapshots, including the buyback rows.
  - DCF: current layout (live valuation date, fade, implied ROIC, target-IRR entry price, WACC × g, reverse DCF, Mauboussin EV/NOPAT). A flag (`DCF!C28` = 0) excludes the 2026E unlevered FCF, because net debt is taken at year-end 2026E.
  - Charts: segment contribution to sales growth, adjusted EBITDA / operating income, returns.
  - The template's `DCF_old` tab is dropped.
- **Calculated values stored**, so the workbook reads correctly in any viewer (`fullCalcOnLoad` stays set).

## Columns (calendar fiscal year; identical to the template)
- **C–I FY2006–FY2012:** annual.
- **J–BV Q1/13–Q4/25 with FY subtotals; BW–BY Q1/26–Q3/26:** grouped and collapsed like the template.
- **BZ Q4/26E, CA 2026E:** forecast, calibrated to the FY26 guidance (Q3-26 release, 28-Oct-2026).
- **CB–CE 2027E–2030E:** scenario forecast.
- **Right of the forecast** (template columns, shift 0): CF notes, CH–CK CAGRs (5Y fwd '25–'30, 5Y, 10Y, 19Y), CN–CR scenario table.

## Basis
- **Policy:** as originally reported (earliest-filed XBRL fact, or the period's own filing), with three documented exceptions on a revised basis:
  - **2016 (all quarters and the year) and Q1-2017:** Forms 10-K/A and 10-Q/A of 11-Aug-2017 and the 2017 Form 10-Q comparatives. Flowserve first furnished adjusted measures in the Q2-2017 release, and its 2016 reconciliations start from the revised figures. Quarter-end balance sheets of 2016 stay as first reported; Q1 / Q2 2016 cash follows the revised cash-flow comparatives ($2.9m lower; the difference sits in the derived other-current-assets line).
  - **2020 (all quarters and the year):** revised in Q3-2020 and again in 2021; values from the 2021 Form 10-Q comparatives and the FY2021 Form 10-K, non-GAAP measures from the 2021 release comparatives. Quarter-end balance sheets stay as first reported.
  - The figures on the other basis (FY2016 and FY2020 as first reported; FY2014–15 and FY2019 as later revised) are memo rows under the income statement.
- **Segments:** Flowserve Pumps Division (FPD) and Flow Control Division (FCD) from 2019. Before that the pump segments are summed as reported: EPD + IPD (2010–18) and FPD + FSD (2006–09), with the legacy segments as memo rows and a Σ check. Segment sales before 2019 include inter-segment sales, eliminated in the Group block. The FPD recast of FY2017–18 (8-K of 23-Apr-2019) is quoted in a cell comment.
- **Revenue types:** original equipment / aftermarket by segment from the revenue note (2019+; Q4 = year − nine months).
- **Adjusted measures:** furnished on EDGAR from the Q2-2017 release (with 2016 and Q1-2017 comparatives). Flowserve furnished no quarterly releases on Form 8-K between Q2-2008 and Q1-2017, nor for Q3-2017 and Q1-2018; those two quarters come from the following year's release comparatives (Q3-2017 with an ASU 2017-07 basis-difference row). 2006–2015 adjusted = GAAP (flagged). Q3-2016 was never published.
- **Per-share data:** 3-for-1 split of 21-Jun-2013 applied to every document filed before the split (shares × 3, per-share ÷ 3).
- **Cash flow:** quarters derived from year-to-date (Q4 = FY − 9M). Working capital & other, other investing and other financing are derived lines so that the reported subtotals tie.

## Model structure (Model tab)
- **Segment build:** FPD and FCD sales = original equipment + aftermarket; adjusted segment operating income = sales × adjusted segment margin; plus adjusted Eliminations and All Other = adjusted operating income (company definition). Bookings and backlog are outputs (sales × book-to-bill; backlog roll-forward with a derived historical adjustments line).
- **Trillium Valves** (acquired 30-Jun-2026, $492.7m) is inside FY26 guidance, so it runs through FCD growth: the Q3/26 y/y rates already include it, and an acquisition-contribution row adds the first half of 2027 (+8 pp to FCD, estimate from the $62.3m Q3 sales). PPA and deal facts are in the schedules and `manual_items.json`.
- **Future M&A lever:** spend ÷ EV/sales (2.2x), 16% adjusted margin, PP&E / intangibles / goodwill split, 8-year amortization.
- **FY26 guidance calibration (Q4/26E):**
  - Sales: one uniform Δ on the Q3/26 y/y growth of the four sales lines, solved so FY26 sales = FY25 × (1 + guided total growth); the scenario uses +3% / +2.5% / +2%.
  - Margins: one uniform Δ on the adjusted segment margins, solved so FY26 adjusted EPS = $4.20 / $4.15 / $4.10 (required Q4 adjusted operating income backed out through NCI, tax, net interest and other income).
  - Information rows, not forced: organic growth, net interest (~$85m, used for the Q4 interest point estimate), adjusted tax rate, the 2030 margin target.
- **GAAP P&L from the build:** operating income = adjusted operating income − adjusted items. Gross profit is implied. Interest on opening balances; tax 24.5% in Q4/26E, then 21.5%.
- **GAAP → adjusted bridges** (checks vs published in every period furnished):
  1. **Operating income → adjusted operating income:** realignment; acquisition / divestiture / merger items; purchase-accounting step-up and acquired-intangible amortization (from Q4-2024); discrete items; a basis-difference row. Company wording and amounts per period are in cell comments.
  2. **Net earnings → EBITDA → adjusted EBITDA:** model definition (Flowserve publishes no EBITDA), checked against adjusted operating income + D&A not added back.
  3. **Net earnings → adjusted net earnings → adjusted EPS:** items below operating income separately; the tax effect is derived from the published adjusted net earnings.
- **Other schedules:** cash flow; buybacks; balance sheet (with contract assets / liabilities from 2018); working capital; Trillium PPA; debt (senior notes 2030 / 2032 / 2036, term loan, $1.0bn revolver to a $600m minimum cash, headroom memo); leverage-target buybacks 2027E+ (1.5x / 1.25x / 1.0x); ratios and valuation.
- **DCF basis:** NOPAT on adjusted operating income (before amortization of intangibles acquired since Oct-2024, after stock-based compensation) less realignment and acquisition-related cash costs; depreciation-only add-back; noncontrolling interests deducted with net debt; market inputs (risk-free 4.25%, ERP 5%, beta 1.15) are labelled assumptions.

## Key forecast assumptions (Base)
- **Sales growth 2027E–30E:** FPD original equipment +5% → +4%, FPD aftermarket +6% → +5%, FCD original equipment +4–5% organic, FCD aftermarket +5% (2030 target: mid-single-digit organic CAGR).
- **Adjusted segment margins:** FPD 21.7% → 23.5%; FCD 16.8% → 19.0%; Eliminations and All Other −3.1% of sales. Base reaches ~18.7% adjusted operating margin in 2030E, below the company's ~20% target (shown as a memo row).
- **Other:** capex 2.0% of sales; realignment $40m (2027E) and $15m (2028E) (assumptions against the ~$202m programme); M&A $150m p.a. (assumption); DPS +5% p.a.; amortization per the FY2025 10-K schedule plus an estimate for the 2026 acquisitions (replace with the FY2026 10-K schedule).
- **Share price $81.00:** provided by the user on 20-Nov-2026. It is an input at `Model!CA` in the valuation block; update it to market.

## Guidance
All guidance comes from Form 8-K Ex. 99.1 releases on SEC EDGAR (5-Feb-2026, 28-Oct-2026). No guidance from outside EDGAR is used, so nothing is marked unverified.

## Data corrections
- FY2009 beginning cash is $472.056m (FY2009 10-K; includes $0.264m of restricted cash reclassified into cash), against FY2008 balance-sheet cash of $471.792m.
- Known data features (documented, not corrected): quarterly bookings do not sum to the year (orders cancelled within the year-to-date period are removed); segment adjusted operating income is published rounded to $0.1m before Q2-2023.

## Sources
SEC EDGAR only (CIK 0000030625):
- Forms 10-K / 10-Q FY2006–Q3 2026, including the Forms 10-K/A and 10-Q/A of 11-Aug-2017.
- Form 8-K Item 2.02 earnings releases (Ex. 99.1), Q2-2017 – Q3-2026.
- 8-Ks: segment recast (23-Apr-2019), credit agreement (15-Apr-2026), senior notes (12-May-2026), Trillium Valves (5-Feb-2026, 30-Jun-2026), Chart merger (4-Jun-2025, 29-Jul-2025), asbestos divestiture (28-Oct-2025, 11-Dec-2025).
- XBRL company facts for the face statements.

The investor-relations site is blocked from the build environment; its releases are the same documents as filed on EDGAR. `filings.csv` indexes the filings, each `data/<period>.json` lists its source URLs, and `data/_xbrl.json` holds the XBRL subset used. `manual_items.json` holds the guidance history, 2030 targets, debt facts, the amortization schedule, deals and PPA, the buyback authorization, the share price and the correction.

## Rebuild
1. Install the tools: `pip install openpyxl beautifulsoup4 lxml`, plus LibreOffice Calc for recalculation.
2. Refresh the data (only needed for new filings; `data/` is committed):
   1. `export FLS_SRC=/path/to/src SEC_UA="name email"`.
   2. Run `python3 make_index.py && python3 fetch.py && python3 extract.py`.
   3. `python3 check_data.py` runs 1,050 checks: statement arithmetic, segment and revenue-type sums, bridges vs published, EPS, cash and balance-sheet tie-outs, quarters vs years. Known exceptions: none.
3. Build: `python3 build.py --snap --recalc` writes `../FLS_Model.xlsx`, reruns with the switch on Bull and Bear to fill the snapshot panels, and stores calculated values. Set `XLSX_RECALC` to a LibreOffice recalculation script (default: the xlsx skill's `recalc.py`).
4. Validate:
   - `python3 ../tools/inspect_model.py ../FLS_Model.xlsx` → 0 error cells, 0 non-zero check rows.
   - `python3 ../tools/cyc.py ../FLS_Model.xlsx` → 0 cycles.
   - `python3 ../tools/residue_scan.py ../FLS_Model.xlsx --allow 'Model!CF2' --extra WWD Woodward 382.17` → 0 residue hits. `Model!CF2` is allowed because it is this model's own switch cell (the columns are the template's).

## Files
- `fw.py`: column map, style cloning from the MLM template archetype rows, row registry.
- `spec.py`, `spec2.py`: Model row specification.
- `build.py`: inputs (V0), compute engine, scenario table, definition flags, column layout, Bull / Bear snapshots, cached-value injection.
- `other_sheets.py`: rewires Bull-Base-Bear / DCF / Charts and re-injects the template chart XML.
- `make_index.py`, `fetch.py`, `h2t.py`: EDGAR filings index, downloads, HTML → text.
- `xbrl.py`: XBRL company-facts helper (earliest-filed fact, filing-date windows for the revised periods).
- `statements.py`: face statements per period (XBRL; FY2006–08 from the FY2008 10-K text).
- `mdna.py`: MD&A segment tables and the original equipment / aftermarket revenue note.
- `parse_release.py`: non-GAAP reconciliations in both release layouts (column format to Q1-2023, row format from Q2-2023), segment reconciliations, key figures.
- `extract.py`: per-period extraction to `data/*.json`.
- `normalize.py`: basis rules, split adjustment, flat model keys, discrete quarterly cash flow, derived lines.
- `check_data.py`: data consistency checks.
- `inspect_model.py`, `cyc.py`: QA tools (copied from `models/tools`).
- `EXTRACTION_SCHEMA.md`: per-period JSON schema and rules.
