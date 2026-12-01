# ESE model build kit

`models/ESE_Model.xlsx` is the ESCO Technologies Inc. (NYSE: ESE) three-statement model. It is built on the MLM template (`MLM_Model.xlsx`, included here, 6-Oct-2026 version) with the standard process in `models/MODEL_BUILD_PLAYBOOK.md`, adapted from the WWD build kit (same 30-September fiscal year):
- **Formatting and rows:** the template's archetype rows and colour conventions:
  - blue = input / published data;
  - black = formula;
  - grey = historical growth;
  - green = cross-sheet link.

  It also keeps the template's check rows and notes column. The view is frozen at C8 with quarterly columns grouped.
- **Scenarios:** Bull / Base / Bear switch in `Model!CK2`, scenario table in `Model!CS:CW`.
- **Other tabs:**
  - Bull-Base-Bear: live panel plus Bull / Bear value snapshots, including the buyback rows. The template's snapshot numbers are cleared before the ESE snapshots are written.
  - DCF: current layout (live valuation date, fade, implied ROIC, target-IRR entry price, WACC × g, reverse DCF, Mauboussin EV/NOPAT). Discount dates are 30-September fiscal year ends. FY2026A is the base year; the explicit years are FY2027E–FY2031E.
  - Charts: A&D and USG contribution to sales growth, adjusted EBITDA / EBIT, returns.
  - The template's `DCF_old` tab is dropped.
- **Calculated values stored**, so the workbook reads correctly in any viewer (`fullCalcOnLoad` stays set).

## Columns (fiscal year ends 30 September; 2026 = Oct-2025 – Sep-2026)
- **C–I FY2006–FY2012:** annual (income statement and segments from the following year's 10-K; see Basis).
- **J–CA Q1/13–Q4/26 with FY subtotals:** grouped and collapsed like the template.
- **CB–CE Q1/27E–Q4/27E, CF 2027E:** forecast, calibrated to the FY27 outlook (19-Nov-2026), which includes Megger.
- **CG–CJ 2028E–2031E:** scenario forecast.
- **Right of the forecast** (template column + 5): CK notes, CM–CP CAGRs (5Y fwd '26–'31, 5Y, 10Y, 20Y), CS–CW scenario table.

## Basis
- **Policy: hybrid recast** (DHR / STE practice), chosen because ESCO re-presents prior years for every divestiture:
  - **Income statement, segments and adjusted measures:** a fiscal year takes the prior-year comparatives printed in the following year's releases (three-month columns for the quarters, twelve-month column for the year). This applies only when all four quarters and the year are presented there on one basis, that is when Σ quarters = year for net sales and every segment. Otherwise the year stays as originally reported.
  - **Years recast:** FY2013 (Aclara discontinued), FY2016 (Technical Packaging segment), FY2019 (Technical Packaging discontinued), FY2020 (re-presented in FY2021: net sales $732.9m → $730.5m, net earnings $102.0m → $99.4m; XBRL latest-filed facts agree), FY2021–FY2023 (adjusted-EPS re-presentations), FY2025 (VACCO discontinued).
  - **Years kept as originally reported:** FY2015, because the Q1 FY16 comparative predates the Technical Packaging segment, and FY2024, because only Q3/Q4 FY24 were re-presented ex-VACCO. The company's FY2025-definition figures for FY2024 (adjusted EPS $0.76 / $1.09 / $1.28 / $1.79; FY $4.77) are kept in a memo row.
  - **FY2006–FY2012:** income statement and segment note of the following year's 10-K (Exhibit 13; segment note in USD m to one decimal, so segment checks use ±0.25).
  - **Recast cells** carry the original figures in a comment.
- **Discontinued operations:** Filtertek (FY2008), Aclara (FY2013–14), Technical Packaging (FY2019–20), VACCO (Q3 FY2025). The model shows continuing operations plus a discontinued-operations line to net earnings.
- **Segments as reported:**
  - Communications, renamed Utility Solutions Group in FY2008.
  - Filtration, renamed Aerospace & Defense in FY2020.
  - Test (RF Test & Measurement).
  - Technical Packaging, FY2015–FY2018 recast / reported (memo rows).
  - Megger joins USG from FY2027 in its own block.
- **Balance sheet, cash flow, entered orders and backlog:** as originally reported in each period's release; FY2006–FY2013 year ends come from the 10-K. Cash flow includes discontinued operations. Quarters are derived from year-to-date statements (Q4 = FY − 9M).
- **Per-share data:** no stock splits; diluted shares as published. Q4 FY2015 diluted shares = 4 × FY − ΣQ1–Q3, because the Q4 FY15 release had no three-month columns. Quarterly DPS comes from the release dividend announcements from FY2021, because XBRL tags the FY total only.

## Model structure (Model tab)
- **Operating build:**
  - A&D, USG (legacy: Doble, NRG) and Test: net sales × adjusted EBIT margin. The company's "as adjusted" segment EBIT is published from Q2 FY2014; before that it equals GAAP.
  - Entered orders = sales × book-to-bill, with a backlog roll-forward. Backlog is as originally reported; Megger's backlog is not disclosed, so it is excluded.
  - Plus Megger and adjusted Corporate = adjusted EBIT.
- **Megger block (closed 1-Oct-2026):**
  - Revenue: FY27 guidance ($640–660m), phased on the FY2026 legacy-USG quarterly pattern (assumption).
  - Margin: standalone adjusted EBIT margin of 15.3% before synergies. This is an assumption derived from the deal terms: ~14x 2026 EBITDA including ~$60m synergies on $2.35bn, against ~$590m revenue.
  - Synergies: phased $15m / $40m / $60m (assumption).
  - Illustrative PPA: intangibles 45% of the $2.3bn consideration over 15 years, DTL at 25%, goodwill residual. The FY26 10-K says the PPA is impracticable to disclose; replace it with the Q1 FY27 10-Q.
  - Consideration: $922m cash + 5.10m shares (~$1.4bn).
- **Future M&A lever:** spend ÷ EV/sales (3.0x), 20% adjusted EBIT margin, 8% PP&E / 45% intangibles (15 years) / goodwill.
- **FY27 outlook calibration (Q1–Q4/27E):**
  - **Sales:** each segment grows at its guided rate (A&D +7–9%, USG organic +7–9%, Test +5–7%), plus Megger revenue. One uniform Δ (Base −0.2pp) closes the total to $2.05 / 2.07 / 2.09bn (Bear / Base / Bull).
  - **Margins:** prior-year quarter margin + Δ. Q1/27E is solved to the Q1 adjusted-EPS guide ($1.85–1.95; Base Δ +1.3pp); Q2–Q4/27E are solved to the FY guide ($9.40–9.70; Base Δ +0.9pp). Required adjusted EBIT = EPS × diluted shares ÷ (1 − 22.5%) + interest.
  - **Information rows (match within 0.1pp):** adjusted EBIT margin (21.2–21.8%) and adjusted EBITDA margin (24.2–24.8%).
  - **Guided point estimates:** interest $61–63m, ETR 22.5%.
- **GAAP P&L from the build:**
  - EBIT (company definition: earnings before taxes + interest) = adjusted EBIT − acquisition-related amortization (10-K schedule $67m FY27 / $46m after, + Megger PPA) − other adjusting items (FY27 Megger integration $25m, assumption).
  - Cost of sales is implied.
  - Interest is calculated on opening balances from 2028E.
- **GAAP → adjusted bridges** (checks vs published in every reported period):
  1. **EBIT → adjusted EBIT:** acquisition-related amortization / purchase-accounting D&A (D&A − "As Adj" D&A) + other items (adjusted − GAAP EBIT less the D&A item). Company wording is in the definition-row comments; segment and corporate item locations are memo rows.
  2. **Earnings → EBIT → EBITDA → adjusted EBITDA:** company definitions (EBITDA from Q2 FY2017; adjusted from Q3 FY2017).
  3. **Earnings from continuing operations → adjusted net earnings → adjusted EPS:**
     - Adjusted net earnings are tabled from FY2015. In FY2013–14 only per-share figures exist, so adjusted net earnings = adjusted EPS × diluted shares.
     - Adjusting items in interest (acquisition financing, Q4 FY24 and FY2026) are a separate line.
     - Acquisition-related amortization is adjusted out from FY2025.
- **Other schedules:**
  - Cash flow; buybacks (FY27: none; 2028E+ leverage plug to 1.5x / 1.0x / 0.5x net debt / adjusted EBITDA).
  - Balance sheet (FY2027E rolled from 30-Sep-2026 + flows + Megger PPA); working capital at FY2026 year-end ratios.
  - Debt: former revolver ($14m) repaid; ~$1.0bn drawn on the new $1.5bn senior secured facilities at the close; surplus cash prepays them to a $100m minimum cash balance. The TLA / TLB amortization schedule is not disclosed.
  - Ratios and valuation.
- **DCF basis:**
  - NOPAT on adjusted EBIT, which excludes acquisition amortization, less restructuring, integration and acquisition costs, × (1 − 22.5%), with an adjusted-D&A add-back (acquired amortization is never added back).
  - Valuation net debt is taken at 30-Sep-2026, before the close. FY2027E UFCF deducts the $922m cash consideration. The 5.10m consideration shares are in the share count; the share consideration is added to opening invested capital.
  - Market inputs (risk-free 4.25%, ERP 5%, beta 1.0) are assumptions: government rate sources are not reachable from the build environment.

## Key forecast assumptions (Base)
- **Segment growth 2028E–31E:** A&D 8% → 6%; USG legacy 7% → 6%; Test 5% → 4%; Megger 7% → 6% (scenario table; assumptions citing FY26 trends and the FY27 guide).
- **Margins:** A&D 30.0% → 31.0%; USG legacy 25.5% → 26.5%; Test 17.0% → 18.0%; Megger standalone 16.0% → 17.0% plus $40m → $60m synergies; corporate 2.2% of sales.
- **Other drivers:**
  - Adjusted D&A 3.0% of sales; capex 2.5% + capitalized software 0.8% of sales.
  - SBC 1.1%; tax 22.5%.
  - M&A $150–250m a year (assumption).
  - DPS flat at $0.32 (unchanged since FY2010).
- **Share price $250.00:** user-provided on 1-Dec-2026, at `Model!CA` in the valuation block; update it to market. The latest SEC-filed price is $229.44 (Form 4 tax-withholding price, 16-Nov-2026).

## Data corrections
- None. Known data exceptions (documented in `check_data.py`, not corrected):
  - Entered orders FY2013 and FY2025: Σ quarters ≠ year, because orders are as originally reported and Q1–Q2 include Aclara / VACCO before they were discontinued.
  - FY2017 adjusting items: Σ quarters ≠ year. The Q1 FY17 adjusted figures were not published, but the FY2017 adjusted figures include the Q1 items (Mayday step-up).
  - XBRL net-sales tags for FY2011, FY2023 and FY2024 are the later recast figures (different basis).

## Sources
SEC EDGAR only (CIK 866706; ESCO Electronics Corp before Feb-2000):
- Forms 10-K FY2005–FY2026 (Exhibit 13 annual reports FY2005–FY2013) and 10-Q.
- Form 8-K Item 2.02 earnings releases (Ex. 99.1), Q1 FY2010 – Q4 FY2026.
- Deal and financing 8-Ks:
  - Megger agreement (15-Apr-2026 release, 16-Apr-2026 8-K);
  - credit agreement (3-Jun-2026);
  - Megger completion and borrowings (2-Oct-2026).
- XBRL company facts: shares issued / treasury, dividends per share, cross-checks (net earnings, CFO, total assets, net sales).

The investor-relations site (escotechnologies.com) is blocked from the build environment; its releases are the same documents as filed on EDGAR.
- `filings.csv` indexes the filings.
- Each `data/<period>.json` lists its source URLs, basis notes and recast comments. `data/_releases.json` holds the parsed release tables, `data/_10k.json` the 10-K Exhibit 13 statements, and `data/_xbrl.json` the XBRL subset.
- `manual_items.json` holds the FY27 guidance, the Megger terms and deal metrics, the financing facts, the amortization schedule, the share count, the buyback authorization, the dividend and the share price, each with its source.

## Rebuild
1. Install the tools: `pip install openpyxl beautifulsoup4 lxml`, plus LibreOffice Calc (`apt-get install libreoffice-calc`) for recalculation.
2. Refresh the data (only needed for new filings; `data/` is committed):
   1. `export ESE_SRC=/path/to/src SEC_UA="name email"`.
   2. Run `python3 make_index.py && python3 fetch.py && python3 extract.py && python3 normalize.py --write && python3 -c "import xbrl; xbrl.dump_subset()"`.
   3. `python3 check_data.py` runs 1,626 checks:
      - statement arithmetic and segment sums;
      - EBIT, adjusted EBIT, EBITDA, adjusted EBITDA, adjusted net earnings and EPS vs published;
      - cash and balance-sheet tie-outs and the backlog roll-forward;
      - quarters vs years and XBRL cross-checks.

      The 6 known exceptions are listed above.
3. Build: `python3 build.py --snap --recalc` writes `../ESE_Model.xlsx`. It reruns with the switch on Bull and Bear to fill the snapshot panels, then stores calculated values. Set `XLSX_RECALC` to a LibreOffice recalculation script (default: the xlsx skill's `recalc.py`).
4. Validate:
   - `python3 ../tools/inspect_model.py ../ESE_Model.xlsx` → 0 error cells, 0 non-zero check rows (also with the switch on Bull and Bear).
   - `python3 ../tools/cyc.py ../ESE_Model.xlsx` → 0 cycles.
   - `python3 ../tools/residue_scan.py ../ESE_Model.xlsx --extra WWD Woodward 382.17` → 0 residue hits.

## Files
- `fw.py`: column map, style cloning from the MLM template archetype rows, row registry.
- `spec.py`, `spec2.py`: Model row specification.
- `build.py`: inputs (V0), compute engine, scenario table, definition flags, column layout, Bull / Bear snapshots, cached-value injection.
- `other_sheets.py`: rewires Bull-Base-Bear / DCF / Charts and re-injects the template chart XML.
- `make_index.py`, `fetch.py`, `h2t.py`: EDGAR filings index (with 10-K Exhibit 13), downloads, HTML → text.
- `parse_release.py`: release parser. It finds tables by title (including titles split over two lines) and returns label / value rows; footnote markers are skipped.
- `extract.py`: per-release extraction of the income statement, segments (GAAP and as adjusted), EBITDA reconciliation (header-driven column layout), balance sheet, cash flow, backlog / orders and adjusted EPS. It covers both current and prior-year columns, plus the 10-K Exhibit 13 statements and segment notes.
- `xbrl.py`: XBRL company-facts helper (30-September fiscal year).
- `normalize.py`: basis policy (hybrid recast), flat model keys, discrete quarterly cash flow, D&A gaps, DPS, backlog.
- `check_data.py`: data consistency checks.
- `inspect_model.py`, `cyc.py`: QA tools (copied from `models/tools`).
- `EXTRACTION_SCHEMA.md`: per-period JSON schema and rules.
