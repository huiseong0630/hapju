"""합주언제 시험 도구. 예:
from kit import *
async def main():
  async with K(8131) as k:
    a=await k.join(1,'희성')                 # 새 계정으로 가입 (번호가 계정)
    await k.shot(a,'shots/x.png')
    print(await k.text(a))
asyncio.run(main())
"""
import asyncio,base64,json
from urllib.parse import urlparse,parse_qs
from playwright.async_api import async_playwright
class K:
  def __init__(s,port): s.U=f'http://localhost:{port}/';s.errs=[]
  async def __aenter__(s): s.p=await async_playwright().start();s.b=await s.p.chromium.launch(args=['--no-sandbox']);return s
  async def __aexit__(s,*a): await s.b.close();await s.p.stop();print('PAGE ERRORS:',s.errs)
  async def page(s,n,name,url=None,dark=False,w=390,h=844):
    c=await s.b.new_context(viewport={'width':w,'height':h},color_scheme='dark' if dark else 'light',has_touch=True);await c.grant_permissions(['clipboard-read','clipboard-write']);g=await c.new_page();g.set_default_timeout(5000);g.on('pageerror',lambda e:s.errs.append(f'{name}: {e}'))
    async def goo(r):
      q={k:v[0] for k,v in parse_qs(urlparse(r.request.url).query).items()};pl=base64.b64encode(json.dumps({'sub':'00000000-0000-4000-8000-%012d'%n,'nonce':q['nonce'],'name':name,'email':f'u{n}@t.kr'}).encode()).decode()
      await r.fulfill(status=200,content_type='text/html',body=f"<script>location.replace({json.dumps(q['redirect_uri']+f'#id_token=x.{pl}.y&state='+q['state'])})</script>")
    await c.route('https://accounts.google.com/**',goo);await g.goto(url or s.U);await g.wait_for_timeout(500);return g
  async def join(s,n,name,url=None,**k):
    """가입까지 끝낸 화면. url에 초대 링크를 주면 초대 화면에서 멈춘다"""
    g=await s.page(n,name,url,**k);await g.click('.gate [data-do=step][data-a=up]');await g.click('[data-do=oauth]');await g.wait_for_timeout(900);await g.fill('#pn1',name);await g.click('#pf .b:not([type])');await g.wait_for_timeout(700);return g
  async def text(s,g): return await g.evaluate("(document.querySelector('#sheet').open?'[창] '+document.querySelector('#sheet').innerText+'\\n[뒤] ':'')+document.querySelector('#v').innerText+'\\n[토스트] '+document.querySelector('#toast').innerText")
  async def shot(s,g,path,full=False): await g.screenshot(path=path,full_page=full)
  async def clip(s,g): return await g.evaluate('navigator.clipboard.readText()')
