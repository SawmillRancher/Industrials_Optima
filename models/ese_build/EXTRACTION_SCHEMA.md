# ESE data extraction: schema and rules

Derived from `models/templates/EXTRACTION_SCHEMA_TEMPLATE.md`. ESCO's releases have used one table layout since FY2010, so extraction is done by a parser (`parse_release.py` / `extract.py`) rather than by hand. The parser keeps both the current and the prior-year column of every table, and `normalize.py` applies the basis policy and writes one JSON per period.

## Sources
- **SEC EDGAR only** (CIK 866706; registrant ESCO Electronics Corp before Feb-2000). The IR site is blocked; its releases are the 8-K Item 2.02 Ex. 99.1 exhibits.
- **Text versions** of every document are in `$ESE_SRC/txt`:
  - one table row per line, cells joined by ` | `, whitespace inside a cell collapsed;
  - file names embed `<date>_<form>_<accession>_<doc>`;
  - a document's URL is `https://www.sec.gov/Archives/edgar/data/866706/<accession-no-dashes>/<doc>`, recorded in `sources`.
- **10-Ks:** FY2005–FY2013 financial statements are in Exhibit 13 (annual report), which `fetch.py` downloads with the primary document.
- **Text quirks:**
  - A cell that was only ")" is dropped, so "(25,433" is negative.
  - "-" / "—" is zero.
  - Footnote markers "(1)" are skipped.
- **Cross-check:** `$ESE_SRC/cf_866706.json` (XBRL company facts; subset in `data/_xbrl.json`).
- **EDGAR requests:** send a User-Agent and stay under 5 per second.

## Raw records
- **`data/_releases.json`:** one record per earnings release (`date`, `acc`, `url`, `fy`, `q`), with these tables:
  - `IS`: `3M` and, in Q4 releases, `12M` columns, each `{cur, py}`. Keys: rev, cogs, sga, amort, int_exp, oth (+ = expense), tot_costs, ebt, tax, cont, disc, ni, eps_d_cont, eps_d_gaap, eps_d, adj_eps, sh_d, other_lines.
  - `SEG`: `{cur, py}`. Keys: `sales` {ad, usg, test, tp}, `ebit` {…}, `ebit_adj` {…}, corp / corp_adj, ebit_tot / ebit_tot_adj, int / int_adj, tax / tax_adj, ni / ni_adj.
  - `EBITDA`: ebitda, dda, ebit, int, tax, ni and their `_adj` values. Column layout is read from the header: A = GAAP cur, GAAP py, adj cur, adj py; B = interleaved; three values = one side without adjustments.
  - `BS`: current period end and prior fiscal year end.
  - `CF`: year to date, current and prior year.
  - `BKL`: beginning backlog, entered orders, sales and ending backlog by segment; `3M` and `12M`.
  - `EPSREC`: "EPS – As Adjusted Basis – Qn yyyy" values; `DA_NOTE`: "Depreciation and amortization expense was $x million…"; `div_ps`: announced quarterly dividend.
- **`data/_10k.json`:** 10-K Exhibit 13 FY2007–FY2013. The income statement has three years, the balance sheet two, the cash flow three. The segment note (net sales, EBIT, D&A; USD millions) has three years.

## Basis rules (normalize.py)
- **Income statement, segments, adjusted measures:**
  - A fiscal year takes the following year's prior-year comparatives (three-month columns for quarters, twelve-month column for the year). This applies only when all four quarters and the year are presented on one basis: Σ quarters = year for net sales and every segment. Otherwise the year stays as originally reported.
  - Q4 missing as a quarter (Q4 FY2015) = FY − 9M on the original basis; diluted shares = 4 × FY − ΣQ1–Q3.
  - FY2006–FY2012 come from the following year's 10-K.
- **Balance sheet / cash flow / orders:** as originally reported. Cash flow is extracted year to date; quarters = differences (Q4 = FY − 9M).
- **D&A (continuing operations, for EBITDA):**
  - from the EBITDA reconciliation (Q2 FY2017+);
  - else the release D&A note ($0.1m), or the 10-K segment note;
  - one missing quarter = FY − other quarters (noted).
- **Adjusted net earnings:**
  - the segment / EBITDA schedule figure where tabled;
  - else adjusted EPS × diluted shares (per-share-only periods FY2013–14);
  - else equal to GAAP (no adjusted measure published).
- **Units:** USD millions (thousands ÷ 1,000); per-share in USD; shares in millions; ratios as decimals.
- **Signs:** costs positive; other expenses (income) + = expense; cash flow as presented.
- **Null vs zero:** a line shown as "—" = 0.0; a line not presented = null. **Never estimate.** Every derived value is stated in `notes`.

## Output: `data/<period>.json`
Period keys: `2006`…`2026`, `Q1-13`…`Q4-26`.

```json
{
  "period": "Q2-25",
  "sources": {"pl": "https://...", "bs": "https://...", "cf": "https://...", "bkl": "https://..."},
  "notes": ["derivations and basis notes"],
  "comments": {"recast": "Recast: following-year comparative used. As originally reported: rev 265.519; ...", "dps": "..."},
  "x": {
    "pl_basis": "Q2 FY2026 release comparative", "recast": 1,
    "rev": 0, "cogs": 0, "sga": 0, "amort": 0, "oth": 0, "oth_op": 0, "oth_op_lab": "", "int_exp": 0, "ebt": 0, "tax": 0,
    "cont": 0, "disc": 0, "ni": 0, "sh_d": 0, "eps_cont": 0, "eps_ni": 0, "adj_eps": 0, "adj_eps_nxt": 0,
    "sr_ad": 0, "sr_usg": 0, "sr_test": 0, "sr_tp": 0, "se_ad": 0, "se_usg": 0, "se_test": 0, "sa_ad": 0, "sa_usg": 0, "sa_test": 0,
    "corp": 0, "corp_adj": 0, "ebit": 0, "ebit_pub": 0, "adj_ebit_pub": 0, "ebitda_pub": 0, "ebitda_adj_pub": 0, "dda_pub": 0, "dda_adj_pub": 0, "dda_pl": 0,
    "oa_tot": 0, "oa_amort": 0, "oa_other": 0, "oa_seg": 0, "oa_corp": 0, "oa_int": 0, "int_adj": 0, "tax_adj": 0, "adj_ni_pub": 0, "adj_ni": 0, "adj_basis": "table",
    "cf_ni": 0, "cf_dda": 0, "cf_sbc": 0, "cf_deftax": 0, "cf_wc": 0, "cf_cfo": 0, "cf_cfo_disc": 0, "cf_capex": 0, "cf_capsw": 0, "cf_acq": 0, "cf_oinv": 0, "cf_cfi": 0,
    "cf_bb": 0, "cf_div": 0, "cf_debt": 0, "cf_ofin": 0, "cf_cff": 0, "cf_fx": 0, "cf_net": 0, "cf_beg": 0, "cf_end": 0,
    "bs_cash": 0, "bs_ar": 0, "bs_ltc": 0, "bs_inv": 0, "bs_oca": 0, "bs_tca": 0, "bs_ppe": 0, "bs_int": 0, "bs_gw": 0, "bs_rou": 0, "bs_onca": 0, "bs_ta": 0,
    "bs_std": 0, "bs_ap": 0, "bs_defrev": 0, "bs_ocl": 0, "bs_tcl": 0, "bs_ltd": 0, "bs_ol": 0, "bs_eq": 0, "bs_tle": 0, "bs_shares": 0,
    "ord_ad": 0, "ord_usg": 0, "ord_test": 0, "ord_tot": 0, "bkl_tot": 0, "bks_tot": 0, "bkb_tot": 0, "dps": 0
  }
}
```

## Adjusting-item locations
ESCO tables its adjustments by location (segment GAAP vs "as adjusted" EBIT, corporate, interest, tax), with the wording in footnotes. The model therefore keeps these location totals:
- `oa_amort`: acquisition-related amortization and purchase-accounting D&A (= D&A − "As Adj" D&A).
- `oa_other`: all other pre-tax items in EBIT (restructuring, inventory step-up, acquisition / integration costs, pension plan termination, gains).
- `oa_seg` / `oa_corp`: where the items sit (memo).
- `oa_int`: items in interest expense.
- Tax effect = adjusted net earnings − earnings from continuing operations − pre-tax items.

## Self-checks (check_data.py)
Re-read the source if any check fails, and report any failure that remains, with the reason, in `notes`.
- **IS:** net sales − costs = EBT; EBT − tax = continuing operations; + disc. ops = net earnings.
- **Segments:** Σ segment sales = net sales; Σ segment EBIT + corporate = consolidated EBIT. Tolerance ±0.11, or ±0.25 for the 10-K segment note.
- **Adjusted:**
  - Σ segment adjusted EBIT + adjusted corporate = published adjusted EBIT;
  - EBIT + items (+ interest items − tax effect) = published adjusted net earnings;
  - adjusted net earnings ÷ diluted shares = published adjusted EPS (±0.015);
  - EBIT + D&A = published EBITDA;
  - adjusted EBIT + adjusted D&A = published adjusted EBITDA.
- **Cash flow:** CFO + CFI + CFF + FX = Δcash; beginning + Δ = ending; ending cash = BS cash.
- **Balance sheet:** TA = TL&E.
- **Backlog:** beginning + orders − sales = ending.
- **Quarters vs year** for every flow key; XBRL first- or latest-filed net earnings, CFO and total assets.
