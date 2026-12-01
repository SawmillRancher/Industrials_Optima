"""Hexcel earnings-release parser (Form 8-K Item 2.02, Ex. 99.1 news release and Ex. 99.2 "Net Sales by Segment and Market").

Input: the text version of an exhibit produced by h2t.py (one table row per line, cells joined by ' | '). The releases are in USD
millions to one decimal throughout (per-share data in dollars), so nothing is scaled. The parser splits the release into its
sections by heading and returns, per section, rows of (label, [values]):

  is       Condensed Consolidated Statements of Operations     columns: quarter cur / prior [, year-to-date cur / prior]
  bs       Condensed Consolidated Balance Sheets               columns as headed (current period end first)
  cf       Condensed Consolidated Statements of Cash Flows     columns: year-to-date cur / prior
  mk       Net Sales to Third-Party Customers by Market        blocks: quarter, year-to-date
  seg      Segment Information                                 blocks by period; values Composite Materials / Engineered Products / Corporate / Total
  oi       Reconciliation of GAAP and non-GAAP operating income (and adjusted EBITDA where published)
  ni       Reconciliation of GAAP and non-GAAP net income / EPS  blocks: quarter, year-to-date; values NI cur, EPS cur, NI prior, EPS prior
  fcf      Free cash flow reconciliation (where shown in the reconciliation table)
  debt     Schedule of Total Debt, Net of Cash
  mx       Ex. 99.2 matrix: segment x market by period

Known text quirks handled: a dropped ")" ("(25.4" is negative), dashes = 0, "%" suffixes, "$" prefixes, footnote markers.
"""
import re

DASH = {'—', '–', '-', '— —', '--', '―', '‒', '—', '–'}
NUM = re.compile(r'^\(?\s*\$?\s*\(?\s*([\d,]*\.?\d+)\s*\)?\s*%?\s*\)?$')

def num(tok):
    """'1,234.5' -> 1234.5; '(25.4' / '(25.4)' -> -25.4; dashes -> 0.0; anything else -> None."""
    t = tok.strip().replace('\xa0', ' ').strip()
    if t in DASH or re.fullmatch(r'\$?\s*[—–-]+\s*%?', t): return 0.0
    m = NUM.match(t)
    if not m: return None
    v = float(m.group(1).replace(',', ''))
    return -v if '(' in t else v

def clean(s):
    return re.sub(r'\s+', ' ', s.replace('\xa0', ' ')).strip()

def split_row(line):
    """-> (label, [numeric values], n non-numeric cells after the label)."""
    cells = [clean(c) for c in line.split(' | ')]
    cells = [c for c in cells if c not in ('', '%', '%)', ')', '$')]
    if not cells: return None, [], 0
    vals, lab, junk = [], [], 0
    for i, c in enumerate(cells):
        v = num(c)
        if v is None or (i == 0 and not re.fullmatch(r'[\d(),.$% —–-]+', c)):
            if vals: junk += 1
            else: lab.append(c)
        else: vals.append(v)
    return ' '.join(lab), vals, junk

def norm_label(lab):
    lab = re.sub(r'\(\s*[a-g]\s*\)', '', lab)            # footnote markers (a) (b)
    lab = re.sub(r'\s+', ' ', lab).strip(' :*')
    lab = lab.replace('’', "'").replace('‘', "'").replace('–', '-').replace('—', '-')
    return lab

HEADS = [
    ('is', r'(?:Condensed\s+)?Consolidated\s+Statements?\s+of\s+Operations'),
    ('bs', r'(?:Condensed\s+)?Consolidated\s+Balance\s+Sheets?'),
    ('cf', r'(?:Condensed\s+)?Consolidated\s+Statements?\s+of\s+Cash\s+Flows?'),
    ('mk', r'Net\s+Sales\s+to\s+Third-Party\s+Customers\s+by\s+Market'),
    ('seg', r'Segment\s+Information'),
    ('eps', r'Schedule\s+of\s+Net\s+Income[^|\n]{0,60}?Per\s+Common\s+Share'),
    ('int', r'Schedule\s+of\s+Interest\s+Expense'),
    ('oi', r'Reconciliation\s+of\s+GAAP'),
    ('debt', r'Schedule\s+of\s+Total\s+Debt,\s+Net\s+of\s+Cash'),
]
MARK = '§§'

def sections(text):
    """split the release into {section: [lines]}. Headings are found on the raw text (they can be broken across lines or share a
    row with "Unaudited" / "Table B"), replaced by a marker line, and each marker starts a section. Only the first statement of
    operations / balance sheet / cash flow heading counts (later mentions are in notes)."""
    text = text.replace('\xa0', ' ')
    for k, pat in HEADS:
        text = re.sub(pat, lambda m, k=k: f'\n{MARK}{k}\n', text)
    out, cur = {}, None
    for l in text.split('\n'):
        l = clean(l)
        if not l: continue
        if l.startswith(MARK):
            k = l[len(MARK):]
            if k in ('is', 'bs', 'cf') and k in out: continue
            cur = k; out.setdefault(cur, [])
            continue
        if cur: out[cur].append(l)
    return out

def table(lines):
    """-> [(label, values)] for the rows that carry numbers; text-only rows are kept with [] (block headings)."""
    rows = []
    for l in lines:
        lab, vals, junk = split_row(l)
        if lab is None: continue
        rows.append((norm_label(lab), vals))
    return rows

PERIOD = re.compile(r'^(?:(first|second|third|fourth) quarter|(first )?(six|nine) months(?: ended \w+ \d+,?)?|year to date(?: ended)?(?: \w+ \d+,?)?|full year|fiscal year|twelve months|year ended \w+ \d+,?)\s*(\d{4})$', re.I)

def seg_blocks(lines):
    """Segment Information -> {(kind, year): {row_label: [cm, ep, corp, total]}}; kind = 'q' | 'ytd'."""
    out, cur = {}, None
    for l in lines:
        lab, vals, junk = split_row(l)
        if lab is None: continue
        m = PERIOD.match(lab.strip())
        if m and not vals:
            kind = 'q' if m.group(1) else 'ytd'
            cur = (kind, int(m.group(4))); out[cur] = {}
            continue
        if cur and vals:
            out[cur][norm_label(lab).lower()] = vals
    return out

def mk_blocks(lines):
    """Net sales by market -> [{'head': heading, 'rows': {market: [cur, prior, pct, fx, prior_cc, pct_cc]}}] in order (quarter, ytd)."""
    blocks, cur, pct = [], None, False
    for l in lines:
        low = l.lower()
        if re.search(r'(quarters?|three months|six months|nine months|years?|twelve months|year to date)\s+ended\b.*\d{4} and', low):
            cur = {'head': l, 'rows': {}}; blocks.append(cur); pct = False; continue
        if cur is None: continue
        if low.startswith('consolidated % of net sales'): pct = True; continue
        lab, vals, junk = split_row(l)
        if lab and vals and not pct and len(vals) >= 2:
            k = norm_label(lab).lower()
            if k not in cur['rows']: cur['rows'][k] = vals
    return blocks

def ni_blocks(lines):
    """Net income / EPS reconciliation -> [{'head': 'quarter'|'ytd' text, 'rows': [(label, [ni_cur, eps_cur, ni_prior, eps_prior])]}]."""
    blocks, cur, head = [], None, ''
    for l in lines:
        low = l.lower()
        if re.match(r'^(quarters?|three months|six months|nine months|years?|twelve months|year to date)\s+ended', low):
            head = l
        lab, vals, junk = split_row(l)
        if lab is None: continue
        ll = norm_label(lab).lower()
        if ll.startswith('gaap') and 'operating' not in ll and len(vals) >= 2:
            cur = {'head': head, 'rows': [(norm_label(lab), vals)], 'done': False}; blocks.append(cur); continue
        if cur and not cur['done'] and vals:
            cur['rows'].append((norm_label(lab), vals))
            if re.match(r'^(adjusted|non-gaap)', ll) and 'operating' not in ll and 'ebitda' not in ll: cur['done'] = True
    return blocks

def mx_blocks(text):
    """Ex. 99.2 -> (market order, {(kind, year, label): {segment: [values by market..., total]}})."""
    lines = [clean(l) for l in text.split('\n')]
    lines = [l for l in lines if l]
    order, out, cur = None, {}, None
    for i, l in enumerate(lines):
        low = l.lower()
        if low.startswith('(in millions)') and order is None:
            prev = [clean(c).lower() for c in lines[i - 1].split(' | ')] if i else []
            this = [clean(c).lower() for c in l.split(' | ')][1:]
            order = []
            joined = ' '.join(prev) + ' ' + ' '.join(this)
            for c in this:
                if 'commercial' in c or c.startswith('aerospace'): order.append('ca')
                elif c.startswith('industrial'): order.append('ind')
                elif 'defense, space' in c or c.startswith('& other') or (c.startswith('defense') and 'other' in joined): order.append('dso')
                elif 'space & defense' in c or c.startswith('defense'): order.append('sd')
                elif c.startswith('total'): order.append('tot')
            continue
        lab, vals, junk = split_row(l)
        if lab is None: continue
        m = PERIOD.match(lab.strip())
        if m and not vals:
            kind = 'q' if m.group(1) else 'ytd'
            cur = (kind, int(m.group(4)), lab.strip()); out[cur] = {}
            continue
        if cur and vals and lab:
            k = lab.lower()
            seg = 'cm' if k.startswith('composite') else 'ep' if k.startswith('engineered') else 'tot' if k.startswith('total') else None
            if seg and seg not in out[cur]: out[cur][seg] = vals
    return order, out

def parse(text):
    s = sections(text)
    out = {'raw': s}
    for k in ('is', 'bs', 'cf', 'oi', 'debt', 'eps', 'int'):
        if k in s: out[k] = table(s[k])
    if 'mk' in s: out['mk'] = mk_blocks(s['mk'])
    if 'seg' in s: out['seg'] = seg_blocks(s['seg'])
    if 'oi' in s: out['ni'] = ni_blocks(s['oi'])
    return out
