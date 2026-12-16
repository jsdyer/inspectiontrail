"""Toronto's current DineSafe CSV, preserving each published observation and date.

The source has no inspection ID. Rows are grouped for display by date and status;
these groups must never be described as a count of separate inspection visits.
"""
import csv, io, json, hashlib, re, urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = 'https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/package_show?id=dinesafe'
PAGE = 'https://open.toronto.ca/dataset/dinesafe/'
OFFICIAL = 'https://www.toronto.ca/community-people/health-wellness-care/health-programs-advice/food-safety/dinesafe/'
REQUIRED = {'unique_id','estId','estName','address','inspectionDate','inspectionStatus','observation','typeDesc','deficiencyDesc','severity','OutcomeDate','OutcomeDesc','amountFined'}

def clean(value):
    value = (value or '').strip()
    return '' if value in ('None', 'NULL') else value

def normalize(rows):
    records = {}; seen = set()
    for row in rows:
        if not REQUIRED.issubset(row): raise ValueError('DineSafe columns changed')
        key, date = row['estId'], row['inspectionDate']
        if not re.fullmatch(r'[A-Za-z0-9]{1,30}',key) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',date):
            raise ValueError('Invalid DineSafe establishment or inspection date')
        if not row['estName'].strip() or not row['inspectionStatus'].strip(): raise ValueError('Missing establishment/status')
        uid = row['unique_id']
        if not uid or uid in seen: raise ValueError('Missing or duplicate DineSafe observation ID')
        seen.add(uid)
        r = records.setdefault(key, {'id':key, 'name':row['estName'].strip(), 'address':row['address'].strip(), 'groups':{}})
        group = r['groups'].setdefault((date,row['inspectionStatus']), {'date':date,'status':row['inspectionStatus'],'observations':[]})
        group['observations'].append({k:clean(row[k]) for k in ['unique_id','observation','typeDesc','deficiencyDesc','severity','OutcomeDate','OutcomeDesc','amountFined']})
        # Keep any differing attribution on the exact published row.
        for key, field, base in [('sourceName','estName','name'), ('sourceAddress','address','address')]:
            if row[field].strip() != r[base]:
                group['observations'][-1][key] = row[field].strip() or 'Unspecified'
    result=[]
    for r in records.values():
        r['groups']=sorted(r['groups'].values(),key=lambda g:(g['date'],g['status']),reverse=True)
        r['latest_date']=r['groups'][0]['date']
        r['latest_statuses']=sorted({g['status'] for g in r['groups'] if g['date']==r['latest_date']})
        result.append(r)
    return sorted(result,key=lambda r:(r['name'].casefold(),r['id']))

def fetch(url,limit=100_000_000):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'CoolCode InspectionTrail (+https://coolcode.ca/inspectiontrail/)'}),timeout=90) as response:
        raw=response.read(limit+1)
    if len(raw)>limit: raise ValueError('DineSafe source exceeded size limit')
    return raw

def read_export(raw, source):
    # Toronto publishes the size in bytes of this exact downloadable CSV.
    # A lost final line can otherwise leave the same number of establishments.
    size = source.get('size')
    if type(size) is not int or size <= 0 or len(raw) != size:
        raise ValueError('DineSafe CSV size differs from the selected city edition')
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''), strict=True)
    fields = reader.fieldnames or []
    if len(set(fields)) != len(fields) or not REQUIRED.issubset(fields):
        raise ValueError('DineSafe columns changed or repeated')
    rows = []
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f'Wrong number of fields at DineSafe line {reader.line_num}')
        rows.append(row)
    return rows


def refresh(cache=None):
    package=json.loads((cache/'toronto-package.json').read_bytes()) if cache else json.loads(fetch(PACKAGE))['result']
    if package.get('license_id')!='open-government-licence-toronto': raise ValueError('Review changed DineSafe licence')
    candidates=[r for r in package['resources'] if r['name']=='Dinesafe.csv' and r['format'].upper()=='CSV']
    if len(candidates)!=1: raise ValueError('Review DineSafe resource selection')
    source=candidates[0]
    raw=(cache/'toronto.csv').read_bytes() if cache else fetch(source['url'])
    rows=read_export(raw,source);records=normalize(rows)
    if len(records)<1000: raise ValueError('DineSafe capture unexpectedly small; previous capture retained')
    now=datetime.now(timezone.utc).isoformat()
    capture={'schema':1,'checked_at':now,'source_updated':source.get('last_modified'), 'source':PAGE,'download_url':source['url'],'licence':'Open Government Licence – Toronto','sha256':hashlib.sha256(raw).hexdigest(),'row_count':len(rows),'record_count':len(records),'date_min':min(r['inspectionDate'] for r in rows),'date_max':max(r['inspectionDate'] for r in rows),'records':records}
    write_capture(capture)
    (ROOT/'web/data/toronto-status.json').write_text(json.dumps({k:v for k,v in capture.items() if k!='records'},indent=2)+'\n')
    print('Toronto:',len(records),'establishments;',len(rows),'published observation rows')
    return capture

def write_capture(capture):
    # Stable buckets keep daily commits small and avoid a single 50+ MB source file.
    folder=ROOT/'web/data/toronto-capture';folder.mkdir(exist_ok=True)
    buckets={format(i,'x'):[] for i in range(16)}
    for row in capture['records']:buckets[hashlib.sha256(row['id'].encode()).hexdigest()[0]].append(row)
    for key,rows in buckets.items():
        target=folder/(key+'.json');temporary=target.with_suffix('.tmp')
        temporary.write_text('[\n'+',\n'.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))for r in rows)+'\n]\n');temporary.replace(target)
    capture['shards']=['toronto-capture/'+k+'.json'for k in sorted(buckets)]


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--source-cache',type=Path);args=parser.parse_args();refresh(args.source_cache)
