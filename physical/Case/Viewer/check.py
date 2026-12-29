"""Exercise the viewer in Chromium, including emulated two-finger gestures."""
from argparse import ArgumentParser
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
from capture import local_scene


def touch(cdp, kind, *points):
    cdp.send('Input.dispatchTouchEvent', {
        'type': 'touch'+kind,
        'touchPoints': [dict(x=x, y=y, id=i+1) for i, (x, y) in enumerate(points)]
    })


def inventory(page):
    layouts = page.evaluate("""Object.fromEntries(['Deployed','Split','Packed','Closed'].map(
      k => [k, layouts[k].map(o=>[o.label,o.key,o.layer,o.still.count,o.moving?.count || 0])]
    ))""")
    for mode, entries in layouts.items():
        items = {label:(key,layer,still,moving) for label,key,layer,still,moving in entries}
        installed = mode=='Deployed'
        assert len(items)==len(entries)=={'Deployed':53,'Split':73,'Packed':73,'Closed':74}[mode]
        if not installed:
            assert items['Lift'][:2]==('Slings','Base')
            assert ('Roof' in items)==(mode=='Closed')
        for station in range(1,4):
            prefix = f'S0{station}_'
            if installed:
                assert items[prefix+'Witness'][:2]==('Fixture','Fixture')
            for pole in 'PN':
                for label, expected in (
                    ('Jaw','Open' if installed else 'Jaw'),
                    ('Heel','HeelDeployed' if installed else 'HeelPacked'),
                    ('Grip','Fanout'),
                    ('Cable','Deployed' if installed else 'Packed')):
                    key, layer, still, moving = items[prefix+label+pole]
                    variant = str(station) if installed and label=='Cable' else ''
                    assert key==expected+pole+variant and layer=='Leads' and min(still,moving)>0, key
    assert page.evaluate('gl.getError()===0')


def check(browser, url, w, h, pictures=None):
    mobile = w < 1000
    page = browser.new_page(viewport=dict(width=w, height=h), has_touch=mobile,
                            is_mobile=mobile, device_scale_factor=2 if mobile else 1)
    errors, requests = [], []
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.on('request', lambda req: requests.append(req.url))
    if isinstance(url, Path) and url.is_dir():
        local_scene(page, url, 'Deployed')
    elif isinstance(url, Path):
        page.context.set_offline(True)
        page.set_content(url.read_text())
    else:
        page.goto(url)
    page.wait_for_selector('#stage[aria-busy=false]')
    assert page.locator('#model').is_visible(), errors
    if page.evaluate("mode!=='Deployed'"):
        page.locator('#modes').get_by_text('Deployed').click()
        page.wait_for_function("layouts.Deployed && stage.getAttribute('aria-busy')==='false'")
    inventory(page)
    assert page.evaluate("getComputedStyle(byId('description'),'::before').content") == '"Preliminary CAD"'
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    original = page.evaluate('[yaw,pitch,zoom,center]')
    if pictures:
        page.screenshot(path=pictures/f'overview-{w}.png')
    print(w, h, 'ready', flush=True)
    if mobile:
        cdp = page.context.new_cdp_session(page)
        x, y = w/2, h/2
        touch(cdp, 'Start', (x, y))
        touch(cdp, 'Move', (x+76, y-30))
        touch(cdp, 'End')
    else:
        page.mouse.move(w/2, h/2)
        page.mouse.down()
        page.mouse.move(w/2+85, h/2-48, steps=3)
        page.mouse.up()
    assert page.evaluate('[yaw,pitch]') != original[:2]
    assert page.evaluate('''layouts[mode].every(o=>o.points.every(v=>{
        const r=v.map((n,i)=>n-center[i]);
        return Math.abs(dot(r,right)*zoom)<width/2 && Math.abs(dot(r,up)*zoom)<height/2;
    }))''')
    if pictures:
        page.wait_for_function('!settling')
        page.screenshot(path=pictures/f'orbit-{w}.png')
    rotated = page.evaluate('[yaw,pitch,zoom,center]')
    if mobile:
        touch(cdp, 'Start', (x-40, y), (x+40, y))
        touch(cdp, 'Move', (x-70, y-20), (x+70, y-20))
        touch(cdp, 'End')
    else:
        page.mouse.wheel(0, -140)
        page.mouse.down(button='right')
        page.mouse.move(w/2+82, h/2+25)
        page.mouse.up(button='right')
    assert page.evaluate('zoom') > rotated[2]
    assert page.evaluate('center') != rotated[3]
    assert page.evaluate('[yaw,pitch]') == rotated[:2]
    page.click('#fit')
    assert page.evaluate('[yaw,pitch,zoom,center]') == rotated
    page.click('#reset')
    assert page.evaluate('[yaw,pitch,zoom,center]') == original
    print(w, 'rotate, zoom, pan, fit, reset passed', flush=True)
    if w == 390:
        for part in ('Inverter', 'Stations', 'Clamps'):
            page.locator('#focus').get_by_text(part, exact=True).click()
            assert page.evaluate('zoom') > original[2]
            if part=='Clamps':
                assert page.evaluate('layouts.Deployed.filter(region).length===15')
            if pictures:
                page.screenshot(path=pictures/f'{part}.png')
        for name in ('Split', 'Packed', 'Closed'):
            page.locator('#modes').get_by_text(name).click()
            assert page.evaluate('mode') == name
            if pictures:
                page.screenshot(path=pictures/f'{name}.png')
            if name=='Packed':
                page.locator('#focus').get_by_text('Clamp pair').click()
                assert page.evaluate('layouts.Packed.filter(region).length===6')
                if pictures:
                    page.screenshot(path=pictures/'Clamp-pair.png')
        page.locator('#modes').get_by_text('Module').click()
        page.wait_for_function("layouts.Module && stage.getAttribute('aria-busy')==='false'")
        assert page.evaluate("mode==='Module' && focus==='Inside' && gl.getError()===0")
        page.locator('#modes').get_by_text('Deployed').click()
        assert page.evaluate("mode==='Deployed' && focus==='Full kit' && gl.getError()===0")
    if not mobile:
        page.select_option('#angle', 'top')
        assert page.evaluate('pitch===Math.PI/2')
        page.focus('#model')
        page.keyboard.press('ArrowLeft')
        assert page.evaluate('angle.value') == 'free'
        page.keyboard.press('Home')
        assert page.evaluate('[yaw,pitch,zoom,center]') == original
    page.click('#notes')
    assert page.locator('#about').is_visible()
    page.keyboard.press('Escape')
    assert not page.locator('#info').is_visible()
    assert not errors, errors
    if isinstance(url, Path):
        assert all(urlsplit(req).hostname=='127.0.0.1' for req in requests) if url.is_dir() else not requests
    else:
        assert all(urlsplit(req).netloc == urlsplit(url).netloc for req in requests)
    page.close()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('offline', type=Path)
    parser.add_argument('--url')
    parser.add_argument('--staged', type=Path)
    parser.add_argument('--pictures', type=Path)
    parser.add_argument('--chromium', default='/usr/bin/chromium')
    args = parser.parse_args()
    if args.pictures:
        args.pictures.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=args.chromium, headless=True,
                                    args=['--enable-unsafe-swiftshader'])
        for w, h in [(390, 844), (1365, 800), (768, 1024)]:
            check(browser, args.url if w == 1365 and args.url else args.staged or args.offline,
                  w, h, args.pictures)
        page = browser.new_page()
        page.context.set_offline(True)
        page.set_content('<script>HTMLCanvasElement.prototype.getContext=()=>null</script>'+
                         args.offline.read_text())
        page.wait_for_function("document.querySelector('#fallback img').naturalWidth>0")
        assert page.locator('#fallback').is_visible()
        browser.close()
    print('Offline fallback passed')


if __name__ == '__main__':
    main()
