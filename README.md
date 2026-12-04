# Inspection Trail

Toronto address display omits a literal `None` missing-unit placeholder immediately before a postal code. The unchanged address is retained as `source_address` in the downloadable report data; source captures and inspection wording are preserved.

[Open Inspection Trail](https://coolcode.ca/inspectiontrail/) to look up Québec food convictions or search Nova Scotia and Toronto food-establishment inspection histories, view dated findings with their remedies, and keep a local watchlist. No account or API key is required.

<!-- coolcode:guide -->
Choose [Québec food convictions](https://coolcode.ca/inspectiontrail/?jurisdiction=QC) to search MAPAQ by business or operator and address. Try Montréal with or without the accent. Compare the offence, judgment and publication dates, and read the operator note. Each row is one published Food Products Act conviction. Several rows can describe the same business. Routine inspections are outside this file, and a match says nothing about current conditions.

**Nova Scotia and Toronto**

In the Nova Scotia restaurant inspection guide, choose a captured establishment and month to open its source-dated entry. The calendar counts published report entries per month and retains separate entries on the same date. Use the provincial lookup to search beyond the selected histories.

Choose Toronto for local search of the dated citywide DineSafe download, including every published observation, original status, severity and enforcement outcome. Use any name or street, open a timeline, save a search or download a report. Source updates and retrieval times are shown separately. The latest recorded status is historical, not a determination of current conditions. Toronto street guides contain real captured results and are included in the project sitemap. The packaged-food guide uses a dated CFIA example to show where the UPC and best-before date appear in a federal recall.

Search any establishment name, community or street, or use the province’s current closures, past-year closures or past-year warnings searches. A live lookup opens the official anonymous ASP.NET search session and reads its public results. Report lookups replay that search and retrieve only a returned establishment ID. Broad searches show up to 200 listings. Several listings can share a report. Check the address on the report before interpreting its findings. Initial examples are explicitly labelled starter captures, with their original source upload and retrieval dates.

Each report retains the province’s inspection dates, status wording, findings and required remedies. Boil-water advisory issue and removal dates are displayed separately. A historical “Deficient” entry does not mean that finding remains unresolved today; no hygiene score, safety rating or present-day health conclusion is inferred. Read the original source and its definitions when interpreting a report.

“Watch establishment” saves its name, address and reproducible search on this device. It survives ordinary browser refreshes, but does not automatically check for changes, send alerts or sync. A saved search can be rerun at any time; a dated report can be downloaded as text. Nova Scotia search inputs leave the browser for CoolCode’s public API and the provincial source; watchlists stay in this browser. Provincial detail URLs require a source session, so the tool links to the official search and explains how to reproduce the result.
<!-- /coolcode:guide -->

After a successful provincial lookup, copy **Link to repeat this live search** to share the search terms. Opening that link queries the provincial source again, so matches can change. Save the dated text report to keep a specific result. Nova Scotia and Toronto include the official source and establishment identifier in downloads. Toronto timelines also link to the same establishment in the latest local capture.

Nova Scotia sometimes links several listings to one report. Counts refer to listings. A shared report notice identifies those links, and the expanded history displays the name and address on the report itself. Check those details before interpreting findings. Nova Scotia watchlist entries use the report ID, listed name and address together so two listings can be saved and removed independently. Older saves remain readable.

If a provincial search fails, use **Retry this search** to repeat the displayed terms or open the official search and enter them there. Earlier results stay collapsed under **Show previous results** so a failed lookup cannot be mistaken for a match or a clean inspection history. If an individual history fails, retry it from its card or use the name and address beside the official link.

## Nova Scotia inspection calendar

The [Nova Scotia restaurant inspection guide](https://coolcode.ca/inspectiontrail/guides/nova-scotia/) is generated from the saved provincial reports with every build. The guide accepts a name, community or street, including a street on its own. The main page starts with empty filters so the saved example below the form cannot constrain a new search. Expand “Browse saved Nova Scotia examples” to load one into the form. In the calendar, choose an address, select a month, then open a specific source entry in Inspection Trail. A dot marks a month with no entry in this capture. Only the explicit lookup form sends a new search. With JavaScript disabled, all calendars and dates remain available alongside the official provincial search. Adding starter queries as described below also expands the calendar when the next validated capture contains matching histories.

## Toronto source and limitations

Toronto uses the daily [DineSafe open dataset](https://open.toronto.ca/dataset/dinesafe/) under the Open Government Licence – Toronto. The importer selects the current `Dinesafe.csv` resource explicitly, rather than the older trademark-named resources. Missing columns, duplicate observation IDs and unexpectedly small captures fail validation before replacing the previous capture. Publisher resource timestamp, retrieval timestamp, source-row SHA-256 and observed date range are stored separately in `web/data/toronto-status.json`.

The source has one row per published observation, with no inspection-visit ID. Grouping by establishment, date and status is for display only. Same-day different statuses are all preserved. The downloadable window is not a complete lifetime history. `None` outcome fields mean no outcome supplied, not that a problem was resolved. A previous closure does not mean an establishment remains closed. Address text is retained from the source.

Stable source shards under `web/data/toronto-capture/` keep daily commits manageable without a monolithic data file. The offline builder creates a search index, content-addressed report chunks and Toronto/street guides from the same capture. Configure additional streets in `web/config.json` under `toronto_streets`; these presets do not limit search. Toronto queries run locally; only static files and the aggregate tool counter are requested. The watchlist can remove individual entries even when an establishment leaves the capture. Toronto entries reopen by establishment ID, including older saves, so branches with identical names remain distinct. Nova Scotia entries repeat the original provincial search. Saved watchlists use existing namespaced storage, with `TO:` identifiers so old Nova Scotia saves remain usable.

Refresh both jurisdictions with `python3 scripts/refresh.py`, or Toronto only with `python3 scripts/toronto.py`. Run all checks below, commit source/config/data and push main to publish through the existing Pages workflow. Its daily collection now refreshes both jurisdictions. Toronto has a separate daily probe at `/inspectiontrail/data/toronto-status.json` (`checked_at`, `record_count`); the original Nova Scotia probe keeps its original meaning. History remains available in Git commits.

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

`.github/workflows/pages.yml` runs at **09:31 UTC daily**, on main changes and manual dispatch. Collection step: **Refresh official inspection starter captures**. The separate schedule guard allowlists `pages.yml` and itself. Small probe `https://coolcode.ca/inspectiontrail/data/status.json` has `checked_at` (successful full configured capture, 36-hour tolerance) and `record_count` (captured full establishment reports, not all establishments or inspections). No dispatch inputs or API keys are required. Grant the independent watchdog’s existing GitHub App access to this repo and register that collector and probe centrally.

Follow the [CoolCode lifecycle](https://github.com/jsdyer/jsdyer.github.io/blob/main/docs/tool-lifecycle.md) for catalogue, guide, sitemap, repository audit, Worker deployment and watchdog integration.

## Commit and publication identity

Push changes directly to this repository; never substitute a ZIP handoff. Use `911357+jsdyer@users.noreply.github.com` for both author and committer on human commits, verify both fields before pushing, and keep the authorized GitHub CLI login configured. Bot refresh commits retain their GitHub Actions noreply identity.
