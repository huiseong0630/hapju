"""앱을 끄지 않고 다시 열었을 때: 새로 올라간 게 있으면 화면을 다시 받고, 쓰던 게 있으면 건드리지 않는다."""
from kit import *
async def main():
  async with K(8123) as k:
    a=await k.join(811,'희성');W=a.wait_for_timeout;await a.click('[data-a=newteam]');await a.fill('#xt','새벽밴드');await a.click('#sheet [value=ok]');await W(900)
    if await a.evaluate("document.querySelector('#sheet').open"): await a.keyboard.press('Escape');await W(300)
    v={'m':'Wed, 30 Dec 2026 01:00:00 GMT','head':0}
    async def doc(r):
      if r.request.method=='HEAD': v['head']+=1;return await r.fulfill(status=200,headers={'last-modified':v['m']})
      x=await r.fetch();await r.fulfill(response=x,headers={**x.headers,'last-modified':v['m']})
    await a.route(k.U,doc);await a.reload();await W(1500)
    back=lambda:a.evaluate("hjT('frT=0');document.dispatchEvent(new Event('visibilitychange'))");mark=lambda:a.evaluate("window.OLD=1");old=lambda:a.evaluate("!!window.OLD")
    await mark();await back();await W(1200);assert await old() and v['head']>=1           # 바뀐 게 없으면 그대로
    v['m']='Wed, 30 Dec 2026 02:00:00 GMT'
    await a.click('nav [data-a=band]');await a.evaluate("hjT(\"open('newteam')\")");await W(300);await a.fill('#xt','쓰던 글');await back();await W(1200)
    assert await old() and await a.input_value('#xt')=='쓰던 글'                            # 쓰던 창이 있으면 안 건드린다
    await a.keyboard.press('Escape');await W(400);await back();await W(1800);assert not await old() and '새벽밴드' in await a.inner_text('body')   # 닫고 돌아오면 새로 받는다
    await mark();await back();await W(1200);assert await old()                              # 한 번만
    v['m']='Wed, 30 Dec 2026 01:00:00 GMT';await back();await W(1200);assert await old()    # 더 옛날 걸로는 안 바뀐다
    await a.unroute(k.U);await a.context.set_offline(True);await back();await W(600);assert await old();await a.context.set_offline(False)
    assert not k.errs,k.errs;print('fresh OK')
asyncio.run(main())
