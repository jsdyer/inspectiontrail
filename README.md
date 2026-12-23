# Inspection Trail

Toronto address display omits a literal `None` missing-unit placeholder immediately before a postal code. The unchanged address is retained as `source_address` in the downloadable report data; source captures and inspection wording are preserved.

[Open Inspection Trail](https://coolcode.ca/inspectiontrail/) to look up Québec food convictions or search Nova Scotia, Surrey and Toronto food-establishment inspection histories, view dated findings with their remedies, and keep a local watchlist. No account or API key is required.

<!-- coolcode:guide -->
Pick a saved example to open a dated history without typing. In Surrey, try King George Boulevard or filter by inspection year, follow-up and words in a finding. Open the full history to see which visits matched. The city directory can be newer than the reports. Check the operator and use Fraser Health for later visits or other communities.
In Nova Scotia, choose a month in the inspection calendar or run a live provincial search. In Toronto, search a street and choose Compare repeated findings to follow the same detail across dates. Check outcomes and link to an individual entry. A later pass alone cannot prove a specific issue was fixed. Use Share this Toronto search to repeat the filters without automatically adding typed terms to your browsing history. Québec lists Food Products Act convictions. Compare the offence, judgment and publication dates before interpreting a fine.
An inspection describes conditions on that date. Check later entries and the official source. Watchlists stay on this device and send no alerts. Nova Scotia live terms go through CoolCode to the province. The other searches use dated downloads. Shared search links include submitted filters.
For Vancouver, Langley, Alberta or another jurisdiction outside the integrated sources, open the official authority links beside the location selector. Coverage is not nationwide; a missing result does not mean a clean inspection.
<!-- /coolcode:guide -->

Choose an area to see which records can be searched. Nova Scotia opens with a labelled saved example. **Check live** submits the displayed example to the provincial service through CoolCode. Choosing a closure or warning list disables the individual search fields. For Toronto, Surrey and Québec the browser suggests names from the selected download after two characters. Search results can be sorted by name, address or the date of the latest inspection, matching visit or judgment respectively. Sorts cover all matches, including rows that have not yet been displayed. **Copy search link** includes the submitted terms and sort order. Treat shared links as public.

Open [Danforth Avenue in Toronto](https://coolcode.ca/inspectiontrail/?jurisdiction=TO&address=Danforth&order=date) and choose an establishment. Search within a long history or jump to a date. Local timeline filters affect only what is visible. The report download and comparisons keep their full scope. Nova Scotia links to individual visits use the saved examples. For other live results, repeat the lookup on the provincial site. The watchlist filter runs on this device and only appears with multiple entries.

[Browse the guides](https://coolcode.ca/inspectiontrail/guides/) by street or area. A street guide can hand its search, including a Surrey inspection year, to the main lookup. Québec entries show offence, judgment and publication dates separately. An inspection finding, an advisory and a conviction describe different events.


If the Nova Scotia example file is temporarily unavailable, live searches and the other jurisdictions remain usable.

After a successful provincial lookup, copy **Link to repeat this live search** to share the search terms. Opening that link queries the provincial source again, so matches can change. Save the dated text report to keep a specific result. Nova Scotia and Toronto include the official source and establishment identifier in downloads. Toronto timelines also link to the same establishment in the latest local capture.

Nova Scotia sometimes links several listings to one report. Counts refer to listings. A shared report notice identifies those links, and the expanded history displays the name and address on the report itself. Check those details before interpreting findings. Nova Scotia watchlist entries use the report ID, listed name and address together so two listings can be saved and removed independently. Older saves remain readable.

If a provincial search fails, use **Retry this search** to repeat the displayed terms or open the official search and enter them there. Earlier results stay collapsed under **Show previous results** so a failed lookup cannot be mistaken for a match or a clean inspection history. If an individual history fails, retry it from its card or use the name and address beside the official link.

## Historical food establishments in Nova Scotia

The [April 2017 planning categories](https://coolcode.ca/inspectiontrail/guides/nova-scotia/#food-2017) are an aggregate from Nova Scotia Environment release [2016-02656-ENV](https://openinformation.novascotia.ca/api/views/f3f7-h4mx/files/6d3bb00b-5629-468f-b7a2-c728efa1e759?filename=2016-02656-ENV_PublicPackage.pdf). The province narrowed the request to a list of active establishments. These 6,266 entries can repeat a business. They do not record visit results. The guide keeps 405 unresolved entries in the denominators. It publishes only category totals and the first and last page for each code. The selection stays local and has no effect on searches.

For a reproducibility check, download the linked PDF and run `python3 scripts/ns_archive.py /path/to/2016-02656-ENV_PublicPackage.pdf` with Poppler’s `pdftotext` installed. The script pins the reviewed SHA-256, checks every page, joins SUBDESC and RISK_VALUE by vertical position, then checks each row against an independent layout pass with wrapped lines. It writes `web/data/ns-2017-food-establishments.csv`. Review the diff. The offline build checks the CSV without the PDF or Poppler. This historical release has no recurring collection or join to current businesses.

## Nova Scotia inspection calendar

The [Nova Scotia restaurant inspection guide](https://coolcode.ca/inspectiontrail/guides/nova-scotia/) is generated from the saved provincial reports with every build. The guide accepts a name, community or street, including a street on its own. The main page starts with empty filters so the saved example below the form cannot constrain a new search. Expand “Browse saved Nova Scotia examples” to load one into the form. In the calendar, choose an address, select a month, then open a specific source entry in Inspection Trail. A dot marks a month with no entry in this capture. Only the explicit lookup form sends a new search. With JavaScript disabled, all calendars and dates remain available alongside the official provincial search. Adding starter queries as described below also expands the calendar when the next validated capture contains matching histories.

## Surrey, British Columbia

The [Surrey guide](https://coolcode.ca/inspectiontrail/guides/surrey/) links dated histories and street searches. Try [King George Boulevard](https://coolcode.ca/inspectiontrail/?jurisdiction=SU&address=King+George), [follow-up inspections](https://coolcode.ca/inspectiontrail/?jurisdiction=SU&visit=Follow-Up) or [temperature findings](https://coolcode.ca/inspectiontrail/?jurisdiction=SU&finding=temperature). Visit filters must match a single source row. The expanded timeline and text download retain other visits for context. Watchlist IDs use the SU prefix and reopen by tracking number.

Contains information licensed under the Open Government License – City of Surrey. [Read the licence](https://opendata-surrey.hub.arcgis.com/pages/55089a19491a4fe59a41e059fd8af708). Adapted from the City of Surrey [Restaurants](https://www.arcgis.com/home/item.html?id=7901c9e7847a441a8e0a0964724240bb) and [Fraser Health Restaurant Inspection Reports](https://www.arcgis.com/home/item.html?id=320cec8503034bb997d8f6e57690dd5d) layers. For current information and other communities, use the [Fraser Health lookup](https://www.fraserhealth.ca/health-topics-a-to-z/food-safety/food-facilities-inspection-reports-and-violation-tickets).

The first capture on December 4, 2026 includes 11,900 dated inspection rows from July 25, 2022 through April 27, 2026. One entirely blank row was excluded. We trim padding from tracking numbers, collapse identical directory listings and join only a unique name and address per ID. Of 2,640 directory IDs, 1,647 match inspections. The 95 remaining inspection rows are available by tracking number without a business attribution. A directory listing without rows says nothing about compliance. The directory describes its own edition and may identify a different operator than the one present during a visit.

The city supplies critical and non-critical counts, inspection types, occasional hazard ratings and a pipe-separated findings field. We show each supplied item separately, preserve same-day rows, distinguish missing fields from zeros and calculate no scores. The city row number identifies a row within this edition. Use the tracking number to reopen a timeline. The last successful check, both layer edit dates and the inspection window are separate. Daily checks can retrieve unchanged historical data.

## Toronto source and limitations

Toronto uses the daily [DineSafe open dataset](https://open.toronto.ca/dataset/dinesafe/) under the Open Government Licence – Toronto. The importer selects the current `Dinesafe.csv` resource explicitly, rather than the older trademark-named resources. A mismatch with the city’s published file size, missing or repeated columns, malformed rows, duplicate observation IDs and unexpectedly small captures fail validation before replacing the previous capture. Publisher resource timestamp, retrieval timestamp, source-row SHA-256 and observed date range are stored separately in `web/data/toronto-status.json`.

The source has one row per published observation, with no inspection-visit ID. Grouping by establishment, date and status is for display only. Same-day different statuses are all preserved. The downloadable window is not a complete lifetime history. `None` outcome fields mean no outcome supplied, not that a problem was resolved. A previous closure does not mean an establishment remains closed. Address text is retained from the source.

Choose **Compare repeated findings** on Toronto results to see the same detailed wording on two or more distinct dates for a single establishment ID. We use only `typeDesc`, ignoring capitalization and whitespace, empty descriptions and generic no-infraction or no-violation summaries. Same-day rows keep their published status and outcome. The status filter narrows only the full timeline. The download includes every row. A missing entry in a newer download produces a notice when a shared `row` or `compare` link is opened.

An establishment ID does not prove operator continuity. Imports now preserve differing names and addresses on individual rows. Earlier captures only retained the first name and address per ID. **Building Report** searches Toronto rental evaluations by published street address, omitting the postal code. The destination can have no result or multiple premises. We do not infer a connection between the two inspection programs.

Stable source shards under `web/data/toronto-capture/` keep daily commits manageable without a monolithic data file. The offline builder creates a search index, content-addressed report chunks and Toronto/street guides from the same capture. Configure additional streets in `web/config.json` under `toronto_streets`; these presets do not limit search. Toronto queries run locally; only static files and the aggregate tool counter are requested. The watchlist can remove individual entries even when an establishment leaves the capture. Toronto entries reopen by establishment ID, including older saves, so branches with identical names remain distinct. Nova Scotia entries repeat the original provincial search. Saved watchlists use existing namespaced storage, with `TO:` identifiers so old Nova Scotia saves remain usable.

Refresh all jurisdictions with `python3 scripts/refresh.py`, or Toronto only with `python3 scripts/toronto.py`. Run all checks below, commit source/config/data and push main to publish through the existing Pages workflow. Its daily collection refreshes all four sources. Toronto has a separate daily probe at `/inspectiontrail/data/toronto-status.json` (`checked_at`, `record_count`); the original Nova Scotia probe keeps its original meaning. History remains available in Git commits.

## Nova Scotia source and limitations

- [Nova Scotia Food Establishment Inspection Reports](https://www.novascotia.ca/food-establishment-inspection-reports)
- [Official search](https://novascotia.ca/nse/food-protection/reports/Request.aspx)
- [Official inspection status definitions](https://novascotia.ca/nse/food-protection/reports/definitions.aspx)

The province says reports are normally available within three days. Its search upload timestamp is shown as `source_updated`; the collection/API retrieval timestamp is separate. Findings and remedies are preserved as text; whitespace is normalized. No deficiency is silently omitted if the source layout changes. Empty findings tables with the province’s explicit no-deficiency statement are legitimate, and dated inspection entries remain visible.

Source: Nova Scotia Environment and Climate Change. Crown copyright, Province of Nova Scotia. This is an independent presentation, not an official service or endorsement. The province advises that original inspection reports take precedence over website discrepancies. The public report website does not advertise a JSON API. It is adapted through a bounded, read-only form submission.

On December 4, 2026, the public provincial form omitted **Current Warnings** and the old action returned an error. Older links explain this and offer a separate past-year lookup. Historical warnings cannot establish which warnings remain active. Other source errors likewise preserve the previous results/capture. Current closures are a dated search category, not a claim that an old starter capture describes today’s operations.

## API adapter

Worker base: `https://coolcode-visitor-api.jeffdyer.workers.dev`.

- `GET /api/inspectiontrail/search?q=NAME&town=COMMUNITY&address=STREET&mode=search`
- `GET /api/inspectiontrail/report?q=NAME&town=COMMUNITY&id=RETURNED_ID&mode=search`
- Modes: `search`, `current-closures`, `closures-year`, `warnings-year`. The retired `current-warnings` action returns HTTP 410.

At least one ordinary search field must contain two characters. Inputs are bounded, unknown/repeated parameters rejected. No arbitrary source URL or caller cookies are accepted. Search is at most two source requests; detail is at most three; each body is limited to 2MB and the chain to 30 seconds. Anonymous source cookies are kept only inside that request chain. The existing Worker D1 cache/client limiter/shared budget provides a five-minute cache and a 1,500-request daily source allowance. The Worker returns `{fetched_at,data}` or its standard non-2xx error envelope.

The maintained helper is [inspection-gateway.js in the hub](https://github.com/jsdyer/jsdyer.github.io/blob/main/services/cloudflare-visitor/inspection-gateway.js). Its parser matches `web/source.mjs`. Update and test both when the source changes. The generated Worker must be deployed after adapter changes; adding a repo ID alone does not deploy the live search implementation. There are no new secrets or bindings.

## Expand or customize

Change `suggestion_limit` in `web/config.json` to a positive integer for more or fewer name suggestions. This affects the menu only. The publisher determines the available records. `web/browse.mjs` handles suggestions and sorting, and `web/visits.mjs` handles dated entries. For presentation changes build from the saved inputs and run the checks below. A push to main runs the existing refresh and publishes after validation. Check the public dates and any notice of a retained capture.

For Surrey, edit `surrey_streets` in `web/config.json` to add a guide with a unique slug, label and literal address fragment. The offline build includes streets with matching histories. The full directory search remains available. If the city moves a layer, update `BASE`, `LAYERS` and the source links in `scripts/surrey.py`. Run `python3 scripts/surrey.py`, inspect the coverage and dates, test, then commit the compressed capture and status together. A failed refresh keeps the previous validated data and check time with a visible warning. The existing daily workflow calls this collector. Its separate probe at `/inspectiontrail/data/surrey-status.json` uses `checked_at` and `record_count` (dated inspection rows). No gateway change is needed.

For Québec, edit `quebec_csv` in `web/config.json` if the [MAPAQ resource](https://www.donneesquebec.ca/recherche/dataset/condamnations-des-etablissements-alimentaires-et-condamnations-concernant-le-bien-etre-des-anim) moves. Gouvernement du Québec, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Run `python3 scripts/quebec.py` to select P-29 rows, normalize dates and preserve the original French wording and operator notes. City and street both filter the combined address. The search runs locally and shareable URLs include the submitted filters. The daily refresh runs the same import. Invalid downloads keep the prior compressed capture and its original check date, mark `web/data/quebec-status.json` as retained and show a warning. Inspect the source before accepting any large coverage drop. The offline builder expands the validated capture for the browser. Commit the archive and status together after running the tests below. Earlier editions remain in Git history.


1. Edit `web/config.json` `starter_queries` to add any name/community/street search or supported report category. Each entry has a label, query fields, mode and `capture_reports` limit. These starter searches do not constrain the visitor’s live input. `api_base` and `official_search` describe the infrastructure and official fallback.
2. Run `python3 scripts/refresh.py`. It fetches each search in a fresh anonymous session, retrieves the configured report count and normalizes through `scripts/normalize.mjs` / `web/source.mjs`. Inspect the result dates and counts. A failed source or unrecognized report prevents replacement of the previous capture.
3. Run the tests/build below, then publish the main branch via GitHub Actions Pages. `dist/` is generated and must not be committed. Content-versioned assets ensure a returning browser loads the current application and committed capture.
4. To add another jurisdiction, implement and test a source-specific adapter with its own terms, dates and definitions. Do not silently treat another province’s labels as Nova Scotia’s meanings.

Earlier validated captures remain in Git history. Existing captures with different query coverage are rendered from their own data, counts and dates; presets are not used as an authoritative inventory. A downloaded dated report remains a historical record when a later capture is published.

## Tests and local use

```sh
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
python3 -m http.server --directory dist 8000
python3 -m pip install -r tests/browser-requirements.txt
CHROMIUM_PATH=/usr/bin/google-chrome python3 tests/browser_smoke.py
```

Builds are offline; collection uses only Python and Node standard libraries. Tests cover exact dated findings/remedies, advisory removals, clean inspections, unexpected layouts, arbitrary search terms, watchlist persistence, source-error handling and narrow/mobile layouts. The hub’s separate gateway tests cover sessions, trusted hosts, input validation and report membership.

## Operations

On a code push, a Nova Scotia network failure can retain the last complete starter capture for the same queries if it is under 36 hours old. The workflow warns and leaves its timestamp, reports and status file unchanged. Scheduled and manual collection still fail on network errors. A changed schema, incomplete or mismatched capture, or a failed parse cannot use this fallback. The historical 2017 table is independent of the live search.

`.github/workflows/pages.yml` runs at **09:31 UTC daily**, on main changes and manual dispatch. Collection step: **Refresh official inspection starter captures**. The separate schedule guard allowlists `pages.yml` and itself. Small probe `https://coolcode.ca/inspectiontrail/data/status.json` has `checked_at` (successful full configured capture, 36-hour tolerance) and `record_count` (captured full establishment reports, not all establishments or inspections). No dispatch inputs or API keys are required. Grant the independent watchdog’s existing GitHub App access to this repo and register that collector and probe centrally.

Follow the [CoolCode lifecycle](https://github.com/jsdyer/jsdyer.github.io/blob/main/docs/tool-lifecycle.md) for catalogue, guide, sitemap, repository audit, Worker deployment and watchdog integration.

## Commit and publication identity

Push changes directly to this repository; never substitute a ZIP handoff. Use `911357+jsdyer@users.noreply.github.com` for both author and committer on human commits, verify both fields before pushing, and keep the authorized GitHub CLI login configured. Bot refresh commits retain their GitHub Actions noreply identity.

### Questions and dated comparisons

The questions below the lookup are rebuilt by `scripts/questions.py` on every
offline build. Download `data/questions.json` for the counts and source check
times. Toronto uses distinct dates within each establishment ID for the next
result, including every status on a later date. A Pass with a graded observation
uses the three named severity grades. Surrey counts source rows. Québec uses
nonnegative calendar intervals and weights each conviction row equally. The
saved Nova Scotia examples cannot support a provincial estimate.

Edit the questions and their tests together. Run the normal build and checks
before publishing. The two-date comparisons in histories and text downloads
share `web/compare.mjs`. Same-day rows stay separate and no grade is inferred.
