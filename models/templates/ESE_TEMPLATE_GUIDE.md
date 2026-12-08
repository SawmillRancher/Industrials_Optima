# ESE template guide

How to adapt [`ESE_Model.xlsx`](ESE_Model.xlsx) (ESCO Technologies, 5-Dec-2026) to another company. It is the current template and supersedes `MLM_Model.xlsx`. The Model, Bull-Base-Bear, DCF and Charts tabs follow the MLM layout that the playbook already covers; this guide covers what is new:

| Tab | New in the ESE template | Data source |
|---|---|---|
| Model | **Model vs. Consensus** section (rows 240–306 in the template) | Model tab + live Bloomberg |
| CAP DCF | Whole tab: Mauboussin CAP DCF and reverse DCF | Model tab + analyst inputs |
| Historical Valuation | Whole tab: month-end multiples, statistics, relative-to-index, 8 charts | Live Bloomberg |
| Comps | Whole tab: peer table, medians, target vs peers, data block, P/E history | Live Bloomberg (peers) + Model tab (target) |
| Data Sources | Whole tab: one row per external data pull | Written by the build |
| Source Audit | **Not in the ESE file; every new build adds it** as the last tab (section 7) | Verification loop |

Tab order: Model, Bull-Base-Bear, DCF, CAP DCF, Historical Valuation, Comps, Charts, Data Sources, Source Audit.

All row and column addresses below are the **template's**. A new build re-lays the Model rows and shifts the columns, so every address is re-pointed through the kit's row map and column map. Never copy a template address into a new workbook as a literal.

---

## 1. Two stages: what is built where

Bloomberg is not reachable from the build environment, so the work is split.

| | Stage 1: build (Claude Code, this repo) | Stage 2: Bloomberg refresh (Claude in Excel on a Bloomberg machine) |
|---|---|---|
| Prompt | [`../prompts/BUILD_MODEL_PROMPT.md`](../prompts/BUILD_MODEL_PROMPT.md) | [`../prompts/BLOOMBERG_REFRESH_PROMPT.md`](../prompts/BLOOMBERG_REFRESH_PROMPT.md) |
| Model tab | Everything, from SEC filings | Share price updated to market; nothing else |
| Consensus section | Model rows, Δ rows, period codes, Bloomberg formulas, segment blocks with ID placeholders | Segment IDs found and entered; fields checked for basis and coverage; notes written |
| CAP DCF | Everything (no Bloomberg on this tab) | Review only |
| Historical Valuation | Ticker, dates, index, formulas, charts re-pointed; old data cleared | Refresh; NTM / LTM basis and outlier filters reviewed; rows extended to the end date |
| Comps | Peer selection and rationale, groups, target row wired to the Model, all formulas | Coverage confirmed, dual-class and currency overrides, blanks explained |
| Data Sources | One row per pull, "Run at" = `pending Bloomberg refresh` | Run time, row counts and notes filled in |
| Source Audit | Complete | Untouched |

Rules that hold in both stages:
- **Bloomberg never feeds a historical cell on the Model tab.** History comes from regulatory filings only. Bloomberg supplies consensus, market prices, multiples and peer data, all on the tabs above or in the consensus section.
- **Bloomberg cells are live formulas, not pasted values**, so the file refreshes when it is opened on a terminal.
- After Stage 1 the Bloomberg cells show `n/a`, blanks or errors. That is expected, and `inspect_model.py` reports them as `BBG-PENDING`. Every other tab must be error-free.

### Writing Bloomberg formulas with openpyxl
- Function names carry the add-in prefix in the file: `_xll.BDP(…)`, `_xll.BDH(…)`, `_xll.BQL(…)`. Newer functions need theirs too (`_xlfn.LET`, `_xlfn._xlws.FILTER`, `_xlpm.` on LET parameter names, `_xlfn.STDEV.S`). Copy the template's formula text and change only the references.
- The single-cell consensus formulas are stored as array formulas (`openpyxl.worksheet.formula.ArrayFormula`). Keep that type and set `ref` to the cell's own address.
- A `BDH` formula sits in the top-left cell and **spills** dates and values into the cells to its right and below. In the template those spilled cells hold ESE's cached numbers as plain constants. **Clear every spill range** in a new build, or ESE data will sit in the new company's file until the first refresh:
  - Historical Valuation `B142:I391` and `C141:I141`; `Y142:AA391` and `Z141:AA141`; `AT142:BA391` and `AU141:BA141`.
  - Comps P/E history rows 70–87 from column `E` rightwards (and the value row under each date row from column `D`); the single-date `BDH` cells in `BC:BH` return one value and have no spill.
- `recalc.py` (LibreOffice) cannot evaluate add-in functions. Cells wrapped in `IFERROR(…,"n/a")` show `n/a`; unwrapped ones show an error. Do not "fix" these by pasting numbers.
- openpyxl drops charts on save. The eight Historical Valuation charts (`xl/charts/chart1–8.xml`, `drawing1.xml`) and the three Charts-tab charts (`chart9–11.xml`, `drawing2.xml`) must be re-injected from the template after every save, with titles and series names changed from "ESE" to the new ticker and cached values removed.
- Conditional formatting exists on CAP DCF (reverse-DCF grid colours) and Comps. Check it survives the save and still points at the right ranges.

---

## 2. Model tab — "Model vs. Consensus" section

Position: after the adjusted-EPS reconciliation and before Growth & Margins. Forecast columns only (the remaining or next-year quarters, then each forecast year), plus the latest actual year's columns for the "model" rows that y/y growth needs.

### Header rows
| Template row | Content | Rule |
|---|---|---|
| 241 | Bloomberg period code per column: `2027Q1` … `2027Q4`, `2027Y` … `2031Y` | **Fiscal** periods as Bloomberg labels them. Quarter estimate columns get `Q` codes, annual columns get `Y` codes. Hard-coded text, generated from the column map |
| 242 | `=IF(RIGHT(x,1)="Y","A","Q")` | BQL period type |
| 243 | `=IF(type="A",LEFT(x,4)&"A",x)` | BQL period reference |
| 244 | Bloomberg security in the notes column, e.g. `WWD US Equity` | Exchange suffix by listing (`US`, `CN`, `LN`, `SW`, `FP`, `IM` …) |

### Consolidated block
Three measures, each as: model, consensus, Δ (model − consensus), Δ %; then the growth or margin view with Δ in pp.

| Measure | Model row links to | Bloomberg field (consensus mean) |
|---|---|---|
| Revenue | The company's headline revenue line | `BEST_SALES` |
| Headline profit | **The profit measure the company guides to and reports** (adjusted EBIT in the template) | `BEST_EBIT`, or `BEST_EBITDA` where the company is run on adjusted EBITDA, or `BEST_OPP` for operating profit. One field per row; state the choice in the notes column |
| EPS | Adjusted diluted EPS (company definition) | `BEST_EPS` (adjusted). Add a GAAP row with `BEST_EPS_GAAP` only if the company publishes no adjusted EPS |

Formula pattern (template `CB248`), kept exactly:
`=IFERROR(_xll.BDP($<sec>,"BEST_SALES","BEST_FPERIOD_OVERRIDE",<period code cell>)*1,"n/a")`

Δ rows use the guarded pattern `=IF(AND(ISNUMBER(model),ISNUMBER(cons)),model-cons,"")`, so `n/a` never produces an error. y/y for the first forecast period compares with the **model's actual** for the prior period; later years compare consensus with prior-year consensus (template note in `CK252`).

Add or remove measures to fit the company: a company guided on organic growth, FCF, operating ratio or gross bookings gets a row for it where a Bloomberg consensus field exists. If no field exists, leave the row out and say so in the section note.

### Segment blocks — adapt to how the company reports
One block per **current reportable segment, exactly as the company reports them** in its latest 10-K / 10-Q segment note (the template has three: A&D, USG, Test). Each block holds the Bloomberg segment ID in the notes column, then segment revenue and segment profit (model, consensus, Δ, Δ %) and segment margin (model, consensus, Δ pp).

- Model rows link to the segment rows of the operating build. Use the segment profit measure the company publishes (segment adjusted EBIT, segment operating income, segment EBITDA).
- Consensus formulas (template `CB271`, `CB275`), values in currency units, hence `/10^6`:
  - Revenue: `=IFERROR(_xll.BQL($<segID>,"sales_rev_turn(fpt="&<type>&",fpr='"&<ref>&"',fa_act_est_data=E)")/10^6,"n/a")`
  - Profit: `=IFERROR(_xll.BQL($<segID>,"cb_is_adj_ebit(fpt="&<type>&",fpr='"&<ref>&"')")/10^6,"n/a")`
- **Segment IDs** look like `SEG0000003840 Segment` and can only be found on a terminal. Stage 1 writes `SEG_ID_PENDING Segment` in each ID cell and names the segment in the label; Stage 2 replaces it. Once known, store the IDs in the kit's `manual_items.json` (source: Bloomberg, with the date) so that a rebuild writes them back instead of the placeholder.
- Where a segment recently changed (a deal folded in, a recast), say in the block label what the model row includes so that it matches what analysts forecast (template: "Utility Solutions Group (incl. Megger from FY2027)").
- **Single-segment company:** replace the segment blocks with the revenue streams, regions or KPIs the company discloses and Bloomberg carries consensus for. If there are none, drop the segment blocks and note "no segment consensus: single reportable segment".
- **More than about six segments:** keep them all; the section simply gets longer.
- The profit field is the usual gap. If Bloomberg has no segment profit consensus, keep the rows, leave the formulas in place and note it in the Data Sources row. Stage 2 decides whether another field fits.

Section comment on the header cell (template `B240`): source, fields, segment IDs, number of periods, run time, and "Full query on the Data Sources tab".

---

## 3. CAP DCF tab

A Rappaport / Mauboussin value-driver DCF: value = PV of free cash flow over the competitive advantage period (CAP) + a residual of NOPAT ÷ WACC with no value creation afterwards. No Bloomberg. It reads the Model tab (18 rows) and the DCF tab (WACC).

| Section | Template rows | Adapt |
|---|---|---|
| 1. Market & capital inputs | 5–16 | Links: scenario, share price, diluted shares, net debt, WACC from `DCF`. "Other claims" input for pensions, legacy liabilities, NCI. Valuation date = the last actual fiscal year end. Pro forma net debt and shares only when a deal has closed after the balance-sheet date |
| 2. CAP-phase value drivers | 18–25 | Inputs for years 6+: sales growth, margin, cash tax rate, incremental investment rate ($ of net investment per $1 of incremental sales), CAP. **Each input sits next to the company's own base rate** computed live from the history block, with a caption formula that quotes the range. Set the inputs from the base rates and the Model's final explicit year, and justify any gap between them in column E |
| 3. CAP DCF | 27–48 | Three historical years, five explicit years linked to the Model's forecast years, then CAP-phase years out to year 30. Net investment = capex + capitalized software + acquisitions + Δ working capital − D&A. One column per possible CAP length gives value per share "if the CAP ends in year t" |
| 4. Results and reverse DCF | 50–60 | Steady-state value (CAP = 0), intrinsic value at the assessed CAP, upside, market-implied CAP (MICAP), market-implied growth at the assessed CAP, buyback value transfer, perpetual-advantage upper bound |
| 5. Reverse DCF grid | 61–78 | Value per share by CAP-phase growth × CAP years, colour-coded around the share price |
| 6a. CAP benchmarks | 81–90 | Static table from Mauboussin's 1995–99 papers. **Keep as is**; it is not ESE-specific |
| 6b. Own base rates | 92–99 | Live from the history block: growth, rolling 5-year CAGR, margin, ROIC, ROIC − WACC |
| 6c. CAP scorecard | 101–118 | **Rewrite for the company.** Row 102 scores the ROIC − WACC spread by formula. The other rows are 1–5 scores with a written rationale: rate of industry change, three or four barriers to entry specific to the business, and industry rivalry. Take the evidence from the 10-K (Item 1 Business and Competition, Item 1A) and cite it. The composite maps linearly from 2 years (score 1) to 22 years (score 5) |
| 6d. Deal value at risk (SVAR) | 120–128 | **Only when a material acquisition is pending or closed in the last year.** Otherwise delete the block |
| 6e. Method notes | 129–135 | Rewrite the company-specific bullets; keep the method bullets |
| History block | 140–150 | One column per annual history year, linked to the Model. Re-range every `AVERAGE` / `MEDIAN` / `MIN` / `MAX` over it when the history length differs from the template's 21 years |
| Helpers | 160–302 | Closed-form value tables for implied growth and extended MICAP. Formula-only; they need no change beyond re-pointing |

Adaptation rules:
- **Profit basis** is the standard NOPAT basis (playbook 5.7): adjusted EBIT before acquired-intangible amortization, less the cash adjusting items the company excludes, taxed at the adjusted rate. It must be the same row the DCF tab and the DuPont block use.
- The explicit years are the Model's forecast years. If the Model has four rather than five, remove a column and move the "years 6+" start; the closed-form helpers assume five explicit years (`…^(t−5)`), so change that constant with it.
- Captions built by formula (`="Rolling 5-yr net sales CAGR 2011–26: …"`) contain years and the company's line names. Regenerate them.
- Net-cash companies: net debt is negative and adds to equity value; nothing else changes.
- Financial years with no balance sheet or cash flow (prospectus-only years) are left out of the base-rate ranges.

Checks: intrinsic value at CAP = 0 equals NOPAT(year 1) ÷ WACC less claims, per share. Value rises with CAP only while the incremental return (row 25) exceeds WACC; if it does not, say so in the notes rather than forcing the inputs. The Bull / Base / Bear switch moves years 1–5.

---

## 4. Historical Valuation tab

Entirely Bloomberg. Stage 1 sets the inputs and formulas; the numbers arrive in Stage 2.

| Section | Template rows | Adapt |
|---|---|---|
| 1. Inputs | 5–10 | Security; start date = the first month-end of the Model's history, or the listing date if later; end date = the last complete month-end before the build date; periodicity `M`; override `BF` (blended forward 12 months) |
| 2. NTM vs LTM coverage | 12–17 | Counts the months of data on each basis and picks the basis with more history, per multiple. Formula-driven; the "Why" column is rewritten in Stage 2 from what Bloomberg returns |
| 3. Summary statistics | 19–38 | Current, average, median, min, max, standard deviation, ±1 SD, z-score, percentile, 10 / 5 / 3-year averages |
| 5a. Charts | 40–76 | Four charts: P/E NTM, EV / EBIT, EV / sales, FCF yield, each with average and ±1 SD lines |
| 5b. Relative valuation | 78–136 | Company multiple ÷ index multiple. Index default `SPRCEWUP Index` (S&P 1500 Equal Weight; Bloomberg valuation data from May-2019). Alternative for longer history: `SPW Index` (S&P 500 Equal Weight). Non-US company: the broad equal-weight or main index of its home market |
| 4. Data | 138–391 | Three `BDH` pulls (company NTM fields; company LTM multiples; index fields) and the derived columns |

Adaptation rules:
- **The data block has one row per month-end.** The template has 251 rows (Jan-2006 to Nov-2026). If the date range differs, extend or trim the derived-column formulas (`K:T`, `AC:AR`, `BC:CB`), the statistics ranges and the chart series to the same last row. A shorter history (recent IPO) simply leaves rows blank; do not shorten the ranges below the template's.
- **EV / EBIT profit basis:** `BEST_EBIT` suits companies valued on EBIT. For a company run and valued on EBITDA, switch the field to `BEST_EBITDA` and `EV_TO_T12M_EBITDA`, and relabel the column, statistics and chart as EV / EBITDA. Use one basis throughout the tab and match the Comps tab.
- The outlier filter in column `L` (consensus EBIT above 50% of consensus sales is treated as a data error) is ESE-specific. Keep a filter, but Stage 2 sets it from the data actually returned and records the excluded months in the Data Sources note.
- Titles, captions and chart titles carry the ticker. Regenerate them.
- Foreign listing: Bloomberg returns local currency for both EV and estimates, so the multiples are unaffected. Say which line is quoted in the security cell.

---

## 5. Comps tab

### 5.1 Choosing the peers (Stage 1 makes the call; the user can change it afterwards)

Aim for **6–10 peers in 2–3 groups**, each group with at least two names. Work through these steps and record the outcome in the workbook.

1. **Named competitors, from the company's own filings.**
   - Item 1 "Competition" (and each segment's competition paragraph) in the latest 10-K and the two before it. Names drop in and out; use the union and note the year.
   - The proxy statement (DEF 14A): compensation peer group, and the peer index or peer list behind the performance graph in the 10-K (Item 5).
   - For a foreign filer: the 20-F / 40-F / annual report "Competition" section.
   - Quote the sentence and cite the filing for each name.
2. **Screen the named list.** Keep a name only if it is listed, has sell-side coverage, and its economics are mostly the competing business. Drop, and say why: private companies and subsidiaries; conglomerates where the competing business is a small division; names with no consensus. A listed parent can stay when the competing division is most of its profit.
3. **Outside-the-box peers**: businesses that do not compete with the company but that an investor would hold for the same reasons. Test candidates on:
   - **Business model:** installed base and aftermarket or recurring revenue; sole-source, specified or regulated positions; route density or network effects; consumable versus capital sales; asset intensity; end-market cyclicality; the M&A model (serial acquirer of niches).
   - **Growth and returns:** 5-year organic growth, adjusted EBIT margin and its trend, ROIC, FCF conversion, leverage.
   - Evidence comes from the candidates' own 10-K figures (XBRL company facts) and from the models already in this repo (`MODEL_LESSONS.md`, the comps of similar models). Build a small table of the five metrics for the target and each candidate and keep the closest matches.
   - Include at least two outside-the-box peers unless the named list already spans the company's economics.
4. **Group the peers** the way the company is organised: by segment when the segments have different peer sets (template: "Aerospace & Defense peers", "Utility Solutions Group peers"), otherwise "Direct competitors" and "Business-model peers". Each group gets its own Median and Mean rows; "All peers" follows.
5. **Record the rationale** in the workbook: a `Selection basis` column added at the first free column to the right of the data block (template: after `DZ`), one line per peer: `Named: FY25 10-K Item 1 "…quote…"`, `Proxy peer group FY25`, or `Outside the box: aftermarket-heavy sole-source components, 20%+ EBIT margin, ROIC ~15%`. Add a note line under the table listing the names that were considered and dropped, with the reason. Put the same summary in the final report so the user can swap names.

### 5.2 Layout

| Block | Template rows | Content |
|---|---|---|
| Title and basis line | 1–2 | Company, peer-set description, units, calendarization statement |
| Presentation table | 4–32 | Column groups: market cap; relative performance vs index 1M / 3M / 6M; EPS revisions 3M / 6M for two years; valuation (P/E NTM, P/E CY+1, 5Y and 10Y median P/E NTM, EV / adj. EBIT CY+1, FCF yield CY+1); revenue four years; revenue growth; adj. EPS growth; adj. EBIT margin four years plus 10Y average / high / low; incremental EBIT margin; FCF margin; net debt / EBITDA LTM and NTM |
| Peer groups | 7–25 | Group header, peers, Median, Mean; then "All peers (n)" Median and Mean |
| Target company | 27–32 | Target row, target vs all-peer median, target vs each group median, rank among all |
| Notes | 34–40 | Calendarization, target basis, data fields, share classes, how to read the comparison rows |
| Inputs | 43–51 | As-of date, 3M / 6M prior dates, P/E history windows, benchmark index, the target's NTM weight and fiscal year-end |
| Data block | 53–65 | Row 53 Bloomberg field, row 54 period override, row 55 key; one row per peer, the target, and the benchmark index. Raw pulls in `C:BH`, calendarized and derived figures in `BJ:DX`, P/E security override in `DY:DZ` |
| Forward P/E history | 67–87 | Monthly `BEST_PE_RATIO` (override `BF`) for ten years, two rows per security (dates, values), feeding the 5Y / 10Y medians |

Every presentation cell is one lookup: `INDEX(data block, MATCH(ticker), MATCH(row-6 key, row 55))`. Changing a peer therefore means changing **one ticker in column A of the data block**; the table, medians and P/E history follow.

### 5.3 Adapting
- **Number of peers and groups.** Insert or delete whole rows in the presentation table, the data block and the P/E history together (two history rows per security). Re-range every Median / Mean, the "All peers (n)" label, the rank formula's union, and the lookup ranges (`$A$56:$DX$64`, `$A$70:$A$87`).
- **Years.** Column headers and row-54 overrides are relative to the build date: CY−1, CY0, CY+1, CY+2 for the presentation; fiscal `Y` overrides for the raw pulls; ten fiscal years of history for the margin statistics. Regenerate them all from one base year.
- **Calendarization** is automatic from `BEST_PERIOD_END_DATE`: CY = (FYE month ÷ 12) × FY N + remainder × FY N+1. A December year-end passes straight through.
- **Target row** reads the Model tab under the active scenario, not Bloomberg, except price, price changes and P/E history. Market cap = Bloomberg price × the Model's diluted shares; EV adds the Model's net debt and NCI. NTM figures time-weight the next two forecast years with the weight in the inputs block. Revision columns show `n/a` for the target.
- **Profit basis** matches the Model's headline measure and the Historical Valuation tab: adjusted EBIT by default; switch the EBIT columns to EBITDA (`BEST_EBITDA`) for an EBITDA-run company and relabel.
- **Dual share classes:** list the class analysts cover and set the P/E price security in `DY` when another class is the liquid one (template: HEICO).
- **Non-USD peers:** the table is in the target's reporting currency. Flag every peer that reports in another currency in the notes; Stage 2 applies and checks the currency override. Ratios (multiples, margins, growth) are unaffected.
- **Benchmark index** for relative performance: `SPX Index` for US companies, the home-market index otherwise.
- Rewrite the title, basis line and notes 1–6. No ESE peer ticker may remain unless it was chosen for the new company.

---

## 6. Data Sources tab

One row per external pull that is not an SEC filing. Columns: Written to | Source | Object | Obtained via | Query or request | Parameters | Run at | Requested by | Row count | Changes after retrieval | Notes.

- Stage 1 writes one row per Bloomberg block (consensus section, the three Historical Valuation pulls, Comps data and P/E history) with the real formula text, the **actual** ranges in the new workbook, the parameters, and `pending Bloomberg refresh` under "Run at".
- Addresses are generated from the built workbook, never typed. (In the template some addresses on this tab and in a few notes predate later row insertions, e.g. `Model!B224:CK291` for a section that now sits at rows 240–306. Do not carry them over.)
- Any non-SEC, non-Bloomberg source the model relies on (a target company's accounts from a foreign registry, an FX series) gets a row too.
- Stage 2 fills in run time, row counts, what was changed after retrieval, and data gaps.

---

## 7. Source Audit tab (new in every build)

The visible record of the source-verification loop (playbook Phase 9A). Last tab in the workbook.

| Block | Content |
|---|---|
| Header | Company, build date, "Every hard-coded historical number on the Model tab is traced to a regulatory filing. Ledger: `models/<ticker>_build/audit/source_ledger.csv`" |
| Coverage | Hard-coded historical cells on the Model tab; ledger rows; verified; derived; exceptions; assumptions / non-SEC. Counts by source type (10-K, 10-Q, 8-K, XBRL …) |
| Pass log | One row per verification pass: pass number, date, cells in scope, cells checked at tier 1 / tier 2 / tier 3, mismatches found, corrected, still open, and a one-line summary of what was wrong |
| Corrections | Every number changed by the loop: cell, period, line, old value, new value, filing and locator, cause (transcription, wrong column, sign, units, basis, restatement), pass |
| Exceptions | Every difference left in place, with the reason and the filing evidence (a company typo proven by arithmetic, a release that preceded a 10-Q restatement, a published figure later re-presented) |
| Non-SEC and assumptions | Every historical cell not sourced from an SEC filing, and why |
| Filings used | Form, period, filing date, accession number, URL |
| Result | "Converged in pass N: 0 open mismatches" or "Not converged: n open items", plus the `source_audit.py` summary line |

The tab is static text and numbers written by the build (no formulas into the ledger). It must agree with the ledger and with the last `source_audit.py` run.
