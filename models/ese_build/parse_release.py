"""ESCO earnings-release parser (8-K Ex. 99.1 text from h2t.py, FY2010 onward; HTML tables).

Finds the release tables by title (statements of operations, business segment information, EBITDA reconciliation, balance
sheets, cash flows, backlog and entered orders, EPS reconciliations) and returns, per table, its period kind ('3M', '6M', '9M',
'12M' or None) and its rows as (label, [values]) with values in the units printed (USD thousands; per-share in dollars).
Text conventions (h2t): a dropped ')' cell means '(25,433' is negative; '-' / '—' is zero; footnote markers '(1)' are skipped.
"""
import re

TITLES = [('IS', r'statements? of operations|statements? of earnings|statements? of income'),
          ('SEG', r'business segment information'),
          ('EBITDA', r'ebitda reconciliation'),
          ('BS', r'balance sheets?'),
          ('CF', r'statements? of cash flows?'),
          ('BKL', r'^backlog and entered orders'),
          ('EPSREC', r'adjusted basis reconciliation|reconciliation of non-gaap|non-gaap financial measures \(unaudited\)')]
NUM = re.compile(r'^\(?-?\$?\s*\(?[\d,]*\.?\d+\)?%?$')
FOOT = re.compile(r'^\(\d\)$|^\([a-z]\)$|^\*+$')

def num(tok):
    t = tok.strip().replace('$', '').replace(' ', '')
    if t in ('-', '—', '–', '--', '— —'): return 0.0
    if FOOT.match(t): return None
    neg = t.startswith('(') or t.startswith('-')
    t = t.strip('()').lstrip('-').rstrip('%')
    if not re.fullmatch(r'[\d,]*\.?\d+', t): return None
    v = float(t.replace(',', ''))
    return -v if neg else v

def is_num(tok):
    t = tok.strip().replace('$', '').replace(' ', '')
    if t in ('-', '—', '–', '--'): return True
    if FOOT.match(t): return False
    return bool(re.fullmatch(r'\(?-?[\d,]*\.?\d+\)?%?', t))

def kind_of(h):
    h = h.lower()
    if re.search(r'nine months|9 months|nine-month', h): return '9M'
    if re.search(r'six months|6 months|six-month', h): return '6M'
    if re.search(r'three months|3 months|three-month|\bq[1-4]\b|quarter', h): return '3M'
    if re.search(r'twelve months|year ended|years ended|fiscal year|\bfy\b|\bfy ?\d\d|12 months|year to date|ytd', h): return '12M'
    return None

def split_row(line):
    cells = [c.strip() for c in line.split(' | ')]
    lab, vals = [], []
    for c in cells:
        if not vals and not is_num(c) and not FOOT.match(c.replace(' ', '')):
            lab.append(c)
        elif is_num(c):
            vals.append(num(c))
        # footnote markers and stray text after the first number are skipped
    return ' '.join(lab).strip(), vals

def sections(text):
    raw = [l.strip() for l in text.split('\n')]
    lines = []
    for l in raw:            # titles split over two lines ('Condensed Consolidated Statements' / 'of Operations (Unaudited)')
        if lines and ((re.match(r'^of (operations|cash flows|earnings)', l, re.I) and re.search(r'statements?$', lines[-1], re.I))
                      or (re.match(r'^reconciliation to net', l, re.I) and lines[-1].strip().lower() == 'ebitda')):
            lines[-1] = lines[-1] + ' ' + l
        else:
            lines.append(l)
    marks = []
    for i, l in enumerate(lines):
        if len(l) > 160 or not l: continue
        ll = l.lower()
        for key, pat in TITLES:
            if re.search(pat, ll):
                if key == 'BKL' and '|' not in l and not ll.startswith('backlog and entered orders'): continue
                if key == 'EPSREC' and '|' in l: continue
                marks.append((i, key)); break
    out = []
    for j, (i, key) in enumerate(marks):
        end = marks[j + 1][0] if j + 1 < len(marks) else len(lines)
        out.append((key, i, end, lines))
    return out

def parse(text):
    """-> list of tables: dict(key, kind, header, rows=[(label, vals)], title)."""
    tabs = []
    for key, i, end, lines in sections(text):
        body = lines[i:end]
        header, kind, rows = [], None, []
        for l in body[:12]:
            if re.search(r'\d{1,3},\d{3}', l): break
            if l: header.append(l)
        hdr = ' '.join(header)
        kind = kind_of(hdr) if key not in ('BS',) else None
        if key == 'BKL': kind = '12M' if re.search(r'\bFY ?\d{2,4}\b|fiscal', body[0], re.I) and not re.search(r'\bQ[1-4]\b', body[0]) else '3M'
        for l in body[1:]:
            if '|' not in l and not re.search(r'\d', l):
                rows.append((l, [])); continue
            lab, vals = split_row(l)
            rows.append((lab, vals))
        tabs.append(dict(key=key, kind=kind, header=hdr[:300], hlines=header, title=body[0][:200], rows=rows))
    return tabs

def eps_footnotes(text):
    """per-share adjusting items in release footnotes / reconciliation text (e.g. '$0.52 of acquisition related amortization')."""
    return re.findall(r'\$\s?(\d+\.\d{2})\s+(?:per share\s+)?(?:of|for|related to)\s+([^,;.$]{3,120})', text)
