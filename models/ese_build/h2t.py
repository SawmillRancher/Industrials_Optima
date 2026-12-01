"""EDGAR HTML -> text: one line per table row, cells joined by ' | ' (whitespace inside a cell collapsed; empty / '$' / ')' /
'%' cells dropped). Quirks: a dropped ')' means '(25,433' is negative; '-' / '—' is zero."""
import re, sys, warnings
from bs4 import BeautifulSoup
warnings.filterwarnings('ignore')

def html_to_text(html):
    s = BeautifulSoup(html, 'lxml')
    for t in s(['script', 'style']): t.decompose()
    for tr in s.find_all('tr'):
        cells = [re.sub(r'\s+', ' ', c.get_text(' ', strip=True).replace('\xa0', ' ')).strip() for c in tr.find_all(['td', 'th'])]
        cells = [c for c in cells if c not in ('', '$', ')', '%', ')%', '$ (', '(')]
        tr.replace_with('\n' + ' | '.join(cells) + '\n')
    return re.sub(r'\n\s*\n+', '\n', s.get_text('\n').replace('\xa0', ' '))

if __name__ == '__main__':
    print(html_to_text(open(sys.argv[1], 'rb').read()))
