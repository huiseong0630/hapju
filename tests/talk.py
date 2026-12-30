"""게시판: 공동관리자 탭, 이모지 반응, 멘션, 링크 버튼."""
import json
from kit import *
async def main():
  async with K(8123) as k:
    ok=lambda g:g.click('#sheet [value=ok]');W=lambda g,n=800:g.wait_for_timeout(n)
    async def rpc(g,f,**a): return await g.evaluate("([f,a])=>fetch('/rest/v1/rpc/'+f,{method:'POST',headers:{Authorization:'Bearer '+JSON.parse(localStorage.getItem('stub')).access_token},body:JSON.stringify({p_token:localStorage.getItem('hj-cur'),...a})}).then(async r=>[r.status,await r.json()])",[f,a])
    async def sql(q):
      r=await a.evaluate("q=>fetch('/sql',{method:'POST',body:q}).then(async r=>[r.status,await r.text()])",q);assert r[0]==200,r;return json.loads(r[1])
    async def tab(g,t): await W(g,400);await g.click(f'nav [data-a={t}]');await W(g,400)
    async def page(g,n): await g.click(f'.fil .tape:has-text("{n}")');await W(g)
    a=await k.join(951,'희성');await a.click('[data-a=newteam]');await a.fill('#xt','합동공연');await ok(a);await W(a,900);await a.click('[data-do=invite]');l=(await k.clip(a)).split('\n')[-1];tk=await a.evaluate("localStorage.getItem('hj-cur')")
    b=await k.join(952,'주아',l,w=320,dark=True);await b.click('#jf .b');await W(b,900);c=await k.join(953,'주아 건반',l);await c.click('#jf .b');await W(c,900)
    ps={p['name']:p['id'] for p in (await rpc(a,'hj_load'))[1]['people']}
    # 공동관리자: 탭 만들기, 고치기는 되고 지우기는 리더만
    await rpc(a,'hj_admin',p_act='role',p_person=ps['주아'],p_val='admin');await b.reload();await W(b,1200);await tab(b,'board');await b.click('[data-a=page].tape');await b.fill('#gn','준비물');await ok(b);await W(b,900);assert '준비물' in await b.inner_text('.fil')
    await b.click('[data-a^="page|"]');assert await b.locator('[data-a^=delpage]').count()==0;await b.fill('#gn','챙길 것');await ok(b);await W(b,900);assert '챙길 것' in await b.inner_text('.fil')
    pid=[g['id'] for g in (await rpc(b,'hj_board'))[1]['pages'] if g['name']=='챙길 것'][0];assert (await rpc(b,'hj_page',p_act='del',p_id=pid))[1]['message']=='leader_only';await W(c);await tab(c,'board');assert '+ 탭' not in await c.inner_text('.fil')
    await W(a);await tab(a,'board');await page(a,'챙길 것');await a.click('[data-a^="page|"]');assert await a.locator('[data-a^=delpage]').count()==1;await a.click('#sheet [data-do=close]')
    # 멘션: 고르면 채워지고, 이름이 겹쳐도 맞는 사람만
    await page(a,'사담');await a.click('.b:has-text("글쓰기")');await a.locator('#pb').press_sequentially('@주');assert await a.locator('.men button').all_inner_texts()==['주아','주아 건반'];await k.shot(a,'shots/t1.png');await a.click('.men button:has-text("주아 건반")');assert await a.input_value('#pb')=='@주아 건반 ' and not await a.is_visible('.men')
    await a.locator('#pb').press_sequentially('이거 들어 봐 a@주아 <i>x</i>');assert not await a.is_visible('.men')
    await a.fill('#plk','아무말');await ok(a);assert '주소가 아닌' in await a.inner_text('#cl');await a.fill('#plk','https://youtu.be/dQw4w9WgXcQ?si=1');await ok(a);await W(a,900)
    body=(await sql("select body from posts"))[0]['body'];assert body.endswith('\nhttps://youtu.be/dQw4w9WgXcQ?si=1'),body
    r=await sql("select kind,to_users from push_out where kind='mention'");assert len(r)==1 and [x[-3:] for x in sorted(r[0]['to_users'])]==['952','953'],r
    await W(c);await page(c,'사담');t=await c.inner_text('.post');assert 'youtu' not in t and '여기서 재생' in t and '<i>x</i>' in t;assert await c.locator('.at.me').inner_text()=='@주아 건반'
    # 멘션 하나만, 댓글로. 부른 사람만 알림
    await sql("update push_out set sent_at=now()");pid=(await sql("select id from posts"))[0]['id'];await c.click('.post .go');await W(c);await c.locator('#cb').press_sequentially('@희');await c.click('.men button');await c.locator('#cb').press_sequentially('좋다');await ok(c);await W(c,900);assert await c.input_value('#cb')=='';assert '@희성 좋다' in await c.inner_text('.cm')
    await sql("select hj_push_key('"+'B'*87+"','{}')")
    for n,i in[('희성',951),('주아',952)]: await sql(f"insert into pushes(user_id,endpoint,p256dh,auth) values('00000000-0000-4000-8000-000000000{i}','https://fcm.googleapis.com/fcm/send/{i}','{'B'*87}','{'a'*22}')")
    await sql("update push_out set due=now()-interval '1 second'");r=(await sql("select hj_push_claim() r"))[0]['r'];assert [(x['endpoint'][-3:],x['msg']['t'],x['msg']['b']) for x in r]==[('951','주아 건반님이 나를 불렀어요 (합동공연)','@희성 좋다')],r
    await rpc(a,'hj_write',p_act='post',p_id=(await rpc(a,'hj_board'))[1]['pages'][0]['id'],p_val='a@b.com 골뱅이만 @아무개');assert await sql("select 1 from push_out where sent_at is null")==[]
    # 반응: 읽기 창에서 아무 이모지, 목록에서 누르기, 빼기
    await c.click('#rb .add');await c.fill('#em1','하이');await ok(c);assert '이모지를' in await c.inner_text('#cl');await k.shot(c,'shots/t2.png');await c.fill('#em1','👩🏽‍🎤');await ok(c);await W(c,1200);assert await c.is_visible('#cb') and '👩🏽‍🎤 1' in ' '.join((await c.inner_text('#rb .re')).split());await c.click('#sheet [data-do=close]')
    await W(b);await page(b,'사담');p=b.locator('.post',has_text='들어 봐');await p.locator('[data-do=react]').click();await W(b,900);assert '2' in await p.locator('[data-do=react]').inner_text() and await p.locator('[data-do=react]').get_attribute('aria-pressed')=='true';assert await b.evaluate('document.documentElement.scrollWidth===innerWidth')
    await p.locator('.add').click();await b.click('.emo button:has-text("🎸")');await W(b,1200);assert not await b.evaluate("document.querySelector('#sheet').open") and '🎸' in await p.inner_text();await k.shot(b,'shots/t3.png')
    # 누가 반응했는지: 버튼으로, 꾹 눌러서, 읽기 창에서 열면 읽기 창으로 돌아가기
    await p.locator('.wh').click();await W(b,300);t=' '.join((await b.inner_text('#sheet')).split());assert '반응한 사람' in t and '👩🏽‍🎤 2명' in t and '🎸 1명' in t and '주아 건반' in t,t;await k.shot(b,'shots/t6.png');await b.click('#sheet [data-do=close]');await W(b,500)
    n=await p.locator('[data-do=react]').first.inner_text();z=await p.locator('[data-do=react]').first.bounding_box();await b.mouse.move(z['x']+12,z['y']+12);await b.mouse.down();await W(b,700);await b.mouse.up();await W(b,900);assert '반응한 사람' in await b.inner_text('#sheet') and await b.evaluate("document.querySelector('#sheet').open") and await p.locator('[data-do=react]').first.inner_text()==n;await b.click('#sheet [data-do=close]');await W(b,500)
    await p.locator('[data-a^=read]').last.click();await W(b,900);await b.click('#rb .wh');await W(b,400);assert '반응한 사람' in await b.inner_text('#sheet');await b.click('#sheet button:has-text("닫기")');await W(b,900);assert await b.is_visible('#cb');await b.click('#sheet [data-do=close]');await W(b,500)
    await p.locator('[data-do=react]').first.click();await W(b,900);x=[z for z in (await rpc(a,'hj_board',p_id=(await rpc(a,'hj_board'))[1]['pages'][0]['id']))[1]['posts'] if z['id']==pid][0]['re'];assert [(z['e'],z['who'],z['mine']) for z in x]==[('👩🏽‍🎤',['주아 건반'],False),('🎸',['주아'],False)],x
    for v in['하이','<b>','1','a','','👍 👍','x'*30]: assert (await rpc(b,'hj_react',p_id=pid,p_val=v))[1]['message']=='bad_emoji',v
    d=await k.join(954,'남');await d.click('[data-a=newteam]');await d.fill('#xt','딴 밴드');await ok(d);await W(d,900);assert (await rpc(d,'hj_react',p_id=pid,p_val='👍'))[1]['message']=='gone'
    # 링크 종류
    m={'https://www.melon.com/song/detail.htm?songId=1':'멜론에서 듣기','[카카오맵] 사거리 합주실\nhttps://kko.to/abc':'카카오맵에서 보기','[네이버 지도]\n합주실\nhttps://naver.me/x1':'네이버 지도에서 보기','https://maps.app.goo.gl/x':'구글 지도에서 보기','https://map.naver.com/p/1':'네이버 지도에서 보기'}
    sad=(await rpc(a,'hj_board'))[1]['pages'][0]['id']
    for v in[*m,'https://melon.com.evil.test/a','http://youtube.com.evil.test']: assert (await rpc(a,'hj_write',p_act='post',p_id=sad,p_val=v))[0]==200
    await tab(a,'home');await tab(a,'board');await W(a);t=await a.inner_text('#v')
    for v in m.values(): assert v in t,v
    assert t.count('듣기')==1 and 'melon.com.evil.test' in t;await k.shot(a,'shots/t4.png')
    # 재생은 앱 안에서
    await a.context.route('https://www.youtube-nocookie.com/**',lambda r:r.fulfill(body='yt'));await a.locator('[data-do=ytb]').last.click();await W(a,300);assert '/embed/dQw4w9WgXcQ' in await a.get_attribute('#dock iframe','src')
    # 예시 화면
    e=await k.page(999,'x');await e.click('[data-do=look]');await tab(e,'board');await page(e,'사담');await e.locator('[data-do=react]').first.click();await W(e,300);assert '3' in await e.locator('[data-do=react]').first.inner_text();await k.shot(e,'shots/t5.png')
    assert not k.errs,k.errs;print('talk OK')
asyncio.run(main())
