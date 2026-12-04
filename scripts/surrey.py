"""Collect the two City of Surrey layers and join only exact tracking numbers."""
from collections import defaultdict
from datetime import datetime, timezone
from http.client import HTTPException
import gzip
import json
from pathlib import Path
import re
import time
from urllib.parse import urlencode
from urllib.request import urlopen

WEB = Path(__file__).resolve().parents[1] / 'web'
BASE = 'https://services5.arcgis.com/YRpe0VKTJytZSSIB/arcgis/rest/services/'
LAYERS = ['Restaurants', 'Fraser_Health_Restaurant_Inspection_Reports']


def now():
    return datetime.now(timezone.utc).isoformat()


def read(url):
    for attempt in range(3):
        try:
            with urlopen(url,timeout=45) as response:
                data=json.load(response)
            if 'error' in data:
                raise ValueError(str(data['error']))
            return data
        except (HTTPException,OSError,ValueError):
            if attempt==2:
                raise
            time.sleep(2**attempt)


def layer(name,request=read):
    base=BASE+name+'/FeatureServer/0'
    def get(path='',**params):
        return request(base+path+'?'+urlencode(dict(f='json',**params,_=int(time.time()*1000))))
    meta=get()
    stamp=meta['editingInfo']['dataLastEditDate']
    key=meta['objectIdField']
    count=get('/query',where='1=1',returnCountOnly='true')['count']
    rows=[]
    while len(rows)<count:
        result=get('/query',where='1=1',outFields='*',returnGeometry='false',orderByFields=key+' ASC',
                   resultOffset=len(rows),resultRecordCount=min(1000,meta['maxRecordCount']))
        batch=[x['attributes'] for x in result['features']]
        if not batch:
            raise ValueError('Incomplete '+name+' page')
        rows.extend(batch)
        print(name,len(rows),count,flush=True)
    if (not rows or len(rows)!=count or len({row[key] for row in rows})!=count
        or get()['editingInfo']['dataLastEditDate']!=stamp):
        raise ValueError('Changing or incomplete '+name+' layer')
    return datetime.fromtimestamp(stamp/1000,timezone.utc).isoformat(),rows


SOURCES={
    'Restaurant directory':'https://www.arcgis.com/home/item.html?id=7901c9e7847a441a8e0a0964724240bb',
    'Inspection rows':'https://www.arcgis.com/home/item.html?id=320cec8503034bb997d8f6e57690dd5d',
    'City of Surrey Open Data License':'https://opendata-surrey.hub.arcgis.com/pages/55089a19491a4fe59a41e059fd8af708',
    'Fraser Health reports and current lookup':'https://www.fraserhealth.ca/health-topics-a-to-z/food-safety/food-facilities-inspection-reports-and-violation-tickets',
}


def identifier(row):
    value=(row['TRACKINGNUMBER'] or '').strip()
    if not isinstance(value,str) or not re.fullmatch('[A-Za-z0-9-]{1,64}',value):
        raise ValueError('Invalid tracking number')
    return value


def normalize(directory,reports):
    names=defaultdict(set)
    for row in directory:
        fields=tuple(row[k].strip() for k in ('NAME','PHYSICALADDRESS','PHYSICALCITY'))
        if not all(fields) or fields[2].casefold()!='surrey':
            raise ValueError('Unexpected Surrey directory entry')
        names[identifier(row)].add(fields)
    visits=defaultdict(list)
    blank=0
    for row in reports:
        if all(row[k] is None for k in ('TRACKINGNUMBER','INSPECTIONDATE','INSPTYPE','NUMCRITICAL',
                                       'NUMNONCRITICAL','VIOLLUMP','HAZARDRATING')):
            blank+=1
            continue
        key=identifier(row)
        date=datetime.strptime(str(row['INSPECTIONDATE']),'%Y%m%d').date().isoformat()
        if not row['INSPTYPE'] or any(type(row[k]) is not int or row[k]<0 for k in ('NUMCRITICAL','NUMNONCRITICAL')):
            raise ValueError('Incomplete Surrey report')
        visits[key].append(dict(date=date,type=row['INSPTYPE'],critical=row['NUMCRITICAL'],
                                other=row['NUMNONCRITICAL'],finding=row['VIOLLUMP'],rating=row['HAZARDRATING'],
                                source_row=row['ObjectId']))
    records=[]
    for key in sorted(set(names)|set(visits)):
        # Never assign historical findings to an ambiguous directory match.
        name,address,town=next(iter(names[key])) if len(names.get(key,()))==1 else ('','','')
        entries=sorted(visits.get(key,()),key=lambda v:v['date'],reverse=True)
        records.append(dict(id=key,name=name,address=address,town=town,visits=entries))
    dates=[v['date'] for r in records for v in r['visits']]
    if not dates or not names:
        raise ValueError('Empty Surrey capture')
    counts=dict(record_count=len(dates),date_min=min(dates),date_max=max(dates),
                directory_rows=len(directory),directory_ids=len(names),report_ids=len(visits),
                matched_ids=sum(bool(r['name'] and r['visits']) for r in records),
                unassigned_rows=sum(len(r['visits']) for r in records if not r['name']),
                ambiguous_ids=sum(len(n)>1 for n in names.values()),blank_rows=blank)
    return records,counts


def refresh(root=WEB,fetch=layer):
    directory=root/'data'
    target=directory/'surrey.json.gz'
    status=directory/'surrey-status.json'
    previous=json.loads(status.read_text()) if status.exists() else {}
    try:
        directory_at,places=fetch(LAYERS[0])
        reports_at,visits=fetch(LAYERS[1])
        records,counts=normalize(places,visits)
        if (counts['matched_ids']<1 or counts['date_max']<previous.get('date_max','')
            or any(counts[k]<previous.get(k,0)*.65 for k in ('record_count','directory_ids','matched_ids'))
            or directory_at<previous.get('directory_updated','') or reports_at<previous.get('reports_updated','')):
            raise ValueError('Unexpected change in Surrey coverage')
    except (HTTPException,OSError,ValueError,KeyError,TypeError,AttributeError) as exc:
        if not previous or not target.exists():
            raise
        print(f'::warning::Surrey retained the previous capture ({exc})')
        meta=dict(previous,retained=True,last_attempt_at=now())
    else:
        stamp=now()
        meta=dict(schema=1,checked_at=stamp,last_attempt_at=stamp,retained=False,
                  directory_updated=directory_at,reports_updated=reports_at,**counts)
        raw=json.dumps(records,ensure_ascii=False,separators=(',',':')).encode()
        target.write_bytes(gzip.compress(raw,mtime=0))
    status.write_text(json.dumps(meta,indent=2)+'\n')
    print('Surrey',meta)


if __name__=='__main__':
    refresh()
