"""Offline index, lazy report chunks and source-backed Toronto street guides."""
import json, hashlib, re, unicodedata
from html import escape as h
from urllib.parse import urlencode
from collections import Counter
from toronto import PAGE, OFFICIAL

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
        search=tool['url']+'?'+urlencode({'jurisdiction':'TO','address':query})+'#search'
        cards=''.join('<article class="card"><h2>'+h(r['name'])+'</h2><p>'+h(r['address'])+'</p><p>Latest published date: '+h(r['latest_date'])+' · '+h(' / '.join(r['latest_statuses']))+'</p><p>'+str(len(r['groups']))+' date/status groups in this capture. These are not necessarily separate inspection visits.</p><a href="'+h(tool['url']+'?'+urlencode({'jurisdiction':'TO','id':r['id']}))+'#search">Read the captured timeline</a></article>' for r in rows[:30])
        body='<h1>'+h(title)+'</h1><p>'+str(len(rows))+' establishments in Toronto’s DineSafe download'+(' whose address contains “'+h(query)+'”' if query else '')+'.</p><p class="notice">Statuses describe published inspections, not conditions today. Pass, Conditional Pass, Closed and Temporarily Not Operating retain Toronto’s meanings. A past Closed notice does not establish that a restaurant is closed now.</p><h2>Latest recorded status in this selection</h2><ul>'+''.join('<li>'+h(k)+': '+str(v)+' establishments</li>' for k,v in sorted(counts.items()))+'</ul><p>An establishment with multiple statuses on its latest date appears in each applicable count.</p><a href="'+h(search)+'">Search all '+str(len(rows))+' matching establishments</a><p>Showing the first '+str(min(30,len(rows)))+' names alphabetically; use the search for the rest.</p>'+cards
        body+='<h2>Source and dates</h2><p>City of Toronto, DineSafe. Open Government Licence – Toronto. Resource updated '+h(capture['source_updated'] or 'date not supplied')+'; retrieved '+h(capture['checked_at'])+'. Inspection dates in the citywide capture: '+h(capture['date_min'])+' to '+h(capture['date_max'])+'. This is the current downloadable window, not a complete lifetime history. CoolCode groups observation rows by date and status and preserves all findings and outcomes.</p><p><a href="'+PAGE+'">Dataset and licence</a> · <a href="'+OFFICIAL+'">Official DineSafe lookup and definitions</a></p><p><a href="../../#packaged-food">How to check the UPC and date code on a packaged food</a> · <a href="https://coolcode.ca/waternotice/">Water Notice</a> · <a href="https://coolcode.ca/field-notes/provincial-records-without-false-equivalence/">How to compare provincial records</a> · <a href="../../">Nova Scotia and Toronto search</a></p>'
        url='https://coolcode.ca'+tool['url']+'guides/'+slug+'/'
        page='<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+h(title)+' · Inspection Trail</title><meta name="description" content="'+h(str(len(rows))+' Toronto establishments with dated food inspection histories, source wording and official links in '+label,quote=True)+'"><link rel="canonical" href="'+url+'"><link rel="icon" type="image/svg+xml" href="../../inspection.svg"><link rel="stylesheet" href="../../style.css"><script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head><body data-tool-id="'+tool['id']+'"><header><a href="../../">Inspection Trail</a><p>No account · No ads · <a href="/about/#our-commitments">How CoolCode works</a></p></header><main>'+body+'</main></body></html>'
        (folder/'index.html').write_text(page);links.append('<li><a href="./guides/'+slug+'/">'+h(label)+'</a> · '+str(len(rows))+' establishments</li>')
    main=stage/'index.html';main.write_text(main.read_text().replace('<!-- toronto-guides -->','<ul>'+''.join(links)+'</ul>').replace('<!-- toronto-count -->',f'{len(records):,}'))
