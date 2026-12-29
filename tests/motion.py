"""손맛: 당겨서 줄 튕기기, 달력 넘기기, 창 끌어내리기, 참석 버튼, 움직임 줄이기."""
import asyncio
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    br=await p.chromium.launch();errs=[]
    async def mk(**o):
      c=await br.new_context(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,device_scale_factor=2,timezone_id='Asia/Seoul',locale='ko-KR',**o);g=await c.new_page();g.on('pageerror',lambda e:errs.append(str(e)));await g.goto('http://localhost:8123/');await g.click('[data-do=look]');await g.wait_for_timeout(500);return g,await c.new_cdp_session(g)
    async def drag(s,x,y,dx,dy,n=12,hold=None,end=True,ms=16):
      t=lambda k,l:s.send('Input.dispatchTouchEvent',{'type':k,'touchPoints':l})
      await t('touchStart',[{'x':x,'y':y}])
      for i in range(1,n+1): await t('touchMove',[{'x':x+dx*i/n,'y':y+dy*i/n}]);await asyncio.sleep(ms/1000)
      if hold: await hold()
      if end: await t('touchEnd',[])
    g,s=await mk()
    async def shot(n): await g.screenshot(path=f'shots/{n}.png')
    # 줄 당기기
    async def h():
      assert await g.evaluate("getComputedStyle(document.querySelector('#str')).visibility")=='visible';await shot('m1')
    await drag(s,240,300,0,180,hold=h);assert await g.evaluate("new DOMMatrix(getComputedStyle(document.querySelector('#str')).transform).e")==0;await g.wait_for_timeout(1500);assert await g.evaluate("getComputedStyle(document.querySelector('#str')).visibility")=='hidden' and await g.evaluate("document.querySelector('#v').style.transform")==''
    # 아래로 내려간 상태에서는 그냥 스크롤
    await g.evaluate('scrollTo(0,300)');await drag(s,200,300,0,80);await g.wait_for_timeout(300);assert await g.evaluate("getComputedStyle(document.querySelector('#str')).visibility")=='hidden';await g.evaluate('scrollTo(0,0)');await g.wait_for_timeout(300)
    # 참석
    b=g.locator('.seg button');now=await g.locator('.seg [aria-pressed=true]').count();await b.nth(0).tap();await g.wait_for_timeout(500);await b.nth(2).tap();await g.wait_for_timeout(90);await shot('m2');await g.wait_for_timeout(500);assert await b.nth(2).get_attribute('aria-pressed')=='true'
    # 달력 넘기기: 왼쪽으로 밀면 다음 달, 조금만 밀면 제자리
    await g.tap('nav [data-a=cal]');await g.wait_for_timeout(500);m=await g.inner_text('#v h1');bx=await g.locator('.cal').bounding_box();cy=bx['y']+150
    await drag(s,320,cy,-60,0,n=20,ms=25);await g.wait_for_timeout(400);assert await g.inner_text('#v h1')==m
    await drag(s,340,cy,-190,4,hold=lambda:shot('m3'));await g.wait_for_timeout(500);m2=await g.inner_text('#v h1');assert m2!=m,(m,m2);await drag(s,60,cy,200,0);await g.wait_for_timeout(500);assert await g.inner_text('#v h1')==m;assert await g.evaluate('document.documentElement.scrollWidth===innerWidth')
    # 창 끌어내리기
    await g.tap('nav [data-a=song]');await g.wait_for_timeout(500);await g.locator('.sg .go').first.tap();await g.wait_for_timeout(500);y=(await g.locator('#sheet').bounding_box())['y']
    await drag(s,195,y+14,0,40,n=20,ms=25);await g.wait_for_timeout(400);assert await g.evaluate("(d=>d.open&&!d.style.transform)(document.querySelector('#sheet'))")
    await drag(s,195,y+14,0,240,hold=lambda:shot('m4'));await g.wait_for_timeout(500);assert not await g.evaluate("document.querySelector('#sheet').open")
    await g.locator('.sg .go').first.tap();await g.wait_for_timeout(400);assert await g.evaluate("document.querySelector('#sheet').open");await g.tap('#sheet [value=ok]')
    # 움직임 줄이기를 켠 사람
    g,s=await mk(reduced_motion='reduce');await g.locator('.seg button').nth(0).tap();assert await g.evaluate("document.getAnimations().length")==0;await drag(s,240,300,0,180);await g.wait_for_timeout(100);assert await g.evaluate("getComputedStyle(document.querySelector('#str')).visibility")=='hidden'
    assert not errs,errs;print('motion OK')
asyncio.run(main())
