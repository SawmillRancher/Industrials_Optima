"""List every cross-sheet reference in a model workbook, grouped by (from sheet → to sheet, target row), with the target row's label.

Usage: python3 xref_check.py <model.xlsx> [--to Model] [--csv]

Why: the valuation tabs (Bull-Base-Bear, DCF, CAP DCF, Comps, Charts) read the Model tab by row number. When a build re-lays the
Model rows for a new company, every one of those references must be re-pointed. Run this on the template to get the full list of
rows the row map has to cover, and on the finished build to confirm that each reference lands on the intended line.

Flags printed per target row:
  EMPTY   the target row has no label in column A/B (almost always a reference that was not re-pointed)
  ERRREF  the formula contains #REF!
Exit code 1 if any flag is raised.
"""
import re
import sys
from collections import defaultdict

import openpyxl

REF = re.compile(r"(?:'([^']+)'|([A-Za-z_][A-Za-z0-9_]*))!\$?([A-Z]{1,3})\$?(\d+)(?::\$?([A-Z]{1,3})\$?(\d+))?")


def formula_text(v):
    if hasattr(v, 'text'):          # openpyxl ArrayFormula
        v = v.text
    return v if isinstance(v, str) and v.startswith('=') else None


def label(ws, r):
    for c in (2, 1):
        v = ws.cell(r, c).value
        if isinstance(v, str) and v.strip() and not v.startswith('='):
            return v.strip()
    return ''


def main(path, only_to, as_csv):
    wb = openpyxl.load_workbook(path)
    names = set(wb.sheetnames)
    refs = defaultdict(list)                       # (src, dst, row) -> [cell]
    bad = []
    for ws in wb:
        for row in ws.iter_rows():
            for c in row:
                f = formula_text(c.value)
                if not f:
                    continue
                if '#REF!' in f:
                    bad.append(f'{ws.title}!{c.coordinate}')
                for m in REF.finditer(f):
                    dst = m.group(1) or m.group(2)
                    if dst not in names or dst == ws.title or (only_to and dst != only_to):
                        continue
                    r0, r1 = int(m.group(4)), int(m.group(6) or m.group(4))
                    for r in ({r0, r1} if r1 - r0 > 50 else range(r0, r1 + 1)):
                        refs[(ws.title, dst, r)].append(c.coordinate)
    n_empty = 0
    sep = ',' if as_csv else ' | '
    print(sep.join(['from', 'to', 'row', 'refs', 'first cell', 'flag', 'target label']))
    for (src, dst, r), cells in sorted(refs.items()):
        lab = label(wb[dst], r)
        flag = '' if lab or r < 8 else 'EMPTY'
        n_empty += flag == 'EMPTY'
        lab = lab[:90].replace(',', ';') if as_csv else lab[:90]
        print(sep.join([src, dst, str(r), str(len(cells)), cells[0], flag, lab]))
    for b in bad:
        print('ERRREF', b)
    print(f'{len(refs)} referenced rows; {n_empty} EMPTY targets; {len(bad)} #REF! formulas')
    return 1 if n_empty or bad else 0


if __name__ == '__main__':
    args = sys.argv[1:]
    as_csv = '--csv' in args
    args = [a for a in args if a != '--csv']
    only = None
    if '--to' in args:
        i = args.index('--to')
        only = args[i + 1]
        del args[i:i + 2]
    if len(args) != 1:
        sys.exit(__doc__)
    sys.exit(main(args[0], only, as_csv))
