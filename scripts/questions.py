"""Small, reproducible comparisons across published records within each jurisdiction."""
from collections import Counter, defaultdict
from datetime import date
from html import escape
from statistics import median
import gzip
import json


def toronto(rows):
    totals = Counter()
    for row in rows:
        days = defaultdict(set)
        for group in row['groups']:
            status = group['status']
            days[group['date']].add(status)
            if status == 'Pass':
                totals['pass_groups'] += 1
                if any(o['severity'] in ('M - Minor','S - Significant','C - Crucial') for o in group['observations']):
                    totals['graded_pass'] += 1
        ordered = sorted(days)
        for i, day in enumerate(ordered):
            if 'Conditional Pass' not in days[day]:
                continue
            totals['conditional'] += 1
            if i + 1 == len(ordered):
                totals['no_later'] += 1
                continue
            later = ordered[i + 1]
            totals['later'] += 1
            totals['only_pass'] += days[later] == {'Pass'}
            totals['two_days'] += (date.fromisoformat(later)-date.fromisoformat(day)).days <= 2
    return dict(totals)


def surrey(rows):
    visits = [v for r in rows for v in r['visits']]
    zero = [v for v in visits if v['critical'] == 0]
    return dict(rows=len(visits), follow=sum(v['type']=='Follow-Up' for v in visits),
                zero=len(zero), other=sum((v['other'] or 0)>0 for v in zero))


def quebec(rows):
    elapsed = []
    for r in rows:
        try:
            gap = (date.fromisoformat(r['published'])-date.fromisoformat(r['offence'])).days
        except (TypeError,ValueError):
            continue
        if gap >= 0:
            elapsed.append(gap)
    return dict(rows=len(rows), dated=len(elapsed), median=median(elapsed) if elapsed else None,
                year=sum(n>=365 for n in elapsed))


def build_questions(stage):
    data = stage/'data'
    def read(name):
        return json.loads((data/name).read_text())
    def compressed(name):
        return json.loads(gzip.decompress((data/name).read_bytes()))
    tm,sm,qm = [read(k+'-status.json') for k in ('toronto','surrey','quebec')]
    t = toronto(r for f in tm['shards'] for r in read(f))
    s = surrey(compressed('surrey.json.gz'))
    q = quebec(compressed('quebec.json.gz'))
    snapshot = {k:dict(checked=m['checked_at'],**values) for k,m,values in
                [('toronto',tm,t),('surrey',sm,s),('quebec',qm,q)]}
    (data/'questions.json').write_text(json.dumps(snapshot,indent=2)+'\n')
    cards = []
    def card(key,title,answer,note,source,label,query):
        checked=escape(snapshot[key]['checked'][:10])
        cards.append(f'<article><span class="eyebrow">{key.title().replace("Quebec","Québec")} · checked {checked}</span>'
                     f'<h3>{title}</h3><p>{answer}</p><p class="small">{note}</p>'
                     f'<a href="{source}">{label}</a> · <a href="{query}">Explore records</a></article>')
    if t.get('later'):
        card('toronto','What follows a conditional pass?',
             f'On <strong>{t.get("only_pass",0):,} of {t["later"]:,}</strong> occasions with a later date, the next date showed only Pass. '
             f'The next entry was within two calendar days in {t.get("two_days",0):,} cases.',
             f'Count each establishment and conditional date once. Skip same-day changes. '
             f'{t.get("no_later",0):,} had no later date in this file. A later entry may cover different issues.',
             tm['source'],'Toronto DineSafe','./guides/toronto/')
    if t.get('pass_groups'):
        card('toronto','Can a Pass still have findings?',
             f'<strong>{t.get("graded_pass",0):,} of {t["pass_groups"]:,}</strong> Pass entries included at least one observation graded minor, significant or crucial.',
             'Each entry groups observations for one establishment, date and status. Open the history to read the individual findings.',
             tm['source'],'Toronto DineSafe','./guides/toronto/')
    if s['rows']:
        card('surrey','Does zero critical mean nothing was found?',
             f'Of {s["zero"]:,} rows with zero critical findings, <strong>{s["other"]:,}</strong> still listed a non-critical finding. '
             f'Across all {s["rows"]:,} rows, {s["follow"]:,} were labelled follow-up.',
             f'City records span {sm["date_min"]} to {sm["date_max"]}. Missing critical counts are excluded from the zero group.',
             'https://www.arcgis.com/home/item.html?id=320cec8503034bb997d8f6e57690dd5d','City of Surrey','?jurisdiction=SU&amp;visit=Follow-Up')
    if q['dated']:
        card('quebec','How old can a newly published offence be?',
             f'The median gap from offence to publication was <strong>{q["median"]:,} days</strong>. '
             f'{q["year"]:,} of {q["dated"]:,} dated conviction rows took at least 365 days.',
             f'This includes time before judgment. Publications span {qm["earliest_publication"]} to {qm["latest_publication"]}. Check who operated the premises then.',
             'https://www.donneesquebec.ca/recherche/dataset/515374ee-ce34-464f-9875-7d1af3fa9b2a','MAPAQ','?jurisdiction=QC')
    return ('<section class="sources questions" id="questions"><h2>What can an inspection tell me?</h2>'
            '<p>Each answer uses one local file. Coverage and inspection rules vary by place.</p>'
            '<div class="answers">'+''.join(cards)+
            '<article><span class="eyebrow">Nova Scotia</span><h3>Did the inspector record a fix?</h3>'
            '<p>Open a history and read the status and remedy beside each finding. Compare the next date for the same issue. '
            'Silence on a later report cannot establish when a problem ended.</p>'
            '<p class="small">Only selected examples are saved here, so a provincial rate would be misleading.</p>'
            '<a href="./guides/nova-scotia/">Explore saved inspections</a></article></div>'
            '<p><a href="./data/questions.json">Counts behind these answers (JSON)</a></p></section>')
