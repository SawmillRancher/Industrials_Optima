"""EDGAR XBRL company facts (us-gaap, Hexcel Corporation, CIK 717605) -> values by calendar period.
value(concept, year, q, kind): kind 'Q' (three months ending quarter q), 'YTD' (year to date to quarter q), 'I' (instant at
quarter-q end). pick='first' = as originally filed (10-K / 10-Q only)."""
import json, os, datetime as dt
S = os.environ.get('HXL_SRC', '/tmp/hxl_src')
CIK = '717605'
_F = None
USED = ['CommonStockDividendsPerShareDeclared', 'CommonStockDividendsPerShareCashPaid', 'ShareBasedCompensation', 'DeferredIncomeTaxExpenseBenefit',
        'Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'SalesRevenueNet', 'NetIncomeLoss', 'Assets', 'EarningsPerShareDiluted',
        'OperatingIncomeLoss', 'NetCashProvidedByUsedInOperatingActivities', 'Goodwill', 'InterestExpense']
SUBSET = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', '_xbrl.json')
QEND = {1: (3, 31), 2: (6, 30), 3: (9, 30), 4: (12, 31)}

def facts():
    global _F
    raw = os.path.join(S, f'cf_{CIK}.json')
    if _F is None and os.path.exists(SUBSET) and not os.path.exists(raw): _F = json.load(open(SUBSET))
    if _F is None:
        _F = {}
        for k, v in json.load(open(raw))['facts'].get('us-gaap', {}).items():
            for u, fs in v['units'].items(): _F.setdefault(k, []).extend(fs)
    return _F

def dump_subset():
    keep = ('start', 'end', 'val', 'filed', 'form')
    out = {k: [{a: f[a] for a in keep if a in f} for f in facts().get(k, []) if f.get('form') in ('10-K', '10-Q')] for k in USED}
    json.dump(out, open(SUBSET, 'w'), separators=(',', ':'))

def value(concept, year, q, kind='Q', pick='first'):
    end = dt.date(year, *QEND[q]); best = None
    for f in facts().get(concept, []):
        if f.get('form') not in ('10-K', '10-Q'): continue
        if f['end'] != end.isoformat(): continue
        if kind == 'I':
            if 'start' in f: continue
        else:
            if 'start' not in f: continue
            d = (end - dt.date.fromisoformat(f['start'])).days
            want = 91 if kind == 'Q' else 91.3 * q
            if abs(d - want) > 12: continue
        if best is None or (f['filed'] < best[0] if pick == 'first' else f['filed'] > best[0]): best = (f['filed'], f['val'])
    if best is None: return None
    v = best[1]
    return v / 1e6 if abs(v) > 5000 else v
