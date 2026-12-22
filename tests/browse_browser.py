from playwright.sync_api import expect

def check_browse(page,home):
    page.goto(home)
    page.set_viewport_size({'width':320,'height':820})
    page.click('[data-region="TO"]')
    expect(page.locator('#status')).to_contain_text('Toronto capture')
    page.fill('#query','cafe')
    assert page.locator('#names option').count()>0
    page.click('#submit')
    expect(page.locator('#status')).to_contain_text('Toronto capture')
    page.select_option('#ordering','date')
    assert 'order=date' in page.get_by_role('link',name='Share this Toronto search').get_attribute('href')
    assert 'cafe' not in page.url
    shared=page.get_by_role('link',name='Share this Toronto search').get_attribute('href')
    page.goto(shared)
    expect(page.locator('#ordering')).to_have_value('date')
    entries=page.locator('#results .card')
    dates=entries.locator('p.small').all_text_contents()
    assert len(dates)>1 and dates[0][:27]>=dates[-1][:27]
    for item in (entries.first,entries.nth(1)):
        item.get_by_role('button',name='Watch establishment').click()
    page.click('#show-saved')
    expect(page.locator('#watch-term')).to_be_visible()
    page.fill('#watch-term','Not a real establishment xyz')
    expect(page.locator('#results .card:visible')).to_have_count(0)
    page.fill('#watch-term','')
    expect(page.locator('#results .card:visible')).to_have_count(2)
    page.click('#reset-form')
    expect(page.locator('#query')).to_have_value('')
    page.click('[data-region="NS"]')
    page.select_option('#mode','closures-year')
    expect(page.locator('#query')).to_be_disabled()
    page.click('#reset-form')
    expect(page.locator('#query')).to_be_enabled()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
