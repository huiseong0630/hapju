"""이스터에그: 곡 탭 일곱 번 → 비밀 합주실. 느리게 누르거나 다른 탭을 섞으면 안 열린다."""
from kit import *
async def main():
  async with K(8123) as k:
    for n,dark,w in((821,False,390),(822,True,320)):
      a=await k.join(n,'희성',dark=dark,w=w);W=a.wait_for_timeout;await a.click('[data-a=newteam]');await a.fill('#xt','새벽밴드');await a.click('#sheet [value=ok]');await W(900)
      if await a.evaluate("document.querySelector('#sheet').open"): await a.keyboard.press('Escape');await W(300)
      tap=lambda t,m:a.evaluate("async([t,m])=>{for(let i=0;i<m;i++){document.querySelector(`nav [data-a=${t}]`).click();await new Promise(r=>setTimeout(r,90))}}",[t,m]);op=lambda:a.evaluate("document.querySelector('#sheet').open")
      await tap('song',6);assert not await op();await tap('home',1);await tap('song',6);assert not await op();await W(800)
      await tap('song',7);await W(400);assert await op() and '비밀 합주실' in await a.inner_text('#sheet')
      await a.evaluate("window.N=0;for(const P of[AudioScheduledSourceNode,AudioBufferSourceNode]){const f=P.prototype.start;P.prototype.start=function(...x){N++;return f.apply(this,x)}}0")
      await k.shot(a,f'shots/egg{n}.png');b={}
      for i in ['드럼','베이스','건반','일렉기타','보컬','기타 악기']:
        c=await a.evaluate('N');z=await a.locator(f'[data-jam="{i}"]').bounding_box();await a.locator(f'[data-jam="{i}"]').dispatch_event('pointerdown');await W(120);assert await a.evaluate('N')>c,i;b[i]=z
      assert '여섯 명 다' in await a.inner_text('#jt')
      hit={i:await a.evaluate("([x,y])=>document.elementFromPoint(x,y)?.closest('[data-jam]')?.dataset.jam",[z['x']+z['width']*(.36 if i=='드럼' else .5),z['y']+z['height']*(.45 if i=='베이스' else .7)]) for i,z in b.items()};assert all(i==x for i,x in hit.items()),hit
      lv=await a.evaluate('''async()=>{const o={},old=hjT('ac');for(const k of['드럼','베이스','건반','일렉기타','보컬','기타 악기']){window.OC=new OfflineAudioContext(1,88200,44100);OC.resume=()=>{};hjT('ac=OC');hjT(`jamPlay('${k}')`);const d=(await OC.startRendering()).getChannelData(0);o[k]=[Math.max(...d.map(Math.abs)).toFixed(2),Math.sqrt(d.slice(0,13230).reduce((a,x)=>a+x*x,0)/13230).toFixed(3)]}window.OC=old;hjT('ac=OC');return o}''');print(lv);assert all(.03<float(x[0])<1 for x in lv.values()),lv
      assert await a.evaluate('document.documentElement.scrollWidth===innerWidth');await a.click('#sheet [data-do=close]');await W(400);assert not await op()
    # 당겨서 새로고침: 12월 31일과 1월 1일에는 새해 인사
    await tap('home',1);await W(400)
    for d,w in(('2026-12-31','받으세요!'),('2027-01-01','받으세요!'),('2027-01-02','새로 불러왔어요')):
      await a.evaluate('''d=>{const D=window.RD??=Date,o=new D(d+'T12:00:00+09:00')-D.now();window.Date=class extends D{constructor(...x){x.length?super(...x):super(D.now()+o)}static now(){return D.now()+o}}}''',d);await a.evaluate('''async()=>{scrollTo(0,0);const v=document.querySelector('#v'),T=(n,y)=>{const t=new Touch({identifier:1,target:v,clientX:150,clientY:y});v.dispatchEvent(new TouchEvent(n,{bubbles:true,touches:n==='touchend'?[]:[t],changedTouches:[t]}))};T('touchstart',120);for(let y=140;y<440;y+=20)T('touchmove',y);T('touchend',440)}''')
      await W(700);t=await a.inner_text('#toast');assert w in t and '제시간' not in t,(d,t);n=await a.locator('#boom').count();assert n==(d!='2027-01-02'),(d,n)
      if n:
        await W(500);await k.shot(a,'shots/ny%s.png'%d[8:]);await a.click('nav [data-a=cal]');assert await a.evaluate("hjT('U.tab')")=='cal';await a.click('nav [data-a=home]');await W(4200);assert not await a.locator('#boom').count()
    assert not k.errs,k.errs;print('egg OK')
asyncio.run(main())
