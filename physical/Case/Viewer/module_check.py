"""Exercise the real S01 assets, controls, close-ups and mobile camera in Chromium."""
from argparse import ArgumentParser
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

from capture import local_scene
from check import touch


def exercise(browser, source, pictures, width, height):
    mobile = width < 1000
    page = browser.new_page(viewport=dict(width=width, height=height), has_touch=mobile,
                            is_mobile=mobile, device_scale_factor=2 if mobile else 1)
    errors, requests = [], []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: requests.append(r.url))
    if isinstance(source, str):
        response = page.goto(source)
        assert response.ok, (response.status, page.title())
        assert page.locator('#stage').count() == 1, page.title()
    elif source.is_dir():
        local_scene(page, source)
    else:
        page.context.set_offline(True)
        page.set_content(source.read_text())
    page.wait_for_selector('#stage[aria-busy=false]')
    assert page.evaluate("mode==='Module' && focus==='Inside' && !layers.has('Housing')"), errors
    assert page.evaluate("layouts.Module.filter(visible).every(o=>o.still.count>0)")
    assert page.evaluate("layouts.Module.filter(o=>o.layer==='Wiring').length===3")
    activate = page.tap if mobile else page.click
    initial = page.evaluate('[yaw,pitch,zoom,center]')
    if pictures:
        page.screenshot(path=pictures/f'module-{width}.png')
    activate('#housing')
    assert page.evaluate("layers.has('Housing') && layouts.Module.every(visible)")
    if pictures:
        page.screenshot(path=pictures/f'assembled-{width}.png')
    activate('#housing')
    assert page.evaluate("!layers.has('Housing') && layers.size===5")
    for i in range(1, 6):
        selector = f'#layers button:nth-child({i})'
        activate(selector)
        assert page.locator(selector).get_attribute('aria-pressed') == 'false'
        assert page.evaluate('layers.size===4')
        activate(selector)
    print(width, 'all six layers toggled independently', flush=True)
    x, y = width/2, height*.44
    if mobile:
        cdp = page.context.new_cdp_session(page)
        touch(cdp, 'Start', (x, y))
        touch(cdp, 'Move', (x+60, y-36))
        touch(cdp, 'End')
    else:
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x+60, y-36, steps=3)
        page.mouse.up()
    camera = page.evaluate('[yaw,pitch,zoom,center]')
    assert camera[:2] != initial[:2]
    if mobile:
        touch(cdp, 'Start', (x-40, y), (x+40, y))
        touch(cdp, 'Move', (x-70, y-20), (x+70, y-20))
        touch(cdp, 'End')
    else:
        page.mouse.wheel(0, -150)
        page.mouse.down(button='right')
        page.mouse.move(x+85, y-55)
        page.mouse.up(button='right')
    assert page.evaluate('zoom') > camera[2]
    assert page.evaluate('center') != camera[3]
    assert page.evaluate('[yaw,pitch]') == camera[:2]
    activate('#fit')
    assert page.evaluate('[yaw,pitch,zoom,center]') == camera
    activate('#reset')
    assert page.evaluate('[yaw,pitch,zoom,center]') == initial
    print(width, 'rotation, zoom, pan, fit and reset passed', flush=True)
    for board in ('Power', 'Control'):
        activate('#'+board.lower())
        assert page.evaluate('[...layers]') == [board]
        assert page.evaluate('layouts.Module.filter(visible).length') == 1
        if pictures:
            page.screenshot(path=pictures/f'{board}-{width}.png')
    for name in ('Battery plug', 'Rail A', 'Rail B', 'Fuse holders', 'Full harness',
                 'Board links', 'Power leads', 'Assembled'):
        page.select_option('#detail', name)
        assert page.evaluate('focus') == name
        assert page.evaluate("layouts.Module.some(region) && Number.isFinite(zoom)")
        if pictures and name in ('Board links', 'Full harness', 'Rail A', 'Power leads'):
            page.screenshot(path=pictures/f'{name.replace(" ", "-")}-{width}.png')
    activate('#inside')
    assert page.evaluate('[yaw,pitch,zoom,center]') == initial
    if mobile:
        for w, h in ((320, 568), (360, 740), (390, 844), (412, 915), (568, 320),
                     (667, 375), (844, 390), (768, 1024)):
            page.set_viewport_size(dict(width=w, height=h))
            assert page.evaluate('''[...document.querySelectorAll('#modes button,#inspect button,#layers button')].every(
                b=>b.scrollWidth<=b.clientWidth+1 && b.getBoundingClientRect().right<=innerWidth+1)
                && document.documentElement.scrollWidth<=innerWidth'''), w
    assert page.evaluate('gl.getError()===0') and not errors, errors
    if isinstance(source, Path) and source.is_file():
        assert not requests, requests
    else:
        assert len({urlsplit(url).netloc for url in requests}) == 1, requests
        assert not any('/kit-' in url for url in requests), requests
    print(width, 'two boards, connector and wiring views, layout and network checks passed', flush=True)
    page.close()


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('source', help='Staged web folder, offline Module HTML, or deep link')
    parser.add_argument('--pictures', type=Path)
    parser.add_argument('--chromium', default='/usr/bin/chromium')
    args = parser.parse_args()
    if args.pictures:
        args.pictures.mkdir(parents=True, exist_ok=True)
    source = args.source if args.source.startswith('http') else Path(args.source)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium, headless=True,
                                     args=['--enable-unsafe-swiftshader'])
        for w, h in ((390, 844), (1365, 800)):
            exercise(browser, source, args.pictures, w, h)
        browser.close()
