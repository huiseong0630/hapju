from kit import *
# 회식이면 한 명 앞에 음식 하나씩, 합주는 악기, 회의는 얼굴
async def main():
  async with K(8123) as k:
    W=lambda g,t=900:g.wait_for_timeout(t)
    a=await k.join(85,'희성');await a.click('[data-a=newteam]');await a.fill('#xt','회식 밴드');await a.click('#sheet [value=ok]');await W(a)
    await a.click('[data-do=invite]');l=(await k.clip(a)).split('\n')[-1]
    b=await k.join(86,'주아',l,w=320,dark=True);await b.click('#jf .b');await W(b)
    await a.click('nav [data-a=band]');await W(a,400);await a.click('[data-a=team]')
    for i,n in enumerate(['도윤','민서','서준','지우']): await a.click('#sheet [data-do=addrow]') if i or not await a.locator('#mm input').count() else None;await a.locator('#mm input').last.fill(n)
    await a.click('#sheet [value=ok]');await W(a)
    async def mk(kind,day):
      await a.click('nav [data-a=home]');await W(a,400);await a.locator('[data-a=event]').first.click();await a.click(f'.pick:has-text("{kind}")');await a.fill('#ed',day);await a.click('#sheet [value=ok]');await W(a)
    await mk('회식','2027-01-05');await a.click('nav [data-a=home]');await W(a,500)
    n=await a.locator('.seat').count();x=await a.locator('.seat svg').evaluate_all("l=>l.map(e=>e.outerHTML)");assert n==6 and len(x)==6 and len(set(x))==6,(n,len(x),len(set(x)));assert not await a.locator('.seat .face').count()
    await a.locator('.next').first.scroll_into_view_if_needed();await k.shot(a,'shots/fo1.png');await a.click('.seg button >> nth=0');await W(a);assert await a.locator('.seat.yes').count()==1
    await b.reload();await W(b,1200);await b.click('nav [data-a=home]');await W(b,400);await k.shot(b,'shots/fo2.png',True);assert await b.locator('.seat svg').evaluate_all("l=>l.map(e=>e.outerHTML)")==x
    await mk('회의','2027-01-04');await a.click('nav [data-a=home]');await W(a,500);assert await a.locator('.seat .face').count()==6
    assert not k.errs;print('food OK')
asyncio.run(main())
