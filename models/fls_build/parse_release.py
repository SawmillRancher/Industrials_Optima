"""Flowserve earnings releases (Form 8-K Item 2.02, Ex. 99.1) -> non-GAAP reconciliations.

Two layouts: (A) Q2-2017 to Q1-2023: columns "As Reported | Realignment | Other Items | As Adjusted" (adjusted = reported -
realignment - other items); (B) from Q2-2023: rows "Reported / item rows / Adjusted" over columns Gross Profit, SG&A, Operating
Income, Other Income (Expense), Net, Provision for Income Taxes, Net Earnings, Effective Tax Rate, Diluted EPS (adjusted =
reported + items). Each table is keyed by (months, year, quarter-end): e.g. (3, 2026, 3) = Q3-26, (9, 2026, 3) = 9M-26.
Amounts are returned in USD millions; item add-backs are signed by their effect on adjusted operating income (+ = cost added back)."""
import re, os, glob
from statements import num
import xbrl
S = xbrl.S
MON = {'March': 1, 'June': 2, 'September': 3, 'December': 4}
NMON = {'Three': 3, 'Six': 6, 'Nine': 9, 'Twelve': 12, 'Year': 12}
PER = re.compile(r'(Three|Six|Nine|Twelve) Months Ended (March|June|September|December) 3[01], (\d{4})|(Year) Ended (December) 31, (\d{4})')

def period(s):
    m = PER.search(s)
    if not m: return None
    if m.group(1): return (NMON[m.group(1)], int(m.group(3)), MON[m.group(2)])
    return (12, int(m.group(6)), 4)

def cells(line):
    cs = [c.strip() for c in line.split('|')]
    lab = cs[0]
    vals = []
    for c in cs[1:]:
        if re.match(r'^\(?[a-z0-9]\)?(\([a-z0-9]\))*$', c) and not re.match(r'^\d+$', c): continue      # footnote markers (3), (a)
        if re.match(r'^\(\d\)$', c): continue
        c2 = c.replace('%', '')
        v = 0.0 if c2 in ('-', '—', '–') else num(c2)
        if v is None: continue
        vals.append(v)
    return lab, vals

def lines(path):
    return [re.sub(r'[ \t]+', ' ', l.replace('\xa0', ' ')).strip() for l in open(path, encoding='utf-8', errors='ignore').read().split('\n') if l.strip()]

def cat(label):
    l = label.lower()
    if 'realignment' in l: return 'realign'
    if 'asbestos' in l: return 'disc'
    if 'termination' in l: return 'disc'
    if 'acquisition' in l or 'merger' in l or 'divestiture' in l: return 'acq'
    if 'amortization' in l or 'purchase accounting' in l or 'step-up' in l: return 'amort'
    if 'below-the-line' in l: return 'btl'
    if 'tax' in l: return 'taxitem'
    return 'disc'

def parse(path):
    L = lines(path)
    out = {}
    # ---------------- layout A
    for i, l in enumerate(L):
        if 'As Reported' in l and 'As Adjusted' in l:
            per = None
            for j in range(i, max(0, i - 4), -1):
                per = period(L[j])
                if per: break
            if not per: continue
            t = {'layout': 'A', 'items': {}, 'labels': []}
            for k in range(i + 1, min(len(L), i + 30)):
                lab, v = cells(L[k])
                if L[k].startswith('(a) Reported') or L[k].startswith('Notes'): break
                if len(v) < 4: continue
                v = v[:4] if len(v) == 4 else [v[0], v[1], v[2], v[-1]]
                if lab.startswith('Gross profit'): t['rep_gp'], t['adj_gp'] = v[0] / 1e3, v[3] / 1e3
                elif lab.startswith('Operating income') and 'percentage' not in lab:
                    t['rep_oi'], t['adj_oi'] = v[0] / 1e3, v[3] / 1e3
                    t['items']['realign'] = -v[1] / 1e3; t['items']['disc'] = -v[2] / 1e3
                elif lab.startswith('Interest and other') or lab.startswith('Other income') or lab.startswith('Other (expense)') or lab.startswith('Other expense'):
                    t.setdefault('rep_below', 0.0); t.setdefault('adj_below', 0.0)
                    t['rep_below'] += v[0] / 1e3; t['adj_below'] += v[3] / 1e3
                elif lab.startswith('Interest expense') or lab.startswith('Interest income'):
                    t.setdefault('rep_below', 0.0); t.setdefault('adj_below', 0.0)
                    t['rep_below'] += v[0] / 1e3; t['adj_below'] += v[3] / 1e3
                elif lab.startswith('Provision for') or lab.startswith('(Provision') or lab.startswith('Benefit') or lab.startswith('(Benefit'):
                    t['rep_tax'], t['adj_tax'] = -v[0] / 1e3, -v[3] / 1e3
                elif lab.startswith('Net') and 'attributable to Flowserve' in lab and 'per share' not in lab:
                    t['rep_ni'], t['adj_ni'] = v[0] / 1e3, v[3] / 1e3
                elif lab == 'Diluted': t['rep_eps'], t['adj_eps'] = v[0], v[3]
                elif lab.startswith('Diluted number'): t['adj_sh'] = v[3] / 1e3
            notes = []
            for k in range(i + 1, min(len(L), i + 45)):
                if re.match(r'^\(\d\)', L[k]) and '|' not in L[k][:3] or re.match(r'^\(\d\) \|', L[k]):
                    notes.append(re.sub(r'\s+', ' ', L[k].replace('|', '')))
                if k > i + 5 and ('RECONCILIATION' in L[k] or 'SEGMENT' in L[k]): break
            t['labels'] = notes
            if 'adj_oi' in t: out.setdefault(per, t)
    # ---------------- layout B (consolidated tables have a tax / EPS column; segment tables do not)
    seg_tabs = {}
    cur_seg = None
    for i, l in enumerate(L):
        u = l.upper()
        if u.startswith('FLOWSERVE PUMP') and '|' not in l: cur_seg = 'FPD'
        elif u.startswith('FLOW CONTROL DIVISION') and '|' not in l: cur_seg = 'FCD'
        if not l.startswith('Reported |'): continue
        hdr, per = None, None
        for j in range(i - 1, max(0, i - 5), -1):
            if 'Gross Profit' in L[j] or 'Gross  Profit' in L[j]:
                hdr = ' '.join(L[j:i]); per = period(L[j]) or period(L[j - 1]) or period(L[j - 2]); break
        if not hdr or not per: continue
        cols = [c.strip() for c in hdr.split('|')]
        cols = [c for c in cols if not PER.search(c) and c and not c.startswith('(Amounts')]
        lab, rv = cells(l)
        if len(rv) != len(cols): continue
        def col(name):
            for n, c in enumerate(cols):
                if c.lower().startswith(name): return n
            for n, c in enumerate(cols):
                if name in c.lower(): return n
            return None
        c_oi, c_oth, c_tax, c_ni, c_eps, c_gp = col('operating income'), col('other income'), col('income taxes'), col('net earnings (loss)'), col('diluted eps'), col('gross profit')
        if c_ni is None: c_ni = col('net earnings')
        t = {'layout': 'B', 'items': {}, 'labels': [], 'btl': 0.0}
        if c_oi is None or (c_eps is not None and (c_tax is None or c_ni is None)): continue
        t['rep_oi'] = rv[c_oi] / 1e3
        if c_gp is not None: t['rep_gp'] = rv[c_gp] / 1e3
        consolidated = c_eps is not None
        if consolidated:
            t['rep_ni'], t['rep_eps'], t['rep_tax'] = rv[c_ni] / 1e3, rv[c_eps], rv[c_tax] / 1e3
        k = i + 1
        while k < len(L) and k < i + 22:
            row = L[k]
            # labels may wrap on to a second line
            if '|' not in row and k + 1 < len(L) and '|' in L[k + 1] and not L[k + 1].startswith(('Reported', 'Adjusted')):
                row = row + ' ' + L[k + 1]; k += 1
            lab, v = cells(row)
            if lab.startswith('Adjusted') and 'percent' not in lab:
                if len(v) == len(cols):
                    t['adj_oi'] = v[c_oi] / 1e3
                    if c_gp is not None: t['adj_gp'] = v[c_gp] / 1e3
                    if consolidated:
                        t['adj_ni'], t['adj_eps'], t['adj_tax'] = v[c_ni] / 1e3, v[c_eps], v[c_tax] / 1e3
                        if c_oth is not None: t['adj_oth'] = v[c_oth] / 1e3; t['rep_oth'] = rv[c_oth] / 1e3
                break
            if 'percent' in lab or lab.startswith('Note'):
                k += 1; continue
            if len(v) == len(cols):
                c = cat(lab)
                if abs(v[c_oi]) > 0:
                    cc = c if c in ('realign', 'acq', 'amort') else 'disc'
                    t['items'][cc] = t['items'].get(cc, 0.0) + v[c_oi] / 1e3
                if consolidated and c_oth is not None and abs(v[c_oth]) > 0: t['btl'] += v[c_oth] / 1e3
                t['labels'].append(re.sub(r'\s*\(\w\)', '', lab).strip() + f' {v[c_oi] / 1e3:+.1f}' + (f' / other income {v[c_oth] / 1e3:+.1f}' if consolidated and c_oth is not None and abs(v[c_oth]) > 0 else ''))
            k += 1
        if 'adj_oi' not in t: continue
        if consolidated: out.setdefault(per, t)
        else:
            lst = seg_tabs.setdefault(per, [])
            if all(abs(x['rep_oi'] - t['rep_oi']) > 1e-9 for x in lst): lst.append(t)
    # segment tables: two per period (Flowserve Pumps Division, then Flow Control Division; FPD is always the larger segment)
    for per, lst in seg_tabs.items():
        if len(lst) != 2 or per not in out: continue
        a, b = sorted(lst, key=lambda x: -x['rep_gp'])
        out[per]['seg_adj'] = {'FPD': a['adj_oi'], 'FCD': b['adj_oi']}; out[per]['seg_rep'] = {'FPD': a['rep_oi'], 'FCD': b['rep_oi']}
        out[per]['seg_items'] = {'FPD': a['items'], 'FCD': b['items']}
    # ---------------- layout A segment adjusted operating income (segment results table: quarter / year-to-date per segment)
    keyfig = {}
    for i, l in enumerate(L):
        if l.startswith('Adjusted Operating Income'):
            lab, v = cells(l)
            keyfig['seg_adj_row'] = v
        if re.match(r'^Backlog \|', l):
            lab, v = cells(l); keyfig.setdefault('backlog_rows', []).append(v)
        if re.match(r'^(Original Equipment Bookings|Aftermarket Bookings|Total Bookings) \|', l):
            lab, v = cells(l); keyfig[lab] = v
        if re.match(r'^(Organic Sales|Organic Bookings)', l):
            lab, v = cells(l); keyfig[lab.split(' 4')[0].strip()] = v
        if re.match(r'^(Acquisitions?/Divestitures? Impact|Foreign Exchange Impact|Acquisition Impact)', l):
            lab, v = cells(l); keyfig.setdefault(lab, []).append(v)
    out['_key'] = keyfig
    return out

def releases():
    fs = sorted(glob.glob(os.path.join(S, 'txt', '*_8-K_*.txt')))
    return [f for f in fs if re.search(r'ex99_?1|dex991', f) and os.path.basename(f)[:10] >= '2017-07-01']

if __name__ == '__main__':
    for f in releases():
        r = parse(f)
        ks = sorted(k for k in r if k != '_key')
        if not ks: continue
        print(os.path.basename(f)[:10], [(k, r[k].get('layout'), round(r[k].get('adj_oi', 0), 1), r[k].get('adj_eps'), r[k].get('seg_adj')) for k in ks])
        print('    key', {k: v for k, v in r['_key'].items()})
