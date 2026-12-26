"""Optional offline UI test. Requires Playwright for Python and installed Chromium."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import sync_playwright


def check(ok, label):
    if not ok:
        raise ValueError(label)


def test(browser):
    page = browser.new_page(offline=True, viewport={'width':1336,'height':1010})
    errors = []
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('request',lambda r:errors.append(r.url) if not r.url.startswith('file:') else None)
    page.set_content((Path(__file__).resolve().parents[1] / 'index.html').read_text(encoding='utf-8'))
    page.set_default_timeout(3000)
    text = page.inner_text
    check(not errors, errors)
    if '--preview' in sys.argv:
        page.screenshot(path='/tmp/dtc-desktop.png')
    check('$1,846.06' in text('#count'), 'base')
    page.click('[data-jump="core"]')
    check('66 rows · $993.81' in text('#count'), 'core')
    page.click('[data-jump="missing"]')
    check('188 rows' in text('#count'), 'open hardware')
    page.click('[data-jump="none"]')
    check('692 rows · $29,533.72' in text('#count'),'master')
    page.select_option('#evidence', 'PARTIAL')
    check('5 rows' in text('#count'), 'partial')
    page.select_option('#view','gaps')
    check('2 rows · $69.00' in text('#count'), 'gaps')
    page.click('[data-jump="trial"]')
    check('273 rows · $3,011.52' in text('#count'), 'trial')
    page.select_option('#evidence', 'PCBA')
    check('93 rows · $95.65' in text('#count'), 'PCBA')
    page.select_option('#view','all')
    check('444 rows · no total' in text('#count'), 'overlaps')
    page.click('#reset')
    page.select_option('#evidence', 'LIST')
    check('60 rows · $910.42' in text('#count'), 'LIST')
    page.select_option('#evidence', 'LIMITED')
    check('68 rows · $935.64' in text('#count'), 'LIMITED')
    page.click('[data-jump="Hardware"]')
    check('12 rows · $303.27' in text('#count'),'area')
    page.click('#reset')
    page.click('[data-key="total_usd"]')
    check(page.get_attribute('#table th:last-child','aria-sort') == 'ascending','sort')
    page.fill('#search','NTS-450-148US')
    check('1 row · $133.39' in text('#count'),'search')
    page.click('[data-more]')
    check('30%' in text('.more') and 'I.INV90001' in text('.more'), 'offer terms')
    page.click('[data-more]')
    page.click('#reset')
    if '--preview' in sys.argv:
        page.evaluate("document.getElementById('ledger').scrollIntoView()")
        page.screenshot(path='/tmp/dtc-register.png')
    check(text('#newtotal') == '$436.66','anchor')
    page.fill('[aria-label="Inverter"]','173.41')
    check(text('#low') == '$1,023.32 left', 'duty')
    page.fill('[aria-label="Inverter"]','-2')
    check('Check inputs' in text('#newtotal'),'negative')
    page.click('#restore')
    for i, value in enumerate(['133.39','303.27','320.09','455.78','276.70','216.45','294.32','0']):
        page.locator('#inputrows input').nth(i).fill(value)
    check(text('#low') == '$500.00 over' and text('#high') == '$0.00 exactly', 'cap test')
    page.click('#restore')
    check(text('#newtotal') == '$436.66', 'reset')
    for w in [1336, 930, 750, 390, 320]:
        page.set_viewport_size({'width':w,'height':880})
        check(page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'),f'width {w}')
        if w == 390 and '--preview' in sys.argv:
            page.evaluate('window.scrollTo(0,0)')
            page.screenshot(path='/tmp/dtc-mobile.png')
    check(not errors,errors)
    page.close()
    print('Offline Chromium checks passed for evidence filters, price extensions, sensitivity and five viewport widths.')


if __name__ == '__main__':
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which('chromium'))
        test(browser)
        browser.close()
