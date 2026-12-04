"""RNS / NSM HTML -> text: one line per table row, cells joined by ' | ' (empty / currency-sign / ')' / '%' cells dropped).
<style> / <script> blocks are removed by regex first: the RNS documents carry Word CSS that makes lxml swallow the body."""
import re, sys, warnings
from bs4 import BeautifulSoup
warnings.filterwarnings('ignore')
DROP = ('', '$', ')', '%', ')%', '£', '€', '£m', )

def html_to_text(html):
    if isinstance(html, bytes): html = html.decode('utf-8', 'replace')
    html = re.sub(r'(?is)<(script|style)\b.*?</\1\s*>', '', html)
    s = BeautifulSoup(html, 'lxml')
    for tr in s.find_all('tr'):
        cells = [re.sub(r'\s+', ' ', c.get_text(' ', strip=True)) for c in tr.find_all(['td', 'th'])]
        cells = [c for c in cells if c not in DROP[:5]]
        tr.replace_with(' | '.join(cells) + '\n')
    t = s.get_text('\n').replace('\xa0', ' ')
    t = re.sub(r'[ \t]+', ' ', t)
    return re.sub(r'\n\s*\n+', '\n', t)

if __name__ == '__main__':
    print(html_to_text(open(sys.argv[1], 'rb').read()))
