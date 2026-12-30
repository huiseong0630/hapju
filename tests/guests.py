"""공연에 다른 밴드와 하위 팀 초대: 링크, 바로 넣기, 곡, 권한, 빼기, 남의 정보가 안 새는지."""
import json
from datetime import date, timedelta
from kit import *
async def main():
  async with K(8123) as k:
    ok=lambda g:g.click('#sheet [value=ok]');W=lambda g,n=900:g.wait_for_timeout(n)
    async def rpc(g,f,**a): return await g.evaluate("([f,a])=>fetch('/rest/v1/rpc/'+f,{method:'POST',headers:{Authorization:'Bearer '+JSON.parse(localStorage.getItem('stub')).access_token},body:JSON.stringify({p_token:localStorage.getItem('hj-cur'),...a},(k,v)=>k==='p_token'&&v===null?undefined:v)}).then(async r=>[r.status,await r.json()])",[f,a])
    async def tab(g,t): await W(g,450);await g.click(f'nav [data-a={t}]');await W(g,450)
    async def re(g,t='gig'): await g.reload();await W(g,1400);await tab(g,t)
    put=lambda g,c,i,d,**x:rpc(g,'hj_put',p_col=c,p_id=i,p_data=d,**x)
    load=lambda g:rpc(g,'hj_load')
    async def mk(n,nm,t): g=await k.join(n,nm);await g.click('[data-a=newteam]');await g.fill('#xt',t);await ok(g);await W(g);await g.click('[data-do=invite]');return g,(await k.clip(g)).split('\n')[-1],await g.evaluate("localStorage.getItem('hj-cur')")
    a,_,ta=await mk(971,'희성','중앙밴드');b,lb,tb=await mk(972,'주아','한빛밴드');m=await k.join(973,'멤버',lb,w=320,dark=True);await m.click('#jf .b:not([type])');await W(m)
    dt=str(date.today()+timedelta(days=9))
    await put(a,'bands','t1',{'name':'1학년팀','color':'red','members':[{'id':'z','name':'희성','part':''}]});await put(a,'songs','s1',{'title':'중앙곡','band':'t1','sec':200,'memo':'비밀 아님'});await put(a,'songs','s2',{'title':'숨은곡','band':'all','sec':100});await put(a,'notices','n1',{'text':'우리끼리 공지','by':'희성','at':1,'read':{}})
    await put(a,'gigs','g1',{'title':'연합공연','date':dt,'start':'18:00','venue':'강당','limit':30,'bands':['all'],'todo':[{'id':'t0','t':'멀티탭','who':'희성','done':False}],'items':[{'id':'i1','song':'s1','title':'중앙곡','sec':200},{'id':'i2','title':'인사','sec':60}]})
    await put(b,'bands','q1',{'name':'2학년팀','color':'blue','members':[{'id':'z','name':'주아','part':''}]});await put(b,'songs','w1',{'title':'한빛곡','band':'q1','sec':180,'key':'Am'});await put(b,'songs','w2',{'title':'한빛둘','band':'all','sec':240})
    # 하위 팀 고르기, 링크 복사
    await re(a);await a.click('[data-a=ginv]');await W(a,400);await k.shot(a,'shots/g1.png');await a.uncheck('#b-all',force=True) if await a.is_checked('#b-all') else None;await a.check('#b-t1',force=True);await ok(a);await W(a);assert (await load(a))[1]['docs']['gigs']['g1']['bands']==['t1']
    await W(a,400);await a.click('[data-a=ginv]');await a.click('[data-do=glink]');await W(a,500);t=await k.clip(a);l=t.split('\n')[-1];assert '#g' in l and '연합공연' in t,t;await a.click('#sheet [data-do=close]')
    # 멤버는 못 받고, 리더는 받는다. 링크는 로그인 전에 열어도 이어진다
    await m.goto(l);await W(m,2200);t=await m.inner_text('#sheet');assert '리더나 공동관리자만' in t and not await m.is_visible('#gjo'),t;await m.click('[data-do=nogig]')
    await b.goto(l);await W(b,2200);assert '중앙밴드' in await b.inner_text('#sheet');await k.shot(b,'shots/g2.png');await ok(b);await W(b,1800);t=await k.text(b);assert '연합공연' in t and '중앙밴드에서 초대한' in t and '중앙곡' in t and '중앙밴드 1학년팀' in t,t
    x=(await load(b))[1];s=json.dumps(x,ensure_ascii=False);assert '숨은곡' not in s and '우리끼리' not in s and x['visits'].keys()=={f'x:{ta}:g1'};vg=f'x:{ta}:g1';assert await b.locator('#set .x').count()==0 and await b.locator('[data-a=addgap],[data-a=ginv]').count()==0
    # 우리 곡 넣기
    await b.click('[data-a=additem]');t=await b.inner_text('#sheet');assert '한빛곡' in t and '중앙곡' not in t;await b.click('#sheet .pick:has-text("한빛곡")');await b.click('#sheet .pick:has-text("한빛둘")');await ok(b);await W(b,1500);t=await b.inner_text('#set');assert '한빛밴드 2학년팀' in t and await b.locator('#set .x').count()==0,t;await b.click('[data-do=oe]');assert await b.locator('#set .x').count()==2;await k.shot(b,'shots/g3.png')
    await re(a);t=await a.inner_text('#v');assert '한빛곡' in t and '한빛밴드 2학년팀' in t and '같이 하는 밴드: 한빛밴드' in t and 'Am' in t,t;await k.shot(a,'shots/g4.png')
    # 초대받은 밴드가 곡을 고치면 바로, 주최가 순서를 바꾸면 그쪽도
    await put(b,'songs','w1',{'title':'한빛곡 새버전','band':'q1','sec':185});it=(await load(a))[1]['docs']['gigs']['g1']['items'];wid=[i['id'] for i in it if i.get('sid')=='w1'][0];await rpc(a,'hj_item',p_col='gigs',p_id='g1',p_val='items:move',p_data={'id':wid,'after':''});await re(a);t=await a.inner_text('#set li');assert '새버전' in t,t;await re(b);assert '새버전' in await b.inner_text('#set li')
    await a.click('[data-a=order]');t=await a.inner_text('#sheet');assert '한빛밴드 2학년팀' in t and '1학년팀' in t and '1번째' in t,t;await W(a,400);await k.shot(a,'shots/g5.png');await a.click('[data-do=ocopy] >> nth=0');assert '새버전' in await k.clip(a);await a.click('#sheet [data-do=close]');await W(a,400);await a.click('[data-do=gcopy]');assert '한빛밴드 2학년팀' in await k.clip(a);await a.click('[data-do=stage]');assert '새버전' in await a.inner_text('#stage') and '한빛밴드' in await a.inner_text('#stage');await a.click('[data-do=offstage]')
    # 멤버: 보기, 챙길 것은 되고 곡은 안 된다. 홈과 달력에도
    await re(m);t=await k.text(m);assert '연합공연' in t and '우리 곡 넣기' not in t;await m.click('.todo input');await W(m);await m.click('[data-a=todo]');await m.fill('#tt','드럼 스틱');await ok(m);await W(m,1200);td=(await load(a))[1]['docs']['gigs']['g1']['todo'];assert td[0]['done'] is True and td[1]['t']=='드럼 스틱' and td[1]['gs']==tb,td;assert await m.locator('[data-do=rmtodo]').count()==1;assert await m.evaluate('document.documentElement.scrollWidth===innerWidth');await k.shot(m,'shots/g6.png');await tab(m,'home');assert '연합공연' in await k.text(m)
    v=lambda g,op,d,**x:rpc(g,'hj_visit',p_id=vg,p_val=op,p_data=d,**x)
    assert (await v(m,'items:add',[{'id':'z','sid':'w1'}]))[1]['message']=='admin_only'
    # 남의 곡은 못 빼고, 이상한 건 안 된다
    await v(b,'items:del',{'id':'i1'});await v(b,'todo:del',{'id':'t0'});g=(await load(a))[1]['docs']['gigs']['g1'];assert any(i['id']=='i1' for i in g['items']) and any(i['id']=='t0' for i in g['todo'])
    await v(b,'items:add',[{'id':'h','sid':'s2'},{'id':'i1','sid':'w2'}]);assert len((await load(a))[1]['docs']['gigs']['g1']['items'])==len(g['items'])
    assert (await v(b,'items:sort',['i1']))[1]['message']=='invalid_argument';assert (await rpc(b,'hj_gig_code',p_id=vg))[1]['message']=='gone';assert (await rpc(m,'hj_gig_join',p_code=l[-24:]))[1]['message']=='admin_only';assert (await rpc(a,'hj_gig_join',p_code=l[-24:]))[1]['message']=='same_band'
    c,_,tc=await mk(974,'남','딴밴드');assert (await v(c,'todo:add',[{'id':'a','t':'x'}]))[1]['message']=='gone' and (await load(c))[1]['visits']=={};assert (await rpc(c,'hj_gig_own',p_id='g1',p_val=ta))[0]>=400;assert (await rpc(c,'hj_gig_peek',p_code='0'*24,p_token=None))[1]['message']=='gone'
    # 곡 빼기
    await re(b);await b.click('[data-do=oe]');await b.locator('#set .x').last.click();await W(b,1200);assert '한빛둘' not in await b.inner_text('#set') and '한빛둘' not in json.dumps((await load(a))[1]['docs']['gigs'],ensure_ascii=False)
    # 내가 관리하는 밴드는 바로, 주최가 빼면 곡도 옛 링크도 사라진다
    await rpc(a,'hj_create',p_team='희성밴드둘',p_token=None);await re(a);await a.click('[data-a=ginv]');await a.click('[data-do=gown]');await W(a,1500);assert '희성밴드둘' in await a.inner_text('#v')
    await a.click('[data-a=ginv]');await a.click(f'[data-a="gout|{tb}"]');assert '한빛밴드 뺄까요' in await a.inner_text('#sheet');await ok(a);await W(a,1500);t=await a.inner_text('#v');assert '한빛' not in t and '희성밴드둘' in t,t;assert (await load(b))[1]['visits']=={};assert (await rpc(b,'hj_gig_join',p_code=l[-24:]))[1]['message']=='gone'
    # 다시 들어왔다가 스스로 빠지기
    n=(await rpc(a,'hj_gig_code',p_id='g1'))[1];await rpc(b,'hj_gig_join',p_code=n);await v(b,'items:add',[{'id':'zz','sid':'w1'}]);await re(b);await b.click('[data-a=gout]');await ok(b);await W(b,1500);assert '연합공연' not in await k.text(b);assert 'w1' not in json.dumps((await load(a))[1]['docs']['gigs'])
    # 공연을 지우면 초대받은 쪽에서도 사라진다
    await rpc(b,'hj_gig_join',p_code=n);await rpc(a,'hj_del',p_col='gigs',p_id='g1');assert (await load(b))[1]['visits']=={}
    e=await k.page(999,'x');await e.click('[data-do=look]');await tab(e,'gig');await e.click('[data-a=ginv]');assert '우리 밴드에서' in await e.inner_text('#sheet')
    assert not k.errs,k.errs;print('guests OK')
asyncio.run(main())
