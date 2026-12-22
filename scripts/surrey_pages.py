"""Build dated Surrey guides and the local lookup from the validated capture."""
import gzip
import json
from html import escape as h
from urllib.parse import urlencode
from search_metadata import add_search_metadata
from surrey import SOURCES
from collection import guide_assets, guide_header, local_form, streets


def lookup(**query):
    return '../../?'+h(urlencode(dict(jurisdiction='SU',**query)))


def build_surrey(stage,tool):
    archive=stage/'data/surrey.json.gz'
    meta=json.loads((stage/'data/surrey-status.json').read_text())
    rows=json.loads(gzip.decompress(archive.read_bytes()))
    visits=[v for r in rows for v in r['visits']]
    dates=[v['date'] for v in visits]
    if (len(visits)!=meta['record_count'] or min(dates)!=meta['date_min'] or max(dates)!=meta['date_max']
        or sum(bool(r['name'] and r['visits']) for r in rows)!=meta['matched_ids']
        or len({r['id'] for r in rows})!=len(rows)):
        raise ValueError('Surrey capture and status disagree')
    rows.sort(key=lambda r:(not r['visits'],not r['name'],r['name'].casefold(),r['id']))
    (stage/'data/surrey.json').write_text(json.dumps(dict(meta,records=rows,sources=SOURCES),separators=(',',':'),ensure_ascii=False))
    archive.unlink()
    configured_streets=json.loads((stage/'config.json').read_text())['surrey_streets']
    groups=[('surrey','Surrey, BC','',rows)]
    for item in configured_streets:
        matches=[r for r in rows if item['query'].casefold() in r['address'].casefold()]
        if any(r['visits'] for r in matches):
            groups.append(('surrey-'+item['slug'],item['label']+', Surrey',item['query'],matches))
    sources=' · '.join(f'<a href="{url}">{h(label)}</a>' for label,url in SOURCES.items())
    credit=f'Contains information licensed under the Open Government License – City of Surrey. Adapted from City of Surrey open data and Fraser Health inspection reports. Independent presentation. {sources}'
    dates=f'Inspection dates in the city download run from {meta["date_min"]} to {meta["date_max"]}. The inspection layer was edited {meta["reports_updated"][:10]} and the directory {meta["directory_updated"][:10]}. Last successful check {meta["checked_at"][:10]} UTC.'
    warning='<p class="notice">The latest check failed. This is the last validated capture.</p>' if meta['retained'] else ''
    scope=f'{meta["record_count"]:,} dated rows cover {meta["report_ids"]:,} tracking numbers. After trimming spaces, {meta["matched_ids"]:,} match one listing in the separate directory of {meta["directory_ids"]:,} IDs. The {meta["unassigned_rows"]:,} rows without a unique listing remain searchable by tracking number. We excluded {meta["blank_rows"]} entirely blank source rows.'
    for slug,label,query,subset in groups:
        examples=sorted((r for r in subset if r['name'] and r['visits']),key=lambda r:(r['visits'][0]['date'],len(r['visits'])),reverse=True)[:8]
        entries=''.join(f'''<li><a href="{lookup(id=r["id"])}">{h(r["name"])}</a><p>{h(r["address"])}</p>
<p>Latest entry · {h(r["visits"][0]["date"])}</p><small>{len(r["visits"])} dated entries</small></li>''' for r in examples)
        title=label+' restaurant inspection reports'
        description='Search Fraser Health inspection records in '+label+'. Follow dated routine visits and follow-ups by tracking number, and check the limits of the city download.'
        url=tool['url']+'guides/'+slug+'/'
        selected=[v for r in subset for v in r["visits"]]
        years=sorted({v["date"][:4] for v in visits},reverse=True)
        options=''.join(f'<option>{h(year)}</option>' for year in years)
        extra=f'<label>Inspection year<select name="year"><option value="">All years</option>{options}</select></label>'
        intro=f'{len(selected):,} inspection rows in this selection. The latest inspection in the city download is dated {meta["date_max"]}. Checked {meta["checked_at"][:10]}.'
        header=guide_header(title,'British Columbia · Fraser Health',intro,
                            [('find','Search'),('streets','Streets'),('histories','Histories'),('source','Source')])
        page=f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(title)} · Inspection Trail</title><meta name="description" content="{h(description)}"><link rel="icon" type="image/svg+xml" href="../../inspection.svg">{guide_assets()}
<script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head>
<body class="guide" data-tool-id="{h(tool["id"])}">{header}<main>{warning}
{local_form("SU",query,extra)}
<p class="g-shortcuts"><a href="{lookup(address=query)}">Search these records</a> · <a href="{lookup(address=query,visit='Follow-Up')}">Find follow-ups</a></p>
{streets(((key,name) for key,name,*_ in groups),slug)}
<section id="histories"><h2>Open a dated history</h2>
<p>Examples show recent entries in the file. Street links match address text and can miss alternate spellings. Verify the operator and address before interpreting findings.</p>
<ul class="g-entries">{entries}</ul><a href="#find">Back to search ↑</a></section>
<section class="sources" id="source"><h2>What the city publishes</h2><p>{dates}</p><p>{scope}</p>
<p>Coverage is limited to the Surrey release. The directory can be newer than a visit. A follow-up alone cannot establish that a particular issue was resolved. Historical ratings describe that visit only. For newer reports or other Fraser Health communities, use the official lookup.</p><p>{credit}</p></section></main></body></html>'''
        folder=stage/'guides'/slug
        folder.mkdir(parents=True)
        (folder/'index.html').write_text(add_search_metadata(page,dict(tool,title=title,description=description,url=url)))
    index=stage/'index.html'
    shortcuts=' · '.join(f'<a href="?jurisdiction=SU&amp;{h(urlencode(dict(address=query)))}">{h(label.split(",")[0])}</a>' for _,label,query,_ in groups[1:])
    text=index.read_text().replace('<!-- surrey-shortcuts -->',shortcuts).replace('<!-- surrey-credit -->',f'<p>{dates}</p>{warning}<p>{scope}</p><p>{credit}</p>')
    captures=json.loads((stage/'data/latest.json').read_text())['captures']
    examples=[]
    for c in captures:
        if c['reports'] and c['query']['mode']=='search':
            key=next(iter(c['reports']))
            examples.append(f'<a href="?jurisdiction=NS&amp;capture={h(key)}">{h(c["query"]["label"])}</a>')
    index.write_text(text.replace('<!-- saved-examples -->',''.join(examples[:1])))
