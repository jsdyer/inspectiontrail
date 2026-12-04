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
    assert page.locator('.report a').first.get_attribute('href').endswith('/Request.aspx')
    with page.expect_download() as download:
     page.locator('.report button').first.click()
    assert '/Request.aspx' in Path(download.value.path()).read_text()
    page.locator('.card').first.get_by_role('button',name='Watch establishment',exact=True).click()
    page.reload();page.locator('.card').first.wait_for();page.locator('#show-saved').click()
    assert page.locator('.card').count()==1
    payload={'fetched_at':'2026-11-25T12:00:00Z','data':{'source_updated':'24 Nov, 2026 3:12 AM','total':1,'truncated':False,'establishments':[{'id':'999','name':'<img src=x onerror=alert(1)> New Cafe','address':'123 New Town'}]}}
    page.route('**/api/inspectiontrail/search?**',lambda route:route.fulfill(status=200,json=payload))
    page.locator('#query').fill('Any New Cafe');page.locator('#town').fill('');page.locator('#submit').click()
    page.get_by_role('heading',name='<img src=x onerror=alert(1)> New Cafe').wait_for()
    assert page.locator('#results img').count()==0
    assert '1 establishment ·' in page.locator('#status').inner_text()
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
    assert 'New Cafe' in page.locator('#results').inner_text()
    page.screenshot(path=str(screenshots/'desktop.png'),full_page=True)
    page.set_viewport_size({'width':390,'height':844})
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    page.screenshot(path=str(screenshots/'mobile.png'),full_page=True)
    page.locator('#jurisdiction').select_option('TO')
    page.wait_for_function("document.querySelector('#status').textContent.startsWith('Toronto capture')")
    page.locator('#query').fill('cafe');page.locator('#submit').click()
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
    assert not errors,errors;browser.close()
   print('Browser task, persistence, safe text, source failures and mobile layout passed')
  finally:server.shutdown()
if __name__=='__main__':main()
