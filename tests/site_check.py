"""테스트 주소용 앱이 가짜 서버로 도는지 확인. bash tests/run.sh 와 따로: python3 tests/site_check.py"""
import asyncio,functools,http.server,mimetypes,pathlib,subprocess,tempfile,threading
from playwright.async_api import async_playwright
R=pathlib.Path(__file__).parent
async def main():
  t=tempfile.mkdtemp();subprocess.run(['node',str(R/'site/build.mjs'),t+'/hapju/test','테스트'],check=True)
  class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
  s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=t));threading.Thread(target=s.serve_forever,daemon=True).start();U=f'http://localhost:{s.server_port}/hapju/test/'
  async with async_playwright() as p:
    b=await p.chromium.launch(args=['--no-sandbox']);c=await b.new_context(viewport={'width':390,'height':844});out=[]
    async def cdn(r):
      f=R/'node_modules/@electric-sql/pglite/dist'/r.request.url.split('/dist/')[1];await r.fulfill(body=f.read_bytes(),content_type='application/wasm' if f.suffix=='.wasm' else mimetypes.guess_type(f.name)[0] or 'application/octet-stream',headers={'access-control-allow-origin':'*'})
    await c.route('https://cdn.jsdelivr.net/**',cdn);c.on('request',lambda r:out.append(r.url) if 'localhost' not in r.url and 'jsdelivr' not in r.url and not r.url.startswith(('data:','blob:')) else None)
    g=await c.new_page();g.set_default_timeout(40000);errs=[];g.on('pageerror',lambda e:errs.append(str(e)));await g.goto(U)
    async def login(kind,who,step):
      await g.click(f'.gate [data-do=step][data-a={step}]');await g.click(f'[data-do=oauth][data-a^={kind}]');await g.click(f'button:has-text("{who}")')
    await login('google','하린','up');await g.click('#pf .b:not([type])');await g.click('[data-a=newteam]');await g.fill('#xt','시험 밴드');await g.click('#sheet [value=ok]');await g.wait_for_selector('#logo button')
    await g.wait_for_timeout(500);await g.click('nav [data-a=board]');await g.click('.fil .tape:has-text("사담")');await g.click('.b:has-text("글쓰기")');await g.fill('#pb','안녕');await g.click('#sheet [value=ok]');await g.wait_for_selector('.post:has-text("안녕")');await g.screenshot(path=str(R/'shots/site.png'))
    await g.reload();await g.wait_for_selector('#logo button');await g.click('nav [data-a=board]');await g.click('.fil .tape:has-text("사담")');await g.wait_for_selector('.post:has-text("안녕")')
    await g.click('text=사람 바꾸기');await login('kakao','유찬','up');await g.wait_for_selector('#pn1');assert await g.input_value('#pn1')=='유찬'
    assert not errs,errs;assert not out,out;print('site OK');await b.close()
asyncio.run(main())
