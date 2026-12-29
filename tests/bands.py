"""왼쪽 위 밴드 이름을 눌러 밴드를 바꾸는 창 확인."""
from kit import *
async def main():
  async with K(8123) as k:
    W=lambda g,n=900:g.wait_for_timeout(n)
    a=await k.join(951,'희성',w=320,h=640,dark=True);assert await a.inner_text('#logo')=='합주언제'
    await a.click('[data-a=newteam]');await a.fill('#xt','이름이 아주아주 긴 합동공연 밴드');await a.click('#sheet [value=ok]');await W(a)
    assert '합동공연' in await a.inner_text('#logo');assert await a.evaluate('document.documentElement.scrollWidth===innerWidth')
    await a.click('#logo button');assert await a.locator('.pickb li').count()==1;await a.click('#sheet [data-a=newteam]');await a.fill('#xt','두 번째');await a.click('#sheet [value=ok]');await W(a)
    assert (await a.inner_text('#logo')).strip()=='두 번째'
    await a.click('nav [data-a=home]');await a.click('.b[data-a=event] >> nth=0');await a.fill('#ed','2027-05-05');await a.click('#sheet [value=ok]');await W(a)
    await a.click('#logo button');t=await a.inner_text('#sheet');assert '보는 중' in t and '5월 5일' in t and '잡힌 일정 없음' in t,t;await k.shot(a,'shots/bd1.png')
    await a.click('.pickb button:has-text("합동공연")');await W(a);assert '합동공연' in await a.inner_text('#logo') and not await a.evaluate("document.querySelector('#sheet').open")
    await a.reload();await W(a);assert '합동공연' in await a.inner_text('#logo');await k.shot(a,'shots/bd2.png')
    await a.click('#logo button');t=await a.inner_text('.pickb li:has-text("두 번째")');assert '5월 5일' in t;await a.click('#sheet [data-do=close] >> nth=-1')
    d=await k.page(952,'x');await d.click('[data-do=look]');assert await d.inner_text('#logo')=='합주언제'
    assert not k.errs;print('bands OK')
asyncio.run(main())
