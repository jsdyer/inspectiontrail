"""Confirm street scope and source-specific filters survive guide handoffs."""
from urllib.parse import urlsplit, parse_qs
from playwright.sync_api import expect


def check_guides(page, home):
    original = page.viewport_size
    page.set_viewport_size({'width': 320, 'height': 830})
    page.goto(home + 'guides/')
    finder = page.locator('#g-filter')
    links = page.locator('.g-lists a:visible')
    expect(finder).to_be_visible()
    total = links.count()
    assert total >= 3
    finder.fill('zzz-no-such-street')
    expect(links).to_have_count(0)
    assert 'zzz-' not in page.url
    page.click('#g-clear')
    expect(links).to_have_count(total)
    expect(finder).to_be_focused()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    for city, code in [('Toronto', 'TO'), ('Surrey', 'SU')]:
        page.goto(home + 'guides/')
        page.fill('#g-filter', city.lower())
        guide = page.locator('.g-lists a:visible').first
        expect(guide).to_contain_text(city)
        guide.click()
        area = page.locator('#streets a:not([aria-current])').first
        if area.count():
            area.click()
            assert page.input_value('.g-search [name=address]')
        street = page.input_value('.g-search [name=address]')
        expect(page.locator('#streets [aria-current]')).to_have_count(1)
        expect(page.locator('.g-entries li a').first).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        if code == 'SU':
            yr = page.locator('.g-search select option').nth(1).text_content()
            page.select_option('.g-search select', yr)
        else:
            expect(page.locator('.g-totals dt').first).to_be_visible()
        page.click('.g-search button')
        query = parse_qs(urlsplit(page.url).query, keep_blank_values=True)
        assert query['jurisdiction'] == [code] and query['address'] == [street]
        if code == 'SU':
            assert query['year'] == [yr]
        expect(page.locator('#jurisdiction')).to_have_value(code)
        expect(page.locator('#address')).to_have_value(street)
    page.set_viewport_size(original)
