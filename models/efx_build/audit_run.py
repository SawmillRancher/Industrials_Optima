"""Verification pass (playbook Phase 9A): Tier 1 (workbook = data = ledger), Tier 2 comparison of the blind re-extraction with the
ledger's source values, Tier 3 recomputation of derived cells. Writes audit/tier_results.json, which make_ledger.py reads.

  python3 audit_run.py --pass N --answers DIR [--key DIR/key.json]

DIR/answers/<accession>.json are the verifiers' files ({id: {value, printed, note}}); they are produced outside the kit by agents that
see only the task files written by `make_ledger.py --tasks DIR`. Results per source value are kept in audit/tier2_results.csv.
"""
import csv, json, os, sys, glob
import openpyxl
import normalize, make_ledger

BASE = os.path.dirname(os.path.abspath(__file__)); AUD = os.path.join(BASE, 'audit')


def close(a, b, tol=5e-7):
    return a is not None and b is not None and abs(a - b) <= max(tol, 1e-9 * max(abs(a), abs(b)))


def recompute(prov, v, PROV, DATA):
    """True when the derived value follows from its stated filing figures"""
    s1 = [s.get('val') for s in prov.get('srcs') or []]
    s2 = [s.get('val') for s in prov.get('srcs2') or []]
    nested = []
    cands = []
    if prov.get('parts'):
        vals = [DATA[p]['x'][k] for p, k in prov['parts']]
        cands += [vals[0] - sum(vals[1:]), sum(vals)]
    if not nested and all(isinstance(x, (int, float)) for x in s1 + s2) and (s1 or s2):
        cands += [sum(s1) - sum(s2), sum(s1) + sum(s2), -(sum(s1) + sum(s2))]
        if len(s1) >= 2: cands += [s1[0] - sum(s1[1:])]
    return any(close(c, v) for c in cands), cands


def main(argv):
    N = int(argv[argv.index('--pass') + 1])
    adir = argv[argv.index('--answers') + 1] if '--answers' in argv else None
    DATA = normalize.run(); PROV = normalize.PROV
    only = set(json.load(open(argv[argv.index('--only') + 1]))) if '--only' in argv else None   # ids re-read in this pass
    H = json.load(open(os.path.join(AUD, '_hist_cells.json')))
    tr_path = os.path.join(AUD, 'tier_results.json')
    TR = json.load(open(tr_path)) if os.path.exists(tr_path) else {}
    TR.setdefault('tier2', {}); TR.setdefault('exceptions', {}); TR.setdefault('notes', {}); TR.setdefault('manual_derived', {})
    ws = openpyxl.load_workbook(os.path.join(BASE, '..', 'EFX_Model.xlsx'))['Model']
    # ---- Tier 1
    t1, bad1 = {}, []
    for sheet, cell, per, key, v in H:
        w = ws[cell].value; d = DATA[per]['x'].get(key)
        ok = isinstance(w, (int, float)) and close(w, v) and close(d, v)
        t1[cell] = 'ok' if ok else 'mismatch'
        if not ok: bad1.append((cell, per, key, w, d, v))
    # ---- Tier 3 (derived cells)
    bad3, n3 = [], 0
    for sheet, cell, per, key, v in H:
        prov = PROV[per][key]
        if prov['kind'] != 'derived': continue
        n3 += 1
        ok, c = recompute(prov, v, PROV, DATA)
        if not ok and cell not in TR['manual_derived']:
            bad3.append((cell, per, key, v, [round(x, 4) for x in c][:4], prov['derivation'][:110]))
    # ---- Tier 2
    out2, bad2, nchk = [], [], 0
    if adir:
        key = json.load(open(os.path.join(adir, 'key.json')))
        ans = {}
        for f in glob.glob(os.path.join(adir, 'answers', '*.json')):
            try: ans.update(json.load(open(f)))
            except Exception as e: print('unreadable answer file', f, e)
        for i, k in key.items():
            a = ans.get(i)
            if a is None or (only and i not in only): continue
            nchk += 1
            av = a.get('value') if isinstance(a, dict) else a
            ok = isinstance(av, (int, float)) and close(float(av), k['val'], 5e-4)
            if not ok and i in TR.get('resolved', {}):
                ok = True
            prev = TR['tier2'].get(i, {})
            TR['tier2'][i] = dict(res='ok' if ok else 'mismatch', **{'pass': N}, verifier=av, ledger=k['val'], first=prev.get('first', 'ok' if ok else 'mismatch'))
            if not ok:
                bad2.append(dict(id=i, acc=k['acc'], table=k['table'][:60], label=k['label'][:70], idx=k['idx'], occ=k.get('occ'), ledger=k['val'], verifier=av,
                                 printed=(a.get('printed') or '')[:160] if isinstance(a, dict) else '', note=(a.get('note') or '')[:200] if isinstance(a, dict) else '', cells=k['cells'][:4]))
        missing = [i for i in key if i not in TR['tier2']]
        with open(os.path.join(AUD, 'tier2_results.csv'), 'w', newline='') as f:
            w = csv.writer(f); w.writerow(['source_id', 'accession', 'table', 'line', 'value_column', 'occurrence', 'ledger_value', 'verifier_value', 'result', 'pass', 'cells'])
            for i, k in key.items():
                r = TR['tier2'].get(i, {})
                w.writerow([i, k['acc'], k['table'], k['label'].strip(), k['idx'] + 1, k.get('occ') or '', k['val'], r.get('verifier', ''), r.get('res', 'not checked'), r.get('pass', ''), ' '.join(k['cells'])])
        print(f'Tier 2: {nchk} source values compared this run; {len(bad2)} differ; {len(missing)} not yet answered')
        json.dump(bad2, open(os.path.join(adir, f'mismatch_pass{N}.json'), 'w'), indent=1)
    TR['tier1'] = t1; TR['pass'] = N
    TR.setdefault('log', {})[str(N)] = dict(cells=len(H), tier1_bad=len(bad1), tier3_derived=n3, tier3_bad=len(bad3), tier2_checked=nchk, tier2_bad=len(bad2))
    json.dump(TR, open(tr_path, 'w'))
    print(f'Tier 1: {len(H)} cells; {len(bad1)} mismatches'); [print('  ', b) for b in bad1[:20]]
    print(f'Tier 3: {n3} derived cells recomputed; {len(bad3)} do not follow from their stated figures'); [print('  ', b) for b in bad3[:60]]


if __name__ == '__main__':
    main(sys.argv[1:])
