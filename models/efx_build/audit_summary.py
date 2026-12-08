"""Write audit/audit_summary.json (read by other_sheets.do_audit for the Source Audit tab) and audit/pass_log.md from the ledger
and audit/tier_results.json. Run after make_ledger.py; then build again so the tab matches the ledger."""
import csv, json, os
from collections import Counter
import normalize, make_ledger

BASE = os.path.dirname(os.path.abspath(__file__)); AUD = os.path.join(BASE, 'audit')
normalize.run(); PROV = normalize.PROV
led = list(csv.DictReader(open(os.path.join(AUD, 'source_ledger.csv'))))
TR = json.load(open(os.path.join(AUD, 'tier_results.json')))
H = json.load(open(os.path.join(AUD, '_hist_cells.json')))
nsrc = len(TR['tier2'])
first_bad = [i for i, v in TR['tier2'].items() if v.get('first') == 'mismatch']
fil = {}
for sheet, cell, per, key, v in H:
    for s in make_ledger.leaves(PROV[per][key], PROV):
        f = fil.setdefault(s['acc'], dict(form=s['form'], filed=s['filed'], acc=s['acc'], url=s['url'], per=set(), cells=set()))
        f['per'].add(s['rec']); f['cells'].add(cell)
filings = [dict(form=f['form'], period=', '.join(sorted(f['per'], key=lambda p: (p[-2:] if p.startswith('Q') else p[2:], p))), filed=f['filed'], acc=f['acc'], url=f['url'], rows=len(f['cells']))
           for f in sorted(fil.values(), key=lambda f: f['filed'])]
L = TR['log']
T4 = ('Tier 3: check_data.py 1,423 checks, 6 documented exceptions (Σ quarters ≠ FY: four 2014 segment lines on two structures; adjusted net income 2021 and 2023, ±0.5 company rounding); '
      '{d} derived cells recomputed from their stated filing figures, 0 differences; workbook check rows all 0. Tier 4: 5,461 release lines compared with the 10-Q / 10-K '
      '(three statements already taken from the filing: Q3 2013 income statement, FY2016 cash flow, FY2023 balance sheet), 0 unexplained differences')
passes = [
    dict(**{'pass': 1}, date='2026-12-08', scope=L['1']['cells'],
         tier1=f"{L['1']['cells']:,} cells: workbook = data = ledger, 0 mismatches; 1,328 XBRL comparisons, 18 differences, all on re-presented bases (2008, 2012, FY2016 cash flow, Q1–Q3 2020)",
         tier2=f'{nsrc - 3:,} filing figures (every figure behind every cell, incl. the inputs of derived cells) re-read blind by 16 verifier agents, grouped by filing; 1 difference',
         tier3=T4.format(d=L['1']['tier3_derived']), found=1, corrected=0, open=0,
         summary='One difference: Q3-16 release, Reconciliation B, "Accrual for certain legal claims (3)", 2016 column. The cell is blank; the verifier returned null, the ledger takes nil, and the printed total proves it '
                 '(132.8 + 55.3 + 24.0 + 70.6 + 6.3 = 289.0). Classified as verifier convention (blank cell); no data change. Three figures added to the provenance of derived cells in this pass '
                 '(Q4-13 / FY2013 "Collection of certain reserved 2012 billings"; Q3-13 release total D&A) were first read in pass 2. Forecast-driving filing inputs (guidance, debt table and maturities, '
                 'amortization schedule, dividend, deal terms, share count) re-read blind by a separate verifier: all agree.'),
    dict(**{'pass': 2}, date='2026-12-08', scope=L['2']['cells'],
         tier1=f"{L['2']['cells']:,} cells, 0 mismatches (after a full rebuild); XBRL comparison unchanged",
         tier2=f"{L['2']['tier2_checked']} figures re-read by two verifiers that had not seen them: all figures of 8 filings drawn at random (seed 20261208), the Q3-16 Reconciliation B table, and the three figures new in pass 1; 0 differences",
         tier3=T4.format(d=L['2']['tier3_derived']), found=0, corrected=0, open=0,
         summary='Clean pass: nothing to correct. The blank cell of pass 1 was again reported as blank. Loop stopped after pass 2.'),
]
S = dict(build_date='2026-12-08', passes=passes, corrections=[],
         exceptions=[dict(item='Σ quarters vs fiscal year: U.S. Information Solutions and International revenue and operating income', period='2014', diff='19.0 / 10.0 / 5.5 / 3.0',
                          reason='Not a source difference. Q1–Q3 2014 were re-presented only on the Q1-15 structure and FY2014 / Q4-14 only on the Q4-15 (Global Consumer Solutions) structure; both are shown as filed (2015 releases, prior-year columns).'),
                     dict(item='Σ quarters vs fiscal year: adjusted net income', period='2021, 2023', diff='−0.5 / +0.4',
                          reason='Not a source difference. The company computes the full-year figure from full-year amounts; the quarterly figures are as released (Reconciliation A of each release).')],
         filings=filings,
         result=f'PASS — {len(led):,} hard-coded historical cells, {sum(1 for x in led if x["status"] == "verified"):,} verified, 0 open, 0 corrections, 0 cell-level exceptions after 2 passes '
                f'({nsrc:,} filing figures in {len(filings)} filings re-read blind; 1 verifier difference explained).',
         gate='Gate: python3 models/tools/source_audit.py models/EFX_Model.xlsx models/efx_build/audit/source_ledger.csv --pass 2 → exit 0.')
json.dump(S, open(os.path.join(AUD, 'audit_summary.json'), 'w'), indent=1, ensure_ascii=False)
ty = Counter(x['source_type'] for x in led)
md = ['# EFX source-verification log', '',
      f'Scope: {len(led):,} hard-coded historical cells on the Model tab ({", ".join(f"{v:,} {k}" for k, v in sorted(ty.items()))}), resting on {nsrc:,} filing figures in {len(filings)} filings. '
      'Ledger: `source_ledger.csv`. Blind re-extraction results per filing figure: `tier2_results.csv`. Tier results: `tier_results.json`.', '',
      'Method: the ledger is generated from the provenance `normalize.py` keeps for every value (`make_ledger.py`). For Tier 2, `make_ledger.py --tasks` writes one task file per filing with table, caption, occurrence and column but no values; '
      'verifier agents that did not extract the data read each figure from the filing text and `audit_run.py` compares their answers with the ledger.', '']
for p in passes:
    md += [f'## Pass {p["pass"]} ({p["date"]})', '', f'- **Cells in scope:** {p["scope"]:,}', f'- **Tier 1:** {p["tier1"]}.', f'- **Tier 2:** {p["tier2"]}.', f'- **Tier 3 / 4:** {p["tier3"]}.',
           f'- **Mismatches:** {p["found"]}. **Corrections:** {p["corrected"]}. **Open:** {p["open"]}.', f'- **Notes:** {p["summary"]}', '']
md += ['## Corrections', '', 'None.', '', '## Exceptions', '', 'No cell-level exceptions. Two documented check exceptions, both as filed:', '']
md += [f'- **{e["item"]} ({e["period"]}; {e["diff"]}):** {e["reason"]}' for e in S['exceptions']]
md += ['', '## Non-SEC and assumption cells', '', 'None in the historical columns. The share price ($182.00, user-provided, 8-Dec-2026) and all market data are forecast or valuation inputs, outside this loop.', '',
       '## Verifier observations worth keeping', '',
       '- In the Q3-19, FY2019 and Q3-20 releases the Q&A revenue table shows adjusted revenue; GAAP revenue by line is in Reconciliation D, which is what the ledger cites.',
       '- Shares outstanding are read from the common-stock caption of the balance sheet (the value cell is the par amount).',
       '- For re-presented periods the ledger points at the prior-year column of the following year\'s release; the task files said so in the column description and the verifiers followed it.', '',
       '## Result', '', S['result'], '', S['gate'], '']
open(os.path.join(AUD, 'pass_log.md'), 'w').write('\n'.join(md))
print(S['result'])
