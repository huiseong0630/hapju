"""새벽 회의에서 정한 것: 바뀐 시간 다시 묻기, 순서 고치기와 팀째 옮기기, 당일 진행, 무대 모드에서 넘기기, 다른 밴드 공연, 이어서 넣기, 두 번 눌러 지우기."""
import json
from datetime import date, timedelta
from kit import *
async def main():
  async with K(8123) as k:
    ok=lambda g:g.click('#sheet [value=ok]');W=lambda g,n=900:g.wait_for_timeout(n);tab=lambda g,t:g.click(f'nav [data-a={t}]');J=lambda g,x:g.evaluate("x=>hjT(x)",x)
    async def rpc(g,f,**a): return await g.evaluate("([f,a])=>fetch('/rest/v1/rpc/'+f,{method:'POST',headers:{Authorization:'Bearer '+JSON.parse(localStorage.getItem('stub')).access_token},body:JSON.stringify({p_token:localStorage.getItem('hj-cur'),...a})}).then(async r=>[r.status,await r.json().catch(()=>null)])",[f,a])
    async def sql(q): r=await a.evaluate("q=>fetch('/sql',{method:'POST',body:q}).then(async r=>[r.status,await r.text()])",q);assert r[0]==200,r;return json.loads(r[1])
    put=lambda g,c,i,d,**x:rpc(g,'hj_put',p_col=c,p_id=i,p_data=d,**x);docs=lambda g:rpc(g,'hj_load')
    async def shut(g):
      if await g.evaluate("document.querySelector('#sheet').open"): await g.keyboard.press('Escape');await W(g,300)
    async def re(g,t='home'): await g.reload();await W(g,1500);await shut(g);await tab(g,t);await W(g,500)
    async def mk(n,nm,t): g=await k.join(n,nm);await g.click('[data-a=newteam]');await g.fill('#xt',t);await ok(g);await W(g);await g.click('[data-do=invite]');return g,(await k.clip(g)).split('\n')[-1],await g.evaluate("localStorage.getItem('hj-cur')")
    D=lambda x:str(date.today()+timedelta(days=x))
    a,la,ta=await mk(851,'희성','중앙밴드');b,lb,tb=await mk(852,'주아','한빛밴드');m=await k.join(853,'도윤',la,w=320);await m.click('#jf .b:not([type])');await W(m)
    for g in(a,b,m): await rpc(g,'hj_part',p_person=None,p_val='건반')
    ma=(await docs(a))[1]['me']['id'];mm=(await docs(m))[1]['me']['id'];ev=lambda:docs(a)
    E=lambda d,s,e,**x:{'band':'all','date':d,'start':s,'end':e,'place':'홍대','title':'','att':{},**x}
    # 시간이 바뀌면 다시 묻고, 끝도 따라온다
    await put(a,'events','e1',E(D(3),'14:00','17:00',att={ma:'yes',mm:'late:30'}));await re(a);await re(m);assert '30분 늦어요' in await m.inner_text('.seat.late') and not await m.locator('.chg').count()
    await a.click('[data-a="event|e1"]');await a.fill('#es','15:00');await W(a,200);assert await a.input_value('#ee')=='18:00';await ok(a);await W(a);t=await a.inner_text('#toast');assert '답은 다시 받아요' in t,t;await a.click('#toast .b');c=await k.clip(a);assert '전: ' in c and '오후 2시' in c and '지금: ' in c and '오후 3시 ~ 오후 6시' in c and '?t=' in c,c
    x=(await ev())[1]['docs']['events']['e1'];KY=lambda d,s:d.replace('-','')+s.replace(':','');assert x['t0']==KY(D(3),'14:00') and x['att']=={ma:'yes::'+KY(D(3),'15:00'),mm:'late:30'},x
    t=await a.inner_text('.sum');assert '가요 1' in t and '답 없음 1' in t,t
    await re(m);t=await m.inner_text('.next');assert '시간이 바뀌었어요' in t and '오후 2시일 때' in t and "'늦어요'" in t and '오후 3시는 어때요' in t and '전에는 늦어요' in t,t;await k.shot(m,'shots/w1.png')
    # 부르기 전에 옛 답을 비워서 그 사람한테 알림이 간다
    await sql(f"insert into pushes(user_id,endpoint,p256dh,auth) select user_id,'https://fcm.googleapis.com/fcm/send/'||id,repeat('B',87),repeat('a',22) from people where id='{mm}' on conflict do nothing");await a.click('.sum .lk');await W(a,300);assert '시간이 바뀌어서 다시 물어요: 도윤' in await a.inner_text('#sheet');await a.click('[data-do=ask]');await W(a,1500);assert '1명한테 알림' in await a.inner_text('#cl'),await a.inner_text('#cl');await shut(a);assert not (await ev())[1]['docs']['events']['e1']['att'].get(mm);assert ma in (await ev())[1]['docs']['events']['e1']['att']
    await m.click('.seg .yes');await W(m);assert (await ev())[1]['docs']['events']['e1']['att'][mm]=='yes::'+KY(D(3),'15:00');assert not await m.locator('.chg').count()
    # 멤버가 바꿔도 되고, 원래대로 돌리면 답이 살아난다
    await m.click('[data-a="event|e1"]');await m.fill('#es','16:00');await ok(m);await W(m);await re(a);assert '전에는 가요' in await a.inner_text('.next')
    await a.click('[data-a="event|e1"]');await a.fill('#es','15:00');await ok(a);await W(a);t=await a.inner_text('.sum');assert '가요 1' in t,t
    # 매주 전부 옮겨도 날마다 자기 시간으로
    for i in(0,1): await put(a,'events',f'r{i}',E(D(10+7*i),'10:00','12:00',rep='rr',att={mm:'yes'}))
    await re(a);await J(a,"open('event','r0')");await a.click('#sheet .pick:has-text("전부")');await a.fill('#es','11:00');await ok(a);await W(a);d=(await ev())[1]['docs']['events'];assert all(d[i]['start']=='11:00' and d[i]['end']=='13:00' and d[i]['t0'].endswith('1000') and d[i]['att'][mm]=='yes' for i in('r0','r1')),d
    # 장소만 바뀌면 그대로
    await put(a,'events','p1',E(D(20),'10:00','12:00',att={mm:'yes'}));await re(a);await J(a,"open('event','p1')");await a.fill('#ep','신촌');await ok(a);await W(a);assert 't0' not in (await ev())[1]['docs']['events']['p1']
    # 잡고 나면 바로 톡 공지
    await J(a,"open('event')");await a.fill('#ed',D(25));await ok(a);await W(a,500);T0=await a.inner_text('#toast');await a.click('#toast .b');await W(a,300);assert '합주 공지' in await k.clip(a),(T0,await k.clip(a))
    # 다음 일정은 넷까지, 더 보기는 그 자리에서
    for i in range(5): await put(a,'events',f'q{i}',E(D(30+i),'10:00','12:00',rep='q'))
    await re(a);assert await a.locator('#v .list li').count()==4;await a.click('[data-do=allev]');await W(a,300);assert await a.locator('#v .list li').count()>8
    # 공연: 순서 고치기, 팀째, 멘트 고치기
    await put(a,'bands','t1',{'name':'새벽팀','color':'red','members':[{'id':'z','name':'희성','part':'건반'}]});await put(a,'bands','t2',{'name':'노을팀','color':'blue','members':[{'id':'y','name':'도윤','part':'드럼'}]});await put(b,'songs','w1',{'title':'한빛곡','band':'all','sec':180})
    for i,(t,bd) in enumerate([('첫곡','t1'),('둘곡','t1'),('셋곡','t2'),('넷곡','t2')]): await put(a,'songs',f's{i}',{'title':t,'band':bd,'sec':240})
    I=lambda n,t:{'id':'i'+n[1],'song':n,'title':t}
    await put(a,'gigs','g1',{'title':'연합공연','date':D(9),'start':'18:00','venue':'강당','limit':30,'bands':['all'],'todo':[],'items':[I('s0','첫곡'),I('s1','둘곡'),{'id':'c1','title':'교체','sec':120},I('s2','셋곡'),I('s3','넷곡')]})
    code=(await rpc(a,'hj_gig_code',p_id='g1'))[1];vid=(await rpc(b,'hj_gig_join',p_code=code))[1];await rpc(b,'hj_visit',p_id=vid,p_val='items:add',p_data=[{'id':'x1','sid':'w1'}])
    ids=lambda:a.evaluate("[...document.querySelectorAll('#set li')].map(x=>x.dataset.id)");await re(a,'gig');assert not await a.locator('#set .x,#set .h').count();y=(await a.locator('.turn').bounding_box())['y'];assert y<300,y
    await a.click('[data-do=oe]');await W(a,300);assert await a.locator('#set .x').count()==6 and '순서를 아직 안 알렸어요' in await a.inner_text('.oebar');await k.shot(a,'shots/w2.png',True)
    await a.click('.tmv:has-text("한빛밴드") [data-a$=top]');await W(a,700);assert await ids()==['x1','c1','i0','i1','i2','i3'],await ids();await a.click('#toast .b');await W(a,600);assert await ids()==['i0','i1','c1','i2','i3','x1'],await ids()
    await a.click('.tmv:has-text("노을팀") [data-a$=up]');await W(a,900);assert await ids()==['i2','i3','c1','i0','i1','x1'];assert [i['id'] for i in (await ev())[1]['docs']['gigs']['g1']['items']]==await ids()
    await a.click('#set .lk:has-text("교체 고치기")');await a.fill('#al','3:00');await ok(a);await W(a);assert [i for i in (await ev())[1]['docs']['gigs']['g1']['items'] if i['id']=='c1'][0]['sec']==180;await a.click('.oebar [data-do=gann]');await W(a);await a.click('[data-do=oe]');assert not await a.locator('#set .x').count() and not await a.locator('.annr').count()
    # 멤버는 남의 곡을 두 번 눌러야 뺀다. 초대받은 밴드는 자기 곡만
    await re(m,'gig');await m.click('[data-do=oe]');await m.click('#set li:has-text("한빛곡") .x');await W(m,300);assert '뺄까요' in await m.inner_text('#set li:has-text("한빛곡")') and await m.locator('#set li').count()==6
    await re(b,'gig');assert '우리 곡 고치기' in await b.inner_text('#v');await b.click('[data-do=oe]');assert await b.locator('#set .x').count()==1 and not await b.locator('#set .h,.tmv').count()
    # 날짜가 바뀌면 맞아요가 풀린다. 옛 확인(날짜 없음)은 그대로
    await b.click('.okc [data-do=gok]');await W(b);await rpc(a,'hj_patch',p_col='gigs',p_id='g1',p_data={'date':D(8)});await re(b,'gig');t=await b.inner_text('.okc');assert '바뀌었어요. 다시 봐' in t and '오후 6시로' in t,t;await b.click('.okc [data-do=gok]');await W(b)
    await sql("update docs set data=jsonb_set(data,array['ok','"+tb+":','sig'],to_jsonb(split_part(data->'ok'->'"+tb+":'->>'sig','.',1))) where id='g1' and col='gigs'");await rpc(a,'hj_patch',p_col='gigs',p_id='g1',p_data={'start':'19:00'});await re(b,'gig');assert '확인했어요' in await b.inner_text('.okc')
    # 다른 밴드를 보고 있어도 그 밴드 공연이 보인다
    await b.click('#logo button');await b.click('#sheet [data-a=newteam]');await b.fill('#xt','솔로');await ok(b);await W(b,1500);await re(b);t=await b.inner_text('#v');assert '연합공연' in t and '한빛밴드 공연' in t,t;await b.click('#logo button');await W(b,300);assert '연합공연' in await b.inner_text('#sheet');await shut(b)
    # 당일: 시작 전에도 모두에게. 초대받은 밴드에도
    now=(await a.evaluate("(()=>{const d=new Date();return [d.getHours(),d.getMinutes()]})()"));st=f"{now[0]:02d}:00"
    await rpc(a,'hj_patch',p_col='gigs',p_id='g1',p_data={'date':D(0),'start':st});await re(m);t=await m.inner_text('.livebox');assert '오늘 연합공연' in t and '1~2번째' in t and '노을팀' in t and '공연 시작' not in t,t;assert (await m.locator('.livebox .tt').bounding_box())['y']<300;await k.shot(m,'shots/w3.png');await re(b);assert '오늘' in await b.inner_text('.ots') and '연합공연' in await b.inner_text('.ots')
    await re(a);await sql("delete from push_out");await a.click('.livebox .big');await W(a,1500);assert '지금' in await a.inner_text('.livebox') and '노을팀' in await a.inner_text('.livebox h1');n=lambda:J(a,"(g=>[g.now?.i,g.now?.k])(S.gigs.g1)");assert (await n())[0]==0
    # 신호가 없으면 안 넘어가고, 쌓이지도 않는다
    await W(a,1600);await a.context.route('**/rest/v1/rpc/**',lambda r:r.abort());await a.click('.livebox .big');await W(a,900);assert '못 넘겼어요' in await a.inner_text('#toast') and '노을팀' in await a.inner_text('.livebox h1');await a.context.unroute('**/rest/v1/rpc/**');await W(a,2500);assert (await ev())[1]['docs']['gigs']['g1']['now']['i']==0
    # 앞 순서가 바뀌어도 지금 팀은 그대로. 지금 팀은 못 옮긴다
    await rpc(a,'hj_item',p_col='gigs',p_id='g1',p_val='items:sort',p_data=['x1','c1','i2','i3','i0','i1']);await re(a);assert '노을팀' in await a.inner_text('.livebox h1') and '다음 팀: 새벽팀' in await a.inner_text('.livebox');await tab(a,'gig');await a.click('[data-do=oe]');assert '지금 하는 팀' in await a.inner_text('.tmv:has-text("노을팀")') and '끝난 팀' in await a.inner_text('.tmv:has-text("한빛밴드")') and not await a.locator('.tmv [data-do=tmove]').count();await a.click('[data-do=oe]')
    # 무대 모드: 넘겨 봐도 진행은 그대로, 넘기기는 따로 묻고
    await a.click('[data-do=stage]');T=lambda:a.inner_text('#stage');assert '지금은 노을팀 차례' in await T();await a.click('[data-do=stgo]');assert '셋곡' in await a.inner_text('#stage h2') and '넘기기' not in await T();await a.click('#stage [data-a="1"]');assert '새벽팀 차례로 넘기기' in await T();await k.shot(a,'shots/w4.png')
    for _ in range(3): await a.click('#stage [data-do=st][data-a="1"]')
    assert (await ev())[1]['docs']['gigs']['g1']['now']['k'].endswith('노을팀');await a.click('[data-do=stq][data-a="?"]');await W(a,100);assert '넘길까요' in await T();await a.click('[data-do=stq][data-a="1"]');await W(a,100);assert '넘길까요' in await T();await W(a,600);await k.shot(a,'shots/w5.png');await a.click('[data-do=stq][data-a="1"]');await W(a,1500);assert (await ev())[1]['docs']['gigs']['g1']['now']['k'].endswith('새벽팀');assert '넘길까요' not in await T();await a.click('[data-do=offstage]')
    # 이어서 넣기, 댓글 두 번, 공지 복사
    await tab(a,'song');await a.click('main [data-a=song]');await a.click('#sheet .pick:has-text("노을팀")');await a.fill('#st','이어1');await a.click('[data-do=again]');await W(a,300);assert await a.input_value('#st')=='' and await a.locator('#sheet .pick:has-text("노을팀") input').is_checked();await a.fill('#st','이어2');await ok(a);await W(a);t=[x['title'] for x in (await ev())[1]['docs']['songs'].values()];assert '이어1' in t and '이어2' in t
    # 달력: 팀 단추는 그 팀만
    await put(a,'events','ta',E(D(1),'10:00','11:00',band='t1'));await re(a,'cal');await J(a,f"A.day('{D(1)}')");await W(a,500);assert '새벽팀' in await a.inner_text('#v .list');await a.click('.fil [data-a=t2]');assert '새벽팀' not in (await a.inner_text('#v .list'));r=await a.locator('#dayh').bounding_box();assert r['y']<760
    print('dawn OK')
asyncio.run(main())
