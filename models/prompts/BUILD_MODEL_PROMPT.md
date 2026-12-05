# Prompt: build a company model (Stage 1)

Paste the block below into a Claude Code session on this repository and fill in the first lines. Only the company is required; everything else has a default. Stage 2 (Bloomberg) is [`BLOOMBERG_REFRESH_PROMPT.md`](BLOOMBERG_REFRESH_PROMPT.md).

```text
Build a three-statement model for: <COMPANY NAME> (<EXCHANGE>: <TICKER>)

Optional (delete the lines you don't need):
- Share price: <price> as of <date>
- Peers I want included or excluded on the Comps tab: <tickers>
- Things to know: <pending deal, segment change, a view on the scenarios, history start year>

What I want
A workbook on the current template, models/templates/ESE_Model.xlsx, adapted to this company: the same tabs, layout,
formatting and logic, with every company-specific part rebuilt from this company's own filings. Tabs: Model (including
the Model vs. Consensus section), Bull-Base-Bear, DCF, CAP DCF, Historical Valuation, Comps, Charts, Data Sources, and
a Source Audit tab at the end.

How to work
1. Follow models/MODEL_BUILD_PLAYBOOK.md from start to finish. Read it in full first, together with
   models/templates/ESE_TEMPLATE_GUIDE.md and the models/MODEL_LESSONS.md entries for the most similar companies I have
   already modelled. Use the playbook's master checklist as your task list and tell me which phase you are in as you go.
2. This is Stage 1 of two. You have SEC EDGAR and nothing else: no Bloomberg, no investor-relations sites. Build
   everything that comes from filings, and write every Bloomberg cell as the live formula the template uses, so that
   it fills in when I open the file on my Bloomberg machine. Never type a consensus or market number in by hand.
3. Adapt the template to how this company reports; don't force the company into ESCO's shape. That applies to the
   operating build, the adjusted-measure bridges, the guidance calibration, and in particular:
   - Model vs. Consensus: the consolidated lines use the profit measure this company guides to, and there is one
     block per reportable segment exactly as the company reports its segments today. Leave SEG_ID_PENDING in the
     segment ID cells; I will have those filled in Stage 2.
   - CAP DCF: set the CAP-phase drivers against this company's own base rates and write the CAP scorecard from
     scratch, with evidence from its 10-K on the pace of industry change, each barrier to entry and rivalry.
   - Historical Valuation and Comps: use the valuation basis that fits the company (EV / EBIT or EV / EBITDA), the
     same on both tabs.
4. Choose the comps yourself. Start with the competitors the company names in its 10-K "Competition" sections (last
   three years) and its proxy peer group, and keep the ones that are listed, covered and mostly the competing
   business. Then add outside-the-box peers: companies that don't compete with it but share its underlying business
   model or its growth and returns profile. Support those with a small table of growth, margin, ROIC, cash conversion
   and leverage from the candidates' own filings, and use what you know from the models already in this repo. Aim
   for 6–10 peers in groups that follow the company's segments. Record the basis for every peer in the workbook, and
   list the names you considered and dropped. Make the call and keep going; I will change names afterwards if I
   disagree. If I listed peers above, include or exclude them as asked and say if you would have chosen otherwise.
5. Verify every number, in a loop. Every hard-coded historical number in the model must be traced to a regulatory
   filing, with the accession number, link and the line it came from, in a cell-level source ledger. Then run the
   playbook's source-verification loop (Phase 9A): a mechanical tie to the extracted data and XBRL, a blind
   re-extraction from the filings by verifier agents that did not do the original extraction and cannot see the
   model's values, the arithmetic and tie-out checks, and release-versus-10-Q/10-K cross-checks. Resolve each
   mismatch from the filing itself, fix it in the data rather than in the workbook, rebuild, and run the whole pass
   again. Keep going until a complete pass finds nothing to correct; a pass that made corrections does not count as
   the last one. Never estimate a historical number, and never mark something verified that was not re-read. If the
   loop has not converged after five passes, stop and show me what is still open.
6. Ask me only if something blocks the build or would change its shape (for example the company turns out to have no
   SEC filings, or two reporting bases are equally defensible). The share price is the one standing question: if I
   didn't give one above, ask me for it at the start and carry on with the rest while you wait, falling back to the
   latest SEC-filed price flagged "update to market" if I don't answer. For everything else, choose, note the
   assumption in the workbook, and tell me at the end.

Done means
- Recalculated with LibreOffice; inspect_model.py shows 0 error cells and 0 non-zero check rows outside the
  Bloomberg-pending tabs; cyc.py 0 cycles; residue_scan.py 0 hits; xref_check.py 0 empty targets, with each
  cross-tab reference landing on the intended line.
- source_audit.py exits 0 on the final ledger, and the Source Audit tab shows the passes, corrections and exceptions.
- Bull, Base and Bear all balance and are ordered sensibly.
- The build kit, extracted data, source ledger and pass log are committed with the workbook; models/README.md and
  models/MODEL_LESSONS.md are updated; everything is pushed.

Finish with a short report: the result of each gate; what the verification loop found and fixed, and any exceptions
left in place; the peer set with the reason for each name and the names you dropped; the share price used and where
it came from; every assumption that is not company-disclosed; and the hand-off list for Stage 2 (the segments that
need Bloomberg IDs, any dual-class or non-USD peers, the Bloomberg security and indices you set).
```

## Notes on using it
- **What you get back from Stage 1:** a complete model in which the consensus cells, Historical Valuation and Comps show `n/a` or blanks until the file is opened on a Bloomberg terminal. That is by design.
- **Then run Stage 2** in Excel on the Bloomberg machine with [`BLOOMBERG_REFRESH_PROMPT.md`](BLOOMBERG_REFRESH_PROMPT.md).
- **Changing peers later:** each peer is one ticker in column A of the Comps data block; the table, medians and P/E history follow it. Say "swap X for Y on the Comps tab of <TICKER>" in either stage.
- **Cost:** the verification loop re-reads every historical number from the filings (several thousand cells for a 20-year quarterly history), so a build takes noticeably longer than the earlier ones. To shorten it, give a later history start year under "Things to know".
- **Updating an existing model** for a new quarter: say "Update the <TICKER> model for <quarter>" instead of "Build"; the same playbook, loop and gates apply to the new period and to anything the new filing recasts.
