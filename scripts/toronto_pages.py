"""Offline index, lazy report chunks and source-backed Toronto street guides."""
import json, hashlib, re, unicodedata
from html import escape as h
from urllib.parse import urlencode
from collections import Counter
from toronto import PAGE, OFFICIAL
from collection import guide_assets, guide_header, local_form, streets
from search_metadata import add_search_metadata

def repeat_link(record):
    """Surface a direct link to the most frequent detail, as in repeatedFindings()."""
    details = {}
    for group in record['groups']:
        for row in group['observations']:
            key = ' '.join(row['typeDesc'].lower().split())
            if not key or re.match(r'no (infractions?|violations?)\b', key):
                continue
            dates, uid = details.setdefault(key, (set(), row['unique_id']))
            dates.add(group['date'])
    dates, uid = max(details.values(), key=lambda pair: len(pair[0]), default=(set(), None))
    return {'repeat': uid} if len(dates) > 1 else {}

def folded(value): return unicodedata.normalize('NFKD',value).encode('ascii','ignore').decode().lower()
def encode(value): return json.dumps(value,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')

def display_address(value):
    # The source appends a literal missing-unit placeholder before postal codes.
    # Keep every other occurrence and retain the unchanged source value in details.
    return re.sub(r'\s+None(?=\s+[A-Z]\d[A-Z]\s*\d[A-Z]\d\s*$)', '', value)

def build_toronto(stage,tool):
    capture=json.loads((stage/'data/toronto-status.json').read_text());records=[];index=[]
    for shard in capture['shards']:
        if not re.fullmatch(r'toronto-capture/[a-f0-9]\.json',shard):raise ValueError('Invalid capture shard')
        records.extend(json.loads((stage/'data'/shard).read_text()))
    records.sort(key=lambda r:(r['name'].casefold(),r['id']))
    for record in records:
        record['source_address'] = record['address']
        record['address'] = display_address(record['address'])
    if len(records)!=capture['record_count']:raise ValueError('Toronto capture count mismatch')
    chunks=stage/'data/toronto';chunks.mkdir(exist_ok=True)
    for start in range(0,len(records),100):
        rows=records[start:start+100];payload=encode(rows);key=hashlib.sha256(payload.encode()).hexdigest()[:20]
        (chunks/(key+'.json')).write_text(payload)
        index.extend({k:r[k] for k in ['id','name','address','latest_date','latest_statuses']}|{'chunk':key}|repeat_link(r) for r in rows)
    meta={k:v for k,v in capture.items() if k!='records'}
    (stage/'data/toronto-index.json').write_text(encode(meta|{'records':index}))
    import shutil
    shutil.rmtree(stage/'data/toronto-capture')
    config=json.loads((stage/'config.json').read_text())
    guides=[('toronto','Toronto',records,'')]
    for item in config['toronto_streets']:
        rows=[r for r in records if folded(item['query']) in folded(r['address'])]
        if rows:guides.append(('toronto-'+item['slug'],item['label']+', Toronto',rows,item['query']))
    links=[]
    for slug,label,rows,query in guides:
        folder=stage/'guides'/slug;folder.mkdir(parents=True)
        title='Food inspection histories: '+label
        counts=Counter(s for r in rows for s in r['latest_statuses'])
        search='../../?'+urlencode({'jurisdiction':'TO','address':query})+'#status'
        summary=f'{len(rows):,} establishments in Toronto’s DineSafe download'
        if query:
            summary+=f' with “{query}” in the address'
        header=guide_header(title,'Toronto · DineSafe',summary+'. Checked '+capture["checked_at"][:10]+'.',
                            [('find','Search'),('streets','Streets'),('counts','Status counts'),('histories','Timelines'),('source','Source')])
        cards=[]
        for r in rows[:30]:
            url='../../?'+urlencode({'jurisdiction':'TO','id':r['id']})+'#status'
            cards.append(f'''<li><a href="{h(url)}">{h(r["name"])}</a>
<p>{h(r["address"])}</p><p>Latest recorded · {h(r["latest_date"])}<br>{h(" / ".join(r["latest_statuses"]))}</p>
<small>{len(r["groups"])} date/status groups</small></li>''')
        totals=''.join(f'<div><dt>{h(key)}</dt><dd>{value:,}</dd></div>' for key,value in sorted(counts.items()))
        url=tool['url']+'guides/'+slug+'/'
        description=f'{len(rows):,} Toronto establishments with dated food inspection histories, source wording and official links in {label}.'
        page=f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(title)} · Inspection Trail</title><meta name="description" content="{h(description)}">
<link rel="icon" type="image/svg+xml" href="../../inspection.svg">{guide_assets()}
<script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head>
<body class="guide" data-tool-id="{h(tool["id"])}">{header}<main>
{local_form("TO",query)}
{streets(((key,name) for key,name,*_ in guides),slug)}
<section id="counts" class="g-paper"><h2>Latest recorded status in this selection</h2>
<p class="notice">Toronto’s statuses describe the inspection date. A past Closed notice cannot establish whether a restaurant is closed today.</p>
<dl class="g-totals">{totals}</dl>
<p>Each count is a number of establishments. If Toronto lists multiple statuses for one establishment on its latest date, it appears in each applicable count.</p>
<a href="{h(search)}">Search all {len(rows):,} matching establishments →</a></section>
<section id="histories"><h2>Open a captured timeline</h2>
<p>First {len(cards)} names in alphabetical order. Match the address and check later reports. Each group combines observations by date and status. Two groups can refer to the same visit.</p>
<ul class="g-entries">{"".join(cards)}</ul><a href="#find">Back to search ↑</a></section>
<section class="sources" id="source"><h2>Source and dates</h2>
<p>City of Toronto, DineSafe. Open Government Licence – Toronto. Resource updated {h(capture["source_updated"] or "date not supplied")}. Retrieved {h(capture["checked_at"])}. The citywide file covers inspection dates from {h(capture["date_min"])} to {h(capture["date_max"])}. It can omit earlier visits. CoolCode groups observation rows by date and status and preserves all findings and outcomes. Address matches can miss alternate spellings.</p>
<p><a href="{PAGE}">Dataset and licence</a> · <a href="{OFFICIAL}">Official DineSafe lookup and definitions</a></p>
<p><a href="../../#packaged-food">How to check the UPC and date code on a packaged food</a> · <a href="https://coolcode.ca/waternotice/">Water Notice</a> · <a href="https://coolcode.ca/field-notes/provincial-records-without-false-equivalence/">How to compare provincial records</a> · <a href="../../">Nova Scotia and Toronto search</a></p></section></main></body></html>'''
        page=add_search_metadata(page,dict(tool,title=title,description=description,url=url))
        (folder/'index.html').write_text(page);links.append('<li><a href="./guides/'+slug+'/">'+h(label)+'</a> · '+str(len(rows))+' establishments</li>')
    main=stage/'index.html';main.write_text(main.read_text().replace('<!-- toronto-guides -->','<ul>'+''.join(links)+'</ul>').replace('<!-- toronto-count -->',f'{len(records):,}'))
