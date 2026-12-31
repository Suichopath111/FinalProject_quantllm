from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
import sys
from threading import Thread

# 使用独立端口，避免误连上一次构建的服务
sys.path.insert(0,str(root/'src/clone'))
from lab import make_server
errors=[]
with make_server(0) as server, sync_playwright() as p:
    Thread(target=server.serve_forever,daemon=True).start()
    b=p.chromium.launch(channel='msedge')
    results=[]
    for local,url in enumerate([(root/'talk/lab.html').as_uri(),f'http://127.0.0.1:{server.server_port}/']):
        c=b.new_context(offline=not local,viewport=dict(width=1360,height=930))
        t=c.new_page()
        t.on('pageerror',lambda e:errors.append(str(e)))
        t.goto(url)
        def click(i):t.locator('nav button').nth(i).click(timeout=5000)
        click(3)
        t.wait_for_selector('#weights',timeout=10000)
        if not local and '--screenshot' in sys.argv:t.screenshot(path=str(root/'talk/demo.png'))
        out=[]
        for k in [1,3,5,10,15]:
            t.select_option('#k',str(k))
            t.wait_for_selector('#weights',timeout=6000)
            out.append(t.locator('.stats').inner_text())
        results.append(out)
        click(2)
        t.locator('#slider').press('ArrowRight')
        assert '6 个百分点' in t.locator('#amount').inner_text()
        click(4)
        assert '57.23%' in t.locator('#result').inner_text()
        click(1)
        t.fill('#q','zzzzzz')
        assert '没有匹配' in t.locator('#body').inner_text()
        t.fill('#q','000520' if local else '000215')
        t.wait_for_selector('#weights',timeout=8000)
        t.set_viewport_size({'width':390,'height':850})
        assert t.evaluate('document.documentElement.scrollWidth<=390')
        print(local,out[3],flush=True)
        c.close()
    server.shutdown()
    assert not errors,errors
    assert results[0]==results[1]
    print('两版联动测试通过',flush=True)
    b.close()
