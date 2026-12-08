"""Tier 4: compare every release statement (income statement, balance sheet, cash flow) with the same statement in the 10-Q / 10-K.

Where a filing statement differs from the release on any line, the filing wins: the filing table is written into the period record
(table-level 'src' = the 10-Q / 10-K, 'replaced' = the lines that differ) and normalize.py reads it instead of the release table.
Run after extract.py: EFX_SRC=<dir> python3 filing_check.py   (writes data/_filing_overrides.json and patches data/<period>.json)
"""
import json, os, re, glob
from parse_release import parse
from extract import classify, qend, colname, rows as rowsof

S = os.environ.get('EFX_SRC', '/tmp/efx_src')
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data')


def norm(l):
    l = re.sub(r'\(\d\)|\*+', '', l.lower())
    l = re.sub(r'[^a-z ]', ' ', l)
    return re.sub(r'\s+', ' ', l).strip()[:60]


def statements(text):
    """-> {'is': {period: table}, 'bs': table, 'cf': table} primary statements only (the long ones)."""
    out = {'is': {}, 'bs': None, 'cf': None}
    for t in parse(text):
        k = classify(t)
        labs = [r[0].lower() for r in t['rows']]
        if k == 'is' and len(t['rows']) >= 18 and t['period'] not in out['is']:
            out['is'][t['period']] = t
        elif k == 'bs' and len(t['rows']) >= 30 and out['bs'] is None and any(l.startswith('cash and cash equivalents') for l in labs):
            out['bs'] = t
        elif k == 'cf' and len(t['rows']) >= 25 and out['cf'] is None and any(l.startswith('capital expenditures') for l in labs):
            out['cf'] = t
    return out


def cut_cf(t):
    """the 10-K parser runs on into the equity statement: stop at the end-of-period cash line."""
    for i, r in enumerate(t['rows']):
        if re.match(r'cash and cash equivalents, end', r[0], re.I):
            t['rows'] = t['rows'][:i + 1]; break
    return t


def diff(rel_rows, fil_rows, ncol=1):
    """compare column 0 (.. ncol) on labels present in both; -> [(label, release, filing)]"""
    d = []
    used = {}
    fr = {}
    for r in fil_rows:
        if len(r) > 1:
            fr.setdefault(norm(r[0]), []).append(r)
    for r in rel_rows:
        if re.match(r'(basic earnings )?per (common )?share|basic earnings per', r[0], re.I):
            break                                       # per-share blocks repeat captions; EPS is tied through net income and XBRL
        if len(r) < 2: continue
        k = norm(r[0]); n = used.get(k, 0); used[k] = n + 1
        if k in fr and n < len(fr[k]):
            f = fr[k][n]
            a, b = r[1], f[1]
            if a is None or b is None: continue
            if abs(a - b) > 0.051 and abs(abs(a) - abs(b)) > 0.051:
                d.append((r[0], a, b))
    return d


def main():
    fl = json.load(open(os.path.join(S, 'filings.json')))
    ovr, ncmp = {}, 0
    for o in sorted(fl, key=lambda o: o['date']):
        if o['form'] not in ('10-K', '10-Q'):
            continue
        p = os.path.join(S, 'txt', f"{o['date']}_{o['form']}_{o['acc']}_{o['primary'].rsplit('.', 1)[0]}.txt")
        if not os.path.exists(p):
            continue
        st = statements(open(p).read())
        yr = int(o['date'][:4])
        n = o['acc'].replace('-', '')
        src = dict(form=o['form'], acc=o['acc'], filed=o['date'], doc=o['primary'], url=f"https://www.sec.gov/Archives/edgar/data/33185/{n}/{o['primary']}")
        if o['form'] == '10-K':
            targets = [(str(yr - 1), 'is', st['is'].get('FY')), (str(yr - 1), 'bs', st['bs']), (f'Q4-{str(yr - 1)[2:]}', 'bs', st['bs']),
                       (str(yr - 1), 'cf', st['cf'])]
        else:
            ist = st['is'].get('Q')
            q, y = qend(ist['head']) if ist else (None, None)
            if q is None:
                m = int(o['date'][5:7]); q = {4: 1, 5: 1, 7: 2, 8: 2, 10: 3, 11: 3}.get(m); y = yr
            per = f'Q{q}-{str(yr)[2:]}'
            targets = [(per, 'is', ist), (per, 'bs', st['bs']), (per, 'cf', st['cf'])]
        for per, k, t in targets:
            f = os.path.join(OUT, per + '.json')
            if t is None or not os.path.exists(f):
                if os.path.exists(f): print('no', k, 'found in', o['form'], o['date'], 'for', per)
                continue
            rec = json.load(open(f))
            rt = rec['tables'].get(k)
            if not rt or rt.get('src'):
                continue
            if k == 'cf': cut_cf(t)
            fr = rowsof(t)
            d = diff(rt['rows'], fr)
            ncmp += sum(1 for r in rt['rows'] if len(r) > 1)
            if d:
                new = dict(col=colname(t), title=t['title'][:300], rows=fr, src=src, replaced=[[l, a, b] for l, a, b in d],
                           release=dict(acc=rec['acc'], url=rec['url']))
                if k == 'cf': new['months'] = rt.get('months')
                rec['tables'][k] = new
                json.dump(rec, open(f, 'w'), indent=0, ensure_ascii=False)
                ovr.setdefault(per, {})[k] = dict(src=src, lines=[[l, a, b] for l, a, b in d])
    json.dump(ovr, open(os.path.join(OUT, '_filing_overrides.json'), 'w'), indent=1, ensure_ascii=False)
    print(ncmp, 'release lines compared with the 10-Q / 10-K;', len(ovr), 'periods with a statement replaced by the filing')
    for per, d in ovr.items():
        for k, v in d.items():
            print(per, k, v['src']['form'], v['src']['filed'], '|', '; '.join(f'{l[:38]}: {a} -> {b}' for l, a, b in v['lines'][:6]), '...' if len(v['lines']) > 6 else '')


if __name__ == '__main__':
    main()
