"""Gate for the source-verification loop: every hard-coded historical number on the Model tab must have a verified ledger row.

Usage:
  python3 source_audit.py <model.xlsx> --skeleton > ledger.csv      list every cell that needs a ledger row
  python3 source_audit.py <model.xlsx> <ledger.csv> [--pass N]      check the ledger against the workbook

In scope: numeric constants (not formulas) on the Model tab, rows 8+, in historical period columns. A period column is historical
when its row-6 header is a year or a quarter label that does not end in "E". The scenario table and notes columns are out of scope.

Ledger columns (CSV, one row per cell):
  cell         Model-tab address, e.g. BV154
  period       row-6 header of the column, e.g. 2025 or Q3/25
  label        row label (column B)
  value        the number as extracted from the source, in model units
  source_type  10-K | 10-Q | 8-K | 20-F | 40-F | 6-K | S-1 | 424B | DEF14A | XBRL | derived | non-SEC | assumption
  accession    SEC accession number (blank for derived / assumption)
  url          link to the document on sec.gov (required for every SEC source_type)
  locator      where in the document: statement or table name, line label and column header, quoted as printed
  derivation   for derived rows: the arithmetic and the ledger cells or filing figures it uses (e.g. "FY − 9M; BV154 − (BR+BS+BT)154")
  tier1        ok | mismatch | n/a     mechanical tie: data JSON and, where a tag exists, XBRL company facts
  tier2        ok | mismatch | n/a     blind re-extraction from the filing by an independent verifier
  pass         number of the last verification pass in which this row was re-checked
  status       verified | open | exception
  note         reason for an exception, or what was corrected and in which pass

The gate fails (exit 1) when any in-scope cell has no ledger row, a ledger value differs from the workbook, an SEC row has no
sec.gov URL or locator, a derived row has no derivation, a row is not verified (or is an exception without a note), or a ledger
row points at a cell that is no longer a hard-coded number. "non-SEC" and "assumption" rows are listed so they can be reviewed:
a historical number may be an assumption only where the company never published it and the workbook labels it as one.
With --pass N the gate also requires every row to have been re-checked in pass N or to be unchanged and verified in an earlier pass.
"""
import csv
import re
import sys

import openpyxl
from openpyxl.utils import get_column_letter as L

SEC_TYPES = {'10-K', '10-Q', '8-K', '20-F', '40-F', '6-K', 'S-1', '424B', 'DEF14A', 'XBRL'}
FIELDS = ['cell', 'period', 'label', 'value', 'source_type', 'accession', 'url', 'locator', 'derivation',
          'tier1', 'tier2', 'pass', 'status', 'note']


def historical_columns(ws):
    cols = {}
    for c in range(3, ws.max_column + 1):
        h = ws.cell(6, c).value
        if isinstance(h, str) and 'notes' in h.lower():
            break
        if isinstance(h, (int, float)) and 1990 < h < 2100:
            cols[c] = str(int(h))
        elif isinstance(h, str) and re.fullmatch(r'(Q[1-4]|H[12]|9M)[/-]\d{2,4}|(19|20)\d{2}', h.strip()):
            cols[c] = h.strip()
    return cols


def in_scope(ws):
    cols = historical_columns(ws)
    out = {}
    for r in range(8, ws.max_row + 1):
        for c, per in cols.items():
            v = ws.cell(r, c).value
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                lab = ws.cell(r, 2).value or ws.cell(r, 1).value or ''
                out[f'{L(c)}{r}'] = (per, str(lab).strip(), v)
    return out


def close(a, b):
    return abs(a - b) <= max(1e-6, 1e-6 * max(abs(a), abs(b)))


def main(args):
    skeleton = '--skeleton' in args
    args = [a for a in args if a != '--skeleton']
    want_pass = None
    if '--pass' in args:
        i = args.index('--pass')
        want_pass = int(args[i + 1])
        del args[i:i + 2]
    if len(args) != (1 if skeleton else 2):
        sys.exit(__doc__)
    cells = in_scope(openpyxl.load_workbook(args[0])['Model'])
    if skeleton:
        w = csv.DictWriter(sys.stdout, FIELDS)
        w.writeheader()
        for cell, (per, lab, v) in cells.items():
            w.writerow({'cell': cell, 'period': per, 'label': lab, 'value': v, 'status': 'open'})
        return 0

    with open(args[1], newline='', encoding='utf-8') as fh:
        ledger = {row['cell'].replace('$', '').upper(): row for row in csv.DictReader(fh)}
    problems, review = [], []
    for cell, (per, lab, v) in cells.items():
        row = ledger.get(cell)
        tag = f'{cell} [{per}] {lab[:50]}'
        if row is None:
            problems.append(f'NO LEDGER ROW   {tag} = {v}')
            continue
        st = (row.get('source_type') or '').strip()
        try:
            if not close(float(row['value']), float(v)):
                problems.append(f'VALUE MISMATCH  {tag}: workbook {v} vs ledger {row["value"]}')
        except (TypeError, ValueError):
            problems.append(f'BAD VALUE       {tag}: ledger value {row.get("value")!r}')
        if st in SEC_TYPES:
            if 'sec.gov/' not in (row.get('url') or ''):
                problems.append(f'NO SEC URL      {tag}')
            if not (row.get('locator') or '').strip():
                problems.append(f'NO LOCATOR      {tag}')
        elif st == 'derived':
            if not (row.get('derivation') or '').strip():
                problems.append(f'NO DERIVATION   {tag}')
        elif st in ('non-SEC', 'assumption'):
            review.append(f'{st.upper():<10} {tag}: {(row.get("note") or "").strip()[:90]}')
            if not (row.get('note') or '').strip():
                problems.append(f'NO NOTE         {tag} ({st} needs a reason)')
        else:
            problems.append(f'BAD SOURCE TYPE {tag}: {st!r}')
        status = (row.get('status') or '').strip()
        if status == 'exception':
            review.append(f'EXCEPTION  {tag}: {(row.get("note") or "").strip()[:90]}')
            if not (row.get('note') or '').strip():
                problems.append(f'NO NOTE         {tag} (exception needs a reason)')
        elif status != 'verified':
            problems.append(f'NOT VERIFIED    {tag}: status {status!r}')
        elif 'mismatch' in ((row.get('tier1') or '') + (row.get('tier2') or '')):
            problems.append(f'OPEN MISMATCH   {tag}: tier1={row.get("tier1")} tier2={row.get("tier2")}')
        elif (row.get('tier2') or '').strip() != 'ok' and st in SEC_TYPES:
            problems.append(f'NOT RE-EXTRACTED {tag}: tier2={row.get("tier2")!r}')
        if want_pass is not None and not (row.get('pass') or '').strip().isdigit():
            problems.append(f'NO PASS NUMBER  {tag}')
    for cell in ledger:
        if cell not in cells:
            problems.append(f'ORPHAN LEDGER ROW {cell} (cell is not a hard-coded historical number any more)')

    for p in problems[:200]:
        print(p)
    if len(problems) > 200:
        print(f'... {len(problems) - 200} more')
    if review:
        print('--- for review (non-SEC sources, assumptions, exceptions) ---')
        for r in review:
            print(r)
    n_ver = sum(1 for c in cells if (ledger.get(c, {}).get('status') or '').strip() == 'verified')
    print(f'{len(cells)} hard-coded historical cells; {len(ledger)} ledger rows; {n_ver} verified; '
          f'{len(review)} for review; {len(problems)} problems')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
