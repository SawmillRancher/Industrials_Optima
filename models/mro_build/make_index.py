"""Build the Melrose Industries PLC filings index (filings.json in $MRO_SRC, filings.csv here) from the FCA National Storage
Mechanism (NSM, https://data.fca.org.uk/#/nsm/nationalstoragemechanism), the UK's official store of regulated information.
Melrose is not an SEC registrant: EDGAR holds only ADR registrations (Form F-6, CIK 0001516535), the 2012 Elster and 2016 Nortek
tender-offer schedules (CIK 0001553042 / 0001516535; bidder financial statements "not applicable") and a 2018 Form D.
Indexed: Final Results, Half-year Financial Reports, Annual Financial Reports, trading statements / updates, capital markets
events, disposals, the Dowlais demerger documents and 'Transaction in Own Shares' notices (share price reference)."""
import json, os, csv, time, urllib.request
S = os.environ.get('MRO_SRC', '/tmp/mro_src'); os.makedirs(S, exist_ok=True)
UA = os.environ.get('NSM_UA', 'Industrials Optima research admin@industrialsoptima.com')
LEI = '213800RGNXXZY2M7TR85'
API = 'https://api.data.fca.org.uk/search?index=nsm-search'
BASE = 'https://data.fca.org.uk/artefacts/'
KEEP = ('Final Results', 'Half-year Financial Report', 'Annual Financial Report', 'Trading Statement', 'Interim Management Statement',
        'Strategy/Company/ Operations Update', 'Disposal', 'Acquisition', 'Dividend Declaration', 'AGM Statement', 'Capital Reorganisation')
MISC = ('capital markets', 'trading update', 'buy-back', 'buyback', 'demerger', 'return of capital', 'investor event', 'gtf',
        'reduction of capital', 'transaction in own shares; miscellaneous')
START = '2017-01-01'

def page(frm, size=200):
    body = {"from": frm, "size": size, "sort": "submitted_date", "keyword": None, "sortorder": "desc",
            "criteriaObj": {"criteria": [{"name": "company_lei", "value": ["Melrose Industries PLC", LEI, "disclose_org", "related_org"]},
                                         {"name": "latest_flag", "value": "Y"}], "dateCriteria": []}}
    r = urllib.request.Request(API, data=json.dumps(body).encode(), headers={'User-Agent': UA, 'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(r, timeout=60))

raw, frm = [], 0
while True:
    d = page(frm); h = d['hits']['hits']
    if not h: break
    raw += [x['_source'] for x in h]; frm += len(h); time.sleep(0.4)
    if frm >= d['hits']['total']['value']: break
json.dump(raw, open(os.path.join(S, 'nsm_all.json'), 'w'))

out, seen = [], set()
for x in sorted(raw, key=lambda x: x['submitted_date']):
    if x['submitted_date'] < START or x['disclosure_id'] in seen: continue
    t, hl = x['type'], x['headline'].strip()
    own = t == 'Transaction in Own Shares'
    if not (t in KEEP or own or (t in ('Miscellaneous', 'Statement re') and any(k in hl.lower() for k in MISC))): continue
    seen.add(x['disclosure_id'])
    out.append(dict(date=x['submitted_date'][:10], published=x['publication_date'], type=t, headline=hl, source=x['source'],
                    format=x['document_format'], id=x['disclosure_id'], link=x['download_link'], url=BASE + x['download_link'],
                    fetch=not own))
# only the latest 'Transaction in Own Shares' notices are downloaded (share-price reference)
for o in [o for o in out if o['type'] == 'Transaction in Own Shares'][-12:]: o['fetch'] = True
json.dump(out, open(os.path.join(S, 'filings.json'), 'w'), indent=1)
here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, 'filings.csv'), 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['filing_date', 'type', 'headline', 'nsm_source', 'format', 'disclosure_id', 'url'])
    for o in out:
        if o['fetch']: w.writerow([o['date'], o['type'], o['headline'], o['source'], o['format'], o['id'], o['url']])
print(len(out), 'indexed;', sum(o['fetch'] for o in out), 'to fetch')
