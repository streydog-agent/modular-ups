"""Render the current display meshes for static fallbacks without a server."""
from argparse import ArgumentParser
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


def local_scene(page, www, mode='Module'):
    def respond(route):
        url = urlsplit(route.request.url)
        assert url.hostname == '127.0.0.1'
        route.fulfill(path=www/Path(url.path).name)

    page.context.set_offline(True)
    page.route('**/*', respond)
    page.goto('http://127.0.0.1/index.html?view='+mode.lower())
    page.wait_for_selector('#stage[aria-busy=false]')
    assert page.locator('#model').is_visible()
    assert page.evaluate('mode') == mode and page.evaluate('gl.getError()===0')
    assert page.evaluate('focus') == ('Inside' if mode=='Module' else 'Full kit')


def capture(browser, www, target, mode='Module'):
    page = browser.new_page(viewport={'width': 1100 if mode=='Module' else 1440, 'height': 840})
    local_scene(page, www, mode)
    page.add_style_tag(content='header,footer{display:none}.upper,#tools,#compass,#scale{visibility:hidden}')
    page.evaluate("size()")
    page.locator('#stage').screenshot(path=target)
    page.close()


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('www', type=Path)
    parser.add_argument('target', type=Path)
    parser.add_argument('--kit-target', type=Path)
    parser.add_argument('--chromium', default='/usr/bin/chromium')
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium,
                                     headless=True, args=['--enable-unsafe-swiftshader'])
        capture(browser, args.www, args.target)
        if args.kit_target:
            capture(browser, args.www, args.kit_target, 'Deployed')
        browser.close()
