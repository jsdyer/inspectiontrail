from guides_browser import check_guides
from visits_browser import check_visits
from browse_browser import check_browse
"""Exercise the real built app at its GitHub project subpath."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, os, shutil, tempfile, threading
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class QuietHandler(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass

def main():
 screenshots=ROOT/'browser-checks';screenshots.mkdir(exist_ok=True)
 with tempfile.TemporaryDirectory() as temp:
  shutil.copytree(ROOT/'dist',Path(temp)/ROOT.name)
  server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=temp));threading.Thread(target=server.serve_forever,daemon=True).start()
  try:
   with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH'),args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1280,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.route('**/assets/tool-metrics.js',lambda route:route.fulfill(status=200,body=''))
    page.route('https://tile.openstreetmap.org/**',lambda route:route.abort())
    page.goto(f'http://127.0.0.1:{server.server_port}/{ROOT.name}/');page.locator('.card').first.wait_for()
    page.set_viewport_size({'width':320,'height':700})
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert page.locator('#questions article').count() >= 4
    assert page.locator('#query').bounding_box()['y'] < 700
    page.set_viewport_size({'width':1280,'height':1000})
    assert all(page.locator('#'+field).input_value()=='' for field in ['query','town','address'])
    assert 'Saved example' in page.locator('#status').inner_text()
    page.locator('#examples summary').click()
    page.locator('#starters button').first.click()
    assert any(page.locator('#'+field).input_value() for field in ['query','town','address']) or page.locator('#mode').input_value()!='search'
    page.get_by_role('link',name='Checking a packaged food for a recall?').click()
    guide=page.locator('#packaged-food')
    assert guide.get_by_role('link',name='search Canadian Food Inspection Agency notices in Recall Radar').get_attribute('href')=='https://coolcode.ca/recallradar/?issuer=CFIA#search-title'
    assert '8 902550 003475' in guide.inner_text()
    page.locator('.card').first.get_by_role('button',name='Read inspection history',exact=True).click()
    page.locator('.report').first.wait_for();assert 'Inspected' in page.locator('.report').first.inner_text()
    assert page.locator('.comparison').first.is_visible()
    assert page.locator('.report a').first.get_attribute('href').endswith('/Request.aspx')
    with page.expect_download() as download:
     page.locator('.report button').first.click()
    assert '/Request.aspx' in Path(download.value.path()).read_text()
    page.locator('.card').first.get_by_role('button',name='Watch establishment',exact=True).click()
    assert page.locator('#watch-count').inner_text()=='1'
    page.reload();page.locator('.card').first.wait_for();page.locator('#show-saved').click()
    assert page.locator('#watch-count').inner_text()=='1'
    assert page.evaluate('document.activeElement.id')=='status'
    assert page.locator('.card').count()==1
    payload={'fetched_at':'2026-11-25T12:00:00Z','data':{'source_updated':'24 Nov, 2026 3:12 AM','total':1,'truncated':False,'establishments':[{'id':'999','name':'<img src=x onerror=alert(1)> New Cafe','address':'123 New Town'}]}}
    page.route('**/api/inspectiontrail/search?**',lambda route:route.fulfill(status=200,json=payload))
    page.locator('#query').fill('Any New Cafe');page.locator('#town').fill('');page.locator('#submit').click()
    page.get_by_role('heading',name='<img src=x onerror=alert(1)> New Cafe').wait_for()
    assert page.locator('#results img').count()==0
    assert '1 listing ·' in page.locator('#status').inner_text()
    repeat=page.get_by_role('link',name='Link to repeat this live search')
    assert 'q=Any+New+Cafe' in repeat.get_attribute('href') and 'lookup=1' in repeat.get_attribute('href')
    repeat.click()
    page.get_by_role('heading',name='<img src=x onerror=alert(1)> New Cafe').wait_for()
    page.locator('#query').fill('New Cafe')
    page.locator('#submit').click()
    page.wait_for_function("!location.search && document.querySelector('#status a').href.includes('q=New+Cafe')")
    page.route('**/api/inspectiontrail/search?**',lambda route:route.fulfill(status=502,json={'error':{'message':'The provincial source is unavailable.'}}))
    page.locator('#query').fill('Another Cafe');page.locator('#submit').click()
    page.wait_for_function("document.querySelector('#status').textContent.includes('previous results')")
    assert page.locator('#previous-results .card').first.is_hidden()
    assert 'Another Cafe' in page.inner_text('#status')
    assert page.locator('#status a').get_attribute('href').endswith('/Request.aspx')
    page.click('#previous-results summary')
    assert 'New Cafe' in page.locator('#results').inner_text()
    shared={'fetched_at':payload['fetched_at'],'data':dict(payload['data'],total=2,establishments=[
     dict(id='88',name=name,address=street,shared_report=True)
     for name,street in [('Market','First St'),('Other Market','Second St')]])}
    page.route('**/api/inspectiontrail/search?**',lambda route:route.fulfill(status=200,json=shared))
    with page.expect_request('**/api/inspectiontrail/search?**') as retry:
     page.get_by_role('button',name='Retry this search').click()
    assert 'q=Another+Cafe' in retry.value.url
    page.get_by_role('heading',name='Other Market').wait_for()
    assert page.locator('#previous-results').count()==0
    assert '2 listings' in page.inner_text('#status')
    cards=page.locator('#results .card')
    assert 'Several provincial listings' in cards.first.inner_text()
    page.route('**/api/inspectiontrail/report?**',lambda route:route.fulfill(status=502,body='Bad gateway'))
    cards.first.get_by_role('button',name='Read inspection history').click()
    cards.first.get_by_role('button',name='Retry inspection history').wait_for()
    assert cards.first.locator('.lookup-error a').get_attribute('href').endswith('/Request.aspx')
    report={'fetched_at':payload['fetched_at'],'data':{'source_updated':'Today','report':{
     'id':'88','name':'Official Market','address':'Third Street','advisories':[],
     'inspections':[dict(date='Yesterday',summary='Example',findings=[])]}}}
    page.route('**/api/inspectiontrail/report?**',lambda route:route.fulfill(status=200,json=report))
    cards.first.get_by_role('button',name='Retry inspection history').click()
    cards.first.locator('.report').wait_for()
    assert all(t in cards.first.locator('.report').inner_text() for t in ['differs','Official Market','Third Street'])
    cards.first.get_by_role('button',name='Watch establishment').click()
    cards.last.get_by_role('button',name='Watch establishment').click()
    page.reload()
    page.click('#show-saved')
    for name in ['Market','Other Market']:
     card=cards.filter(has=page.get_by_role('heading',name=name,exact=True))
     card.get_by_role('button',name='Remove from watchlist').click()
    assert cards.count()==1
    page.route('**/api/inspectiontrail/search?**',lambda route:route.fulfill(status=502,body='Bad gateway'))
    page.goto(f'http://127.0.0.1:{server.server_port}/{ROOT.name}/?jurisdiction=NS&lookup=1&mode=current-warnings')
    page.get_by_text('Current warnings unavailable',exact=True).wait_for()
    assert not page.locator('#mode option[value=current-warnings]').count()
    with page.expect_request('**/api/inspectiontrail/search?**') as past:
     page.get_by_role('button',name='Search warnings from the past 12 months').click()
    assert 'mode=warnings-year' in past.value.url
    page.goto(f'http://127.0.0.1:{server.server_port}/{ROOT.name}/?jurisdiction=NS&lookup=1&q=food')
    page.get_by_role('button',name='Retry this search').wait_for()
    assert page.locator('#previous-results').count()==0
    assert 'previous results' not in page.inner_text('#status')
    assert page.locator('#status a').get_attribute('href').endswith('/Request.aspx')
    page.screenshot(path=str(screenshots/'desktop.png'),full_page=True)
    page.set_viewport_size({'width':390,'height':844})
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    page.screenshot(path=str(screenshots/'mobile.png'),full_page=True)
    assert page.locator('#other-jurisdictions').is_visible()
    assert page.get_by_role('link',name='official Canada-wide directory').get_attribute('href').startswith('https://inspection.canada.ca/')
    assert 'not searched here' in page.locator('#other-jurisdictions').inner_text()
    page.locator('[data-region="TO"]').click()
    page.wait_for_function("document.querySelector('#status').textContent.startsWith('Toronto capture')")
    assert page.locator('#mode').is_hidden() and page.locator('#town').is_hidden()
    page.locator('#query').fill('cafe');page.locator('#submit').click()
    assert page.evaluate('document.activeElement.id')=='status'
    assert page.locator('#status time').last.get_attribute('datetime')==page.locator('#status time').last.get_attribute('title')
    assert 'q=cafe' in page.get_by_role('link',name='Share this Toronto search').get_attribute('href')
    assert 'q=cafe' not in page.url
    page.wait_for_function("document.querySelector('#status').textContent.startsWith('Toronto capture')")
    page.get_by_role('link',name='Checking a packaged food for a recall?').click()
    guide=page.locator('#packaged-food')
    assert guide.get_by_role('link',name='search Canadian Food Inspection Agency notices in Recall Radar').get_attribute('href')=='https://coolcode.ca/recallradar/?issuer=CFIA#search-title'
    assert '8 902550 003475' in guide.inner_text()
    page.locator('.card').first.get_by_role('button',name='Read inspection history',exact=True).click()
    page.get_by_role('heading',name='Toronto DineSafe timeline').wait_for()
    assert 'Published severity' in page.locator('.report').inner_text() or 'No enforcement outcome' in page.locator('.report').inner_text()
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    assert page.get_by_role('link',name='City of Toronto DineSafe data',exact=True).get_attribute('href')=='https://open.toronto.ca/dataset/dinesafe/'
    with page.expect_download() as download:
     page.locator('.report button').first.click()
    assert '/dataset/dinesafe/' in Path(download.value.path()).read_text()
    page.get_by_role('link',name='Link to this establishment').click()
    page.wait_for_function("document.querySelector('#status').textContent.includes('Toronto capture · 1 match')")
    assert page.locator('.card').count()==1
    page.locator('.card').first.get_by_role('button',name='Read inspection history',exact=True).click()
    page.get_by_role('heading',name='Toronto DineSafe timeline').wait_for()
    page.screenshot(path=str(screenshots/'toronto-mobile.png'),full_page=True)
    expected_id=page.evaluate("new URL(location.href).searchParams.get('id')")
    page.get_by_role('button',name='Watch establishment',exact=True).click()
    page.reload()
    page.locator('#show-saved').click()
    page.get_by_role('button',name='Find this Toronto establishment').click()
    page.wait_for_function("document.querySelector('#status').textContent.includes('Toronto capture · 1 match')")
    assert page.evaluate("new URL(location.href).searchParams.get('id')")==expected_id
    page.locator('#show-saved').click()
    page.locator('.card').filter(has_text='Find this Toronto establishment').get_by_role('button',name='Remove from watchlist').click()
    page.reload()
    page.locator('#show-saved').click()
    assert page.locator('.card').count()==1
    assert page.get_by_role('button',name='Run saved search').is_visible()
    page.goto(f'http://127.0.0.1:{server.server_port}/{ROOT.name}/guides/nova-scotia/')
    picker=page.locator('#datebook-establishment')
    assert picker.is_visible()
    history=page.locator('.est-history:visible')
    assert history.count()==1
    calendar=history.locator('.visit-cell[href]')
    calendar.first.click()
    assert calendar.first.get_attribute('aria-current')=='true'
    entry=history.locator('.visit-group:visible a').first
    date=entry.inner_text()
    establishment=history.locator('h3').first.inner_text()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.screenshot(path=str(screenshots/'nova-scotia-mobile.png'))
    entry.click()
    page.wait_for_function("document.activeElement.hasAttribute('data-inspection-date')")
    assert page.evaluate('document.activeElement.dataset.inspectionDate')==date
    assert page.get_by_role('heading',name=establishment,exact=True).is_visible()
    page.go_back()
    assert page.locator('.visit-cell[aria-current]').count()==1
    page.locator('input[name=address]').fill('Barrington')
    page.route('**/api/inspectiontrail/search?**',lambda route:route.fulfill(status=200,json=payload))
    with page.expect_request('**/api/inspectiontrail/search?**') as request:
     page.get_by_role('button',name='Search provincial reports').click()
    assert 'address=Barrington' in request.value.url
    page.get_by_role('heading',name='<img src=x onerror=alert(1)> New Cafe').wait_for()
    static=browser.new_page(java_script_enabled=False,viewport={'width':320,'height':700})
    static.goto(f'http://127.0.0.1:{server.server_port}/{ROOT.name}/guides/nova-scotia/')
    assert static.locator('.est-history:visible').count()>0
    assert static.get_by_role('link',name='open Nova Scotia’s official food inspection search').is_visible()
    assert static.evaluate('document.documentElement.scrollWidth<=innerWidth')
    static.close()
    page.set_viewport_size({'width':320,'height':700})
    page.goto(f'http://127.0.0.1:{server.server_port}/{ROOT.name}/?jurisdiction=QC&town=Montréal')
    page.locator('.qc-card').first.wait_for()
    assert page.locator('#mode').is_hidden()
    assert page.locator('#qc-credit').count()==1
    page.locator('.qc-card summary').first.click()
    assert page.locator('.qc-card details [lang=fr]').first.is_visible()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.get_by_role('button',name='Show more convictions').click()
    assert page.locator('.qc-card').count()>25
    page.locator('#query').fill('no-matching-fixture-xxxx')
    page.locator('#submit').click()
    page.get_by_text('No matching conviction',exact=False).first.wait_for()
    assert 'no-matching-fixture' not in page.url and 'town=' not in page.url
    assert 'no-matching-fixture' in page.get_by_role('link',name='Share this search').get_attribute('href')
    page.locator('[data-region="NS"]').click()
    assert page.locator('#mode').is_visible()
    assert page.locator('#qc-help').is_hidden()
    # Hold a deep-linked capture while switching provinces. A late result must not replace Nova Scotia.
    pending=[]
    page.route('**/data/quebec.json*',lambda route:pending.append(route))
    page.goto(f'http://127.0.0.1:{server.server_port}/{ROOT.name}/?jurisdiction=QC',wait_until='commit')
    page.wait_for_function("document.querySelector('#status')?.textContent.includes('Loading Québec')")
    page.locator('[data-region="NS"]').click()
    assert pending
    pending[0].fulfill(status=503,body='')
    page.wait_for_load_state()
    assert 'Saved example' in page.locator('#status').inner_text()
    base=f'http://127.0.0.1:{server.server_port}/{ROOT.name}/'
    # Exercise deep links against the current Toronto capture, independent of any one business.
    records=json.loads((ROOT/'dist/data/toronto-index.json').read_text())['records']
    candidate=next(row for row in records if row.get('repeat') and row['address'][:1].isdigit())
    page.set_viewport_size({'width':320,'height':800})
    address=base+'?jurisdiction=TO&id='+candidate['id']
    page.goto(address)
    page.get_by_text('Compare repeated findings',exact=True).click()
    panel=page.locator('.repeat-panel')
    panel.locator('.repeat-detail').wait_for()
    assert panel.locator('a[href*="row="]').count()>=2
    assert page.locator('.building-lookup a').get_attribute('href').startswith('/buildingreport/?city=toronto&q=')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    panel.locator('a[href*="row="]').first.click()
    page.locator('.linked-row').wait_for()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.goto(address+'&compare=expired')
    page.locator('.report .notice[data-target]').wait_for()
    assert not panel.locator('.repeat-detail').count()
    page.set_viewport_size({'width':360,'height':844})
    page.goto(base+'guides/surrey/')
    page.locator('a[href*="&id="]').first.click()
    page.locator('.su-card details[open] .timeline').first.wait_for()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.screenshot(path=str(screenshots/'surrey.png'))
    with page.expect_download() as download:
     page.get_by_role('button',name='Download this dated report').click()
    assert 'Tracking number' in Path(download.value.path()).read_text()
    page.get_by_role('button',name='Watch establishment',exact=True).click()
    page.reload()
    page.locator('#show-saved').click()
    page.get_by_role('button',name='Find this Surrey history').click()
    page.locator('.su-card details[open]').wait_for()
    page.locator('.su-card').get_by_role('button',name='Remove from watchlist').click()
    page.get_by_text('Clear Surrey filters',exact=True).click()
    page.locator('.su-card').first.wait_for()
    page.locator('#su-visit').select_option('Follow-Up')
    page.locator('#submit').click()
    page.locator('.su-card summary').first.click()
    page.locator('.su-card').first.get_by_text('Matches your visit filters',exact=True).first.wait_for()
    assert 'visit=Follow-Up' in page.get_by_text('Share this Surrey search').get_attribute('href')
    page.locator('#su-finding').fill('no-such-finding-in-test')
    page.locator('#submit').click()
    page.get_by_text('No match in this city download.',exact=False).wait_for()
    page.locator('[data-region="NS"]').click()
    assert page.locator('#su-visit').is_hidden()
    page.route('**/data/latest.json*',lambda route:route.fulfill(status=503,body=''))
    page.goto(base)
    page.wait_for_function("document.querySelector('#status').textContent.includes('Saved examples are unavailable')")
    assert page.locator('#submit').is_enabled()
    page.locator('[data-region="TO"]').click()
    page.wait_for_function("document.querySelector('#status').textContent.startsWith('Toronto capture')")
    assert not errors,errors
    extra=browser.new_page(viewport={'width':1280,'height':860})
    extra.route('**/assets/tool-metrics.js',lambda route:route.fulfill(status=200,body=''))
    extra.on('pageerror',lambda e:errors.append(str(e)))
    check_guides(extra,base)
    check_visits(extra,base)
    check_browse(extra,base)
    assert not errors,errors;browser.close()
   print('Browser task, persistence, safe text, source failures and mobile layout passed')
  finally:server.shutdown()
if __name__=='__main__':main()
