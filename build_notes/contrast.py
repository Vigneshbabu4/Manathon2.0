from playwright.sync_api import sync_playwright
import subprocess,sys,time,urllib.request
with sync_playwright() as driver:
    browser=driver.chromium.launch(channel='chrome',headless=True)
    for theme,port in [('light',8563),('dark',8564)]:
        url=f'http://127.0.0.1:{port}'
        cmd=[sys.executable,'-m','streamlit','run','app.py','--server.headless=true','--server.address=127.0.0.1',f'--server.port={port}','--browser.gatherUsageStats=false',f'--theme.base={theme}']
        if theme=='dark':
            cmd+=['--theme.backgroundColor=#0e1117','--theme.textColor=#fafafa','--theme.secondaryBackgroundColor=#262730']
        server=subprocess.Popen(cmd,stdout=subprocess.DEVNULL)
        try:
            for i in range(40):
                try:
                    urllib.request.urlopen(url+'/_stcore/health',timeout=1)
                    break
                except OSError:time.sleep(.5)
            page=browser.new_page(color_scheme=theme,viewport={'width':1230,'height':920},device_scale_factor=.65)
            page.goto(url)
            for index,(tab,label) in enumerate([('Daily queue','Inspections by plant'),('Explore data','Inspection image quality'),('Predict action','Replay a sensor change'),('Model review','Held-out calibration')]):
                if index:page.get_by_text(tab,exact=True).first.click()
                target=page.get_by_text(label,exact=False).first
                target.wait_for(timeout=45000)
                page.wait_for_timeout(600)
                assert not page.locator('[data-testid=stException]').count()
                if index==2:target.scroll_into_view_if_needed()
                if index==3:page.evaluate('document.querySelector("[data-testid=stMain]").scrollTop=420')
                page.screenshot(path=f'build_notes/{theme}{index}.png')
                print(theme,tab,page.locator('[data-testid=stCaptionContainer] p').first.evaluate('e=>getComputedStyle(e).color'),flush=True)
            page.close()
        finally:
            server.terminate()
            server.wait()
    browser.close()
