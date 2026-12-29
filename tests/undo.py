"""시간 칠하기 되돌리기, 다시 하기, 칠하다 끊겼을 때."""
import asyncio
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();errs=[]
    c=await b.new_context(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,device_scale_factor=2);g=await c.new_page();g.set_default_timeout(5000);g.on('pageerror',lambda e:errs.append(str(e)))
    await g.goto('http://localhost:8123/');await g.wait_for_timeout(700);await g.click('[data-do=look]');await g.wait_for_timeout(400);await g.locator('button.go[data-do=poll]').first.tap();await g.wait_for_timeout(300)
    cd=await c.new_cdp_session(g);q=g.locator('#pg i');n=await g.locator('#pg .hd').count();st=lambda:g.evaluate("[...document.querySelectorAll('#pg i')].map(i=>+i.classList.contains('me')).join('')")
    T=lambda k,l:cd.send('Input.dispatchTouchEvent',{'type':k,'touchPoints':l})
    async def paint(a,z,end='touchEnd',two=False):
      s=await q.nth(a).bounding_box();e=await q.nth(z).bounding_box();P=lambda x:{'x':x['x']+x['width']/2,'y':x['y']+10};s,e=P(s),P(e);await T('touchStart',[{**s,'id':0}])
      for i in range(1,9): await T('touchMove',[{'x':s['x']+(e['x']-s['x'])*i/8,'y':s['y']+(e['y']-s['y'])*i/8,'id':0}])
      if two: await T('touchStart',[{**e,'id':0},{'x':60,'y':300,'id':1}])
      await T(end,[]);await g.wait_for_timeout(250)
    await g.locator('#pg').scroll_into_view_if_needed();assert await g.locator('.unb').count()==0
    U='.unb [data-do=unpaint]';s0=await st();await paint(n+1,n*3+3);s1=await st();assert s1!=s0;await paint(n*4,n*5+2);s2=await st();assert s2!=s1
    await g.locator('#pg .hd').nth(4).tap();await g.wait_for_timeout(250);s3=await st();assert s3!=s2;await g.screenshot(path='shots/u1.png')
    un,re=g.locator(U).nth(0),g.locator(U).nth(1)
    for want in(s2,s1,s0): await un.tap();await g.wait_for_timeout(300);assert await st()==want
    assert await un.is_disabled();await re.tap();await g.wait_for_timeout(300);assert await st()==s1;await paint(n*6,n*6+1);assert await re.is_disabled();await un.tap();await g.wait_for_timeout(300);assert await st()==s1
    # 끊기거나 두 손가락이면 안 칠해진다
    await paint(n*8,n*9+3,end='touchCancel');assert await st()==s1;await paint(n*8,n*9+3,two=True);assert await st()==s1;await un.tap();await g.wait_for_timeout(300);assert await st()==s0
    assert await g.evaluate('document.documentElement.scrollWidth===innerWidth');assert not errs,errs;print('undo OK');await b.close()
asyncio.run(main())
