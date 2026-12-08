# EFX source-verification log

Scope: 6,841 hard-coded historical cells on the Model tab (190 10-K, 45 10-Q, 5,680 8-K, 926 derived), resting on 6,491 filing figures in 70 filings. Ledger: `source_ledger.csv`. Blind re-extraction results per filing figure: `tier2_results.csv`. Tier results: `tier_results.json`.

Method: the ledger is generated from the provenance `normalize.py` keeps for every value (`make_ledger.py`). For Tier 2, `make_ledger.py --tasks` writes one task file per filing with table, caption, occurrence and column but no values; verifier agents that did not extract the data read each figure from the filing text and `audit_run.py` compares their answers with the ledger.

## Pass 1 (2026-12-08)

- **Cells in scope:** 6,841
- **Tier 1:** 6,841 cells: workbook = data = ledger, 0 mismatches; 1,328 XBRL comparisons, 18 differences, all on re-presented bases (2008, 2012, FY2016 cash flow, Q1–Q3 2020).
- **Tier 2:** 6,488 filing figures (every figure behind every cell, incl. the inputs of derived cells) re-read blind by 16 verifier agents, grouped by filing; 1 difference.
- **Tier 3 / 4:** Tier 3: check_data.py 1,423 checks, 6 documented exceptions (Σ quarters ≠ FY: four 2014 segment lines on two structures; adjusted net income 2021 and 2023, ±0.5 company rounding); 926 derived cells recomputed from their stated filing figures, 0 differences; workbook check rows all 0. Tier 4: 5,461 release lines compared with the 10-Q / 10-K (three statements already taken from the filing: Q3 2013 income statement, FY2016 cash flow, FY2023 balance sheet), 0 unexplained differences.
- **Mismatches:** 1. **Corrections:** 0. **Open:** 0.
- **Notes:** One difference: Q3-16 release, Reconciliation B, "Accrual for certain legal claims (3)", 2016 column. The cell is blank; the verifier returned null, the ledger takes nil, and the printed total proves it (132.8 + 55.3 + 24.0 + 70.6 + 6.3 = 289.0). Classified as verifier convention (blank cell); no data change. Three figures added to the provenance of derived cells in this pass (Q4-13 / FY2013 "Collection of certain reserved 2012 billings"; Q3-13 release total D&A) were first read in pass 2. Forecast-driving filing inputs (guidance, debt table and maturities, amortization schedule, dividend, deal terms, share count) re-read blind by a separate verifier: all agree.

## Pass 2 (2026-12-08)

- **Cells in scope:** 6,841
- **Tier 1:** 6,841 cells, 0 mismatches (after a full rebuild); XBRL comparison unchanged.
- **Tier 2:** 820 figures re-read by two verifiers that had not seen them: all figures of 8 filings drawn at random (seed 20261208), the Q3-16 Reconciliation B table, and the three figures new in pass 1; 0 differences.
- **Tier 3 / 4:** Tier 3: check_data.py 1,423 checks, 6 documented exceptions (Σ quarters ≠ FY: four 2014 segment lines on two structures; adjusted net income 2021 and 2023, ±0.5 company rounding); 926 derived cells recomputed from their stated filing figures, 0 differences; workbook check rows all 0. Tier 4: 5,461 release lines compared with the 10-Q / 10-K (three statements already taken from the filing: Q3 2013 income statement, FY2016 cash flow, FY2023 balance sheet), 0 unexplained differences.
- **Mismatches:** 0. **Corrections:** 0. **Open:** 0.
- **Notes:** Clean pass: nothing to correct. The blank cell of pass 1 was again reported as blank. Loop stopped after pass 2.

## Corrections

None.

## Exceptions

No cell-level exceptions. Two documented check exceptions, both as filed:

- **Σ quarters vs fiscal year: U.S. Information Solutions and International revenue and operating income (2014; 19.0 / 10.0 / 5.5 / 3.0):** Not a source difference. Q1–Q3 2014 were re-presented only on the Q1-15 structure and FY2014 / Q4-14 only on the Q4-15 (Global Consumer Solutions) structure; both are shown as filed (2015 releases, prior-year columns).
- **Σ quarters vs fiscal year: adjusted net income (2021, 2023; −0.5 / +0.4):** Not a source difference. The company computes the full-year figure from full-year amounts; the quarterly figures are as released (Reconciliation A of each release).

## Non-SEC and assumption cells

None in the historical columns. The share price ($182.00, user-provided, 8-Dec-2026) and all market data are forecast or valuation inputs, outside this loop.

## Verifier observations worth keeping

- In the Q3-19, FY2019 and Q3-20 releases the Q&A revenue table shows adjusted revenue; GAAP revenue by line is in Reconciliation D, which is what the ledger cites.
- Shares outstanding are read from the common-stock caption of the balance sheet (the value cell is the par amount).
- For re-presented periods the ledger points at the prior-year column of the following year's release; the task files said so in the column description and the verifiers followed it.

## Result

PASS — 6,841 hard-coded historical cells, 6,841 verified, 0 open, 0 corrections, 0 cell-level exceptions after 2 passes (6,491 filing figures in 70 filings re-read blind; 1 verifier difference explained).

Gate: python3 models/tools/source_audit.py models/EFX_Model.xlsx models/efx_build/audit/source_ledger.csv --pass 2 → exit 0.
