"""Map the extracted Equifax release tables (data/<period>.json) to flat model keys: DATA[period]['x'][key] (USD m; costs
positive; two-sided items signed by their effect on income; cash flow as presented), with the provenance of every value in
PROV[period][key] so the source ledger is generated from it.

Basis policy
  - Income statement, balance sheet, cash flow, adjusted measures: as originally reported in each period's earnings release
    (8-K Item 2.02, Ex. 99.1). Annual columns come from the fourth-quarter release's twelve-month tables.
  - Segments (hybrid recast, applied to a year only when every quarter of it was re-presented):
      2006            <- prior-year column of the FY2007 release (2007 structure: USCIS / International / NAPS / NACS)
      2007 - 2013     as originally reported (USCIS, International, TALX / Workforce Solutions, NAPS, NACS)
      2014            prior-year columns of the 2015 releases. Q1-Q3 are on the Q1-15 structure (commercial folded into USIS and
                      International; UK consumer-direct moved to Personal Solutions); Q4-14 and FY2014 come from the Q4-15 release
                      and are on the Global Consumer Solutions structure of Q4-15, like 2015-2019. The company never re-presented
                      Q1-Q3 2014 on the GCS structure, so the 2014 quarters do not sum to FY2014 by segment (USIS +19.0,
                      International +10.0, GCS -29.0; operating income USIS +5.5, International +3.0): documented check exceptions
      2015            prior-year columns of the 2016 releases (GCS structure; segment adjusted EBITDA first published in 2016)
      2016 - 2019     as originally reported (USIS, International, Workforce Solutions, Global Consumer Solutions)
      2020 - 2021     three-segment structure (GCS folded into USIS and International in Q4-21): segment revenue, operating
                      income and adjusted EBITDA from the re-presented quarterly history in the Q4-21 release (Q&A 4);
                      revenue lines for Q4-20, FY2020 and 2021 from the prior-year columns of the Q4-21 and 2022 releases;
                      Q1-Q3 2020 revenue lines stay as originally reported (the difference is the "outside the lines" row)
      2024            Online Information Solutions incl. Mortgage Solutions <- prior-year columns of the 2025 releases
    The originally reported figures of re-presented periods are kept under *_orig keys (legacy memo rows).
  - Discontinued operations: 2009 and 2012 are taken from the prior-year columns of the FY2010 and FY2013 releases (income
    statement, segments, adjusted EPS), i.e. re-presented for the businesses sold in 2010 (Direct Marketing Services, APPRO) and
    in 2013 (Equifax Settlement Services, talent management), so that 2010 and 2013 growth is like for like. 2006-2008 and
    2010-2011 are as originally reported and include those businesses (series breaks 2008/2009 and 2011/2012). Balance sheet
    and cash flow are always as originally reported.
  - Release v. filing: every release statement is compared with the 10-Q / 10-K (filing_check.py). Where they differ the filing
    statement replaces the release table (Q3-13: purchase-accounting amortization added in the 10-Q; FY2016 cash flow; FY2023
    balance sheet and cash flow). Q3-13 adjusted net income then starts from the prior-year column of the Q3-14 release.
  - Pension accounting change (Q4-20, mark-to-market): Q1-Q3 2020 other income, income taxes, net income, diluted EPS, adjusted
    net income, adjusted EPS and adjusted EBITDA are the "(revised)" figures of the Q4-20 release (Q&A table), so that the four
    quarters sum to FY2020 as reported; the previously reported figures are kept under *_orig. 2018 and 2019 are not recast.
  - Cash flow: releases give year-to-date statements; discrete quarters are derived (Q2 = 6M - Q1, Q3 = 9M - 6M, Q4 = FY - 9M).
"""
import json, glob, os, re

BASE = os.path.dirname(os.path.abspath(__file__))
DATA, PROV, LOG, REC = {}, {}, [], {}
MAN = json.load(open(os.path.join(BASE, 'manual_items.json'))) if os.path.exists(os.path.join(BASE, 'manual_items.json')) else {}
Y0, YQ0, YC, QLAST = 2006, 2013, 2026, 3


def qk(y, q): return f'Q{q}-{str(y)[2:]}'
def fyq(p): return (int(p), None) if p.isdigit() else (2000 + int(p[-2:]), int(p[1]))
def periods():
    out = [str(y) for y in range(Y0, YC)]
    for y in range(YQ0, YC + 1):
        out += [qk(y, q) for q in (1, 2, 3, 4) if not (y == YC and q > QLAST)]
    return out


def load():
    for f in glob.glob(os.path.join(BASE, 'data', '*.json')):
        k = os.path.basename(f)[:-5]
        if not k.startswith('_'):
            REC[k] = json.load(open(f))
            for kind, t in REC[k]['tables'].items():
                if isinstance(t, dict) and t.get('src'):
                    OVR[(k, TABLE_NAMES[kind])] = t['src']


OVR = {}                                                # (period, table name) -> 10-Q / 10-K source of a table that replaced the release table


def src(p, table, label, col, idx, val=None, occ=None):
    d = _src(p, table, label, col, idx)
    if val is not None: d['val'] = val
    if occ: d['occ'] = occ
    return d


def _src(p, table, label, col, idx):
    r = REC[p]
    o = OVR.get((p, table))
    if o:
        return dict(kind='src', form=o['form'], acc=o['acc'], url=o['url'], filed=o['filed'], rec=p, table=table, label=label, col=col, idx=idx,
                    note=f"{o['form']} figure: the statement in the {o['form']} differs from the earnings release, and the filing wins")
    return dict(kind='src', form=r['form'], acc=r['acc'], url=r['url'], filed=r['filed'], rec=p, table=table, label=label,
                col=col, idx=idx)


def put(p, k, v, prov):
    if v is None:
        return
    DATA.setdefault(p, {}).setdefault('x', {})[k] = round(v, 6) if isinstance(v, float) else v
    if prov and 'val' not in prov and isinstance(v, (int, float)):
        prov['val'] = v
    PROV.setdefault(p, {})[k] = prov


def get(p, k): return (DATA.get(p, {}).get('x') or {}).get(k)


def derived(text, parts=()):
    """parts: [(period, key)] whose provenance the derivation uses."""
    return dict(kind='derived', derivation=text, parts=list(parts))


TABLE_NAMES = {'is': 'Consolidated Statements of Income', 'bs': 'Consolidated Balance Sheets', 'cf': 'Consolidated Statements of Cash Flows',
               'segrev': 'Q&A: operating revenue by operating segment', 'segoi': 'Q&A: operating income by operating segment',
               'segda': 'Q&A: depreciation and amortization by segment', 'recA': 'Reconciliation A: net income to adjusted net income / adjusted EPS',
               'recB': 'Reconciliation B: net income to adjusted EBITDA', 'recC': 'Reconciliation C: segment operating income to adjusted EBITDA',
               'recast': 'Q&A: impact of the GCS integration on operating segment performance (re-presented quarterly history)'}


class T:
    """one extracted table of one record; rows [label, v0, v1, ...]"""
    def __init__(self, p, kind, tab=None, sub=None):
        self.p, self.kind = p, kind
        t = tab if tab is not None else REC[p]['tables'].get(kind)
        self.t = t
        self.rows = t['rows'] if t else []
        self.col = (t or {}).get('col', '')
        self.name = TABLE_NAMES.get(kind, kind) + (f' ({sub})' if sub else '')
        self.used = set()

    def find(self, rx, nth=0, start=0, stop=None):
        n = 0
        for i, r in enumerate(self.rows[start:stop], start):
            if re.search(rx, r[0].strip(), re.I):
                if n == nth:
                    return i
                n += 1
        return None

    def occ(self, i):
        lab = self.rows[i][0].strip()
        same = [j for j, r in enumerate(self.rows) if r[0].strip() == lab]
        return f'{same.index(i) + 1} of {len(same)}' if len(same) > 1 else None

    def val(self, i, c=0):
        r = self.rows[i]
        return r[1 + c] if len(r) > 1 + c else None

    def take(self, p_out, key, rx, c=0, sign=1, nth=0, start=0, stop=None, colnote=None, scale=1.0):
        i = self.find(rx, nth, start, stop)
        if i is None:
            return None
        v = self.val(i, c)
        if v is None:
            return None
        self.used.add(i)
        cn = colnote or ('current-period column' if c == 0 else f'column {c + 1}')
        put(p_out, key, sign * v * scale, src(self.p, self.name, self.rows[i][0], f'{self.col} [{cn}]', c, val=v, occ=self.occ(i)))
        return sign * v


# ---------------------------------------------------------------------------------------------- income statement
IS_FROM_PY = {'2009': '2010', '2012': '2013'}


def do_is(p):
    sp = IS_FROM_PY.get(p, p)                           # 2009, 2012: re-presented for discontinued operations in the next release
    c = 0 if sp == p else 1
    t = T(sp, 'is')
    tk = lambda *a, **k: t.take(*a, c=c, colnote='current-period column' if c == 0 else 'prior-year column (re-presented for discontinued operations)', **k)
    if not t.rows:
        LOG.append(f'{p}: no income statement'); return
    eb = t.find(r'^basic earnings per')
    ed = t.find(r'^diluted earnings per')
    end = eb if eb is not None else len(t.rows)
    tk(p, 'rev', r'^operating revenue', stop=end)
    tk(p, 'cos', r'^cost of services', stop=end)
    tk(p, 'sga', r'^selling, general', stop=end)
    tk(p, 'da', r'^depreciation and amortization', stop=end)
    tk(p, 'opex_rep', r'^total operating expenses', stop=end)
    tk(p, 'oi_rep', r'^operating (\(loss\) )?income', stop=end)
    tk(p, 'int', r'^interest expense', sign=-1, stop=end)
    tk(p, 'oth', r'^other (\(?(income|expense|loss)\)?[ ,/]*)+net', stop=end)
    tk(p, 'mi_pre', r'^minority interests', sign=-1, stop=end)
    tk(p, 'pretax_rep', r'income.*before income taxes', stop=end)
    tk(p, 'tax', r'(provision|benefit).*for income taxes', sign=-1, stop=end)
    tk(p, 'disc', r'^discontinued operations, net of tax', stop=end)
    tk(p, 'cni_rep', r'^consolidated net (\(loss\) )?income( \(loss\))?$', stop=end)
    tk(p, 'nci', r'^less:.*attributable to noncontrolling', sign=-1, stop=end)
    if tk(p, 'ni_rep', r'^net (\(loss\) )?income( \(loss\))? attributable to equifax', stop=end) is None:
        tk(p, 'ni_rep', r'^net income$', stop=end)
    if get(p, 'mi_pre') is not None:                    # 2006-2008 presentation: minority interests deducted before tax
        put(p, 'nci', get(p, 'mi_pre'), PROV[p]['mi_pre'])
    # per share
    if eb is not None and ed is not None:
        if len(t.rows[eb]) > 1 + c:                         # value on the heading row itself (2006-2008, 2015-16)
            tk(p, 'eps_basic', r'^basic earnings per', start=eb)
        else:
            tk(p, 'eps_basic', r'^net (\(loss\) )?income', start=eb, stop=ed)
        if len(t.rows[ed]) > 1 + c:
            tk(p, 'eps', r'^diluted earnings per', start=ed)
        else:
            tk(p, 'eps', r'^net (\(loss\) )?income', start=ed)
            tk(p, 'eps_cont', r'^income from continuing operations', start=ed)
        tk(p, 'sh_basic', r'weighted-average shares.*basic|used in computing basic', start=eb)
        tk(p, 'sh_dil', r'weighted-average shares.*diluted|used in computing diluted', start=eb)
    tk(p, 'dps', r'^dividends per')
    x = DATA[p]['x']
    for k in ('rev', 'cos', 'sga', 'da', 'oi_rep', 'int', 'tax', 'ni_rep', 'eps', 'sh_dil'):
        if k not in x:
            LOG.append(f'{p}: income statement line missing: {k}')


# ---------------------------------------------------------------------------------------------- balance sheet
BS_MAP = [('bs_cash', r'^cash and cash equivalents'), ('bs_ar', r'^trade accounts receivable'), ('bs_prepaid', r'^prepaid expenses'),
          ('bs_oca', r'^other current assets'), ('bs_tca_rep', r'^total current assets'), ('bs_ppe', r'^total property and equipment, net'),
          ('bs_gw', r'^goodwill$'), ('bs_indef', r'^indefinite-lived intangible'), ('bs_pia', r'^purchased intangible assets'),
          ('bs_gwi', r'^goodwill and other intangibles'), ('bs_ppa', r'^prepaid pension asset'), ('bs_oa', r'^other assets, net'),
          ('bs_ta_rep', r'^total assets'),
          ('bs_std', r'^short-term debt and current maturities'), ('bs_ap', r'^accounts payable'), ('bs_accr', r'^accrued expenses'),
          ('bs_sal', r'^accrued salaries'), ('bs_defrev', r'^deferred revenue'), ('bs_ocl', r'^other current liabilities'),
          ('bs_tcl_rep', r'^total current liabilities'), ('bs_ltd', r'^long-term debt'), ('bs_dtl', r'^deferred income tax liabilities'),
          ('bs_pen', r'^long-term pension'), ('bs_oltl', r'^other long-term liabilities'), ('bs_cap', r'^capital lease obligation'),
          ('bs_tl_rep', r'^total liabilities$'), ('bs_rnci', r'^(commitments and contingencies.*)?redeemable noncontrolling interests$'),
          ('bs_eq', r'^total (equifax )?shareholders\s?[’\']\s?equity'), ('bs_nci', r'^noncontrolling interests'),
          ('bs_teq_rep', r'^total (shareholders[’\'] )?equity$'), ('bs_tle_rep', r'^total liabilities(,| and).*equity')]


def do_bs(p):
    t = T(p, 'bs')
    if not t.rows:
        LOG.append(f'{p}: no balance sheet'); return
    for k, rx in BS_MAP:
        t.take(p, k, rx, colnote='period-end column')
    x = DATA[p]['x']
    # Equifax shareholders' equity: the first "Total ... shareholders' equity" row; from Q4-17 a second row gives total equity
    i1 = t.find(r'^total (equifax )?shareholders\s?[’\']\s?equity')
    i2 = t.find(r'^total (equifax )?shareholders\s?[’\']\s?equity', nth=1)
    if i2 is not None and 'bs_teq_rep' not in x:
        put(p, 'bs_teq_rep', t.val(i2), src(p, t.name, t.rows[i2][0], f'{t.col} [period-end column]', 0))
    if 'bs_teq_rep' not in x and 'bs_eq' in x and 'bs_nci' not in x:
        put(p, 'bs_teq_rep', x['bs_eq'], PROV[p]['bs_eq'])
    for r in t.rows:
        m = re.search(r'Outstanding shares\s*[-–]\s*([\d.]+)', r[0])
        if m:
            put(p, 'sh_out', float(m.group(1)), src(p, t.name, r[0], f'{t.col} [share count printed in the common stock caption, period end]', 0))
    for k in ('bs_cash', 'bs_ar', 'bs_ta_rep', 'bs_tl_rep', 'bs_eq', 'bs_tle_rep', 'bs_ltd', 'bs_std'):
        if k not in x:
            LOG.append(f'{p}: balance sheet line missing: {k}')


# ---------------------------------------------------------------------------------------------- cash flow (year to date)
CF_MAP = [('cni', r'^(consolidated )?net (\(loss\) )?income( \(loss\))?$', 1), ('da', r'^depreciation and amortization', 1),
          ('sbc', r'^stock-based compensation', 1), ('deftax', r'^deferred income taxes', 1), ('ar', r'^accounts receivable', 1),
          ('cfo', r'^cash (provided by|\(?used in\)?|provided by \(used in\)|\(used in\) provided by) operating activities|^cash.*operating activities', 1),
          ('capex', r'^capital expenditures', 1), ('acq', r'^acquisitions, net of cash', 1),
          ('cfi', r'^cash.*investing activities', 1),
          ('std', r'^net short-term', 1), ('ltd_rep', r'^payments on long-term debt', 1),
          ('tsy', r'^treasury stock purchases', 1), ('div', r'^dividends paid( to equifax shareholders)?$', 1),
          ('opt', r'^proceeds from exercise of stock options', 1), ('cff', r'^cash.*financing activities', 1),
          ('fx', r'^effect of foreign currency', 1), ('beg', r'^cash and cash equivalents, beginning', 1),
          ('end', r'^cash and cash equivalents, end', 1)]
CF_FLOW = ['cni', 'da', 'sbc', 'deftax', 'ar', 'cfo', 'capex', 'acq', 'cfi', 'std', 'ltd_iss', 'ltd_rep', 'rev', 'tsy', 'div', 'opt', 'cff', 'fx']
YTD = {}


def do_cf_ytd(p):
    t = T(p, 'cf')
    if not t.rows:
        LOG.append(f'{p}: no cash flow statement'); return
    months = t.t.get('months')
    fy, q = fyq(p)
    want = 12 if q is None else 3 * q
    if months != want:
        LOG.append(f'{p}: cash-flow period {months} months, expected {want}')
    y = YTD.setdefault(p, {})
    for k, rx, _ in CF_MAP:
        i = t.find(rx)
        if i is not None:
            y[k] = (t.val(i), src(p, t.name, t.rows[i][0], f'{t.col} [{months} months, current-period column]', 0, val=t.val(i), occ=t.occ(i)))
    # long-term debt proceeds: one or two captions; long-term revolver (2006-2011)
    for k, rx in (('ltd_iss', r'^(proceeds from issuance of|borrowings on) long-term debt'), ('rev', r'under long-term revolving credit')):
        i = t.find(rx)
        if i is not None:
            y[k] = (t.val(i), src(p, t.name, t.rows[i][0], f'{t.col} [{months} months, current-period column]', 0, val=t.val(i), occ=t.occ(i)))
    for k in ('cni', 'da', 'cfo', 'capex', 'cfi', 'cff', 'beg', 'end'):
        if k not in y:
            LOG.append(f'{p}: cash-flow line missing: {k}')


def do_cf(p):
    fy, q = fyq(p)
    y = YTD.get(p)
    if not y:
        return
    if q in (None, 1):
        for k, (v, pr) in y.items():
            put(p, 'cf_' + k, v, pr)
    else:
        prev = qk(fy, q - 1) if q > 1 else None
        if q == 4:
            cur = YTD.get(str(fy)); curp = str(fy)       # FY statement (same release)
        else:
            cur, curp = y, p
        py = YTD.get(prev)
        if not cur or not py:
            LOG.append(f'{p}: cannot derive discrete cash flow'); return
        for k in CF_FLOW:
            if k not in cur and k not in py:
                continue
            a = cur[k][0] if k in cur else 0.0
            b = py[k][0] if k in py else 0.0
            put(p, 'cf_' + k, a - b, dict(kind='derived', derivation=f'{3 * q if q < 4 else 12} months less {3 * (q - 1)} months, year to date '
                                           f'({a:,.1f} − {b:,.1f}); a caption absent in one statement is taken as nil',
                                           srcs=[cur[k][1]] if k in cur else [], srcs2=[py[k][1]] if k in py else []))
        put(p, 'cf_end', y['end'][0], y['end'][1]) if 'end' in y else None
        if 'end' in py:
            put(p, 'cf_beg', py['end'][0], py['end'][1])


# ---------------------------------------------------------------------------------------------- segments
SEG_REV = [('ws_ver', r'^(verification services|the work number)\*{0,2}$'), ('ws_emp', r'^(employer services|tax and talent management services)\*{0,2}$'),
           ('ws', r'^total (talx( workforce solutions)?|workforce solutions)\*{0,2}$|^talx$'),
           ('us_ois', r'^online (consumer )?information solutions( \(\d\))?$'), ('us_mtg', r'^mortgage solutions$'),
           ('us_fms', r'^(consumer )?financial marketing services( \(adjusted\))?$|^credit marketing services$'),
           ('us_dms', r'^direct marketing services$'),
           ('us', r'^total u\.s\. (consumer )?information solutions( \(adjusted\))?$|^u\.s\. consumer information solutions$'),
           ('in_eur', r'^europe$'), ('in_lat', r'^latin america$'), ('in_can', r'^canada( consumer)?$'), ('in_apac', r'^asia pacific$'),
           ('in', r'^total international$|^international$'),
           ('gcs', r'^global consumer solutions$|^(north america )?personal solutions$'), ('nacs', r'^north america commercial solutions$'),
           ('tot', r'^total( adjusted)?( operating)? revenue$|^total$')]
SEG_OI = [('ws', r'^(talx( workforce solutions)?|workforce solutions)\*{0,2}$'), ('us', r'^u\.s\. (consumer )?information solutions'),
          ('in', r'^international$'), ('gcs', r'^global consumer solutions$|^(north america )?personal solutions$'),
          ('nacs', r'^north america commercial solutions$'), ('corp', r'^general corporate expense'), ('tot', r'^total')]
COLKEY = [('ws', r'workforce'), ('us', r'u\.s\. information'), ('in', r'international'), ('gcs', r'global consumer'), ('corp', r'general corporate'),
          ('tot', r'^total')]
SEGS = ['ws', 'us', 'in', 'gcs', 'nacs']
REV_FROM_PY = {'2006': '2007', '2009': '2010', '2012': '2013'}
for _y in (2014, 2015, 2021, 2024):
    for _q in (1, 2, 3, 4):
        REV_FROM_PY[qk(_y, _q)] = qk(_y + 1, _q)
    REV_FROM_PY[str(_y)] = str(_y + 1)
REV_FROM_PY['Q4-20'] = 'Q4-21'; REV_FROM_PY['2020'] = '2021'
RECAST_Q = [qk(y, q) for y in (2020, 2021) for q in (1, 2, 3, 4)] + ['2020', '2021']


def seg_rev_from(p_out, p_src, c, suffix='', only=None):
    t = T(p_src, 'segrev')
    if not t.rows:
        return False
    basis = t.t.get('basis', 'gaap')
    cn = 'current-period column' if c == 0 else 'prior-year column'
    if c == 1 and re.search(r'% of', t.col):            # 2006-2012 layout: value, % of revenue, prior year, % of revenue
        c = 2
    for k, rx in SEG_REV:
        if only and k not in only:
            continue
        t.take(p_out, f'sr_{k}{suffix}', rx, c=c, colnote=cn + ('' if basis == 'gaap' else f'; table basis: {basis}'))
    return True


def do_segrev(p):
    own = T(p, 'segrev')
    srcp = REV_FROM_PY.get(p)
    if srcp and srcp in REC:
        seg_rev_from(p, srcp, 1)
        seg_rev_from(p, p, 0, suffix='_orig')
    else:
        seg_rev_from(p, p, 0)
    x = DATA[p]['x']
    # adjusted-revenue tables (Q4-13 / FY2013): GAAP = adjusted + collection of certain reserved 2012 billings (reconciliations B / C)
    adj = MAN.get('segrev_adjusted', {}).get(p)
    if adj and own.t and own.t.get('basis') == 'adjusted':
        for k in ('us_fms', 'us', 'tot'):
            v0 = x[f'sr_{k}']
            pr = PROV[p][f'sr_{k}']
            put(p, f'sr_{k}', v0 + adj['amount'], dict(kind='derived', derivation=f"adjusted revenue {v0:,.1f} + {adj['amount']:,.1f} "
                                                        f"({adj['label']}; {adj['locator']})", srcs=[pr],
                                                        srcs2=[src(p, 'Reconciliation B: revenue and operating income to adjusted revenue and operating income, excluding the collection of certain reserved billings',
                                                                   'Collection of certain reserved 2012 billings (1)',
                                                                   ('Twelve' if p.isdigit() else 'Three') + ' Months Ended December 31, 2013 | 2012 | $ Change | % Change [current-period column; first of the two rows with this caption, in the revenue block]',
                                                                   0, val=-adj['amount'], occ='1 of 2')]))
    # local-currency and organic growth of total revenue (whole percentages as printed)
    if own.rows:
        i = own.find(r'^total( adjusted)?( operating)? revenue$|^total$')
        if i is not None and own.t.get('basis') == 'gaap':
            pc = own.rows[i][4:]
            npct = own.t.get('npct', 0)
            if pc:
                put(p, 'g_rep', pc[0] / 100, src(p, own.name, own.rows[i][0], f'{own.col} [% Change]', 3, val=pc[0]))
            if len(pc) >= 2 and npct >= 2:
                put(p, 'g_lc', pc[1] / 100, src(p, own.name, own.rows[i][0], f'{own.col} [Local Currency % Change]', 4, val=pc[1]))
            if len(pc) >= 3 and npct >= 3:
                put(p, 'g_org', pc[2] / 100, src(p, own.name, own.rows[i][0], f'{own.col} [Organic Local Currency % Change]', 5, val=pc[2]))


def do_segoi(p):
    """segment operating income, D&A and adjusted EBITDA."""
    fy, q = fyq(p)
    nxt = str(fy + 1) if q is None else qk(fy + 1, q)
    use_py = p in REV_FROM_PY and p not in ('Q4-20', '2020') and fy not in (2024,) and REV_FROM_PY[p] in REC
    sp, c = (REV_FROM_PY[p], 'py') if use_py else (p, 'cur')
    # operating income by segment: Q&A table to 2015, reconciliation C from 2016
    def oi_table(pp, which, suffix):
        t = T(pp, 'segoi')
        if t.rows and any('(adjusted)' in r[0] for r in t.rows) and which == 'cur':
            t.rows = []                                 # adjusted operating income table (Q4-13 / FY2013): not GAAP
        if t.rows:
            ci = 0 if which == 'cur' else 2
            for k, rx in SEG_OI:
                t.take(p, f'so_{k}{suffix}', rx, c=ci, colnote='current-period column' if ci == 0 else 'prior-year column')
            return
        rc = REC[pp]['tables'].get('recC', {}).get(which)
        if rc and len(rc.get('cols', [])) >= 4:
            t = T(pp, 'recC', rc, sub=rc['col'][:60])
            cols = rc['cols']
            for k, rx in COLKEY:
                for j, cname in enumerate(cols):
                    if re.search(rx, cname.strip(), re.I):
                        for key, lrx in (('so', r'^operating income'), ('sd', r'^depreciation and amortization'), ('se', r'^adjusted ebitda$'),
                                         ('sadj', r'^adjustments'), ('soth', r'^other .*net'), ('snci', r'^noncontrolling interest')):
                            t.take(p, f'{key}_{k}{suffix}', lrx, c=j, colnote=f'column "{cname.strip()}"')
                        break
    oi_table(sp, c, '')
    if use_py:
        oi_table(p, 'cur', '_orig')
    m = MAN.get('segoi_manual', {}).get(p)
    if m:
        for k, (v, lab) in m['values'].items():
            put(p, f'so_{k}', v, dict(kind='src', form=m['form'], acc=m['acc'], url=m['url'], filed=m['filed'], rec=p, table=m['table'], label=lab,
                                      col=m['col'], idx=0, note=m['why']))
    # D&A by segment (Q&A table, 2013-2015 quarters)
    t = T(p, 'segda')
    if t.rows:
        for k, rx in SEG_OI:
            t.take(p, f'sd_{k}', rx, c=0)
    # re-presented 2020-2021 history (Q4-21 release, Q&A 4): revenue, operating income, adjusted EBITDA "(revised)" per segment
    if p in RECAST_Q and 'recast' in REC.get('Q4-21', {}).get('tables', {}):
        for k in list(DATA[p]['x']):
            if re.match(r'(so|sd|se|sadj|soth|snci|sr)_(ws|us|in|gcs|corp|tot)$', k) and p not in ('Q4-21', '2021'):
                if k.startswith('sr_') and k[3:] not in ('ws', 'us', 'in', 'gcs'):
                    continue
                DATA[p]['x'][k + '_orig'] = DATA[p]['x'].pop(k); PROV[p][k + '_orig'] = PROV[p].pop(k)
        tab = REC['Q4-21']['tables']['recast'][0]
        hdr = ['Q1 2020', 'Q2 2020', 'Q3 2020', 'Q4 2020', 'FY 2020', 'Q1 2021', 'Q2 2021', 'Q3 2021', 'Q4 2021', 'FY 2021']
        j = hdr.index((f'Q{q} {fy}' if q else f'FY {fy}'))
        t = T('Q4-21', 'recast', tab)
        blocks = [('sr', 0), ('so', 1), ('se', 2)]
        for key, nth in blocks:
            for k, nm in (('ws', 'workforce solutions'), ('us', r'u\.s\. information solutions'), ('in', 'international')):
                i = t.find(rf'^{nm} \(revised\)$', nth=nth)
                if i is not None:
                    put(p, f'{key}_{k}', t.val(i, j), src('Q4-21', t.name, t.rows[i][0] + f' [{("revenue", "operating income", "adjusted EBITDA")[nth]} block]',
                                                           f'column "{hdr[j]}"', j))
        if p not in ('Q4-21', '2021'):
            for key in ('so', 'se'):
                tot = get(p, f'{key}_tot_orig');
                if tot is not None:
                    put(p, f'{key}_tot', tot, PROV[p][f'{key}_tot_orig'])
                    put(p, f'{key}_corp', tot - sum(get(p, f'{key}_{k}') for k in ('ws', 'us', 'in')),
                        derived('consolidated total less the three re-presented segments (general corporate expense is not shown in the '
                                're-presented history)', [(p, f'{key}_tot'), (p, f'{key}_ws'), (p, f'{key}_us'), (p, f'{key}_in')]))
            if get(p, 'sr_tot') is None and get(p, 'rev') is not None:
                put(p, 'sr_tot', get(p, 'rev'), PROV[p]['rev'])


# ---------------------------------------------------------------------------------------------- adjusted measures
CATS = [('amort', r'acquisition-related amortization'),
        ('taxd', r'income tax (benefit|effects|impact)|uncertain tax|tax legislation|valuation allowance|deferred tax balances|state income tax|tax benefit on legal'),
        ('cyber', r'cybersecurity'),
        ('acq', r'acquisition[- ]related (costs|amounts)|veda acquisition|paynet|fees associated with the acquisition|csc'),
        ('restr', r'realignment|restructuring|organizational'),
        ('inv', r'fair (market )?value adjustment|equity investment|impairment of|deconsolidation|escrow'),
        ('pens', r'pension'),
        ('fx', r'foreign currency|argentina'),
        ('legal', r'legal|litigation|settlement|antitrust|commercial customers|reserved .*billings')]
CATK = [c for c, _ in CATS]
NGAAP_FROM_PY = {'Q3-13': 'Q3-14', '2009': '2010', '2012': '2013'}
CAT_LAB = {'amort': 'acquisition-related amortization', 'cyber': '2017 cybersecurity incident', 'acq': 'acquisition-related costs',
           'restr': 'realignment / restructuring', 'inv': 'investment gains, losses and impairments', 'pens': 'pension', 'fx': 'foreign currency',
           'legal': 'legal and other', 'taxd': 'discrete tax items'}


def cat_of(label):
    l = label.lower()
    for c, rx in CATS:
        if re.search(rx, l):
            return c
    return 'legal'


def do_ngaap(p):
    tabs = REC[p]['tables']
    # --- reconciliation A: adjusted net income and adjusted EPS
    sa = NGAAP_FROM_PY.get(p, p)                        # Q3-13: the 10-Q changed net income; the Q3-14 release re-presents the bridge
    cnA = 'current-period column' if sa == p else 'prior-year column'
    if 'recA' in REC[sa]['tables']:
        t = T(sa, 'recA')
        if sa != p:
            t.rows = [[r[0]] + r[2:3] for r in t.rows]
        rows = t.rows
        i0 = 0
        iN = t.find(r'^(net income.*adjusted|adjusted net income)')
        iE = t.find(r'^(diluted eps.*adjusted|adjusted diluted eps)')
        if iE is None and iN is not None and iN + 1 < len(rows) and rows[iN + 1][0] == '':
            iE = iN + 1                                 # 2019: the adjusted EPS row is printed without its caption
            rows[iE][0] = '(row without a caption directly below adjusted net income: adjusted diluted EPS)'
        if iN is None or iE is None:
            LOG.append(f'{p}: reconciliation A without adjusted net income / EPS rows')
        else:
            # several stacked sub-reconciliations (2007-2009): take the last adjusted net income before the EPS row
            cands = [i for i, r in enumerate(rows[:iE]) if re.search(r'^(net income.*adjusted|adjusted net income)', r[0].strip(), re.I)]
            iN = cands[-1]
            put(p, 'a_start', rows[i0][1], src(sa, t.name, rows[i0][0], f'{t.col} [{cnA}]', 0))
            put(p, 'a_start_lab', rows[i0][0], None)
            items, labs = {}, []
            net = False
            for i in range(i0 + 1, iN):
                lab = rows[i][0]
                if i in cands or len(rows[i]) < 2 or rows[i][1] is None:
                    continue
                v = rows[i][1]
                if re.match(r'^tax impact of adjustments', lab.strip(), re.I):
                    put(p, 'a_taximp', v, src(sa, t.name, lab, f'{t.col} [{cnA}]', 0)); continue
                c = cat_of(lab)
                if 'net of tax' in lab.lower(): net = True
                items.setdefault(c, []).append((lab, v, i))
                if abs(v) > 1e-9: labs.append(f'{re.sub(chr(92) + "s*" + chr(92) + "(" + chr(92) + "d+" + chr(92) + ")", "", lab).strip()} {v:,.1f}')
            for c, lst in items.items():
                tot = sum(v for _, v, _ in lst)
                if len(lst) == 1:
                    put(p, f'a_{c}', tot, src(sa, t.name, lst[0][0], f'{t.col} [{cnA}]', 0))
                else:
                    put(p, f'a_{c}', tot, dict(kind='derived', derivation='Σ of ' + ' + '.join(f'"{l[:70]}" {v:,.1f}' for l, v, _ in lst),
                                                srcs=[src(sa, t.name, l, f'{t.col} [{cnA}]', 0, val=v) for l, v, _ in lst]))
            put(p, 'a_labels', '; '.join(labs), None)
            put(p, 'a_ni', rows[iN][1], src(sa, t.name, rows[iN][0], f'{t.col} [{cnA}]', 0))
            put(p, 'a_eps', rows[iE][1], src(sa, t.name, rows[iE][0], f'{t.col} [{cnA}]', 0))
            put(p, 'a_basis', 'net of tax' if net and 'a_taximp' not in DATA[p]['x'] else 'pre-tax', None)
            iS = t.find(r'^weighted-average shares', start=iE)
            if iS is not None:
                put(p, 'a_sh', rows[iS][1], src(sa, t.name, rows[iS][0], f'{t.col} [{cnA}]', 0))
    m = MAN.get('ngaap_manual', {}).get(p)
    if m and 'a_ni' not in DATA[p]['x']:
        def ms(lab): return dict(kind='src', form=m['form'], acc=m['acc'], url=m['url'], filed=m['filed'], rec=p, table=m['table'], label=lab, col=m['col'], idx=0, note=m['why'])
        put(p, 'a_start', m['start'][0], ms(m['start'][1])); put(p, 'a_start_lab', m['start'][1], None)
        labs = []
        for c, lst in m['items'].items():
            tot = sum(v for v, _ in lst)
            labs += [f'{l} {v:,.1f}' for v, l in lst]
            put(p, f'a_{c}', tot, ms(lst[0][1]) if len(lst) == 1 else dict(kind='derived', derivation='Σ of ' + ' + '.join(f'"{l}" {v:,.1f}' for v, l in lst),
                                                                             srcs=[dict(ms(l), val=v) for v, l in lst]))
        put(p, 'a_labels', '; '.join(labs), None); put(p, 'a_basis', m['basis'], None)
        put(p, 'a_ni', m['ni'][0], ms(m['ni'][1])); put(p, 'a_eps', m['eps'][0], ms(m['eps'][1]))
    # --- reconciliation B: adjusted EBITDA
    if 'recB' in tabs:
        t = T(p, 'recB')
        rows = t.rows
        iN = t.find(r'^(consolidated )?net (income|\(loss\) income|income \(loss\))')
        iT = t.find(r'^income taxes'); iI = t.find(r'^interest expense, net'); iD = t.find(r'^depreciation and amortization')
        iE = t.find(r'^adjusted ebitda,? excluding|^adjusted ebitda$')
        if None in (iN, iT, iI, iD, iE):
            LOG.append(f'{p}: reconciliation B rows missing')
        else:
            put(p, 'b_ni', rows[iN][1], src(p, t.name, rows[iN][0], f'{t.col} [current-period column]', 0))
            put(p, 'b_netint', rows[iI][1], src(p, t.name, rows[iI][0], f'{t.col} [current-period column]', 0))
            lst = []
            for i in range(iD + 1, iE):
                r = rows[i]
                if len(r) < 2 or r[1] is None or r[0].lower().startswith('adjusted revenue'):
                    continue
                v = r[1]
                # an empty current-period cell is dropped by h2t: "x | (x) | nm" is prior year x and change (x), current period nil
                if len(r) in (3, 4) and abs(r[1] + (r[2] or 0.0)) < 0.051 and abs(r[1]) > 0 and (len(r) == 3 or r[3] is None):
                    v = 0.0
                lst.append((r[0], v))
            tot = sum(v for _, v in lst)
            if len(lst) == 1:
                put(p, 'b_items', tot, src(p, t.name, lst[0][0], f'{t.col} [current-period column]', 0))
            else:
                put(p, 'b_items', tot, dict(kind='derived', derivation=('Σ of the adjusting items in reconciliation B: ' +
                                                                         ' + '.join(f'"{l[:60]}" {v:,.1f}' for l, v in lst)) if lst else 'no adjusting items in reconciliation B',
                                            srcs=[src(p, t.name, l, f'{t.col} [current-period column]', 0, val=v) for l, v in lst]))
            put(p, 'b_labels', '; '.join(f'{re.sub(chr(92) + "s*" + chr(92) + "(" + chr(92) + "d+" + chr(92) + ")", "", l).strip()} {v:,.1f}' for l, v in lst if abs(v) > 1e-9), None)
            put(p, 'b_ebitda', rows[iE][1], src(p, t.name, rows[iE][0], f'{t.col} [current-period column]', 0))
            if get(p, 'int') is not None:
                put(p, 'intinc', get(p, 'int') - rows[iI][1],
                    dict(kind='derived', derivation=f'interest expense {get(p, "int"):,.1f} (income statement) − interest expense, net {rows[iI][1]:,.1f} '
                                                    '(reconciliation B) = interest income excluded from adjusted EBITDA',
                         srcs=[PROV[p]['int'], PROV[p]['b_netint']]))


def do_pension20():
    """Q1-Q3 2020 on the mark-to-market pension basis adopted in Q4-20 (Q4-20 release, Q&A table "(revised)")."""
    rc = REC.get('Q4-20', {}).get('tables', {}).get('recast')
    if not rc:
        LOG.append('Q4-20: pension re-presentation table not found'); return
    t = T('Q4-20', 'recast', rc[0]); t.name = 'Q&A: impact of the change in pension accounting on previously reported results'
    for j, p in ((3, 'Q1-20'), (4, 'Q2-20'), (5, 'Q3-20')):
        x = DATA[p]['x']; col = f'column "Q{p[1]} 2020"'
        def mv(k):
            if k in x and k + '_orig' not in x:
                x[k + '_orig'] = x[k]; PROV[p][k + '_orig'] = PROV[p][k]
        for k, rx, sign in (('oth', r'^other income \(expense\), net \(revised\)', 1), ('tax', r'^provision for income taxes \(revised\)', -1),
                            ('ni_rep', r'^net income attributable to efx \(revised\)', 1), ('eps', r'^diluted earnings per common share \(revised\)', 1),
                            ('a_ni', r'^adjusted net income \(revised\)', 1), ('a_eps', r'^adjusted eps \(revised\)', 1),
                            ('b_ebitda', r'^adjusted ebitda \(revised\)', 1)):
            i = t.find(rx); mv(k)
            put(p, k, sign * t.val(i, j), src('Q4-20', t.name, t.rows[i][0], col, j, val=t.val(i, j), occ=t.occ(i)))
        i_o = t.find(r'^impact of change on pension expense', nth=0); i_n = t.find(r'^impact of change on pension expense', nth=2)
        d_o, d_n = t.val(i_o, j), t.val(i_n, j)
        for k, d, i in (('pretax_rep', d_o, i_o), ('cni_rep', d_n, i_n), ('b_ni', d_n, i_n), ('a_start', d_n, i_n), ('se_tot', d_o, i_o), ('se_corp', d_o, i_o)):
            if k in x:
                v0 = x[k]; pr0 = PROV[p][k]; mv(k)
                put(p, k, v0 + d, dict(kind='derived', derivation=f'as first reported {v0:,.1f} + {d:,.1f} "Impact of change on pension expense" '
                                       f'(Q4-20 release, pension accounting change table, {col})',
                                       srcs=[pr0, src('Q4-20', t.name, t.rows[i][0], col, j, val=d, occ=t.occ(i))]))
        if 'eps_cont' in x: mv('eps_cont'); del x['eps_cont']


def do_fix13():
    """Q3-13: the 10-Q added 7.7 of amortization (U.S. Consumer Information Solutions) to the released figures; Q4-13 segment
    operating income (the release shows an adjusted basis) = FY2013 (10-K) less the three quarters."""
    p = 'Q3-13'; x = DATA[p]['x']
    if 'so_us' in x and abs(x.get('so_tot', 0) - x.get('oi_rep', 0)) < 0.051 and 'sd_tot' in x:
        d = x['da'] - x['sd_tot']
        if abs(d) > 0.051:
            pr_tot = PROV[p]['sd_tot']
            for k in ('sd_us', 'sd_tot'):
                v0 = x[k]; pr = PROV[p][k]
                put(p, k, v0 + d, dict(kind='derived', derivation=f'release Q&A figure {v0:,.1f} + {d:,.1f}: depreciation and amortization in the 10-Q '
                                       f'({x["da"]:,.1f}) less the release ({x["sd_tot"] if k != "sd_tot" else v0:,.1f}); the addition is in U.S. Consumer '
                                       'Information Solutions, whose operating income fell by the same amount in the 10-Q', srcs=[pr, PROV[p]['da']], srcs2=[pr_tot]))
    q = 'Q4-13'
    for k in SEGS + ['corp', 'tot']:
        fy = get('2013', f'so_{k}'); parts = [get(qk(2013, i), f'so_{k}') for i in (1, 2, 3)]
        if fy is None or None in parts or get(q, f'so_{k}') is not None:
            continue
        put(q, f'so_{k}', fy - sum(parts), dict(kind='derived', derivation=f'FY2013 {fy:,.1f} (10-K segment note) − Q1 {parts[0]:,.1f} − Q2 {parts[1]:,.1f} − Q3 {parts[2]:,.1f}; '
                                                'the Q4-13 release shows segment operating income on an adjusted basis only',
                                                srcs=[PROV['2013'][f'so_{k}']] + [PROV[qk(2013, i)][f'so_{k}'] for i in (1, 2, 3)]))


def do_alias():
    """model keys that select or combine published figures; manual values taken from 10-K / 10-Q notes."""
    for p in list(DATA):
        x = DATA[p]['x']
        if x.get('a_basis') == 'pre-tax' and 'a_amort' in x:
            put(p, 'amort_pre', x['a_amort'], PROV[p]['a_amort'])
        if 'b_ebitda' in x:
            put(p, 'ebitda_pub', x['b_ebitda'], PROV[p]['b_ebitda'])
        elif 'se_tot' in x and p.endswith('15'):        # 2015: total of the segment adjusted EBITDA reconciliation (prior-year columns, 2016 releases)
            put(p, 'ebitda_pub', x['se_tot'], PROV[p]['se_tot'])
    for p, d in MAN.get('manual_values', {}).items():
        for k, m in d.items():
            put(p, k, m['value'], dict(kind='src', form=m['form'], acc=m['acc'], url=m['url'], filed=m['filed'], rec=p, table=m['table'], label=m['label'],
                                       col=m['col'], idx=0))


def run():
    if DATA:
        return DATA
    load()
    ps = [p for p in periods() if p in REC]
    for p in periods():
        if p not in REC:
            LOG.append(f'{p}: no record')
    for p in ps:
        do_is(p); do_bs(p); do_cf_ytd(p)
    for p in ps:
        do_cf(p)
    for p in ps:
        do_segrev(p)
    for p in ps:
        do_segoi(p)
    for p in ps:
        do_ngaap(p)
    do_pension20(); do_fix13(); do_alias()
    return DATA


if __name__ == '__main__':
    run()
    print(len(DATA), 'periods;', sum(len(v['x']) for v in DATA.values()), 'values')
    for l in LOG:
        print(l)
