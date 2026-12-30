import json
from kit import *
from push import FAKE
# 한 번만 묻는 알림 창, 설치 창, 아이폰 안내
AND='Mozilla/5.0 (Linux; Android 16) AppleWebKit/537.36 Chrome/143.0 Mobile Safari/537.36'
IOS='Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1'
FIRE="()=>{const e=new Event('beforeinstallprompt',{cancelable:true});e.prompt=()=>{window.PR=(window.PR||0)+1};e.userChoice=Promise.resolve({outcome:'accepted'});dispatchEvent(e);return e.defaultPrevented}"
async def main():
  async with K(8123) as k:
    W=lambda g,t=900:g.wait_for_timeout(t);op=lambda g:g.evaluate("document.querySelector('#sheet').open?document.querySelector('#sheet h2').innerText:''")
    a=await k.join(951,'희성');r=await a.evaluate("q=>fetch('/sql',{method:'POST',body:q}).then(r=>r.status)","select hj_push_key('"+'B'*87+"','{\"x\":1}')");assert r==200
    await a.click('[data-a=newteam]');await a.fill('#xt','설치 밴드');await a.click('#sheet [value=ok]');await W(a)
    st=await a.context.storage_state()
    async def dev(ua,init='',**x):
      c=await k.b.new_context(viewport={'width':x.pop('w',390),'height':844},user_agent=ua,storage_state=st,**x)
      if init: await c.add_init_script(init)
      g=await c.new_page();g.set_default_timeout(6000);g.on('pageerror',lambda e:k.errs.append(str(e)));await g.goto(k.U);await W(g,1000);return g
    # 안드로이드: 알림을 먼저 묻고, 받기를 누르면 바로 켜진다
    g=await dev(AND,FAKE);assert await g.evaluate(FIRE);await g.wait_for_selector('#sheet h2:has-text("알려 줄까요")');await k.shot(g,'shots/in1.png');await g.click('[data-do=askon]');await g.wait_for_selector('#sheet h2:has-text("화면 위에")');await g.click('#sheet [data-do=close]');await W(g,400)
    assert '앱처럼' in await g.inner_text('#v');await k.shot(g,'shots/in2.png');await W(g,2600);assert await op(g)=='',await op(g)
    # 다음에 열면 설치 창 한 번, 그 뒤로는 안 묻는다
    await g.reload();await W(g,900);await g.evaluate(FIRE);await g.wait_for_selector('#sheet h2:has-text("앱처럼 써요")');await k.shot(g,'shots/in3.png');await g.click('#sheet [data-do=install]');await W(g,500);assert await g.evaluate('PR')==1 and await op(g)==''
    await g.evaluate("localStorage.setItem('hj-nopush','1')") # 가짜 구독은 새로고침하면 사라져서 알림 카드가 먼저 나온다
    await g.reload();await W(g,900);await g.evaluate(FIRE);await W(g,2800);assert await op(g)=='';await g.click('.memo [data-do=install]');await W(g,300);assert await g.evaluate('PR')==1
    await g.evaluate("dispatchEvent(new Event('appinstalled'))");await W(g,200);assert '생겼어요' in await g.inner_text('#toast') and '앱처럼' not in await g.inner_text('#v')
    await g.click('#mef');await W(g,400);assert '설치 방법 보기' in await g.inner_text('#sheet');await g.click('#sheet [data-do=install]');await W(g,400);assert '⋮' in await g.inner_text('#sheet')
    # 전에 괜찮아요를 눌렀던 사람한테도 한 번은 뜬다
    g=await dev(AND,FAKE+";localStorage.setItem('hj-nopush','1')");await g.wait_for_selector('#sheet h2:has-text("알려 줄까요")');await g.click('#sheet [data-do=close]');await g.reload();await W(g,3200);assert await op(g)==''
    # 글을 쓰고 있으면 끼어들지 않는다
    g=await dev(AND,FAKE);await g.click('#mef');await W(g,2600);assert await op(g)=='내 정보';await g.click('#sheet [data-do=close]') if await g.locator('#sheet [data-do=close]').count() else await g.keyboard.press('Escape');await g.wait_for_selector('#sheet h2:has-text("알려 줄까요")')
    # 아이폰 사파리: 추가하는 방법. 한 번만
    NO="delete window.PushManager;delete window.Notification;"
    g=await dev(IOS,NO,w=320,color_scheme='dark');await g.wait_for_selector('#sheet h2:has-text("홈 화면에 추가")');await k.shot(g,'shots/in4.png');assert await g.evaluate("document.querySelector('#sheet').scrollWidth<=innerWidth");await g.click('#sheet [data-do=close]');await g.reload();await W(g,3200);assert await op(g)==''
    await g.click('.memo [data-do=pushon]');await W(g,400);assert '홈 화면에 추가' in await op(g)
    # 홈 화면에서 연 아이폰: 설치 얘기는 없고 알림을 묻는다
    g=await dev(IOS,FAKE+";Object.defineProperty(navigator,'standalone',{value:true})");await g.wait_for_selector('#sheet h2:has-text("알려 줄까요")');await g.click('#sheet [data-do=close]');await W(g,300);await g.click('#mef');await W(g,400);assert '앱으로 설치' not in await g.inner_text('#sheet')
    # 카톡 안
    g=await dev(IOS+' KAKAOTALK 11.0',NO);await g.wait_for_selector('#sheet h2:has-text("브라우저에서")');assert await g.locator('[data-do=kout]').count()==1
    m=await (await g.context.request.get(k.U+'manifest.json')).json();assert m['start_url']=='./' and m['display']=='standalone'
    assert not k.errs,k.errs;print('install OK')
if __name__=='__main__': asyncio.run(main())
