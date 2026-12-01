"""EDGAR XBRL company facts (us-gaap, Flowserve Corporation, CIK 30625) -> values by calendar-year period.

Durations: 'Q' (~3 months), 'H' (6), '9M' (9), 'FY' (12); instants at period end. pick='first' returns the value as originally
filed (earliest 10-K / 10-Q that carries the fact), pick='last' the latest (restated) value. Facts tagged 0 for a concept that is
reported under another tag in the same filing (e.g. `Revenues`) are skipped with skip0=True. Values are returned in USD millions
(shares in millions, per-share data unchanged)."""
import json, os, datetime as dt
S = os.environ.get('FLS_SRC', '/tmp/fls_src')
CIK = '30625'
_F = None
SUBSET = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', '_xbrl.json')
FORMS = ('10-K', '10-Q', '10-K/A', '10-Q/A')
QEND = {1: '03-31', 2: '06-30', 3: '09-30', 4: '12-31'}

def facts():
    global _F
    if _F is None:
        raw = os.path.join(S, f'cf_{CIK}.json')
        if os.path.exists(raw):
            _F = {}
            d = json.load(open(raw))['facts'].get('us-gaap', {})
            for k, v in d.items():
                for u, fs in v['units'].items():
                    _F.setdefault(k, []).extend(f for f in fs if f.get('form') in FORMS)
        else:
            _F = json.load(open(SUBSET))
    return _F

def dump_subset(used):
    """write the concepts used by the model to data/_xbrl.json so the extraction re-runs without the raw company-facts download."""
    keep = ('start', 'end', 'val', 'filed', 'form', 'accn')
    out = {k: [{a: f[a] for a in keep if a in f} for f in facts().get(k, [])] for k in sorted(used)}
    json.dump(out, open(SUBSET, 'w'), separators=(',', ':'))

def dur(f):
    if 'start' not in f: return 'I'
    d = (dt.date.fromisoformat(f['end']) - dt.date.fromisoformat(f['start'])).days
    return 'Q' if d < 100 else 'H' if d < 190 else '9M' if d < 280 else 'FY' if d < 380 else None

USED = set()
def value(concept, year, kind, q=None, pick='first', skip0=False, forms=None, exact=True, window=None):
    """kind: 'FY' | 'Q' (discrete 3 months of quarter q) | 'YTD' (q: 1->Q, 2->H, 3->9M, 4->FY) | 'I' (instant at quarter q end).
    exact=True drops the rounded quarterly figures of the 10-K "quarterly financial data" note (values rounded to $0.1m) unless
    nothing else exists. Returns (value, filed, form, accession) or None."""
    USED.add(concept)
    want = {'FY': 'FY', 'Q': 'Q', 'I': 'I'}.get(kind) or {1: 'Q', 2: 'H', 3: '9M', 4: 'FY'}[q]
    qq = 4 if kind == 'FY' else q
    end = f'{year}-{QEND[qq]}'
    cands = []
    for f in facts().get(concept, []):
        if forms and f['form'] not in forms: continue
        if window and not (window[0] <= f['filed'] <= window[1]): continue
        if f['end'] != end or dur(f) != want: continue
        if want != 'I' and want != 'Q' and f['start'][5:] != '01-01': continue
        if skip0 and f['val'] == 0: continue
        cands.append(f)
    if not cands: return None
    if exact and want == 'Q':
        ex = [f for f in cands if not (abs(f['val']) >= 1e6 and f['val'] % 100000 == 0)]
        cands = ex or cands
    cands.sort(key=lambda f: f['filed'], reverse=(pick == 'last'))
    f = cands[0]
    return f['val'], f['filed'], f['form'], f.get('accn')

def first_of(concepts, *a, **k):
    """value of the first concept that has one; with pick='first' (default) the earliest-filed fact across all listed concepts."""
    vals = [v for v in (value(c, *a, **k) for c in concepts) if v is not None]
    if not vals: return None
    if k.get('pick', 'first') == 'first': vals.sort(key=lambda v: v[1])
    return vals[0]
