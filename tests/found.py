"""페르소나 8명이 써 보고 찾은 버그. 지난 일정, 동시에 고치기, 연습 상태, 주소, 겹침, 끊긴 채 닫기, 초대 공연, 무대 모드, 옆 밴드에 바로."""
import json
from datetime import date, timedelta
from kit import *
async def main():
  async with K(8123) as k:
    ok=lambda g:g.click('#sheet [value=ok]');W=lambda g,n=900:g.wait_for_timeout(n);tab=lambda g,t:g.click(f'nav [data-a={t}]')
    async def rpc(g,f,**a): return await g.evaluate("([f,a])=>fetch('/rest/v1/rpc/'+f,{method:'POST',headers:{Authorization:'Bearer '+JSON.parse(localStorage.getItem('stub')).access_token},body:JSON.stringify({p_token:localStorage.getItem('hj-cur'),...a})}).then(async r=>[r.status,await r.json().catch(()=>null)])",[f,a])
    put=lambda g,c,i,d,**x:rpc(g,'hj_put',p_col=c,p_id=i,p_data=d,**x);docs=lambda g:rpc(g,'hj_load')
    async def re(g,t='home'): await g.reload();await W(g,1500);await shut(g);await tab(g,t);await W(g,500)
    async def shut(g):
      if await g.evaluate("document.querySelector('#sheet').open"): await g.keyboard.press('Escape');await W(g,300)
    async def mk(n,nm,t): g=await k.join(n,nm);await g.click('[data-a=newteam]');await g.fill('#xt',t);await ok(g);await W(g);await g.click('[data-do=invite]');return g,(await k.clip(g)).split('\n')[-1],await g.evaluate("localStorage.getItem('hj-cur')")
    D=lambda x:str(date.today()+timedelta(days=x))
    a,la,ta=await mk(801,'희성','중앙밴드');b,lb,tb=await mk(802,'주아','한빛밴드');m=await k.join(803,'도윤',la);await m.click('#jf .b:not([type])');await W(m)
    for g in(a,b,m): await rpc(g,'hj_part',p_person=None,p_val='건반')
    E=lambda d,s,e,**x:{'band':'all','date':d,'start':s,'end':e,'place':'','title':'','att':{},**x}
    await put(a,'bands','t1',{'name':'새벽팀','color':'red','members':[{'id':'z','name':'희성','part':'건반'}]});await put(a,'bands','t2',{'name':'노을팀','color':'blue','members':[{'id':'z2','name':'희성','part':'건반'}]})
    await put(a,'events','old',E(D(-1),'14:00','16:00',place='지난방',fee=30000));await put(a,'events','n1',E(D(2),'10:00','12:00',place='다음방'));await put(a,'events','n2',E(D(3),'14:00','16:00',place='모레방'));await put(a,'events','n3',E(D(3),'15:30','17:30',place='딴방'))
    # 지난 일정은 그 일정이, 오늘 탭을 다시 누르면 다음 일정이
    await re(a,'cal');await a.evaluate("x=>hjT(x)",f"A.mon(0);U.mon='{D(-1)[:7]}';A.day('{D(-1)}')");await a.click('[data-do=ev][data-a=old]');await W(a,500);t=await a.inner_text('.next');assert '지난방' in t and '끝났어요' in t and '1만' in t or '원' in t,t;assert not await a.locator('.next .lk').count()
    await tab(a,'cal');await tab(a,'home');await W(a,300);assert '다음방' in await a.inner_text('.next')
    # 날짜를 눌러도 열리고, 겹치는 끝은 먼저 끝나는 쪽
    t=await a.inner_text('.list');assert '오후 4시까지 겹쳐요' in t and '5시 30분까지 겹' not in t,t
    x=a.locator('.list li:has-text("딴방") .d');await x.evaluate("e=>e.scrollIntoView({block:'center'})");await W(a,200);x=await x.bounding_box();await a.mouse.click(x['x']+8,x['y']+8);await W(a,500);assert '딴방' in await a.inner_text('.next')
    # 둘이 동시에 시간을 고치면 나중 것 한 벌로
    await re(a);await re(m)
    for g in(a,m): await g.click('[data-a="event|n1"]');await W(g,300)
    await a.fill('#es','16:00');await a.fill('#ee','18:00');await ok(a);await W(a);await m.fill('#es','08:00');await m.fill('#ee','12:00');await ok(m);await W(m);e=(await docs(a))[1]['docs']['events']['n1'];assert (e['start'],e['end'])==('08:00','12:00'),e
    # 30분 늦는다고 한 뒤 늦어요를 또 눌러도 30분 그대로
    await a.click('.seg button:has-text("늦어요")');await W(a,400);await a.click('.latr button:has-text("30분")');await W(a,600);await a.click('.seg button:has-text("늦어요")');await W(a,600);assert '30분 늦어요' in await a.inner_text('.seat.late')
    # 끊긴 채 답하고 앱을 닫아도 다시 열면 저장
    await m.context.route('**/rest/v1/rpc/hj_p*',lambda r:r.abort());await m.click('.seg button:has-text("못 가요")');await W(m,700);assert '연결이 끊겨서' in await m.inner_text('#note');c=m.context;m2=await c.new_page();await m.close(run_before_unload=False);await c.unroute('**/rest/v1/rpc/hj_p*');await m2.goto(k.U);await W(m2,2500)
    me=(await docs(m2))[1]['me']['id'];assert (await docs(a))[1]['docs']['events']['n1']['att'].get(me).startswith('no'),(await docs(a))[1]['docs']['events']['n1'];assert await m2.evaluate("localStorage.getItem('hj-out')") in('[]',None);m=m2;m.set_default_timeout(5000)
    # 연습 상태: 안 적은 사람은 안 적었다고
    pid=await a.evaluate("x=>hjT(x)","mem('all').find(m=>m.name==='희성').id");await put(a,'songs','s0',{'title':'첫곡','artist':'가','band':'all','sec':240,'ready':{pid:1}});await put(a,'songs','s1',{'title':'둘곡','band':'t1','sec':240});await put(a,'songs','s2',{'title':'셋곡','band':'t2','sec':0});await put(a,'songs','s3',{'title':'넷곡','band':'t2','sec':200})
    await re(a,'song');t=await a.inner_text('.sg li:has-text("첫곡")');assert '희성 연습 중, 1명은 아직 안 적었어요' in t,t
    await a.click('[data-do=nr]');await a.click('.fil [data-do=sb] >> nth=0');await W(a,300);assert not await a.evaluate("x=>hjT(x)","!!U.nr")
    # 주소 안의 한글은 두고, 붙은 조사는 뗀다
    assert await a.evaluate("x=>hjT(x)","segs('여기 https://map.kakao.com/link/search/홍대합주실 봐').filter(x=>x[0])[0][1]")=='https://map.kakao.com/link/search/홍대합주실'
    assert await a.evaluate("x=>hjT(x)","segs('https://youtu.be/dQw4w9WgXcQ에서 봐').filter(x=>x[0])[0][1]")=='https://youtu.be/dQw4w9WgXcQ'
    # 공지 속 주소는 오늘 화면에서도 눌린다
    await put(a,'notices','no1',{'text':'악보 https://drive.google.com/abc <b>','by':'희성','at':1,'read':{}});await re(a);assert await a.locator('#v a[href="https://drive.google.com/abc"]').count()==1 and '<b>' in await a.inner_text('#v')
    # 팀이 다 내 팀이어도 확인 카드가 뜬다. 길이 없는 곡은 알려 준다
    I=lambda *l:[{'id':'i'+x[1],'song':x,'title':x} for x in l]
    await put(a,'gigs','g1',{'title':'연합공연','date':D(9),'start':'18:00','venue':'강당','limit':30,'bands':['all'],'todo':[],'items':I('s1','s2','s3')});await re(a,'gig');assert await a.locator('.okc [data-do=gok]').count()==2 and '안 적은 곡 1개는' in await a.inner_text('#v');await a.click('[data-do=gcopy]');assert '안 적은 곡 1개는' in await k.clip(a)
    # 초대를 받으면 원래 있던 공연 말고 그 공연
    await put(b,'gigs','own',{'title':'단독공연','date':D(5),'start':'18:00','bands':['all'],'items':[],'todo':[]});await put(b,'songs','w1',{'title':'한빛곡','band':'all','sec':180});await re(b,'gig');assert '단독공연' in await b.inner_text('.hero')
    await a.click('[data-a=ginv]');await W(a,400);await a.click('#sheet [data-do=glink]');await W(a,500);l=(await k.clip(a)).split('\n')[-1];await shut(a);await b.goto(l);await W(b,2600);await ok(b);await W(b,2200);assert '연합공연' in await b.inner_text('.hero'),await b.inner_text('.hero')
    # 주최가 바꾸면 초대받은 밴드에 바로. 거꾸로도
    await b.click('[data-a=additem]');await b.click('#sheet .pick:has-text("한빛곡")');await ok(b);await W(a,2000);assert '한빛곡' in await a.inner_text('#set');await rpc(a,'hj_gig_mark',p_id='g1',p_act='ann',p_data={'m':{ta+':새벽팀':'1번째, 오후 6시쯤'}})
    await a.evaluate("x=>hjT(x)","gitem('g1','items','move',{id:'i3',after:''})");await a.wait_for_timeout(2500);o=[await g.evaluate("x=>hjT(x)","$$('#set li').map(x=>x.querySelector('.ti').firstChild.nextSibling?.textContent||x.innerText)") for g in(a,b)];assert o[0]==o[1],o
    # 바뀐 차례 메모는 지금 차례와 같은 말
    await a.click('[data-do=gann]');await W(a,1500);await a.evaluate("x=>hjT(x)","gitem('g1','items','sort',['i1','i2','i3'])");await W(a,1200);await tab(a,'home');await W(a,400)
    for x in await a.evaluate("x=>hjT(x)","$$('.memo').filter(x=>/차례가 바뀌/.test(x.innerText)).map(x=>x.querySelector('b[style]').textContent)"): assert x in await a.evaluate("x=>hjT(x)","Object.values(turnMap(S.gigs.g1))"),x
    # 무대 모드: 다른 폰이 순서를 바꿔도 '다음'이 맞고, 나갔다 와도 그 곡
    await tab(a,'gig');await W(a,300);await a.click('[data-do=stage]');await a.click('#stage [data-a="1"]');T=lambda:a.inner_text('#stage');assert '셋곡' in await a.inner_text('#stage h2');wid=await a.evaluate("x=>hjT(x)","S.gigs.g1.items.find(i=>i.sid).id")
    await rpc(m,'hj_load');await rpc(b,'hj_load');await rpc(a,'hj_item',p_col='gigs',p_id='g1',p_val='items:move',p_data={'id':wid,'after':'i2'});await a.evaluate("t=>fetch('/bc?c=hj-'+t)",ta);await W(a,1500);assert '다음: 한빛곡' in await T() and '셋곡' in await a.inner_text('#stage h2'),await T()
    await a.click('#stage [data-a="1"]');assert '한빛곡' in await a.inner_text('#stage h2');await a.click('[data-do=offstage]');await W(a,300);await a.click('[data-do=stage]');assert '한빛곡' in await a.inner_text('#stage h2');await a.click('[data-do=offstage]')
    # 뒤로 가기로 창을 닫아도 보던 자리
    for i in range(14): await put(a,'songs',f'z{i}',{'title':f'긴{i}','band':'all','sec':100})
    await re(a,'song');await a.evaluate("scrollTo(0,500)");await W(a,200);y=await a.evaluate('scrollY');await a.evaluate("x=>hjT(x)","open('play','z5')");await W(a,500);await a.go_back();await W(a,600);assert not await a.evaluate("x=>hjT(x)","$('#sheet').open") and abs(await a.evaluate('scrollY')-y)<3,(y,await a.evaluate('scrollY'))
    print('found OK')
asyncio.run(main())
