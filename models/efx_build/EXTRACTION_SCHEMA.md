# EFX data extraction: schema and rules

Equifax's history is extracted by script, not by reading agents: `parse_release.py` splits every earnings release into its tables and `extract.py` stores them, so each number keeps the caption and column it was printed under. This file is the schema of those records and the rules `normalize.py` applies. It follows `models/templates/EXTRACTION_SCHEMA_TEMPLATE.md`; the differences are noted.

## Sources
- **SEC EDGAR only** (Equifax Inc., CIK 0000033185; no predecessor registrant). The investor-relations site is blocked; its releases are the 8-K Item 2.02 Ex. 99.1 exhibits.
- **Text versions** of every document are in `$EFX_SRC/txt`: one table row per line, cells joined by ` | `. File names embed `<date>_<form>_<accession>_<doc>`. A document's URL is `https://www.sec.gov/Archives/edgar/data/33185/<accession-no-dashes>/<doc>`.
- **Index:** `filings.csv` (and `$EFX_SRC/filings.json`) lists the 10-Ks for FY2006 onwards, the 10-Qs and earnings releases from 2013, the fourth-quarter releases for FY2006–FY2012, recent financing 8-Ks and the last three proxy statements.
- **Text quirks:**
  - A cell that was only ")" is dropped, so "(25.4" is negative.
  - "—" or "-" in a value cell is zero; "nm" is not a number.
  - A blank cell is dropped from the row, so a row can print fewer cells than the header has columns (segment rows without a local-currency figure; an adjusting item with no current-year amount). `normalize.py` checks the row length before it reads a column.
- **Cross-check:** `$EFX_SRC/cf_33185.json` (XBRL company facts; the URL needs the 10-digit CIK).
- **EDGAR requests:** a User-Agent is sent and requests stay under 5 per second.

## Basis rules
- **Quarters (Q1-13 … Q3-26):** the release's three-month tables, as originally reported.
- **Fiscal years (2006 … 2025):** the fourth-quarter release's twelve-month tables.
- **Balance sheet:** the period-end statement in the release. **Cash flow:** the year-to-date statement (`months` = 3, 6, 9 or 12); discrete quarters are derived in `normalize.py`.
- **Release versus filing:** `filing_check.py` compares every release statement with the same statement in the 10-Q / 10-K. Where a line differs, the filing table replaces the release table (Q3 2013 income statement, FY2016 cash flow, FY2023 balance sheet) and the ledger cites the filing.
- **Re-presented periods:** 2009 and 2012 income statements (discontinued operations) and the segment structure changes take the following year's comparative; see the basis policy at the top of `normalize.py`. Q1–Q3 2020 take the revised figures in the Q4-20 release's pension-accounting table.
- **Units:** USD millions to one decimal as printed; shares in millions; per-share as printed; percentages as printed (whole numbers in the Q&A tables).
- **Signs:** stored as printed. `normalize.py` applies the model convention (costs positive; two-sided items signed by their effect on income; cash flow as presented).
- **Null vs zero:** a dash is 0.0; a line not presented is absent. Nothing is estimated. Every computed value carries its derivation in the provenance.
- **Stock splits:** none since 2006.

## Output
One JSON file per period, `data/<period>.json` (`2006` … `2025`, `Q1-13` … `Q3-26`):

```json
{
  "period": "Q3-25", "form": "8-K", "acc": "0000033185-25-000061", "filed": "2025-10-21",
  "doc": "exhibit99120250930.htm", "url": "https://www.sec.gov/Archives/edgar/data/33185/…",
  "tables": {
    "is":     {"title": "…", "col": "<header text as printed>", "rows": [["<caption as printed>", 1544.9, 1441.8], …]},
    "bs":     {"…": "period-end column first"},
    "cf":     {"months": 9, "rows": […]},
    "segrev": {"npct": 3, "basis": "gaap", "rows": [["Verification Services", …]]},
    "segoi":  {"rows": […]},  "segda": {"rows": […]},
    "recA":   {"rows": […]},  "recB": {"rows": […]},
    "recC":   {"cur": {"cols": ["Workforce Solutions", …], "rows": […]}, "py": {…}},
    "recast": {"…": "re-presented segment history, when a release prints one"},
    "guid":   {"rows": […]}
  }
}
```

| Table | Content | Used for |
|---|---|---|
| `is`, `bs`, `cf` | The three statements as printed | Income statement, balance sheet, cash flow |
| `segrev` | Q&A: operating revenue by segment and business line, with reported, local-currency and organic growth | Operating build; growth decomposition |
| `segoi`, `segda` | Q&A: operating income and D&A by segment (to 2015) | Segment operating income |
| `recA` | Net income to adjusted net income and adjusted EPS | Adjusted EPS bridge |
| `recB` | Net income to adjusted EBITDA | Adjusted EBITDA bridge |
| `recC` | Segment operating income to segment adjusted EBITDA (from 2016) | Segment adjusted EBITDA and margins |
| `recast` | Re-presented quarterly segment history (Q4-21 release: 2020–2021 on the three-segment structure) | Segment recast |
| `guid` | Guidance table | Outlook inputs (also in `build.py` notes) |

Rows keep every numeric cell in printed order: current period, prior-year period, then the change columns. A table that a filing replaced also carries `src` (the 10-Q / 10-K) and `replaced` (the captions that differ).

## Model keys (normalize.py)
`DATA[period]['x'][key]` and `PROV[period][key]`. Prefixes: income statement (`rev`, `cos`, `sga`, `da`, `oi_rep`, `int`, `oth`, `tax`, `ni_rep`, `eps`, `sh_dil`, `dps`), `bs_*`, `cf_*` (discrete) and `ytd_*`, `sr_*` segment and business-line revenue, `so_*` segment operating income, `se_*` segment adjusted EBITDA, `sd_*` segment D&A, `a_*` adjusted-EPS bridge (items grouped by category), `b_*` adjusted-EBITDA bridge, `g_*` growth rates, `ds_*` debt-note figures from `manual_items.json`.

A provenance record is either a filing figure (`kind: src` with form, accession, URL, table, caption, column, the printed value and, where a caption repeats in a table, which occurrence) or a derivation (`kind: derived` with the arithmetic and the filing figures it uses). `make_ledger.py` turns these into `audit/source_ledger.csv`.

## Self-checks
`check_data.py` (1,423 checks): statement arithmetic, segment and business-line sums, bridge totals against the published adjusted figures, Σ quarters = fiscal year, cash and balance-sheet ties. Documented exceptions are in `manual_items.json` (`check_exceptions`). `xbrl_check.py` compares 1,328 values with XBRL company facts as first filed; the 18 differences are explained by the basis: 2008 (XBRL exists only on the 2009 re-presented basis), 2012 (re-presented for discontinued operations), FY2016 cash flow (10-K figure used) and Q1–Q3 2020 (revised for the pension accounting change).
