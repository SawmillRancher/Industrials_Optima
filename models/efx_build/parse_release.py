"""Parse an Equifax earnings release (Form 8-K Item 2.02, Ex. 99.1; text from h2t.py) into its tables.

Every table row is kept with the label exactly as printed and every numeric cell, so each extracted value can be traced to
(release, table, line label, column). h2t conventions: cells are joined by ' | '; a dropped ")" means "(25.4" is negative;
a dash is zero; "nm" is not meaningful (None).

parse(text) -> list of tables: {'kind', 'title', 'period', 'head': [header lines], 'rows': [(label, [numbers])]}
kind: is | bs | cf | segrev | segoi | segda | recA | recB | recC | qa | other
period: 'Q' (three months), 'YTD6', 'YTD9', 'FY' (twelve months) or None (balance sheet, undated tables).
"""
import re

NUM = re.compile(r'^\(?-?\$?\s?\(?[\d,]*\.?\d+\)?%?$')
DASH = {'—', '–', '-', '--', '— %', '-%', '—%', '$—', '$ —'}


def cell(c):
    """-> (is_numeric, value)"""
    c = c.strip().replace('\xa0', ' ')
    if c in DASH:
        return True, 0.0
    if c.lower() in ('nm', 'n/m', 'nm%', 'nm %'):
        return True, None
    t = c.replace('$', '').replace(' ', '').replace('%', '').replace('pts', '').replace('bps', '')
    if re.fullmatch(r'\d{1,3}\.\d{3}\.\d', t):           # company typo: a period typed for the thousands comma (3.532.6)
        t = t.replace('.', ',', 1)
    if NUM.match(t) and re.search(r'\d', t):
        neg = t.startswith('(') or t.startswith('-')
        v = float(t.strip('()-').replace(',', '').replace('(', '').replace(')', ''))
        return True, -v if neg else v
    return False, None


def split_row(line):
    """-> (label, [values]) when the line is a data row, else None."""
    if ' | ' not in line:
        return None
    cells = [c for c in line.split(' | ')]
    lab = cells[0].strip()
    isnum0, _ = cell(lab)
    vals = []
    body = cells if isnum0 else cells[1:]
    for c in body:
        ok, v = cell(c)
        if not ok:
            if c.strip().lower() in ('margin', 'amount', '%'):
                continue
            return None
        vals.append(v)
    if not vals:
        return None
    if isnum0:                                          # a row whose caption cell is empty (e.g. the adjusted EPS row in 2019)
        lab = ''
    if re.fullmatch(r'(19|20)\d\d', cells[1].strip()) and all(re.fullmatch(r'(19|20)\d\d', c.strip()) for c in cells[1:]):
        return None                                     # a row of years is a header
    return lab, vals


HEADS = [
    ('is', re.compile(r'CONSOLIDATED STATEMENTS? OF\s+(INCOME|OPERATIONS)', re.I)),
    ('bs', re.compile(r'CONSOLIDATED BALANCE SHEETS?', re.I)),
    ('cf', re.compile(r'CONSOLIDATED STATEMENTS? OF\s+CASH FLOWS', re.I)),
    ('notes', re.compile(r'^Notes to Reconciliations', re.I)),
    ('rec', re.compile(r'^([A-H])\.\s*(\|\s*)?Reconciliation', re.I)),
    ('qa', re.compile(r'^(\d{1,2})\.\s*(\|\s*)?(Can|What|How|Why|Please|Could|Is |Are |Do|Did|Has|Have|Where|When|Provide)', re.I)),
]
PERIOD = re.compile(r'(three|six|nine|twelve)\s+months\s+ended', re.I)
PMAP = {'three': 'Q', 'six': 'YTD6', 'nine': 'YTD9', 'twelve': 'FY'}
YEARHDR = re.compile(r'\b(19|20)\d\d\b')


def parse(text):
    lines = [l.strip() for l in text.split('\n')]
    # join headings that h2t split over two lines
    tables, cur = [], None
    kind, title = 'other', ''
    period, head = None, []
    pending = []
    i = 0

    def start(k, t):
        nonlocal kind, title, period, head, cur
        kind, title, period, head, cur = k, t, None, [], None

    while i < len(lines):
        l = lines[i]
        j3 = ' '.join(lines[i:i + 3])
        j2 = ' '.join(lines[i:i + 2])
        hit = None
        for k, rx in HEADS:
            if k in ('is', 'bs', 'cf'):
                if len(l) < 90 and not split_row(l) and l[:1].isupper():
                    if rx.search(l) or (l.isupper() and rx.search(j2) and not rx.search(lines[i + 1] if i + 1 < len(lines) else '')) \
                            or (l.isupper() and rx.search(j3) and not rx.search(' '.join(lines[i + 1:i + 3]))):
                        hit = (k, rx.search(j3).group(0))
            elif rx.search(l):
                hit = (k, l[:400])
            if hit:
                break
        if hit:
            k, t = hit
            if k == 'rec':
                k = 'rec' + re.match(r'^([A-H])', l).group(1).upper()
                # the description of a reconciliation can run over several lines
                t = ' '.join(x for x in lines[i:i + 6] if ' | ' not in x or x is l)[:900]
            if k == 'qa':
                t = ' '.join(lines[i:i + 3])[:400]
            start(k, t)
            i += 1
            continue
        pm = PERIOD.search(l)
        row = split_row(l)
        if pm and not row:
            period = PMAP[pm.group(1).lower()]
            head = [l]; cur = None
            i += 1
            continue
        if row is None and cur is not None and cur['rows'] and l and not l.endswith(('.', ':')) and len(l) < 200 \
                and not re.fullmatch(r'\d{1,2}', l) and not l.isupper():
            # a caption wrapped over two or three table rows: the numbers are on the last one
            nx = [x for x in lines[i + 1:i + 3]]
            if nx and (split_row(nx[0]) or (len(nx) > 1 and nx[0] and not nx[0].endswith(('.', ':')) and len(nx[0]) < 200 and split_row(nx[1]))):
                pending.append(l)
                i += 1
                continue
        if row is None:
            if cur is None or not cur['rows']:
                head.append(l)
                head = head[-8:]
            elif l and not re.fullmatch(r'\d{1,2}', l) and not l.endswith(':'):
                # free text after a table: the next rows start a new table under the same heading
                if len(l) > 250 or l.lower().startswith(('(in millions', '(dollars')):
                    cur = None; head = [l]
            else:
                cur_lab = l
                if l.endswith(':') and cur is not None:
                    cur['rows'].append((l, []))
            i += 1
            continue
        if cur is None:
            cur = {'kind': kind, 'title': title, 'period': period, 'head': list(head), 'rows': []}
            tables.append(cur)
        if pending:
            row = (' '.join(pending + [row[0]]), row[1]); pending.clear()
        cur['rows'].append(row)
        i += 1
    for t in tables:
        hd = ' '.join(t['head'])
        labs = ' '.join(r[0] for r in t['rows'][:40]).lower()
        if t['kind'] in ('qa', 'other'):
            if 'total operating revenue' in labs and ('total international' in labs or 'international' in labs):
                t['kind'] = 'segrev'
            if 'total operating income' in labs and 'general corporate expense' in labs:
                t['kind'] = 'segoi' if t['kind'] != 'segrev' else 'segrev'
            if 'total depreciation and amortization' in labs:
                t['kind'] = 'segda'
        t['years'] = YEARHDR.findall(hd) and re.findall(r'\b(?:19|20)\d\d\b', hd) or []
    return tables


if __name__ == '__main__':
    import sys
    for t in parse(open(sys.argv[1]).read()):
        print('==', t['kind'], t['period'], '|', t['title'][:90], '|', ' / '.join(t['head'][-3:])[:150])
        for lab, v in t['rows']:
            print('   ', lab[:90], v)
