"""Build the ESCO Technologies SEC filings index (filings.json in $ESE_SRC, filings.csv here) from the EDGAR submissions JSON
(ESCO Technologies Inc., CIK 866706; ESCO Electronics Corp before Feb-2000). Indexed from Oct-2005 (fiscal 2006): 10-K, 10-Q,
8-K Item 2.02 earnings releases (Ex. 99.1) and the deal / financing / restructuring / guidance 8-Ks (Items 1.01, 2.01, 2.03, 2.05,
7.01, 8.01). EDGAR requests carry a User-Agent and are throttled below 5 per second."""
import json, subprocess, os, time, csv
S = os.environ.get('ESE_SRC', '/tmp/ese_src'); os.makedirs(os.path.join(S, 'docs'), exist_ok=True)
UA = os.environ.get('SEC_UA', 'Industrials Optima research admin@industrialsoptima.com')
CIK = '866706'
ITEMS = ('2.02', '1.01', '2.01', '2.03', '2.05', '7.01', '8.01')
START = '2005-10-01'

def sub_files():
    p = os.path.join(S, f'sub_{CIK}.json')
    if not os.path.exists(p):
        subprocess.run(['curl', '-sS', '-A', UA, f'https://data.sec.gov/submissions/CIK{int(CIK):010d}.json', '-o', p], check=True)
    d = json.load(open(p)); yield d['filings']['recent']
    for f in d['filings'].get('files', []):
        q = os.path.join(S, f['name'])
        if not os.path.exists(q):
            subprocess.run(['curl', '-sS', '-A', UA, f'https://data.sec.gov/submissions/{f["name"]}', '-o', q], check=True)
        yield json.load(open(q))

def main():
    out = []
    for r in sub_files():
        for i in range(len(r['form'])):
            f, d = r['form'][i], r['filingDate'][i]
            if d < START: continue
            if f not in ('10-K', '10-Q', '8-K', '10-K/A', '10-Q/A', '8-K/A'): continue
            if f.startswith('8-K') and not any(it in r['items'][i] for it in ITEMS): continue
            acc = r['accessionNumber'][i]; n = acc.replace('-', '')
            p = os.path.join(S, 'docs', acc + '.idx.json')
            for k in range(6):
                if os.path.exists(p) and open(p, 'rb').read(1) == b'{': break
                subprocess.run(['curl', '-sS', '-A', UA, f'https://www.sec.gov/Archives/edgar/data/{CIK}/{n}/index.json', '-o', p]); time.sleep(0.25 * 2 ** k)
            items = [x['name'] for x in json.load(open(p))['directory']['item']]
            out.append(dict(cik=CIK, date=d, form=f, acc=acc, primary=r['primaryDocument'][i], items=r['items'][i], report=r['reportDate'][i],
                            files=[x for x in items if x.lower().endswith(('.htm', '.html', '.txt')) and not x.startswith('R')
                                   and 'index' not in x and not x.startswith(acc)]))
            time.sleep(0.22)
    out.sort(key=lambda o: o['date'])
    json.dump(out, open(os.path.join(S, 'filings.json'), 'w'), indent=1)
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, 'filings.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['filing_date', 'form', 'period', 'accession', 'items', 'primary_document', 'exhibits', 'url'])
        for o in out:
            ex = ';'.join(x for x in o['files'] if x != o['primary'])
            w.writerow([o['date'], o['form'], o['report'], o['acc'], o['items'], o['primary'], ex,
                        f"https://www.sec.gov/Archives/edgar/data/{CIK}/{o['acc'].replace('-', '')}/{o['primary']}"])
    print(len(out), 'filings')

if __name__ == '__main__':
    main()
