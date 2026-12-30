"""써 보고 찾은 버그들이 다시 안 나는지, 팀별 순서표."""
import json
from datetime import date, timedelta
from kit import *
async def main():
  async with K(8123) as k:
    ok=lambda g:g.click('#sheet [value=ok]');W=lambda g,n=900:g.wait_for_timeout(n)
    async def rpc(g,f,**a): return await g.evaluate("([f,a])=>fetch('/rest/v1/rpc/'+f,{method:'POST',headers:{Authorization:'Bearer '+JSON.parse(localStorage.getItem('stub')).access_token},body:JSON.stringify({p_token:localStorage.getItem('hj-cur'),...a})}).then(async r=>[r.status,await r.json()])",[f,a])
    async def sql(q):
      r=await a.evaluate("q=>fetch('/sql',{method:'POST',body:q}).then(async r=>[r.status,await r.text()])",q);assert r[0]==200,r;return json.loads(r[1])
    async def tab(g,t): await W(g,450);await g.click(f'nav [data-a={t}]');await W(g,450)
    put=lambda g,c,i,d:rpc(g,'hj_put',p_col=c,p_id=i,p_data=d)
    D=lambda n:str(date.today()+timedelta(days=n))
    a=await k.join(961,'희성');await a.click('[data-a=newteam]');await a.fill('#xt','합동공연');await ok(a);await W(a);await a.click('[data-do=invite]');l=(await k.clip(a)).split('\n')[-1]
    # 초대 화면에서 돌아가기: 버튼, 뒤로 가기, 밴드가 없는 사람
    b=await k.join(962,'주아');await b.click('[data-a=newteam]');await b.fill('#xt','내밴드');await ok(b);await W(b);await b.goto(l);await W(b,2200);assert '초대받은' in await k.text(b);await k.shot(b,'shots/f0.png');await b.click('[data-do=nojoin]');await W(b,1200);assert '초대받은' not in await k.text(b) and '내밴드' in await b.inner_text('#logo') and '#' not in b.url
    await b.goto(l);await W(b,2200);assert '초대받은' in await k.text(b);await b.go_back();await W(b,1500);assert '초대받은' not in await k.text(b)
    c=await k.join(963,'도윤',l);await c.click('[data-do=nojoin]');await W(c);assert '초대받은' not in await k.text(c) and await c.locator('[data-a=newteam]').count()
    await b.goto(l);await W(b,2200);await b.click('#jf .b:not([type])');await W(b,1200);assert '합동공연' in await b.inner_text('#logo')
    # 파트를 바꾸면 하위 팀에도
    ps={p['name']:p['id'] for p in (await rpc(a,'hj_load'))[1]['people']};await put(a,'bands','t1',{'name':'1학년팀','color':'red','members':[{'id':'z','name':'주아','part':'보컬'}]});await put(a,'bands','t2',{'name':'2학년팀','color':'blue','members':[{'id':'y','name':'희성','part':'건반'}]});await rpc(a,'hj_part',p_person=ps['주아'],p_val='드럼');await a.reload();await W(a,1300);await tab(a,'band');t=await k.text(a);assert '주아 드럼' in t and '주아 보컬' not in t
    # 셋리스트: 둘이 동시에 옮기기, 같은 곡 두 번, 긴 목록 끌기
    for i in range(24): await put(a,'songs',f's{i}',{'title':f'곡{i}','band':['t1','t2','all'][i%3],'sec':200 if i else 0})
    await put(a,'gigs','g',{'title':'겨울공연','date':D(5),'start':'18:00','venue':'강당','limit':90,'bands':['all'],'todo':[],'items':[{'id':f'i{i}','song':f's{i}'} for i in range(20)]})
    for g in(a,b): await g.reload();await W(g,1300);await tab(g,'gig')
    ids=lambda g:g.evaluate("[...document.querySelectorAll('#set li')].map(l=>l.dataset.id)")
    async def grab(g,i,dy):
      h=g.locator('#set .h').nth(i);await h.evaluate("e=>e.scrollIntoView({block:'center'})");await W(g if 'g' in dir() else a,200);x=await h.bounding_box();await g.mouse.move(x['x']+10,x['y']+10);await g.mouse.down();await g.mouse.move(x['x']+10,x['y']+10+dy/2,steps=3);await g.mouse.move(x['x']+10,x['y']+10+dy,steps=3)
    for g in(a,b):
      assert not await g.locator('#set .h,#set .x').count();await g.click('[data-do=oe]')
    await W(a,300);await grab(a,0,150);await grab(b,6,-130);await a.mouse.up();await W(a,100);await b.mouse.up();await W(b,1800);x,y=await ids(a),await ids(b);assert x==y and x.index('i0')>1 and x.index('i6')<6,(x,y)
    await rpc(a,'hj_item',p_col='gigs',p_id='g',p_val='items:add',p_data=[{'id':'q1','song':'s21'}]);await rpc(b,'hj_item',p_col='gigs',p_id='g',p_val='items:add',p_data=[{'id':'q2','song':'s21'},{'id':'q3','title':'멘트','sec':60}]);it=(await rpc(a,'hj_load'))[1]['docs']['gigs']['g']['items'];assert sum(i.get('song')=='s21' for i in it)==1 and it[-1]['id']=='q3'
    await a.reload();await W(a,1300);await tab(a,'gig');await a.click('[data-do=oe]');f=(await ids(a))[0];h=a.locator('#set .h').first;await h.evaluate("e=>e.scrollIntoView({block:'center'})");await W(g if 'g' in dir() else a,200);x=await h.bounding_box();await a.mouse.move(x['x']+10,x['y']+10);await a.mouse.down();await a.mouse.move(x['x']+10,830,steps=6);await W(a,3800);await a.mouse.up();await W(a);z=await ids(a);assert z[-1]==f or z.index(f)>=len(z)-2,(f,z)
    await a.locator('#set [data-do=rm]').nth(3).click();await W(a,300);z2=await ids(a);await a.click('#toast button');await W(a);assert await ids(a)==z and len(z2)==len(z)-1
    # 팀 이름, 순서표
    assert '1학년팀' in await a.inner_text('#set') and '밴드 전체' not in await a.inner_text('#set');await a.click('[data-a=order]');t=await a.inner_text('#sheet');assert '1학년팀' in t and '다 같이' in t and '오후 6시' in t and '길이를 안 적은 곡이 1개' in t,t;await k.shot(a,'shots/f1.png');await a.click('[data-do=ocopy][data-a=t1]');q=await k.clip(a);assert '1학년팀 순서' in q and '번째' in q and '2학년팀' not in q,q;await a.click('#sheet [data-do=close]')
    await W(a,400);await a.click('[data-a=addgap]');await a.fill('#al','abc');await ok(a);assert '1:30처럼' in await a.inner_text('#cl');await a.fill('#al','1.30');await ok(a);await W(a);it=(await rpc(a,'hj_load'))[1]['docs']['gigs']['g']['items'];assert it[-1]['sec']==90
    # 무대 모드 가로: 메모가 보인다
    await put(a,'songs','s0',{'title':'아주 아주 긴 제목을 가진 노래','band':'t1','sec':100,'memo':'첫 줄\n둘째 줄','key':'Am'});await rpc(a,'hj_item',p_col='gigs',p_id='g',p_val='items:move',p_data={'id':'i0','after':''});await a.reload();await W(a,1300);await a.set_viewport_size({'width':844,'height':390});await tab(a,'gig');await a.click('[data-do=stage]');r=await a.evaluate("(()=>{const m=document.querySelector('.mm').getBoundingClientRect(),b=document.querySelector('#stage [data-do=st]').getBoundingClientRect();return[m.bottom,b.top,m.height]})()");await k.shot(a,'shots/f2.png');assert r[0]<=r[1]+1 and r[2]>35,r;await a.click('[data-do=offstage]');await a.set_viewport_size({'width':390,'height':844})
    # 반복 일정: 옮기면 겹친다고 알려 주고, 전부 고칠 때 다른 주도 본다
    e=lambda n,**x:{'band':'all','date':D(n),'start':'16:00','end':'18:00','place':'','title':'','att':{},**x}
    for i in range(3): await put(a,'events',f'r{i}',e(3+7*i,rep='R'))
    await put(a,'events','m',e(10,start='20:00',end='21:00',title='회의'));await a.reload();await W(a,1300)
    async def op(i): await a.evaluate("i=>{const b=document.createElement('button');b.dataset.do='sheet';b.dataset.a='event|'+i;document.querySelector('#v').append(b);b.click()}",i);await W(a,300)
    await op('r0');await a.fill('#ed',D(10));await W(a,200);assert '겹쳐요' in await a.inner_text('#cl');await a.fill('#ed',D(3));await W(a,200);assert await a.inner_text('#cl')=='',await a.inner_text('#cl')
    await a.fill('#ee','21:00');await W(a,200);assert await a.inner_text('#cl')=='';await a.check('#sc2',force=True);await W(a,200);assert '회의와 겹쳐요' in await a.inner_text('#cl');await a.fill('#ee','18:00');await a.fill('#ed',D(4));await W(a,200);assert await a.inner_text('#cl')=='';await a.click('#sheet [data-do=close]')
    # 관리자가 지웠다 되돌려도 만든 사람은 그대로
    await put(b,'events','own',e(20));o=(await rpc(a,'hj_load'))[1]['docs']['events']['own'];await rpc(a,'hj_del',p_col='events',p_id='own');await put(a,'events','own',o);assert 'events/own' in (await rpc(b,'hj_load'))[1]['own'];assert 'events/own' not in (await rpc(a,'hj_load'))[1]['own']
    # 겹치는 시간: 짧게 여럿, 길게 둘
    R=4;cell=lambda s:s.ljust(R,'0')
    await put(a,'polls','p',{'mode':'range','step':30,'bands':['all'],'from':D(-1),'days':2,'h0':10,'h1':12,'places':[],'votes':{'희성':{'cells':'1111'+cell('11')},'주아':{'cells':'1111'+cell('11')},'가':{'cells':'0000'+cell('1')},'나':{'cells':'0000'+cell('01')}}})
    await put(a,'bands','all',{'name':'합동공연','color':'yellow','members':[{'id':'m1','name':'가','part':''},{'id':'m2','name':'나','part':''}]});await a.reload();await W(a,1300);await tab(a,'home');await a.click('button.go[data-do=poll]');await W(a);t=await a.inner_text('.best');now=await a.evaluate("new Date().getHours()")
    y=date.today()-timedelta(days=1);assert f'{y.month}월 {y.day}일' not in t,t;assert '1시간' in t and '3명만 되는 때' in t and '2명만 되는 때' in t,t
    # 게시판: 링크, 초안, 멘션 고치기, 이전 글
    sad=(await rpc(a,'hj_board'))[1]['pages'][0]['id'];w=lambda g,v,act='post',i=None:rpc(g,'hj_write',p_act=act,p_id=i or sad,p_val=v)
    for v in['이거 https://youtu.be/dQw4w9WgXcQ.','(https://map.naver.com/p/1)','https://youtu.be/dQw4w9WgXcQ이거 봐','https://namu.wiki/w/합주 봐','\n'.join('https://youtu.be/dQw4w9WgX%02d'%i for i in range(9))]: assert (await w(a,v))[0]==200
    await tab(a,'board');await a.click('.fil .tape:has-text("사담")');await W(a);h=await a.evaluate("[...document.querySelectorAll('.post')].map(p=>[...p.querySelectorAll('a.b,[data-do=ytb]')].map(x=>x.href||x.dataset.a))");assert len(h[0])==9 and h[1]==[] and h[2]==['dQw4w9WgXcQ'] and h[3]==['https://map.naver.com/p/1'] and h[4]==['dQw4w9WgXcQ'],h
    for how in('esc','뒤로','바깥'):
      await a.click('.b:has-text("글쓰기")')
      if how=='esc': await a.fill('#pb','긴 초안')
      assert await a.input_value('#pb')=='긴 초안',how
      if how=='esc': await a.keyboard.press('Escape')
      elif how=='뒤로': await a.go_back()
      else: await a.mouse.click(200,15)
      await W(a,600);assert not await a.evaluate("document.querySelector('#sheet').open")
    await a.click('.b:has-text("글쓰기")');await ok(a);await W(a,1200);await a.click('.b:has-text("글쓰기")');assert await a.input_value('#pb')=='';await a.click('#sheet [data-do=close]');await W(a,500)
    await a.locator('.post .go').first.click();await W(a);await a.fill('#cb','쓰던 댓글');await a.click('#rb .add');await a.click('.emo button >> nth=0');await W(a,1500);assert await a.input_value('#cb')=='쓰던 댓글';await a.click('#rb .add');await a.click('#sheet [data-do=sheet][data-a^=read]');await W(a);assert await a.input_value('#cb')=='쓰던 댓글'
    await a.click('#rb .add');await a.fill('#em1','👍');await ok(a);assert '이미 단' in await a.inner_text('#cl');await a.click('#sheet [data-do=sheet][data-a^=read]');await W(a);await ok(a);await W(a,1200);assert await a.input_value('#cb')=='';await a.click('#sheet [data-do=close]')
    M="select data->>'text' t from push_out where kind='mention' and sent_at is null"
    i=(await w(a,'@주아 3시'))[1];await w(a,'@주아 5시','edit',i);assert [x['t'] for x in await sql(M)]==['@주아 5시'];await w(a,'취소','edit',i);assert await sql(M)==[];await w(a,'@주아 다시','edit',i);await sql("update push_out set sent_at=now()");await w(a,'@주아 또','edit',i);assert await sql(M)==[]
    await sql(f"insert into posts(space_id,page_id,person_id,body,created_at) select p.space_id,p.page_id,p.person_id,'옛글'||n,now()-n*interval '1 minute' from (select * from posts limit 1) p, generate_series(1,40) n")
    await a.reload();await W(a,1300);await tab(a,'board');await a.click('.fil .tape:has-text("사담")');await W(a);await a.click('[data-do=older]');await W(a);n=await a.locator('.post').count();assert n==40,n;L=a.locator('.post').nth(35);await L.locator('.add').click();await a.click('.emo button >> nth=3');await W(a,1500);assert await a.locator('.post').count()==40 and await a.locator('.post').nth(35).locator('[data-do=react]').count()==1
    # 두 손가락이 닿아도 안 멈춘다
    s=await a.context.new_cdp_session(a);T=lambda kk,ll:s.send('Input.dispatchTouchEvent',{'type':kk,'touchPoints':ll});await tab(a,'home');await a.evaluate('scrollTo(0,0)')
    async def two(x,y,dy):
      await T('touchStart',[{'x':x,'y':y,'id':0}])
      for i in range(1,9): await T('touchMove',[{'x':x,'y':y+dy*i/8,'id':0}])
      await T('touchStart',[{'x':x,'y':y+dy,'id':0},{'x':60,'y':600,'id':1}]);await T('touchEnd',[]);await W(a,500)
    await two(240,300,150);assert await a.evaluate("document.querySelector('#v').style.transform")=='';await tab(a,'song');assert '곡5' in await k.text(a)
    await a.locator('.sg .go').first.click();await W(a,500);await two(195,(await a.locator('#sheet').bounding_box())['y']+14,90);assert await a.evaluate("document.querySelector('#sheet').style.transform")==''
    assert not k.errs,k.errs;print('fixes OK')
asyncio.run(main())
