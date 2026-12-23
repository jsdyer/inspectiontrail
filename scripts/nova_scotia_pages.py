"""Build an accessible calendar of dated Nova Scotia inspection report entries."""
from calendar import month_abbr
from collections import defaultdict
from datetime import datetime
from html import escape
import json
from urllib.parse import urlencode
from collection import guide_assets, guide_header
from ns_archive import archive_html


def place_searches(prefix):
    links = []
    for town, street, label in (
        ("Halifax", "Argyle", "Argyle Street"),
        ("Dartmouth", "Portland", "Portland Street"),
        ("Wolfville", "Main", "Main Street"),
        ("Lunenburg", "Montague", "Montague Street"),
        ("Sydney", "Charlotte", "Charlotte Street"),
        ("Digby", "Water", "Water Street"),
    ):
        query = urlencode(dict(jurisdiction="NS", lookup=1, town=town, address=street))
        links.append(f'<a href="{prefix}?{escape(query)}#status">{label}, {town}</a>')
    links.append(f'<a href="{prefix}?jurisdiction=NS&amp;lookup=1&amp;town=Halifax&amp;q=Donair#status">Halifax names containing “Donair”</a>')
    return ('<section class="ns-places"><h2>Try a Nova Scotia search</h2>'
            '<p>Each link runs a fresh provincial search through CoolCode. These are starting places, '
            'chosen without regard to inspection outcomes. Match the street number before opening a report.</p>'
            f'<div>{"".join(links)}</div></section>')


TITLE = "Nova Scotia food inspection reports"
DESCRIPTION = "Search Nova Scotia restaurant and food establishment inspection reports by name, community or street. Check an address, read findings and verify the provincial record."
OFFICIAL_GUIDE = "https://www.novascotia.ca/food-establishment-inspection-reports"


def date_key(label):
    try:
        return datetime.strptime(label, "%d %b, %Y").date()
    except ValueError:
        return None


def selected_histories(snapshot):
    histories = {}
    for capture in snapshot["captures"]:
        for report in capture["reports"].values():
            ident = str(report["id"])
            if not ident.isascii() or not ident.isdigit():
                raise ValueError("Invalid provincial establishment ID")
            histories.setdefault(ident, (report, capture))
    return list(histories.values())


def report_url(report, capture, visit=None, occurrence=0):
    params = {"jurisdiction": "NS", "capture": report["id"]}
    for field in ("q", "town", "address", "mode"):
        if capture["query"].get(field):
            params[field] = capture["query"][field]
    if not params.get("q") and not params.get("town") and not params.get("address"):
        params["q"] = report["name"]
    if visit is not None:
        params.update(visit=visit, entry=occurrence)
    return escape("../../?" + urlencode(params), quote=True)


def history_view(report, capture):
    ident = str(report["id"])
    months = defaultdict(list)
    duplicates = defaultdict(int)
    for item in report["inspections"]:
        label = item["date"]
        date = date_key(label)
        key = (date.year, date.month) if date else (0, 0)
        occurrence = duplicates[label]
        duplicates[label] += 1
        entry_link = report_url(report, capture, label, occurrence)
        count = len(item.get("findings", []))
        rows = f'{count} finding row' + ('' if count == 1 else 's')
        months[key].append(f'<li><a href="{entry_link}">{escape(label or "Date unavailable")}</a> <span>{rows}</span></li>')
    years = sorted({year for year, _ in months if year}, reverse=True)
    strips = []
    for year in years:
        cells = []
        for month in range(1, 13):
            abbrev = month_abbr[month]
            amount = len(months.get((year, month), ()))
            if amount:
                target = f'm-{ident}-{year}-{month}'
                noun = "entry" if amount == 1 else "entries"
                cells.append(f'<a class="visit-cell recorded" href="#{target}" aria-label="{abbrev} {year}, {amount} report {noun}"><small>{abbrev}</small><b>{amount}</b></a>')
            else:
                cells.append(f'<span class="visit-cell empty" aria-label="{abbrev} {year}, no published entry in this capture"><small>{abbrev}</small><span aria-hidden="true">·</span></span>')
        strips.append(f'<div class="year-strip"><strong>{year}</strong><div class="month-strip">{"".join(cells)}</div></div>')
    groups = []
    for (year, month), entries in sorted(months.items(), reverse=True):
        heading = f"{month_abbr[month]} {year}" if year else "Other source dates"
        groups.append(f'<section class="visit-group" id="m-{ident}-{year}-{month}"><h4>{heading}</h4><ul>{"".join(entries)}</ul></section>')
    return f'''<article class="est-history" id="e-{ident}">
      <div class="calendar-face"><h3>{escape(report["name"])}</h3><p>{escape(report["address"])}</p>
      <p class="chart-caption">Published report entries per month</p>
      {"".join(strips) or "<p>No dated entries in this capture.</p>"}
      <p class="calendar-key">Numbers count entries at this address. A dot means the capture lists none for that month.</p></div>
      <div class="visit-list"><h3>Open a dated inspection</h3>
      <p>Choose a date to read its findings and required remedies.</p>
      {"".join(groups) or "<p>No inspection entries are available in this history.</p>"}
      <a href="{report_url(report, capture)}">Open the full captured history</a></div></article>'''


def build_nova_scotia(stage, tool):
    config = json.loads((stage / "config.json").read_text())
    snapshot = json.loads((stage / "data/latest.json").read_text())
    histories = selected_histories(snapshot)
    options = "".join(f'<option value="e-{report["id"]}">{escape(report["name"])} · {escape(report["address"])}</option>' for report, _ in histories)
    panels = "".join(history_view(report, capture) for report, capture in histories)
    original = escape(config["official_search"], quote=True)
    canonical = "https://coolcode.ca" + tool["url"] + "guides/nova-scotia/"
    schema = {"@context": "https://schema.org", "@type": "WebPage", "name": TITLE, "url": canonical,
              "description": DESCRIPTION, "inLanguage": "en-CA", "citation": OFFICIAL_GUIDE}
    folder = stage / "guides/nova-scotia"
    folder.mkdir(parents=True, exist_ok=True)
    header = guide_header(TITLE, 'Nova Scotia · Provincial registry',
                          'Match the street address, then open a dated report to read findings and any required action.',
                          [('lookup-title','Live search'),('datebook-title','Inspection calendar'),('food-2017','2017 register'),('source','Reading reports')])
    page = f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
      <title>{TITLE} · Inspection Trail</title><meta name="description" content="{DESCRIPTION}"><link rel="canonical" href="{canonical}">
      <meta property="og:title" content="{TITLE}"><meta property="og:description" content="{DESCRIPTION}"><meta property="og:url" content="{canonical}"><meta property="og:type" content="website">
      <link rel="icon" type="image/svg+xml" href="../../inspection.svg">{guide_assets()}<script type="application/ld+json">{json.dumps(schema)}</script><script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head>
      <body class="guide ns-guide" data-tool-id="{escape(tool["id"])}">{header}
      <main><section class="g-paper" aria-labelledby="lookup-title"><h2 id="lookup-title">Find an establishment in Nova Scotia</h2>
      <p>Enter at least two characters in any one field. Submitting sends the search through CoolCode to the provincial registry.</p>
      <form class="ns-lookup g-search" action="../../#search" method="get" hidden><input type="hidden" name="jurisdiction" value="NS"><input type="hidden" name="lookup" value="1">
      <label>Establishment name or part of a name<input type="search" name="q" maxlength="120" placeholder="e.g. Donair"></label>
      <label>Community<input type="search" name="town" maxlength="100" placeholder="e.g. Halifax"></label>
      <label>Street or part of an address<input type="search" name="address" maxlength="120" placeholder="e.g. Barrington"></label>
      <button type="submit">Search provincial reports</button></form>
      <p>For the province’s own search, including inspection date ranges and closure notices, <a href="{original}">open Nova Scotia’s official food inspection search</a>.</p></section>
      {place_searches("../../")}
      <details><summary>Can’t find the restaurant or its latest report?</summary>
      <p>Try the street name alone. A sign may use a different name from the one on the report. For chains, match the civic number and community before opening the inspection history. If a broad search reaches the display limit, add the community or part of the name.</p>
      <p>Check the inspection date against the province’s upload date above the search results. The calendar below contains selected examples. Use the search above for other addresses.</p>
      <p>Looking for a closure or warning? In <a href="../../#search">Inspection Trail</a>, choose Nova Scotia, select a current or past 12 months option under Report search, then choose Search official reports. A past notice alone cannot establish current status.</p></details>
      <section class="datebook" aria-labelledby="datebook-title"><h2 id="datebook-title">Inspection calendar</h2>
      <p>Explore {len(histories)} selected establishment histories from the capture retrieved {escape(snapshot["checked_at"][:10])}. A recorded visit describes conditions on its inspection date. The calendar covers these examples only.</p>
      <noscript><p>All captured calendars and entry dates are listed below. To read full findings with JavaScript disabled, use the establishment name and address in the <a href="{original}">official provincial search</a>.</p></noscript>
      <div class="datebook-controls" hidden><label>Example establishment<select id="datebook-establishment">{options}</select></label></div>
      {panels or "<p>This capture contains no saved establishment histories. Use the provincial search above.</p>"}</section>
      {archive_html(stage)}
      <section class="sources" id="source"><h2>How to read a report</h2><p>Compare the inspector’s observation, its status and the required remedy on the same dated entry. Read later entries separately. A finding count alone cannot tell you whether a location is safe today.</p>
      <p>The province usually posts reports within three days of the inspection. To reproduce a captured report in the provincial portal, search the establishment name and match the address. <a href="{OFFICIAL_GUIDE}">About the provincial reports</a> · <a href="https://novascotia.ca/nse/food-protection/reports/definitions.aspx">Provincial definitions</a></p>
      <p><a href="#lookup-title">Back to search ↑</a> · <a href="../../">Search Nova Scotia and Toronto</a> · <a href="../toronto/">Toronto DineSafe guide</a></p></section></main><footer><a href="https://coolcode.ca/report/?tool=inspectiontrail">Report an issue</a></footer>
      <script type="module" src="../../datebook.mjs"></script></body></html>'''
    (folder / "index.html").write_text(page)
