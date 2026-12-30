from kit import *
# 프로필을 단색으로: 고르고, 저장하고, 남한테도 보이고, 다시 뺀다
async def main():
  async with K(8123) as k:
    W=lambda g,t=900:g.wait_for_timeout(t)
    a=await k.join(81,'희성');await a.click('[data-a=newteam]');await a.fill('#xt','색 밴드');await a.click('#sheet [value=ok]');await W(a)
    await a.click('[data-do=invite]');l=(await k.clip(a)).split('\n')[-1]
    b=await k.join(82,'주아',l,w=320,dark=True);await b.click('#jf .b');await W(b)
    bg="e=>getComputedStyle(e).backgroundColor"
    await a.click('#mef');await W(a,400);await a.click('[data-do=phue][data-a="3f76d1"]');assert await a.locator('#phb .face').evaluate(bg)=='rgb(63, 118, 209)'
    await k.shot(a,'shots/hue1.png');await a.click('#sheet [value=ok]');await W(a,1200)
    assert await a.locator('#mef .face').evaluate(bg)=='rgb(63, 118, 209)' and not await a.locator('#mef img').count()
    await b.reload();await W(b,1200);await b.click('nav [data-a=band]');await W(b,400);assert await b.locator('li:has-text("희성") .face').first.evaluate(bg)=='rgb(63, 118, 209)'
    await k.shot(b,'shots/hue2.png')
    await b.click('#mef');await W(b,400);await b.evaluate("()=>{const i=document.querySelector('#phc');i.value='#ffee88';i.dispatchEvent(new Event('change',{bubbles:true}))}")
    assert await b.locator('#phb .face').evaluate("e=>getComputedStyle(e).color")=='rgb(26, 26, 29)' and await b.locator('.hues [data-on]').count()==1
    assert await b.evaluate("document.querySelector('#sheet').scrollWidth<=document.querySelector('#sheet').clientWidth");await k.shot(b,'shots/hue3.png')
    await b.click('#sheet [value=ok]');await W(b,1200);assert await b.locator('#mef .face').evaluate(bg)=='rgb(255, 238, 136)'
    await a.click('#mef');await W(a,400);await a.click('[data-do=nophoto]');await a.click('#sheet [value=ok]');await W(a,1200);assert await a.locator('#mef .face').evaluate(bg)!='rgb(63, 118, 209)'
    assert not k.errs;print('hue OK')
asyncio.run(main())
