"""Download the ESCO source documents (10-K / 10-Q primary documents; Ex. 99 exhibits and cover documents of the indexed 8-Ks)
into $ESE_SRC/docs, convert them to text ($ESE_SRC/txt) with h2t.py, and download the XBRL company facts ($ESE_SRC/cf_866706.json).
Run make_index.py first. EDGAR requests carry a User-Agent and are throttled below 5 per second."""
import json, subprocess, os, re, time
from h2t import html_to_text
S = os.environ.get('ESE_SRC', '/tmp/ese_src')
UA = os.environ.get('SEC_UA', 'Industrials Optima research admin@industrialsoptima.com')
CIK = '866706'
os.makedirs(os.path.join(S, 'txt'), exist_ok=True)

def ok(p): return os.path.exists(p) and os.path.getsize(p) > 1500 and b'Request Rate Threshold' not in open(p, 'rb').read(5000)

def main():
    cf = os.path.join(S, f'cf_{CIK}.json')
    if not ok(cf):
        subprocess.run(['curl', '-sS', '-A', UA, f'https://data.sec.gov/api/xbrl/companyfacts/CIK{int(CIK):010d}.json', '-o', cf], check=True)
    for o in json.load(open(os.path.join(S, 'filings.json'))):
        n = o['acc'].replace('-', '')
        if o['form'].startswith(('10-K', '10-Q')):     # primary document + Ex. 13 (annual report with the financial statements, FY2005-FY2013)
            want = [o['primary']] + [x for x in o['files'] if re.search(r'ex-?v?13|dex13', x.lower())]
        else:      # 8-K cover document + exhibits other than agreements / charters / plans (Ex. 2, 3, 4, 10)
            want = [o['primary']] + [x for x in o['files'] if x != o['primary'] and not re.search(r'ex-?(10|2|3|4)[-_.w\d]|credit|agreement|plan', x.lower())]
        for w in want:
            base = f"{o['date']}_{o['form'].replace('/', '')}_{o['acc']}_{w}"
            p = os.path.join(S, 'docs', base)
            for k in range(6):
                if ok(p): break
                subprocess.run(['curl', '-sS', '-A', UA, f"https://www.sec.gov/Archives/edgar/data/{CIK}/{n}/{w}", '-o', p]); time.sleep(0.22 * 2 ** k)
            t = os.path.join(S, 'txt', base.rsplit('.', 1)[0] + '.txt')
            if not os.path.exists(t) and os.path.exists(p):
                raw = open(p, 'rb').read()
                if w.lower().endswith('.txt') and b'<table' not in raw.lower()[:200000] and b'<html' not in raw.lower()[:5000]:
                    open(t, 'w').write(raw.decode('latin-1'))
                else:
                    open(t, 'w').write(html_to_text(raw))
            time.sleep(0.12)

if __name__ == '__main__':
    main()
