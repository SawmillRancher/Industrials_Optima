"""EDGAR HTML -> text: one line per table row, cells joined by ' | ' (empty / '$' / ')' / '%' cells dropped).

<img> tags are removed first: with the logo image in place lxml truncates some releases (Q2-21, Q1-25, Q2-26) after the first
table row. Check that every converted release still contains its statement headings."""
import re, sys, warnings
from bs4 import BeautifulSoup
warnings.filterwarnings('ignore')

def html_to_text(html):
    if isinstance(html, str): html = html.encode('utf-8')
    html = re.sub(rb'<img[^>]*>', b'', html, flags=re.S | re.I)
    s = BeautifulSoup(html, 'lxml')
    for t in s(['script', 'style']): t.decompose()
    for tr in s.find_all('tr'):
        cells = [re.sub(r'\s+', ' ', c.get_text(' ', strip=True)) for c in tr.find_all(['td', 'th'])]      # labels can wrap inside a cell
        cells = [c for c in cells if c not in ('', '$', ')', '%', ')%')]
        tr.replace_with(' | '.join(cells) + '\n')
    return re.sub(r'\n\s*\n+', '\n', s.get_text('\n'))

if __name__ == '__main__':
    print(html_to_text(open(sys.argv[1], 'rb').read()))
