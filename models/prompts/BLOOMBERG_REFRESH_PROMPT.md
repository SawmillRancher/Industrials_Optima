# Prompt: Bloomberg refresh (Stage 2)

Run this in Excel on a machine with the Bloomberg add-in, using Claude in Excel with the Bloomberg connector, on the workbook that Stage 1 produced ([`BUILD_MODEL_PROMPT.md`](BUILD_MODEL_PROMPT.md)). Paste the block and fill in the ticker.

```text
This workbook is my <TICKER> model. It was built from SEC filings, and its Bloomberg cells were written as formulas
but have never been run. Finish the Bloomberg parts. Work through the steps in order and tell me what you find.

Ground rules
- Do not change any historical number on the Model tab, and do not change formulas outside the Bloomberg parts
  (the Model vs. Consensus section, Historical Valuation, Comps, Data Sources) except the share price in step 6.
  The history comes from regulatory filings and has been verified cell by cell; Bloomberg must never overwrite it.
- Keep every Bloomberg cell a live formula (BDP, BDH, BQL). Do not paste values over formulas.
- If a field returns nothing, find out why (wrong period code, no coverage, different field name) before changing
  it, and tell me what you changed. If you are not sure a field means what the row label says, check its
  definition on the terminal rather than assuming.

1. Refresh
   Refresh the workbook. On Comps, set the as-of date to the last close. On Historical Valuation, set the end date
   to the last complete month-end.

2. Segment IDs (Model tab, Model vs. Consensus section)
   Each segment block has a cell reading SEG_ID_PENDING. Find the Bloomberg segment ID for each of the company's
   reportable segments and enter it in the form "SEG0000001234 Segment". Check that the name Bloomberg gives the ID
   matches the segment label on the row, and that the revenue it returns for the last reported year matches the
   Model's segment revenue for that year. If Bloomberg's segments differ from the company's current segments
   (an old structure, or a recast not yet reflected), tell me rather than mapping them loosely.

3. Consensus section
   - Check every consensus cell for every period column. For each line tell me whether it returns data and how
     many brokers are behind it where you can see that.
   - Check the basis of each line against the model row it is compared with: adjusted versus GAAP EPS; whether
     consensus EBIT or EBITDA is before or after acquisition amortization and stock compensation; whether the
     segment profit field matches the company's segment measure. If the default segment profit field returns
     nothing, try the alternatives and say which one you used.
   - Compare the annual consensus with the sum of the four quarterly figures. Where they differ materially, say so
     in the notes column and say which is the cleaner comparison.
   - Write a short note per line in the notes column: field, basis, coverage, gaps. Update the comment on the
     section header with the fields, segment IDs, number of periods and run time.

4. Historical Valuation
   - Confirm the three history pulls returned data and from what date.
   - Review the NTM-versus-LTM coverage table and the basis it selects for each multiple, and rewrite the "Why"
     column from what the data shows.
   - Look for bad data points (consensus scaled in the wrong units, negative or near-zero denominators) and set
     the outlier filter to exclude them. List the months excluded.
   - Make sure the calculation columns, the statistics and the chart series all run to the last data row.
   - Check the relative-valuation index returns data; if its history is short, tell me the alternative and how
     much longer its history is.
   - Check that all eight charts draw and are titled for this company.

5. Comps
   - Confirm every peer returns price, market cap, EV and consensus for each year used. For any peer with no or
     thin coverage, tell me and suggest a replacement with the same rationale; don't replace it yourself.
   - Share classes: where the listed line is not the one analysts or the market use for P/E, set the P/E price
     security override and note it.
   - Currency: for any peer that reports in a currency other than this company's, make the dollar columns
     comparable and note what you did. Ratios need no conversion.
   - Check the calendarization picked up each peer's fiscal year-end.
   - Check the company's own row: price from Bloomberg, fundamentals from the Model tab.
   - Explain every blank cell in the table in the notes (no estimate for that year, no history that far back).
   - Read the medians and the company-versus-peers rows and tell me anything that looks like a data problem
     rather than a real difference.

6. Share price
   Set the share price input on the Model tab to the last close, put the date and "Bloomberg PX_LAST" in its
   note, and remove the "update to market" flag. Tell me the old and new price and how the price target upside,
   DCF upside and CAP DCF outputs moved.

7. Data Sources tab
   For each row, replace "pending Bloomberg refresh" with the run time, and fill in the row count, anything
   changed after retrieval, and the data gaps you found. Check that the cell ranges quoted on each row are where
   the data actually is.

8. Final check
   - No errors anywhere in the workbook other than #N/A in chart helper columns or where Bloomberg has no data.
   - The Model tab's check rows still read zero and the balance sheet still balances in Bull, Base and Bear.
   - Compare Bloomberg's reported actuals for the last fiscal year (revenue, EBIT, EPS) with the Model. List any
     differences for my information, with the likely reason. Do not change the Model to match Bloomberg.

Finish with a summary: segment IDs entered; consensus lines with and without data; the model-versus-consensus
picture in two or three sentences (where the model is above or below, by segment); where the stock sits against its
own valuation history and against peers; peers you suggest replacing; and anything you could not resolve.
```

## Notes
- If the workbook is later rebuilt in Stage 1 (new quarter, changed peers), the Bloomberg cells are rewritten as formulas and the segment IDs are carried over from the previous workbook where the segments are unchanged, so Stage 2 is then mostly a refresh and review.
- After Stage 2, save the workbook back to `models/<TICKER>_Model.xlsx` in the repository so the committed copy has the Bloomberg values cached. `python3 models/tools/inspect_model.py <file> --strict` should then pass.
