"""최근 활동 시간: 같은 밴드만, 끄면 서로 안 보임, 시각이 지워짐, 다른 밴드 사람은 못 봄."""
from kit import *
async def main():
  async with K(8123) as k:
    W=lambda g,n=900:g.wait_for_timeout(n);ok=lambda g:g.click('#sheet [value=ok]')
    async def shut(g):
      if await g.evaluate("document.querySelector('#sheet').open"): await g.keyboard.press('Escape');await W(g,300)
    async def sql(q): return await a.evaluate("q=>fetch('/sql',{method:'POST',body:q}).then(async r=>r.ok?r.json():Promise.reject(await r.text()))",q)
    async def rpc(g,t,off=None): return await g.evaluate("([t,off])=>fetch('/rest/v1/rpc/hj_here',{method:'POST',headers:{Authorization:'Bearer '+JSON.parse(localStorage.getItem('stub')||'{}').access_token},body:JSON.stringify({p_token:t,p_off:off})}).then(async r=>[r.status,await r.json().catch(()=>0)])",[t,off])
    a=await k.join(841,'희성');await a.click('[data-a=newteam]');await a.fill('#xt','새벽밴드');await ok(a);await W(a);await a.click('[data-do=invite]');link=(await k.clip(a)).split('\n')[-1];await shut(a)
    b=await k.join(842,'주아',link,dark=True,w=320);await b.click('#jf .b:not([type])');await W(b,1500);await shut(b)
    x=await k.join(843,'남남');await x.click('[data-a=newteam]');await x.fill('#xt','딴밴드');await ok(x);await W(x)
    t=await a.evaluate("localStorage.getItem('hj-cur')");tx=await x.evaluate("localStorage.getItem('hj-cur')")
    band=lambda g:g.click('nav [data-a=band]');txt=lambda g:g.inner_text('.ppl');tick=lambda g:g.evaluate("hjT('here()')")
    await band(a);await tick(a);await W(a,400);assert '지금 활동 중' in await txt(a) and (await txt(a)).count('활동')==1,await txt(a);await k.shot(a,'shots/act1.png');assert '새벽밴드' in await a.inner_text('#logo')
    U='00000000-0000-4000-8000-000000000842'
    for m,w in((12,'12분 전 활동'),(130,'2시간 전 활동'),(60*24*3+5,'3일 전 활동'),(60*24*15,'2주 전 활동')):
      await sql(f"update public.activity set at=now()-interval '{m} minutes' where user_id='{U}'");await tick(a);await W(a,300);assert w in await txt(a),(w,await txt(a))
      if m==130: await k.shot(a,'shots/act2.png')
    await sql(f"update public.activity set at=now()-interval '40 days' where user_id='{U}'");await tick(a);await W(a,300);assert '활동' not in await txt(a)
    await tick(b);await tick(a);await W(a,300);await a.click('.ppl [data-do=sheet][data-a^=info] >> nth=1');await W(a,400);assert '지금 활동 중' in await a.inner_text('#sheet');await shut(a)
    # 끄면 서로 안 보이고 시각이 지워진다
    await band(b);await tick(b);await W(b,300);assert '지금 활동 중' in await txt(b);await k.shot(b,'shots/act3.png');await b.click('[data-do=hereoff]');await W(b,700);assert '활동' not in await txt(b) and '나도 다른 사람 걸' in await b.inner_text('#hrb')
    assert (await sql(f"select at,off from public.activity where user_id='{U}'"))==[{'at':None,'off':True}];await tick(b);assert (await sql(f"select at from public.activity where user_id='{U}'"))[0]['at'] is None
    await tick(a);await W(a,300);assert '활동' not in await txt(a);await b.reload();await W(b,2500);await shut(b);await band(b);await W(b,400);assert '껐어요' in await b.inner_text('#hrb');await b.click('[data-do=hereon]');await W(b,700);assert '지금 활동 중' in await txt(b)
    # 권한
    r=await rpc(x,t);assert r[0]==400 and r[1]['message']=='no_access',r;r=await rpc(x,tx);assert len(r[1]['ago'])==1,r
    n=await k.page(0,'x');assert (await n.evaluate("t=>fetch('/rest/v1/rpc/hj_here',{method:'POST',body:JSON.stringify({p_token:t})}).then(r=>r.status)",t))!=200
    assert await b.evaluate('document.documentElement.scrollWidth===innerWidth');assert not k.errs,k.errs;print('active OK')
asyncio.run(main())
