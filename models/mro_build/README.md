# MRO model build kit

`models/MRO_Model.xlsx` is the Melrose Industries PLC (LSE: MRO) three-statement model. It is built on the MLM template (`MLM_Model.xlsx`, included here, 6-Oct-2026 version) with the standard process in `models/MODEL_BUILD_PLAYBOOK.md`:
- **Formatting and rows:** the template's archetype rows and colour conventions:
  - blue = input / published data;
  - black = formula;
  - grey = historical growth;
  - green = cross-sheet link.

  It also keeps the template's check rows and notes column. The view is frozen at C8 with the half-year columns grouped.
- **Scenarios:** Bull / Base / Bear switch in `Model!Z2`, scenario table in `Model!AH:AL`.
- **Other tabs:**
  - Bull-Base-Bear: live panel plus Bull / Bear value snapshots, including the buyback rows.
  - DCF: current layout (live valuation date, fade, implied ROIC, target-IRR entry price, WACC × g, reverse DCF, Mauboussin EV/NOPAT).
  - Charts (ten annual points, FY2022–FY2031E, in `Charts!M:V`).
  - The template's `DCF_old` tab is dropped.
- **Calculated values stored**, so the workbook reads correctly in any viewer.

## Not an SEC registrant
Melrose files nothing with financial statements on SEC EDGAR. EDGAR holds only ADR registrations (Form F-6, CIK 0001516535), the 2012 Elster and 2016 Nortek tender-offer schedules ("Financial statements: not applicable") and a 2018 Form D; there are no XBRL company facts. On the user's instruction the model is sourced from the UK equivalent of EDGAR, the **FCA National Storage Mechanism (NSM)**, which stores the company's regulatory announcements (RNS) and annual financial reports. Workbook header row 3 says so. Because nothing can be cross-checked on EDGAR:
- every historical number is as published by the company in an NSM-stored document (none is estimated);
- all guidance, targets and the Garden Grove estimates are flagged "not on EDGAR — unverified against EDGAR" in the scenario table, notes column and `manual_items.json`.

## Columns (fiscal year ends 31 December; GBP millions, per-share data in pence)
- **C–E FY2019–FY2021:** annual memo columns holding only the Aerospace segment revenue and adjusted operating profit of the pre-demerger group. Nothing else is filled, because the group then included the automotive, powder metallurgy and other businesses.
- **F–Q H1 / H2 / FY for 2022–2025:** grouped and collapsed like the template. H2 cells are formulas (flows = FY − H1, balances = FY).
- **R H1/26:** actual. **S H2/26E, T 2026E:** forecast, calibrated to the FY26 guidance.
- **U–Y 2027E–2031E:** scenario forecast.
- **Right of the forecast** (template column − 58): Z notes, AB–AE CAGRs, AH–AL scenario table.

## Basis
- **Policy:** continuing operations as presented in the latest document covering the period. FY2022 and H1/22 use the comparatives in the FY2023 and H1/23 reports, which restate them for the Dowlais demerger (20-Apr-2023).
- **Recasts and discontinued operations:** Dowlais (GKN Automotive, GKN Powder Metallurgy, GKN Hydrogen) is discontinued in 2022–2023 and shown on one line. The 2022 and H1/22 balance sheets still include Dowlais and are not loaded; the balance sheet starts at 30-Jun-2023. FY2023 total assets were later restated to £7,104m; the model keeps the originally published £6,929m.
- **Segments as reported per year:** Engines and Airframes ("Structures" until FY2025), plus corporate costs. Segment revenue and adjusted operating profit are available from 2022.
- **Per-share data:** in pence, on the share count after the 1-for-3 consolidation of April 2023 (comparatives as restated by the company).
- **Cash flow:** IFRS note layout starting from adjusted operating profit; H2 = FY − H1.

## Model structure (Model tab)
- **Operating build:** Engines and Airframes revenue × adjusted operating margin, corporate costs, and a separate Garden Grove block (lost revenue and profit) layered on Airframes.
- **FY26 guidance calibration:** H2/26E segment revenue and adjusted operating profit = the FY26 guidance end-point (Bull high / Base mid / Bear low) less the H1 actual; guidance excludes Garden Grove, so the incident impact is added on top. Two check rows confirm the FY26 total excluding Garden Grove equals the guidance point. FY26 free cash flow guidance (£150–200m excluding Garden Grove) is an information row that is not forced (Base model £124m vs £100m guidance mid-point less Garden Grove cash).
- **IFRS P&L from the build:** operating profit = adjusted operating profit − adjusting items (amortisation of acquired intangibles, restructuring, derivative fair-value movements, Garden Grove costs, other); gross profit from an operating-expense ratio; finance costs from the debt, lease and pension schedules; tax = adjusted tax + tax effect of adjusting items.
- **IFRS → adjusted bridges** (checks vs published in every reported period):
  1. **Operating profit → adjusted operating profit:** company definition.
  2. **Adjusted operating profit → adjusted EBITDA:** company definition (published for FY2024 and FY2025 only; other periods are the model bridge) → adjusted operating profit, full-cost (after acquired-intangible amortisation), used for NOPAT.
  3. **Profit after tax → adjusted profit after tax → adjusted diluted EPS:** company definition.
- **Free cash flow:** the company's definition, rebuilt from the cash flow statement with its glossary reconciling items and checked against the published figure.
- **Other schedules:** share count and buybacks; full IFRS balance sheet with roll-forwards (goodwill and intangibles, PP&E including right-of-use assets, non-current receivables with the unbilled variable consideration, provisions including Garden Grove, deferred tax, pensions, GTF powder-metal payments); working capital; leases; borrowings (plug to £150m minimum cash; capitalised debt-raising costs netted against borrowings); leverage-targeted buybacks; ratios and valuation.
- **DCF basis:** NOPAT on full-cost adjusted operating profit less cash paid on restructuring and provisions; leases treated as operating costs (payments deducted, lease obligations outside net debt); explicit years FY2027E–FY2036E with net debt at 31-Dec-2026E; GBP m with the per-share value in pence.

## Key forecast assumptions (Base)
- **FY2026E:** guidance mid-points (revenue £3,850m, adjusted operating profit £725m, excluding Garden Grove) — company RNS, unverified against EDGAR.
- **2027E–2031E:** Engines revenue +11% fading to +7%, Airframes +8% fading to +5%; group adjusted operating margin rising from 18.0% to 24.7%. Base FY2029E lands at revenue £4.9bn, adjusted operating profit £1.15bn and free cash flow £0.55bn against the company's 2029 targets of £5bn, £1.2bn+ and £600m. All are assumptions.
- **Variable consideration (unbilled work done):** c.£360m in FY2026E (guidance £340–380m), then a declining share of Engines revenue — assumption.
- **Buybacks:** none in H2/26E (the £175m programme is paused); from 2027E the plug to target leverage of 1.5x (Bull 1.75x) net debt / adjusted EBITDA, inside the company's 1.5–2.0x range.
- **Tax:** 22% adjusted rate; cash tax builds slowly as UK losses are used — assumption.
- **DCF:** WACC 9.4% (risk-free 4.5%, ERP 5.0%, beta 1.2, pre-tax cost of debt 5.5%, 18% debt) and 3% terminal growth — assumptions.

## Data notes
- H1/23 borrowings less cash is £555m vs the published net debt of £553m (fair-value adjustment on debt); the published figure is kept as the memo.
- The unbilled-work-done disclosure is on different bases at half year and full year; the model uses the variable consideration recognised in the period from the segment KPIs.
- Adjusted EBITDA is published only for FY2024 (£682m) and FY2025 (£785m).

## Sources
FCA National Storage Mechanism only (LEI 213800RGNXXZY2M7TR85; https://data.fca.org.uk/#/nsm/nationalstoragemechanism):
- Final Results announcements FY2023–FY2025 (with FY2022 comparatives) and Annual Reports 2019–2025.
- Half-year Financial Reports H1/23–H1/26 (with H1/22 comparatives).
- Trading updates to 18-Nov-2026, including the Garden Grove appendix.
- Refinancing announcement of 4-Nov-2026.

`filings.csv` indexes the documents, and each `data/<period>.json` lists its source URLs. `manual_items.json` holds the sourcing note, the share price, FY26 guidance, Garden Grove estimates, debt facts and buyback status.

The share price (535p, provided by the user on 4-Dec-2026) is an input in the valuation block of the Model tab; update it to market.

## Rebuild
1. Install the tools: `pip install openpyxl beautifulsoup4 lxml`, plus LibreOffice Calc (`apt-get install libreoffice-calc`) for recalculation and `pdftotext` (poppler-utils) for the annual reports.
2. Refresh the data (only needed for new documents; `data/` is committed):
   1. `export MRO_SRC=/path/to/src NSM_UA="name email"`. The build environment must allow `api.data.fca.org.uk` and `data.fca.org.uk`.
   2. Run `python3 make_index.py && python3 fetch.py`.
   3. There is no `extract.py`: RNS text flattens multi-line table cells, so each period was extracted by reading the statements against `EXTRACTION_SCHEMA.md` (its self-checks must pass) and saved as `data/<period>.json`.
   4. `python3 check_data.py` runs the statement-arithmetic, segment, bridge, half-year, cash and balance-sheet checks (200 checks). Known exceptions: none.
3. Build: `python3 build.py --snap --recalc` writes `../MRO_Model.xlsx`, reruns with the switch on Bull and Bear to fill the snapshot panels, and stores calculated values. Set `XLSX_RECALC` to a LibreOffice recalculation script (default: the xlsx skill's `recalc.py`).
4. Validate:
   - `python3 ../tools/inspect_model.py ../MRO_Model.xlsx` should show 0 error cells and 0 non-zero check rows.
   - `python3 ../tools/cyc.py ../MRO_Model.xlsx` should show 0 cycles.
   - `python3 ../tools/residue_scan.py ../MRO_Model.xlsx --extra WWD 382.17 Woodward` should show 0 residue hits.
   - Intentional blanks: Charts ROIC / RONTA for 2022 (no continuing-group balance sheet before 31-Dec-2023).

## Files
- `fw.py`: column map, style cloning from the MLM template archetype rows, row registry.
- `spec.py`, `spec2.py`: Model row specification.
- `build.py`: inputs, compute engine, scenario table, definition flags, column layout.
- `other_sheets.py`: Bull-Base-Bear, DCF and Charts rewiring (pence conversions, chart ranges).
- `normalize.py`, `check_data.py`: flatten and check `data/*.json`.
- `make_index.py`, `fetch.py`, `h2t.py`: NSM index, download and text conversion.
- `manual_items.json`, `EXTRACTION_SCHEMA.md`, `filings.csv`, `data/`.
- `inspect_model.py`, `cyc.py`: copies of the validation tools.
