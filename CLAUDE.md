# Industrials Optima

The repository has two parts:
- **News aggregator / hazardous-waste tools:** the Python package in `src/industrials_optima/` (see `README.md`).
- **Company financial models:** three-statement Excel models under `models/`.

## Building or updating a company model
When asked to build a new model (or rebuild or update one), follow `models/MODEL_BUILD_PLAYBOOK.md`:
- **Read it in full first**, together with `models/templates/ESE_TEMPLATE_GUIDE.md`. Use the playbook's master checklist (section 3) as the task list and report progress by phase.
- **Similar companies:** read the `models/MODEL_LESSONS.md` entries for the most similar models (same industry, reporting basis, deal situation or history shape) and apply their reusable lessons.
- **Template:** start from `models/templates/ESE_Model.xlsx`, the current template (Model with a Model vs. Consensus section, Bull-Base-Bear, DCF, CAP DCF, Historical Valuation, Comps, Charts, Data Sources; every build adds a Source Audit tab). Don't use an older template unless asked.
- **Adapt, don't copy:** the consensus section follows the company's own reportable segments and headline profit measure; the CAP scorecard, comps and valuation basis are rebuilt for the company.
- **Reference kit:** copy the build kit closest to the company as your starting scripts. All models and kits are in `models/`, indexed in `models/README.md`. The most complete kits are STE, DHR, ONON, LOAR and WWD. They predate the ESE template, so regenerate their template-row maps (`models/tools/xref_check.py`).
- **Kit docs:** write the kit README from `models/templates/NEW_MODEL_README_TEMPLATE.md` and the extraction schema from `models/templates/EXTRACTION_SCHEMA_TEMPLATE.md`.
- **Sources:** SEC EDGAR only (send a User-Agent; stay under 5 requests/s). Investor-relations sites and SEDAR are blocked; the 8-K Ex. 99.1 releases are the same documents. Never estimate a historical number.
- **Bloomberg (two stages):** Bloomberg is not reachable here. Stage 1 writes every Bloomberg cell as the template's live formula (`_xll.BDP` / `BDH` / `BQL`), leaves `SEG_ID_PENDING` in the segment ID cells, clears the template's cached Bloomberg data, and logs each pull on the Data Sources tab. Bloomberg never feeds a historical cell on the Model tab. Stage 2 runs in Excel with `models/prompts/BLOOMBERG_REFRESH_PROMPT.md`.
- **Comps:** choose the peers yourself: competitors named in the 10-K "Competition" text and proxy peer group first, then outside-the-box peers with a similar business model or growth / returns profile. Record the basis for each in the workbook and report it; the user may change them afterwards.
- **Share price:** if the user didn't give one, ask. Otherwise use the latest SEC-filed price (10-Q average repurchase price, or a Form 4 transaction / withholding price), cite the form and date, and flag it "update to market".
- **Source verification loop (playbook Phase 9A):** every hard-coded historical number gets a row in `models/<ticker>_build/audit/source_ledger.csv` (filing, accession, URL, locator). Run the four-tier pass, including a blind re-extraction by verifier agents that did not extract the data, fix mismatches in the data and rebuild, and repeat until a full pass finds nothing to correct (cap: 5 passes, then report what is open).
- **Done means:**
  1. Recalculate with LibreOffice Calc (the xlsx skill's `recalc.py`).
  2. `python3 models/tools/inspect_model.py <file>` shows 0 error cells and 0 non-zero check rows (errors on the two Bloomberg tabs are listed as `BBG-PENDING` and are expected before Stage 2).
  3. `python3 models/tools/cyc.py <file>` shows 0 cycles, `python3 models/tools/residue_scan.py <file>` shows 0 residue hits, and `python3 models/tools/xref_check.py <file>` shows 0 EMPTY targets.
  4. `python3 models/tools/source_audit.py <file> <ledger.csv>` exits 0, and the Source Audit tab matches the ledger.
  5. The model is added to `models/README.md`.
  6. Everything is committed and pushed.
- **Improvements:** every new model adds its own entry to `models/MODEL_LESSONS.md`, in the same format. When a build teaches something general (a fix, a pitfall, a new adaptation), also add it to the playbook in the same commit.
- **Prompts:** `models/prompts/BUILD_MODEL_PROMPT.md` is the standard request for a new model.

## Repo notes
- `.gitignore` ignores `*.md` except `README.md`, `CLAUDE.md` and Markdown under `models/`. Any new doc elsewhere needs an exception.
- Raw EDGAR downloads go outside the repo (scratchpad or `$<TICKER>_SRC`). Commit only the extracted `data/*.json`.
