"""Download the indexed Melrose documents from the FCA National Storage Mechanism into $MRO_SRC/docs and convert them to text
($MRO_SRC/txt): RNS announcements (HTML) with h2t.py, annual reports (PDF) with `pdftotext -layout`. Run make_index.py first.
Raw documents stay outside the repository."""
import json, subprocess, os, time
from h2t import html_to_text
S = os.environ.get('MRO_SRC', '/tmp/mro_src')
UA = os.environ.get('NSM_UA', 'Industrials Optima research admin@industrialsoptima.com')
for d in ('docs', 'txt'): os.makedirs(os.path.join(S, d), exist_ok=True)

def ok(p): return os.path.exists(p) and os.path.getsize(p) > 1500

for o in json.load(open(os.path.join(S, 'filings.json'))):
    if not o['fetch'] or o['format'] == 'Tagged': continue          # ESEF zips duplicate the PDF annual report
    ext = o['link'].rsplit('.', 1)[-1].lower()
    base = f"{o['date']}_{o['type'].replace('/', '-').replace(' ', '_')}_{o['id'][:12]}"
    p = os.path.join(S, 'docs', base + '.' + ext)
    for k in range(5):
        if ok(p): break
        subprocess.run(['curl', '-sS', '-L', '-m', '300', '-A', UA, o['url'], '-o', p]); time.sleep(0.3 * 2 ** k)
    t = os.path.join(S, 'txt', base + '.txt')
    if os.path.exists(t) or not ok(p): continue
    if ext in ('html', 'htm'): open(t, 'w').write(html_to_text(open(p, 'rb').read()))
    elif ext == 'pdf': subprocess.run(['pdftotext', '-layout', p, t])
print('done')
