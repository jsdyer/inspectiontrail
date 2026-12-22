"""Exercise local timeline filtering, navigation and provincial date links."""
import json
from pathlib import Path
from urllib.parse import urlencode
from playwright.sync_api import expect

def check_visits(page,home):
    size=page.viewport_size
    data=Path(__file__).resolve().parents[1]/'dist'/'data'
    reports=(r for capture in json.loads((data/'latest.json').read_text())['captures']
             for r in capture['reports'].values())
    report=max(reports,key=lambda r:len(r['inspections']))
    page.set_viewport_size({'width':320,'height':815})
    page.goto(home+'?'+urlencode({'jurisdiction':'NS','capture':report['id']}))
    search=page.get_by_label('Search dated entries')
    expect(search).to_be_visible()
    timeline=page.locator('.dated-entries .timeline:visible')
    expect(timeline).to_have_count(len(report['inspections']))
    search.fill('unknown-visit-fixture-xyz')
    expect(timeline).to_have_count(0)
    expect(page.locator('.comparison')).to_be_visible()
    assert 'unknown-visit' not in page.url
    page.locator('.visit-clear').click()
    expect(search).to_be_focused()
    date=report['inspections'][-1]['date']
    search.fill(date)
    expect(timeline.first.locator('h3 mark').first).to_be_visible()
    page.locator('.visit-go').click()
    assert page.evaluate("document.activeElement.dataset.inspectionDate")==date
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    timeline.last.locator('.visit-return').click()
    expect(search).to_be_focused()
    timeline.last.get_by_text('Link to this dated entry').click()
    page.wait_for_function("document.activeElement.hasAttribute('data-inspection-date')")
    assert page.evaluate("document.activeElement.dataset.inspectionDate")==date
    expect(timeline).to_have_count(len(report['inspections']))

    rows=json.loads((data/'surrey.json').read_text())['records']
    row=next(row for row in rows if len({v['type'] for v in row['visits'] if v['type']})>1)
    kind=row['visits'][0]['type']
    page.goto(home+'?'+urlencode({'jurisdiction':'SU','id':row['id'],'visit':kind}))
    page.locator('.visit-limit input').check()
    expect(timeline).to_have_count(sum(v['type']==kind for v in row['visits']))
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.set_viewport_size(size)
    page.locator('.visit-clear').click()
    expect(timeline).to_have_count(len(row['visits']))
