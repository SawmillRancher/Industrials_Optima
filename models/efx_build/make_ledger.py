"""Source ledger for the verification loop (playbook Phase 9A).

  python3 make_ledger.py            write audit/source_ledger.csv from audit/_hist_cells.json (written by build.py), the provenance
                                    kept by normalize.py and the tier results in audit/tier_results.json
  python3 make_ledger.py --tasks D  also write the blind Tier-2 task files (one per filing, no values) and the answer key into D
                                    (a directory outside the kit; verifiers get the task files only)

One ledger row per hard-coded historical cell on the Model tab. A cell read straight from a filing carries the filing and the
locator (table, line label as printed, column). A derived cell carries the arithmetic and the filing figures it uses; each of those
figures is a "source value" with its own id, and Tier 2 re-reads every source value from the filing.
"""
import csv, hashlib, json, os, sys
import openpyxl
import normalize

BASE = os.path.dirname(os.path.abspath(__file__))
AUD = os.path.join(BASE, 'audit')
FIELDS = ['cell', 'period', 'label', 'value', 'source_type', 'accession', 'url', 'locator', 'derivation', 'tier1', 'tier2', 'pass', 'status', 'note']


def leaves(prov, PROV, seen=None):
    """all filing figures behind a provenance record (derived records are walked recursively)"""
    seen = seen or set()
    if not prov:
        return []
    if prov.get('kind') == 'src':
        return [prov]
    out = []
    for k in ('srcs', 'srcs2'):
        for s in prov.get(k) or []:
            out += leaves(s, PROV, seen)
    for per, key in prov.get('parts') or []:
        if (per, key) not in seen:
            seen.add((per, key))
            out += leaves(PROV[per][key], PROV, seen)
    return out


def sid(s):
    raw = '|'.join(str(s.get(k, '')) for k in ('acc', 'table', 'label', 'col', 'idx', 'occ'))
    return hashlib.sha1(raw.encode()).hexdigest()[:10]


def locator(s):
    occ = f' (occurrence {s["occ"]} of that caption in the table)' if s.get('occ') else ''
    return f'{s["table"]}; line "{s["label"].strip()}"{occ}; column: {s["col"]}'


def main(argv):
    normalize.run()
    PROV = normalize.PROV
    H = json.load(open(os.path.join(AUD, '_hist_cells.json')))
    tr_path = os.path.join(AUD, 'tier_results.json')
    TR = json.load(open(tr_path)) if os.path.exists(tr_path) else {}
    t2 = TR.get('tier2', {})            # sid -> {'res': ok|mismatch, 'pass': n}
    t1 = TR.get('tier1', {})            # cell -> ok|mismatch
    cellnote = TR.get('notes', {})      # cell -> note
    exc = TR.get('exceptions', {})      # cell -> reason
    wb = openpyxl.load_workbook(os.path.join(BASE, '..', 'EFX_Model.xlsx'))
    ws = wb['Model']
    rows, SRC = [], {}
    for sheet, cell, per, key, v in H:
        assert sheet == 'Model', sheet
        col = ''.join(ch for ch in cell if ch.isalpha()); r = int(cell[len(col):])
        prov = PROV[per][key]
        ls = leaves(prov, PROV)
        for s in ls:
            e = SRC.setdefault(sid(s), dict(s=s, cells=[]))
            e['cells'].append(cell)
        res = [t2.get(sid(s), {}) for s in ls]
        if not ls:
            tier2, ps = 'n/a', TR.get('pass', '')
        elif all(x.get('res') == 'ok' for x in res):
            tier2, ps = 'ok', max(x['pass'] for x in res)
        elif any(x.get('res') == 'mismatch' for x in res):
            tier2, ps = 'mismatch', max(x.get('pass', 0) for x in res)
        else:
            tier2, ps = '', ''
        row = dict(cell=cell, period=str(ws[f'{col}6'].value), label=str(ws[f'B{r}'].value or '').strip(), value=repr(round(v, 6)) if isinstance(v, float) else v,
                   tier1=t1.get(cell, ''), tier2=tier2, note=cellnote.get(cell, ''))
        row['pass'] = TR.get('pass', ps) if tier2 in ('ok', 'n/a') and t1.get(cell) == 'ok' else ps
        if prov['kind'] == 'src':
            row.update(source_type=prov['form'], accession=prov['acc'], url=prov['url'], locator=locator(prov), derivation='')
            pv = prov.get('val')
            if isinstance(pv, (int, float)) and abs(pv - v) > 1e-9:
                how = 'sign reversed to the model convention' if abs(pv + v) < 1e-9 else 'percentage stored as a fraction' if abs(pv / 100 - v) < 1e-9 else 'rescaled to the model unit'
                row['note'] = (row['note'] + '; ' if row['note'] else '') + f'printed {pv:,.6g}; {how}'
            if prov.get('note'):
                row['note'] = (row['note'] + '; ' if row['note'] else '') + prov['note']
        else:
            fig = '; '.join(sorted({f'{s["form"]} {s["acc"]} {s["table"][:60]} "{s["label"].strip()[:60]}"' + (f' = {s["val"]:,.6g}' if isinstance(s.get('val'), (int, float)) else '') for s in ls}))
            row.update(source_type='derived', accession='', url='', locator='', derivation=prov['derivation'] + (' || filing figures: ' + fig if fig else ''))
        if cell in exc:
            row['status'] = 'exception'; row['note'] = exc[cell]
        else:
            row['status'] = 'verified' if row['tier1'] == 'ok' and tier2 in ('ok', 'n/a') else 'open'
        rows.append(row)
    with open(os.path.join(AUD, 'source_ledger.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, FIELDS); w.writeheader(); w.writerows(rows)
    from collections import Counter
    print(len(rows), 'ledger rows;', len(SRC), 'source values;', dict(Counter(r['source_type'] for r in rows)), dict(Counter(r['status'] for r in rows)))
    if '--tasks' in argv:
        out = argv[argv.index('--tasks') + 1]
        os.makedirs(os.path.join(out, 'tasks'), exist_ok=True)
        key, byf = {}, {}
        for i, e in SRC.items():
            s = e['s']
            key[i] = dict(val=s.get('val'), acc=s['acc'], cells=e['cells'], form=s['form'], url=s['url'], table=s['table'], label=s['label'], col=s['col'], idx=s['idx'], occ=s.get('occ'))
            byf.setdefault(s['acc'], dict(form=s['form'], url=s['url'], filed=s['filed'], items=[]))['items'].append(
                dict(id=i, table=s['table'], line=s['label'].strip(), occurrence=s.get('occ') or '', column=s['col'], value_column_number=s['idx'] + 1))
        for acc, d in byf.items():
            d['items'].sort(key=lambda x: (x['table'], x['column']))
            json.dump(d, open(os.path.join(out, 'tasks', acc + '.json'), 'w'), indent=1)
        json.dump(key, open(os.path.join(out, 'key.json'), 'w'))
        print(len(byf), 'task files')
    return SRC


if __name__ == '__main__':
    main(sys.argv[1:])
