"""참석 요약, 늦는 시간, 다시 부르기, 톡 답하기 링크, 곡 찾기, 곡 넣는 순서, 댓글 알림, 게시판 점, 프로필 바로 저장, 기본 시간."""
import json
from datetime import date, timedelta
from kit import *
async def main():
  async with K(8123) as k:
    ok=lambda g:g.click('#sheet [value=ok]');W=lambda g,n=900:g.wait_for_timeout(n)
    async def rpc(g,f,**a): return await g.evaluate("([f,a])=>fetch('/rest/v1/rpc/'+f,{method:'POST',headers:{Authorization:'Bearer '+JSON.parse(localStorage.getItem('stub')).access_token},body:JSON.stringify({p_token:localStorage.getItem('hj-cur'),...a})}).then(async r=>[r.status,await r.json().catch(()=>null)])",[f,a])
    async def sql(q):
      r=await a.evaluate("q=>fetch('/sql',{method:'POST',body:q}).then(async r=>[r.status,await r.text()])",q);assert r[0]==200,r;return json.loads(r[1])
    put=lambda g,c,i,d:rpc(g,'hj_put',p_col=c,p_id=i,p_data=d);tab=lambda g,t:g.click(f'nav [data-a={t}]')
    a=await k.join(711,'희성');await a.click('[data-a=newteam]');await a.fill('#xt','답 밴드');await ok(a);await W(a);await a.click('[data-do=invite]');l=(await k.clip(a)).split('\n')[-1]
    b=await k.join(712,'김주아',l,w=320,dark=True);await b.click('#jf .b:not([type])');await W(b);c=await k.join(713,'도윤',l);await c.click('#jf .b:not([type])');await W(c)
    D=lambda x:str(date.today()+timedelta(days=x));T=await a.evaluate("localStorage.getItem('hj-cur')")
    await put(a,'events','e1',{'band':'all','date':D(3),'start':'15:00','end':'17:00','place':'음악실','title':'','att':{}});await sql('delete from push_out')
    await a.reload();await W(a,1300);assert '답 없음 3' in await a.inner_text('.sum') and '파트를 골라 두면' in await a.inner_text('#v')
    # 늦는 시간
    await a.click('.seg button:has-text("늦어요")');await W(a,300);await a.click('.latr button:has-text("30분")');await W(a);assert '30분 늦어요' in await a.inner_text('.seat.late') and '늦어요 1' in await a.inner_text('.sum');await k.shot(a,'shots/r1.png',True)
    # 톡 링크로 답하기
    await a.click('[data-do=kakao]');await W(a,300);x=(await k.clip(a)).split('\n')[-1];assert x.endswith(f'?t={T}&e=e1'),x
    await b.goto(x);await b.wait_for_selector('.ans');await k.shot(b,'shots/r2.png')
    # 늦어요를 눌러도 버튼이 안 움직이고, 몇 분인지도 여기서 저장
    await W(b,700);q=b.locator('.ans button:has-text("늦어요")');y=(await q.bounding_box())['y'];await q.click();await W(b,700);z2=(await q.bounding_box())['y'];assert abs(z2-y)<1.5,(y,z2);await b.click('#sheet .latr button:has-text("30분")');await W(b);assert '30분 늦어요' in await a.inner_text('#v') and '지워진' not in await b.inner_text('#sheet')
    async with a.context.expect_page() as pg: await a.click('[data-do=ical]')
    cal=await pg.value;assert 'calendar.google.com' in cal.url or 'google' in cal.url,cal.url;await cal.close()
    await b.click('.ans button:has-text("갈게요")');await W(b);assert '가요 1' in await b.inner_text('#sheet .sum');await b.click('#sheet [data-do=close]');await b.reload();await W(b,1300);assert not await b.locator('.ans').count()
    # 가입 안 한 사람은 가입하고 나서, 남의 밴드면 안내만
    z=await k.join(714,'남남',x);await W(z);assert '들어갈 차례' in await z.inner_text('#v') and not await z.locator('.ans').count()
    # 답 없는 사람만 부르기, 하루 한 번, 관리자만
    assert (await rpc(b,'hj_ask',p_id='e1'))[1]['message']=='admin_only' and not await b.locator('.sum .lk').count()
    await sql("insert into pushes(user_id,endpoint,p256dh,auth) select user_id,'https://fcm.googleapis.com/fcm/send/'||id,repeat('B',87),repeat('a',22) from people where name in ('도윤','김주아')")
    await a.click('.sum .lk');await W(a,400);assert '도윤' in await a.inner_text('#sheet') and '김주아' not in await a.inner_text('#sheet');await k.shot(a,'shots/r3.png');await a.click('[data-do=ask]');await W(a,600);assert '1명한테' in await a.inner_text('#cl')
    o=await sql("select *, cardinality(to_users) n from push_out where kind='ask'");assert len(o)==1 and o[0]['n']==1,o;await sql("update push_out set due=now()-interval '1 second'");r=(await sql("select hj_push_claim() r"))[0]['r'];assert len(r)==1 and '올 수 있어요?' in r[0]['msg']['t'] and '오후 3시' in r[0]['msg']['b'],r
    assert (await rpc(a,'hj_ask',p_id='e1'))[1]['message']=='asked';await a.click('[data-do=asktalk]');await W(a,300);assert '@도윤' in await k.clip(a);await a.click('#sheet [data-do=close]');await W(a,500)
    # 게시판: 한 번 연 뒤에도 점, 내 글 댓글 알림
    p=(await rpc(a,'hj_page',p_act='add',p_id='',p_val='후기'))[1];await tab(b,'board');await W(b);await b.click(f'[data-do=page]:has-text("후기")');await W(b);await tab(b,'home');await W(b,500)
    q=(await rpc(a,'hj_write',p_act='post',p_id=p,p_val='www.youtube.com/watch?v=dQw4w9WgXcQ 보기'))[1];await a.evaluate("t=>fetch('/bc?c=hj-'+t)",T);await W(b,1300);assert 'new' in (await b.get_attribute('nav [data-a=board]','class') or '')
    await tab(b,'board');await W(b);assert '여기서 재생' in await b.inner_text('.post') or '유튜브' in await b.inner_text('.post')
    await sql('delete from push_out');await rpc(b,'hj_write',p_act='comment',p_id=q,p_val='좋다');await rpc(a,'hj_write',p_act='comment',p_id=q,p_val='고마워');o=await sql("select * from push_out");assert len(o)==1 and o[0]['kind']=='comment' and o[0]['data']['text']=='김주아: 좋다',o
    await rpc(b,'hj_write',p_act='comment',p_id=q,p_val='@희성 이거');assert [x['kind'] for x in await sql("select kind from push_out order by id")]==['comment','mention']
    # 멘션은 이름 가운데로도
    await tab(a,'board');await W(a);await a.click('[data-do=page]:has-text("후기")');await W(a);await a.click('[data-a=post]');await W(a,400);await a.type('#pb','@주아');await W(a,300);assert '김주아' in await a.inner_text('.men');await a.click('#sheet [data-do=close]');await W(a,500)
    # 곡 찾기, 안 된 곡만, 팀 통째로 누른 순서대로
    for i in range(9): await put(a,'songs',f's{i}',{'title':f'노래{i}','artist':'가수','band':'all','sec':100,'ready':{}})
    await put(a,'gigs','g1',{'title':'공연','date':D(9),'start':'18:00','bands':['all'],'items':[],'todo':[]});await a.reload();await W(a,1300);await tab(a,'song');await W(a,400);await a.type('#sq','노래 3');await W(a,300);assert await a.locator('.sg li').count()==1 and await a.evaluate("document.activeElement.id")=='sq';await k.shot(a,'shots/r4.png');await a.fill('#sq','');await W(a,200)
    await a.click('.sg li:first-child .go');await W(a,400);n=await a.locator('#sheet [data-r]').count();await a.locator('#sheet [data-r]').first.evaluate("e=>{e.value=3;e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}))}")
    for _ in range(5): await a.click('#sheet [data-do=tap]');await W(a,350)
    await a.click('#sbpm');await W(a,400);assert (await rpc(a,'hj_load'))[1]['docs']['songs']['s0'].get('bpm',0)>=30;await a.click('#sheet [value=ok]');await W(a,500);await a.click('[data-do=nr]');await W(a,300);assert await a.locator('.sg li').count()==8;await a.click('[data-do=nr]')
    await tab(a,'gig');await W(a,400);await a.click('[data-a=additem]');await W(a,400)
    for x in('노래5','노래2'): await a.click(f'.pick:has-text("{x}")')
    await k.shot(a,'shots/r5.png');await ok(a);await W(a);assert [i['song'] for i in (await rpc(a,'hj_load'))[1]['docs']['gigs']['g1']['items']]==['s5','s2']
    await a.click('[data-a=additem]');await W(a,400);await a.click('[data-do=allsong]');await ok(a);await W(a);assert len((await rpc(a,'hj_load'))[1]['docs']['gigs']['g1']['items'])==9
    # 지난 공연 날짜 알려 주기, 초대 링크는 두 번 눌러야
    await a.click('[data-a^="gig|"]');await W(a,400);await a.fill('#gd','2020-01-01');assert '지난 날짜' in await a.inner_text('#cl');await a.click('#sheet [data-do=close]');await W(a,500)
    await tab(a,'band');await a.click('[data-a=team]');await W(a,400);await a.fill('#tn','새 이름');u=await sql(f"select code from spaces where id='{T}'");await a.click('[data-do=newcode]');await W(a,400);assert u==await sql(f"select code from spaces where id='{T}'");await a.click('[data-do=newcode]');await W(a);assert u!=await sql(f"select code from spaces where id='{T}'") and await a.input_value('#tn')=='새 이름';await a.click('#sheet [data-do=close]');await W(a,500)
    # 파트 한 번에
    await a.click('[data-a=nopart]');await W(a,400);await a.select_option('#np1','드럼');await ok(a);await W(a);assert [x['part'] for x in (await rpc(a,'hj_load'))[1]['people']][1]=='드럼'
    # 색은 고르면 바로
    await a.click('#mef');await W(a,400);await a.click('[data-do=phue][data-a="3f9d6b"]');await W(a);await a.click('#sheet [data-do=close]');await a.reload();await W(a,1300);assert await a.locator('#mef .face').evaluate("e=>getComputedStyle(e).backgroundColor")=='rgb(63, 157, 107)'
    for g in(a,b): assert await g.evaluate("document.documentElement.scrollWidth<=innerWidth")
    # 저녁이면 기본 시간이 지난 시간이 아니다
    e=await k.b.new_context(viewport={'width':390,'height':844},storage_state=await a.context.storage_state(),timezone_id='Asia/Seoul');g=await e.new_page();await g.clock.install(time='2027-03-05T19:10:00+09:00');await g.goto(k.U);await g.clock.run_for(3000);await W(g,1500);await g.clock.run_for(2000)
    if await g.evaluate("document.querySelector('#sheet').open"): await g.keyboard.press('Escape');await g.clock.run_for(500)
    await g.click('main [data-a=event]');await g.clock.run_for(500);assert await g.input_value('#es')=='20:00' and await g.input_value('#ed')=='2027-03-05'
    assert not k.errs,k.errs;print('reply OK')
if __name__=='__main__': asyncio.run(main())
