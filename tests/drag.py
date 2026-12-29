import asyncio
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(args=['--no-sandbox'])
    c=await b.new_context(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,device_scale_factor=2);g=await c.new_page();g.on('pageerror',lambda e:print('ERR',e))
    await g.goto('http://localhost:8123/');await g.wait_for_timeout(900);await g.click('[data-do=look]');await g.wait_for_timeout(400)
    await g.locator('button.go[data-do=poll]').first.tap();await g.wait_for_timeout(300)
    cd=await c.new_cdp_session(g);q=g.locator('#pg i');cnt=lambda:g.locator('#pg i.me').count()
    async def drag(a,z,back=None,hold=0):
      await q.nth(a).scroll_into_view_if_needed();s=await q.nth(a).bounding_box();e=await q.nth(z).bounding_box()
      P=lambda x:(x['x']+x['width']/2,x['y']+10)
      (x0,y0),(x1,y1)=P(s),P(e)
      await cd.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x0,'y':y0}]})
      for i in range(1,13):await cd.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x0+(x1-x0)*i/12,'y':min(840,y0+(y1-y0)*i/12)}]})
      print('  끄는중',await cnt());await g.wait_for_timeout(hold)
      if hold:print('  따라내려감',await g.evaluate('scrollY'),await cnt())
      if back is not None:
        X,Y=P(await q.nth(back).bounding_box());await cd.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':X,'y':Y}]});print('  되돌림',await cnt())
      await cd.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});await g.wait_for_timeout(300)
    n=await g.locator('#pg .hd').count();N=await q.count();print('열',n,'칸',N,'처음',await cnt())
    m0=await cnt();await drag(n*2+1,n*6+4,n*4+2);print('저장후',await cnt())
    await drag(n*8,n*10+n-1);print('가로전체',await cnt())
    await drag(n*8,n*10+n-1);print('다시(지우기)',await cnt());await g.screenshot(path='shots/drag.png')
    await g.evaluate('scrollTo(0,0)');await drag(n*3+0,N-n,None,900)
    await b.close()
asyncio.run(main())
