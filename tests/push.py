"""알림: 켜기·끄기 화면, 누구한테 무엇이 가는지, 묶기, 되돌리기, 밤 시간."""
import json
from datetime import date, timedelta
from kit import *
FAKE="""(()=>{const mk=()=>{const n='https://fcm.googleapis.com/fcm/send/'+Math.random().toString(36).slice(2);return{endpoint:n,options:{},toJSON:()=>({endpoint:n,keys:{p256dh:'B'.repeat(87),auth:'a'.repeat(22)}}),unsubscribe:async()=>{window.SB=null}}};PushManager.prototype.getSubscription=async()=>window.SB||null;PushManager.prototype.subscribe=async o=>window.SB=mk();Notification.requestPermission=async()=>'granted';Object.defineProperty(Notification,'permission',{get:()=>'granted'})})()"""
async def main():
  async with K(8123) as k:
    ok=lambda g:g.click('#sheet [value=ok]');W=lambda g,n=700:g.wait_for_timeout(n)
    async def rpc(g,f,**a): return await g.evaluate("([f,a])=>fetch('/rest/v1/rpc/'+f,{method:'POST',headers:{Authorization:'Bearer '+JSON.parse(localStorage.getItem('stub')).access_token},body:JSON.stringify(a)}).then(async r=>[r.status,await r.json()])",[f,a])
    async def sql(q):
      r=await a.evaluate("q=>fetch('/sql',{method:'POST',body:q}).then(async r=>[r.status,await r.text()])",q);assert r[0]==200,r;return json.loads(r[1])
    async def send():
      await sql("update push_out set due=now()-interval '1 second' where sent_at is null");r=(await sql("select hj_push_claim() r"))[0]['r'];return sorted((names[x['endpoint']],x['msg']['t'],x['msg']['b']) for x in r)
    a=await k.join(941,'희성');await sql("select hj_push_key('"+'B'*87+"','{\"x\":1}')")
    await a.click('[data-a=newteam]');await a.fill('#xt','합동공연');await ok(a);await W(a,900);await a.click('[data-do=invite]');l=(await k.clip(a)).split('\n')[-1];tk=await a.evaluate("localStorage.getItem('hj-cur')")
    gs=[a]
    for n,nm in[(942,'주아'),(943,'도윤')]:
      g=await k.join(n,nm,l);await g.click('#jf .b');await W(g,900);gs.append(g)
    names={}
    for g,nm in zip(gs,['희성','주아','도윤']):
      await g.context.add_init_script(FAKE);await g.reload();await W(g,1200);await g.wait_for_selector('#sheet h2:has-text("알려 줄까요")');await g.click('#sheet [data-do=close]');await W(g,400);assert '알림으로 알려 줄까요' in await k.text(g),await k.text(g)
      if nm=='주아': await k.shot(g,'shots/p1.png')
      await g.click('.memo [data-do=pushon]');await g.wait_for_selector('#toast:has-text("알림을 켰어요")');assert '알려 줄까요' not in await g.inner_text('#v');names[await g.evaluate('SB.endpoint')]=nm
    # 안드로이드: 켜자마자 팝업 안내가 뜨고, 연습 알림은 서버를 거치지 않는다. 다른 기기에는 안 뜬다
    assert not await a.evaluate("document.querySelector('#sheet').open")
    o=await k.b.new_context(viewport={'width':390,'height':844},user_agent='Mozilla/5.0 (Linux; Android 16) AppleWebKit/537.36 Chrome/143.0 Mobile Safari/537.36',storage_state=await gs[1].context.storage_state());await o.add_init_script(FAKE+";ServiceWorkerRegistration.prototype.showNotification=async function(t,x){window.NT=[t,x.body]}")
    g=await o.new_page();g.set_default_timeout(5000);g.on('pageerror',lambda e:k.errs.append(str(e)));await g.goto(k.U);await W(g,1200);await g.evaluate("localStorage.setItem('hj-push','')");await g.reload();await W(g,1200)
    await g.click('.memo [data-do=pushon]');await g.wait_for_selector('#sheet h2:has-text("화면 위에 뜨게 하기")');await W(g);await k.shot(g,'shots/p3.png');await g.click('[data-do=pushtry]');await W(g,300);assert (await g.evaluate('NT'))[0]=='연습 알림이에요';await g.click('#sheet [data-do=close]');await W(g)
    await g.click('#mef');await g.locator('#pushbox').scroll_into_view_if_needed();await k.shot(g,'shots/p4.png');await g.click('[data-do=pushpop]');await W(g);assert '화면 위에 뜨게' in await g.inner_text('#sheet');await g.click('#sheet [data-do=close]');await W(g)
    await g.click('#mef');await g.click('[data-do=pushoff]');await W(g);await o.close()
    b,c=gs[1:]
    D=lambda n:str(date.today()+timedelta(days=n))
    put=lambda g,i,d,col='events':rpc(g,'hj_put',p_token=tk,p_col=col,p_id=i,p_data=d)
    ev=lambda n,**x:{'band':'all','date':D(n),'start':'15:00','end':'17:00','place':'음악실','title':'','att':{},**x}
    # 새 일정: 만든 사람 빼고
    await put(a,'e1',ev(3));r=await send();assert [x[0] for x in r]==['도윤','주아'] and r[0][1]=='합동공연, 합주 잡혔어요' and '오후 3시, 음악실' in r[0][2],r
    assert await send()==[]
    # 참석이나 메모는 조용히, 시간이 바뀌면 알림. 두 번 바꿔도 한 번
    await rpc(b,'hj_patch',p_token=tk,p_col='events',p_id='e1',p_data={'memo':'x'});assert await send()==[]
    await rpc(b,'hj_patch',p_token=tk,p_col='events',p_id='e1',p_data={'start':'09:30'});await rpc(b,'hj_patch',p_token=tk,p_col='events',p_id='e1',p_data={'start':'12:05'});r=await send();assert [x[0] for x in r]==['도윤','희성'] and '바뀌었어요' in r[0][1] and '오후 12시 5분' in r[0][2],r
    # 매주 반복은 하나로
    for i in range(4): await put(a,f'r{i}',ev(5+7*i,rep='R',title='회의'))
    r=await send();assert len(r)==2 and '회의 잡혔어요' in r[0][1] and r[0][2].endswith('외 3번'),r
    # 지웠다 되돌리면 없던 일. 만들자마자 지워도
    old=(await rpc(a,'hj_load',p_token=tk))[1]['docs']['events']['e1'];await rpc(a,'hj_del',p_token=tk,p_col='events',p_id='e1');await put(a,'e1',old);assert await send()==[]
    await put(a,'e2',ev(4));await rpc(a,'hj_del',p_token=tk,p_col='events',p_id='e2');assert await send()==[]
    await rpc(a,'hj_del',p_token=tk,p_col='events',p_id='e1');r=await send();assert len(r)==2 and '취소됐어요' in r[0][1],r
    # 팀 일정은 그 팀만, 지난 일정은 조용히, 이상한 값이어도 저장은 된다
    me=[{'id':'z1','name':'희성','part':''},{'id':'z2','name':'주아','part':''}];await put(a,'t1',{'name':'듀엣','color':'red','members':me},'bands')
    await put(a,'e3',ev(6,band='t1'));r=await send();assert [x[0] for x in r]==['주아'],r
    await put(a,'e4',ev(-2));assert (await put(a,'e5',{'band':'all','date':'이상함'}))[0]==200;assert await send()==[]
    # 공지, 읽음 표시는 조용히
    await put(a,'n1',{'text':'토요일 1시까지!','by':'희성','at':1,'read':{}},'notices');await rpc(b,'hj_patch',p_token=tk,p_col='notices',p_id='n1',p_data={'read':{'x':1}});r=await send();assert r==[('도윤','합동공연 공지','토요일 1시까지!'),('주아','합동공연 공지','토요일 1시까지!')],r
    # 전날 저녁: 못 간다고 한 사람 빼고 다, 하루 한 번
    ju=[p['id'] for p in (await rpc(a,'hj_load',p_token=tk))[1]['people'] if p['name']=='주아'][0];await put(a,'e6',ev(1));await send();await rpc(b,'hj_patch',p_token=tk,p_col='events',p_id='e6',p_data={'att':{ju:'no'}});await sql('select hj.push_eve()');await sql('select hj.push_eve()');r=await send();assert [x[0] for x in r]==['도윤','희성'] and r[0][1]=='내일 합동공연 합주 있어요',r;await sql('select hj.push_eve()');assert await send()==[]
    # 내보낸 사람한테는 안 간다. 끄기, 로그아웃
    di=[p['id'] for p in (await rpc(a,'hj_load',p_token=tk))[1]['people'] if p['name']=='도윤'][0];await rpc(a,'hj_admin',p_token=tk,p_act='kick',p_person=di,p_val='');await put(a,'e7',ev(8));assert [x[0] for x in await send()]==['주아']
    await b.click('#mef');await b.locator('#pushbox').scroll_into_view_if_needed();await k.shot(b,'shots/p2.png');await b.click('[data-do=pushoff]');await W(b);assert '알림 켜기' in await b.inner_text('#pushbox');assert (await sql("select count(*)::int n from pushes"))[0]['n']==2
    await a.click('#mef');await a.click('[data-do=logout]');await W(a,1200);assert (await sql("select count(*)::int n from pushes"))[0]['n']==1
    # 엉뚱한 주소, 남이 못 부르는 것
    assert (await rpc(b,'hj_push_on',p_data={'endpoint':'https://evil.test/x','p256dh':'B'*87,'auth':'a'*22}))[0]==400
    for f,x in[('hj_push_claim',{}),('hj_push_key',{'p_pub':'x','p_priv':None})]: assert (await rpc(b,f,**x))[0]==400,f
    t=await sql("select hj.when_ko('{\"date\":\"2027-01-02\",\"start\":\"00:00\"}') w, hj.due(now()+interval '2 hours')<now()+interval '2 minutes' s, extract(hour from hj.due(now()+interval '9 days') at time zone 'Asia/Seoul')::int h");assert t[0]['w']=='1월 2일(토) 오전 12시' and t[0]['s'] and 8<=t[0]['h']<=23,t
    # 밴드를 통째로 지워도 문제없다
    await sql(f"delete from spaces where id='{tk}'")
    assert not k.errs,k.errs;print('push OK')
if __name__=="__main__": asyncio.run(main())
