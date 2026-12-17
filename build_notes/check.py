from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    p=browser.new_page(viewport={'width':1360,'height':960})
    p.goto('http://127.0.0.1:8501')
    p.wait_for_timeout(7000)
    print(p.locator('body').inner_text()[:450])
    p.screenshot(path='build_notes/desktop.png')
    if p.locator('.brand').count():
        p.set_viewport_size({'width':390,'height':844})
        p.wait_for_timeout(600)
        p.screenshot(path='build_notes/mobile.png')
        p.set_viewport_size({'width':1360,'height':960})
        for label in ['Explore data','Predict action','Model review']:
            p.get_by_text(label,exact=True).first.click(timeout=4000)
            p.wait_for_timeout(1750)
            print(label,p.locator('[data-testid=stException]').count(),p.locator('body').inner_text()[120:210])
    browser.close()
