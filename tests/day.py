"""공연 챙기기: 우리 차례, 팀 확인, 순서 알리기, 당일 진행, 날짜 바뀜 알림. 초대받은 밴드까지."""
import json
from datetime import date, timedelta
from kit import *
async def main():
  async with K(8123) as k:
    ok=lambda g:g.click('#sheet [value=ok]');W=lambda g,n=900:g.wait_for_timeout(n)
    async def rpc(g,f,**a): return await g.evaluate("([f,a])=>fetch('/rest/v1/rpc/'+f,{method:'POST',headers:{Authorization:'Bearer '+JSON.parse(localStorage.getItem('stub')).access_token},body:JSON.stringify({p_token:localStorage.getItem('hj-cur'),...a})}).then(async r=>[r.status,await r.json().catch(()=>null)])",[f,a])
    async def sql(q):
      r=await a.evaluate("q=>fetch('/sql',{method:'POST',body:q}).then(async r=>[r.status,await r.text()])",q);assert r[0]==200,r;return json.loads(r[1])
    async def re(g,t='gig'): await g.reload();await W(g,1500);await shut(g);await g.click(f'nav [data-a={t}]');await W(g,500)
    async def shut(g):
      if await g.evaluate("document.querySelector('#sheet').open"): await g.keyboard.press('Escape');await W(g,300)
    put=lambda g,c,i,d,**x:rpc(g,'hj_put',p_col=c,p_id=i,p_data=d,**x)
    gig=lambda:rpc(a,'hj_load')
    async def mk(n,nm,t): g=await k.join(n,nm);await g.click('[data-a=newteam]');await g.fill('#xt',t);await ok(g);await W(g);await g.click('[data-do=invite]');return g,(await k.clip(g)).split('\n')[-1],await g.evaluate("localStorage.getItem('hj-cur')")
    a,la,ta=await mk(701,'희성','중앙밴드');b,lb,tb=await mk(702,'주아','한빛밴드')
    m=await k.join(703,'도윤',la,w=320,dark=True);await m.click('#jf .b:not([type])');await W(m);n=await k.join(704,'나은',lb);await n.click('#jf .b:not([type])');await W(n)
    for g in(a,b,m,n): await rpc(g,'hj_part',p_person=None,p_val='건반')
    D=lambda x:str(date.today()+timedelta(days=x))
    async def out(w="true"): return await sql(f"select o.kind,o.key,o.data,(select count(*)::int from unnest(o.to_users)) n,s.name from push_out o join spaces s on s.id=o.space_id where o.sent_at is null and {w} order by o.id")
    await put(a,'bands','t1',{'name':'새벽팀','color':'red','members':[{'id':'z','name':'희성','part':'건반'}]});await put(a,'bands','t2',{'name':'노을팀','color':'blue','members':[{'id':'y','name':'도윤','part':'드럼'}]})
    for i,(t,bd) in enumerate([('첫곡','t1'),('둘곡','t1'),('셋곡','t2')]): await put(a,'songs',f's{i}',{'title':t,'band':bd,'sec':240})
    await put(b,'songs','w1',{'title':'한빛곡','band':'all','sec':180})
    await put(a,'gigs','g1',{'title':'연합공연','date':D(9),'start':'18:00','venue':'강당','limit':30,'bands':['all'],'todo':[],'items':[{'id':'i0','song':'s0','title':'첫곡','sec':240},{'id':'i1','song':'s1','title':'둘곡','sec':240},{'id':'g','title':'교체','sec':120},{'id':'i2','song':'s2','title':'셋곡','sec':240}]})
    c=(await rpc(a,'hj_gig_code',p_id='g1'))[1];vid=(await rpc(b,'hj_gig_join',p_code=c))[1];assert (await rpc(b,'hj_visit',p_id=vid,p_val='items:add',p_data=[{'id':'x1','sid':'w1'}]))[0]<300
    await sql("delete from push_out")
    # 우리 차례
    await re(a);t=await a.inner_text('.turn');assert '우리 차례 1~2번째' in t and '오후 6시쯤' in t,t
    await re(m);t=await m.inner_text('.turn');assert '우리 차례 3번째' in t and '6시 10분' in t and '앞은 새벽팀' in t,t;assert await m.locator('#set li.mine').count()==1;await k.shot(m,'shots/d1.png',True)
    await re(n);t=await n.inner_text('.turn');assert '4번째' in t and '6시 14분' in t and '노을팀' in t,t
    # 팀 확인: 하위 팀은 그 팀 멤버, 초대받은 밴드는 관리자
    assert not await n.locator('.okc').count();await re(b);await b.click('.okc [data-a^=need]');await b.fill('#nd','건반 스탠드 하나');await ok(b);await W(b);assert '주아 확인했어요' in await b.inner_text('.okc')
    await m.click('.okc [data-do=gok]');await W(m);assert '도윤 확인했어요' in await m.inner_text('.okc')
    assert (await rpc(m,'hj_gig_mark',p_id='g1',p_act='ok',p_data={'k':ta+':새벽팀','sig':'x'}))[0]==400
    assert (await rpc(n,'hj_gig_mark',p_id=vid,p_act='ok',p_data={'k':tb+':','sig':'x'}))[0]==400 and (await rpc(b,'hj_gig_mark',p_id=vid,p_act='ok',p_data={'k':ta+':노을팀','sig':'x'}))[0]==400
    for x in('ann','now','ask'): assert (await rpc(b,'hj_gig_mark',p_id=vid,p_act=x,p_data={'i':0,'m':{},'k':[]}))[0]==400 and (await rpc(m,'hj_gig_mark',p_id='g1',p_act=x,p_data={'i':0,'m':{},'k':[]}))[0]==400,x
    await re(a);assert '3팀 중 2팀' in await a.inner_text('#v');await a.click('[data-a=chk]');await W(a,400);t=await a.inner_text('#sheet');assert '건반 스탠드 하나' in t and '건반 2' in t and '확인했어요' in t,t;await k.shot(a,'shots/d2.png')
    await a.click('[data-do=gask]');await W(a,600);assert '1팀에 알림' in await a.inner_text('#cl');o=await out();assert len(o)==1 and o[0]['n']==1 and '팀 확인해 주세요' in o[0]['data']['title'],o;await sql("delete from push_out");await a.click('#sheet [data-do=close]');await W(a,500)
    # 남의 팀 확인 내용은 초대받은 밴드에 안 보인다
    v=(await rpc(n,'hj_load'))[1]['visits'][vid];assert list(v['ok'])==[tb+':'],v['ok']
    # 순서 알리기: 처음엔 모두, 바꾸면 바뀐 팀만
    await a.click('[data-do=gann]');await W(a);o=await out();assert len(o)==3 and all('차례가 나왔어요' in x['data']['title'] for x in o) and {x['name'] for x in o}=={'중앙밴드','한빛밴드'} and [x['n'] for x in o if x['name']=='한빛밴드']==[2],o;await sql("delete from push_out")
    await rpc(a,'hj_item',p_col='gigs',p_id='g1',p_val='items:move',p_data={'id':'x1','after':'g'});await re(a);assert '2팀 차례가 바뀌었어요' in await a.inner_text('#v');await a.click('[data-do=gann]');await W(a);o=await out();assert len(o)==2 and all('→' in x['data']['text'] for x in o),o;await sql("delete from push_out")
    await re(n,'home');t=await n.inner_text('.memo');assert '우리 차례가 바뀌었어요' in t and '3번째' in t,t;await k.shot(n,'shots/d3.png');await n.click('[data-do=gseen]');await W(n);assert '차례가 바뀌었어요' not in await n.inner_text('#v');await re(n,'home');assert '차례가 바뀌었어요' not in await n.inner_text('#v')
    await re(a);await a.click('[data-a=chk]');await W(a,400);assert '1명이 봤어요' in await a.inner_text('#sheet');await a.click('#sheet [data-do=close]');await W(a,400)
    # 곡이 바뀌면 다시 확인
    await put(a,'songs','s2',{'title':'셋곡','band':'t2','sec':300});await re(m);assert '다시 봐 주세요' in await m.inner_text('.okc')
    # 날짜가 바뀌면 같이 하는 밴드까지, 되돌리면 없던 일
    await sql("delete from push_out");pt=lambda **x:rpc(a,'hj_patch',p_col='gigs',p_id='g1',p_data=x);await pt(date=D(10));o=await out();assert len(o)==2 and all('날짜가 바뀌었어요' in x['data']['title'] for x in o),o;await pt(date=D(9));assert await out()==[];await pt(limit=50);assert await out()==[]
    # 당일이 아니면 진행을 못 누른다. 당일
    assert (await rpc(a,'hj_gig_mark',p_id='g1',p_act='now',p_data={'i':0}))[0]==400;await pt(date=D(0),start='00:00');await sql("delete from push_out")
    await re(a,'home');assert '오늘 연합공연' in await a.inner_text('.livebox') and '공연 시작' in await a.inner_text('.livebox');await re(m,'home');t=await m.inner_text('.livebox');assert '오늘 연합공연' in t and '번째' in t and '노을팀' in t and '공연 시작' not in t,t
    await a.click('[data-do=gnow]');await W(a);assert '새벽팀' in await a.inner_text('.livebox h1');o=await out();assert len(o)==1 and '곧 우리 차례' in o[0]['data']['title'] and '지금 새벽팀' in o[0]['data']['text'],o
    await re(m,'home');t=await m.inner_text('.livebox');assert '우리 앞에 1팀' in t and '쯤' in t,t;await k.shot(m,'shots/d4.png');await re(n,'home');t=await n.inner_text('.livebox');assert '바로 다음' in t,t
    await W(a,1600);await a.click('[data-do=gnow] >> nth=0');await W(a);await re(n,'home');assert '우리 차례예요' in await n.inner_text('.livebox')
    # 오래 안 누르면 확인 중
    await sql("update docs set data=jsonb_set(data,'{now,at}',to_jsonb((extract(epoch from now())*1000)::bigint-3600000)) where id='g1'");await re(m,'home');t=await m.inner_text('.livebox');assert '확인 중' in t and '쯤' not in t,t;await re(a,'home');assert '차례예요?' in await a.inner_text('.livebox');await k.shot(a,'shots/d5.png')
    for _ in range(2): await a.click('[data-do=gnow] >> nth=0');await W(a,2600)
    assert '끝났어요' in await a.inner_text('.livebox')
    await a.click('nav [data-a=gig]');await W(a,400);await a.click('[data-do=stage]');await W(a,400);assert '우리 차례' in await a.inner_text('#stage');await a.click('[data-do=offstage]');await a.click('[data-do=gcopy]');await W(a,300);t=await k.clip(a);assert '밤 12시' in t and '교체 2:00' in t,t
    assert await m.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not k.errs,k.errs;print('day OK')
if __name__=='__main__': asyncio.run(main())
