"""게시판(기본 탭, 탭 만들기, 글·댓글, 권한)과 밴드마다 켜는 상세 정보 확인."""
import json
from kit import *
async def rpc(g,f,**a):
  return await g.evaluate("([f,a])=>fetch('/rest/v1/rpc/'+f,{method:'POST',headers:{Authorization:'Bearer '+JSON.parse(localStorage.getItem('stub')).access_token},body:JSON.stringify({p_token:localStorage.getItem('hj-cur'),...a})}).then(async r=>[r.status,await r.json()])",[f,a])
async def main():
  async with K(8123) as k:
    ok=lambda g:g.click('#sheet [value=ok]');W=lambda g,n=600:g.wait_for_timeout(n)
    async def tab(g,t): await W(g,400);await g.click(f'nav [data-a={t}]');await W(g,400)
    a=await k.join(901,'희성');await a.click('[data-a=newteam]');await a.fill('#xt','합동공연');await ok(a);await W(a,900);await a.click('[data-do=invite]');l=(await k.clip(a)).split('\n')[-1]
    b=await k.join(902,'주아',l,dark=True);await b.click('#jf .b');await W(b,900);c=await k.join(903,'도윤',l);await c.click('#jf .b');await W(c,900)
    # 기본 탭
    await tab(a,'board');tabs=lambda g:g.locator('.fil .tape').all_inner_texts();t=await tabs(a);assert [x.split('\n')[0] for x in t]==['공지','사담','+ 탭'],t
    await a.click('[data-a=notice].b');await a.fill('#nt','토요일 리허설 1시');await ok(a);await W(a);assert '토요일 리허설' in await k.text(a)
    await tab(b,'board');assert '토요일 리허설' in await k.text(b);assert await b.locator('.in>.sp .b:has-text("글쓰기")').count()==0;assert '+ 탭' not in await tabs(b);await k.shot(b,'shots/b1.png')
    # 사담 글, 댓글, 새 글 점
    async def page(g,n): await g.click(f'.fil .tape:has-text("{n}")');await W(g)
    await page(b,'사담');await b.click('.b:has-text("글쓰기")');await b.fill('#pb','   ');await ok(b);assert await b.is_visible('#pb')
    await b.fill('#pb','떡볶이 갈 사람 <b>모여</b>\nhttps://example.com/a?b=1&c=2');await ok(b);await W(b)
    assert await c.locator('nav .new[data-a=board]').count()==1;await tab(c,'board');assert await c.locator('.fil .new:has-text("사담")').count()==1
    await page(c,'사담');assert '<b>모여</b>' in await c.inner_text('.post');await W(c,400);assert await c.locator('nav .new').count()==0
    await c.click('.post .go');await W(c);assert await c.locator('#rb a[href="https://example.com/a?b=1&c=2"]').count()==1;assert await c.locator('#rb [data-a^="delpost"]').count()==0
    await page(a,'사담');await a.click('.post .go');await W(a);await c.fill('#cb','나');await ok(c);await W(c,900);assert '나' in await a.inner_text('.cm p'),'실시간 댓글';await a.fill('#cb','나도');await ok(a);await W(a,900)
    assert await c.locator('.cm').count()==2;assert await c.locator('.cm [data-do=uncm]').count()==1;await k.shot(c,'shots/b2.png')
    await c.click('.cm [data-do=uncm]');await W(c,900);assert await c.locator('.cm').count()==1;await c.click('#sheet [data-do=close]');await a.click('#sheet [data-do=close]')
    # 쓰던 글은 실시간 갱신에도 남는다, 연결이 끊겨도 남는다
    await c.click('.b:has-text("글쓰기")');await c.fill('#pb','쓰는 중');await b.click('.b:has-text("글쓰기")');await b.fill('#pb','두 번째');await ok(b);await W(c,900);assert await c.input_value('#pb')=='쓰는 중'
    await c.context.route('**/rest/v1/rpc/hj_write',lambda r:r.abort());await ok(c);await W(c);assert await c.input_value('#pb')=='쓰는 중' and '그대로' in await c.inner_text('#cl');await c.context.unroute('**/rest/v1/rpc/hj_write');await ok(c);await W(c,900);assert '쓰는 중' in await c.inner_text('.post >> nth=0')
    # 고치기, 지우기
    await c.click('.post .go >> nth=0');await W(c);await c.click('[data-a^="post|"]');assert await c.input_value('#pb')=='쓰는 중';await c.fill('#pb','다 씀');await ok(c);await W(c,900);t=await c.inner_text('.post >> nth=0');assert '다 씀' in t and '고침' in t
    await W(a);await a.click('.post .go >> nth=0');await W(a);assert await a.locator('[data-a^="post|"]').count()==0;await a.click('[data-a^=delpost]');await ok(a);await W(a,900);assert '다 씀' not in await k.text(a);await W(c);assert '다 씀' not in await k.text(c)
    # 리더가 탭 만들기, 관리자만 글쓰기
    await a.click('[data-a=page].tape');await a.fill('#gn','사담');await ok(a);await W(a);assert '이미' in await a.inner_text('#cl');await a.fill('#gn','준비물');await a.check('#ga');await k.shot(a,'shots/b3.png');await ok(a);await W(a,900);assert '준비물' in ' '.join(await tabs(a)) and '관리자만' in await k.text(a)
    await W(b);await page(b,'준비물');assert await b.locator('.in>.sp .b:has-text("글쓰기")').count()==0
    pid=[g for g in (await rpc(b,'hj_board',p_id='',p_val=''))[1]['pages'] if g['name']=='준비물'][0]['id']
    for f,x,e in [('hj_write',dict(p_act='post',p_id=pid,p_val='몰래'),'admin_only'),('hj_page',dict(p_act='add',p_id='',p_val='내탭'),'leader_only'),('hj_page',dict(p_act='del',p_id=pid,p_val=''),'leader_only'),('hj_write',dict(p_act='edit',p_id='x',p_val='z'),'gone')]:
      r=await rpc(b,f,**x);assert r[0]==400 and r[1]['message']==e,(f,r)
    # 다른 밴드 사람은 못 읽고 못 쓴다
    post=(await rpc(b,'hj_board',p_id=[g['id'] for g in (await rpc(b,'hj_board',p_id='',p_val=''))[1]['pages']][0],p_val=''))[1]['posts'][0]['id'];sp=await b.evaluate("localStorage.getItem('hj-cur')")
    d=await k.join(904,'남');await d.click('[data-a=newteam]');await d.fill('#xt','딴 밴드');await ok(d);await W(d,900)
    assert (await rpc(d,'hj_post',p_id=post))[1]['message']=='gone';assert (await rpc(d,'hj_write',p_act='comment',p_id=post,p_val='x'))[1]['message']=='gone';assert (await rpc(d,'hj_board',p_id=pid,p_val=''))[1]['posts']==[];assert (await rpc(d,'hj_board',p_token=sp,p_id='',p_val=''))[1]['message']=='no_access'
    # 20개 넘으면 나눠서
    sad=(await rpc(a,'hj_board',p_id='',p_val=''))[1]['pages'][0]['id']
    for i in range(18): assert (await rpc(a,'hj_write',p_act='post',p_id=sad,p_val=f'글{i}'))[0]==200
    rs=[(await rpc(a,'hj_write',p_act='post',p_id=sad,p_val='더'))[1] for _ in range(4)];assert any(isinstance(r,dict) and r.get('message')=='slow_down' for r in rs)
    await tab(a,'home');await tab(a,'board');await page(a,'사담');n=await a.locator('.post').count();await a.click('[data-do=older]');await W(a);m=await a.locator('.post').count();assert n==20 and m>20,(n,m);assert await a.locator('[data-do=older]').count()==0
    ids=[await x.get_attribute('data-a') for x in await a.locator('.post .go').all()];assert len(ids)==len(set(ids))
    await page(a,'준비물');await a.click('[data-a^="page|"]');await a.click('[data-a^=delpage]');await ok(a);await W(a,900);assert '준비물' not in ' '.join(await tabs(a))
    # 상세 정보: 켠 밴드에서만
    await b.click('#mef');await b.fill('#fullName','김주아');await b.fill('#school','한빛고');await b.fill('#phone','010-0000-0000');await ok(b);await W(b,900)
    d0=json.dumps((await rpc(a,'hj_load'))[1],ensure_ascii=False);assert '010-0000-0000' not in d0 and '한빛고' not in d0,'켜기 전'
    await tab(a,'band');await a.click('.tapme:has-text("주아")');assert '보여주지 않기로' in await a.inner_text('#sheet');await a.click('#sheet [data-do=close]')
    await tab(b,'band');await b.click('.b[data-a^="part|"]');await b.check('#shr');await k.shot(b,'shots/b4.png');await ok(b);await W(b,900);await W(c);await tab(c,'band');assert '한빛고' in await k.text(c);await c.click('.tapme:has-text("주아")');t=await c.inner_text('#sheet');assert '김주아' in t and '010-0000-0000' in t;assert await c.get_attribute('.nfo a','href')=='tel:01000000000';await k.shot(c,'shots/b5.png');await c.click('#sheet [data-do=close]')
    await b.click('.b[data-a^="part|"]');await b.uncheck('#shr');await ok(b);await W(b,900);assert '010-0000-0000' not in json.dumps((await rpc(a,'hj_load'))[1])
    # 나간 사람 글은 남고 이름 옆에 표시
    await b.click('[data-a=leave]');await ok(b);await W(b,900);await tab(a,'board');await page(a,'사담');await a.click('[data-do=older]');await W(a);assert '주아 (나감)' in await k.text(a)
    # 구경 모드, 작은 화면
    e=await k.page(999,'x',w=320,h=568);await e.click('[data-do=look]');await tab(e,'board');await page(e,'사담');await k.shot(e,'shots/b6.png');await e.click('.post .go >> nth=0');await W(e);await e.fill('#cb','저도요');await ok(e);await W(e);assert '저도요' in await e.inner_text('#rb');await k.shot(e,'shots/b7.png');assert await e.evaluate('document.documentElement.scrollWidth===innerWidth')
    assert not k.errs,k.errs;print('board OK')
asyncio.run(main())
