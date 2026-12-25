"""Headless UI smoke test for the offline HTML only."""
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
(root/'build').mkdir(exist_ok=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium', headless=True,args=['--enable-unsafe-swiftshader','--use-angle=swiftshader','--disable-dev-shm-usage'])
    t=browser.new_page(viewport={'width':1150,'height':760})
    t.set_default_timeout(40000)
    errors=[]
    t.on('pageerror',lambda err:errors.append(str(err)))
    t.set_content((root/'mechanical/review/L31_viewer.html').read_text().replace("let scheduled=false;","window.objects=objects;let scheduled=false;"),wait_until='load',timeout=80000)
    t.locator('#modes button').first.wait_for()
    assert t.locator('#modes button').count()==7
    assert t.locator('#span').inner_text()=='664 mm joined'
    t.locator('#ac').select_option('1500')
    t.locator('#count').fill('16')
    assert t.locator('#span').inner_text()=='2002 mm joined'
    for i in [1,2,3,4,5,6,0]:
        t.locator('#modes button').nth(i).click()
        t.wait_for_timeout(180)
        print(i,t.locator('#title').inner_text(),t.evaluate('objects().length'),flush=True)
        assert t.evaluate('objects().length>0')
        if i in [6,0]:
            t.screenshot(path=str(root/('build/Viewer%d.png'%i)))
        if i==6:
            assert t.locator('#span').inner_text()=='136 mF nominal'
            t.locator('#ac').select_option('450')
            assert t.locator('#span').inner_text()=='40.8 mF nominal'
    assert not errors,errors
    browser.close()
