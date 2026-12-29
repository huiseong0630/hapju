import asyncio,base64,json
from urllib.parse import urlparse,parse_qs
from playwright.async_api import async_playwright
U='http://localhost:8123/'
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(args=['--no-sandbox'])
    async def pg(mode):
      c=await b.new_context(viewport={'width':390,'height':844});g=await c.new_page();g.on('pageerror',lambda e:print('ERR',e));st={}
      async def au(r):
        q={k:v[0] for k,v in parse_qs(urlparse(r.request.url).query).items()};st.update(q)
        h='error=access_denied&state='+q['state'] if mode=='cancel' else 'code=abcdefghij12345&state='+('bad' if mode=='state' else q['state'])
        await r.fulfill(status=200,content_type='text/html',body=f"<script>location.replace({json.dumps(q['redirect_uri']+'?'+h)})</script>")
      async def fn(r):
        st['posted']=r.request.post_data
        if mode=='fail': return await r.fulfill(status=503,content_type='application/json',headers={'Access-Control-Allow-Origin':'*'},body='{"err":"no_secret"}')
        d={'sub':'00000000-0000-4000-8000-000000000077','nonce':st['nonce'],'name':'하린' if mode!='bare' else None,'picture':'http://k.kakaocdn.net/a.jpg' if mode!='bare' else None}
        if mode=='bare': d['sub']=d['sub'][:-1]+'8'
        pl=base64.b64encode(json.dumps(d).encode()).decode()
        await r.fulfill(status=200,content_type='application/json',body=json.dumps({'id_token':f'x.{pl}.y'}))
      await c.route('https://kauth.kakao.com/**',au);await c.route('**/functions/v1/kakao',fn);await c.route('**k.kakaocdn.net/**',lambda r:r.fulfill(path='../icon-180.png'))
      await g.goto(U);await g.wait_for_timeout(500);await g.click('.gate [data-do=step][data-a=up]')
      if mode=='ok': await g.screenshot(path='shots/k1.png')
      await g.click('[data-a^="kakao|"]');await g.wait_for_timeout(1000)
      print(mode,'|',await g.evaluate("document.querySelector('#v').innerText.replace(/\\n+/g,' ').slice(0,110)"),'|',g.url,'|',st.get('scope'),st.get('posted'))
      if mode in('ok','bare'):
        print('  이름칸',repr(await g.input_value('#pn1')),'사진',await g.evaluate("document.querySelector('#phb img')?.src"))
        if mode=='bare': await g.fill('#pn1','무명')
        await g.click('#pf .b:not([type])');await g.wait_for_timeout(600);print('  가입 뒤',await g.evaluate("document.querySelector('#v').innerText.replace(/\\n+/g,' ').slice(0,60)"))
    for m in('ok','bare','cancel','state','fail'): await pg(m)
    await b.close()
asyncio.run(main())
