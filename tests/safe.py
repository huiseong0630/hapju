"""신고, 차단, 약관 동의."""
from kit import *
async def main():
  async with K(8123) as k:
    W=lambda g,n=900:g.wait_for_timeout(n);ok=lambda g:g.click('#sheet [value=ok]')
    async def shut(g):
      if await g.evaluate("document.querySelector('#sheet').open"): await g.keyboard.press('Escape');await W(g,300)
    async def sql(q): return await a.evaluate("q=>fetch('/sql',{method:'POST',body:q}).then(async r=>r.ok?r.json():Promise.reject(await r.text()))",q)
    async def safe(g,t,act,i='',d={}): return await g.evaluate("([t,a,i,d])=>fetch('/rest/v1/rpc/hj_safe',{method:'POST',headers:{Authorization:'Bearer '+JSON.parse(localStorage.getItem('stub')||'{}').access_token},body:JSON.stringify({p_token:t,p_act:a,p_id:i,p_data:d})}).then(async r=>[r.status,await r.json().catch(()=>0)])",[t,act,i,d])
    a=await k.join(851,'희성');await a.click('[data-a=newteam]');await a.fill('#xt','새벽밴드');await ok(a);await W(a);await a.click('[data-do=invite]');link=(await k.clip(a)).split('\n')[-1];await shut(a)
    async def mk(n,nm,**kw): g=await k.join(n,nm,link,**kw);await g.click('#jf .b:not([type])');await W(g,1500);await shut(g);return g
    b=await mk(852,'주아');c=await mk(853,'도윤',dark=True,w=320);t=await a.evaluate("localStorage.getItem('hj-cur')")
    # 처음 쓸 때 약관 동의: 쓰던 글이 그대로 있고, 동의하면 바로 올라간다
    await sql("delete from hj.agrees where user_id='00000000-0000-4000-8000-000000000852'");await b.reload();await W(b,2600);await shut(b);await W(b,500)
    async def board(g,p='자유'):
      await W(g,500);await g.click('nav [data-a=board]');await W(g,600);await g.locator('.fil .tape').nth(1).click();await W(g,600)
    await board(b);await b.click('[data-a=post]');await b.fill('#pb','나쁜 글 @희성');await ok(b);await W(b,300);assert '이용약관' in await b.inner_text('#cl') and await b.input_value('#pb')=='나쁜 글 @희성' and not await sql('select id from public.posts');await k.shot(b,'shots/safe1.png')
    await b.click('[data-do=agree]');await W(b,1200);assert len(await sql('select id from public.posts'))==1 and '나쁜 글' in await b.inner_text('#v')
    await b.click('[data-a=post]');await b.fill('#pb','두 번째 글');await ok(b);await W(b,1200);assert len(await sql('select id from public.posts'))==2   # 다시 안 묻는다
    # 신고: 글, 댓글
    await board(c);await c.click('.post:has-text("나쁜 글") [data-a^=read] >> nth=0');await W(c);await c.fill('#cb','보기 싫다');await ok(c);await W(c,1200);await c.click('#rb .rp >> nth=0');await W(c,300);await k.shot(c,'shots/safe2.png');await c.check('[name=why][value=private]',force=True);await c.fill('#rm','제 번호가 있어요 <b>');await c.check('#rk');await ok(c);await W(c,1500)
    x=await c.inner_text('#v');assert '나쁜 글' not in x and x.count('숨겼어요')==2,x;await k.shot(c,'shots/safe3.png')
    assert '신고' not in ' '.join((await b.inner_text('#v')).split('두 번째')[0:1]);await b.reload();await W(b,2000);await shut(b);await board(b);await b.click('.post:has-text("나쁜 글") [data-a^=read] >> nth=0');await W(b);assert await b.locator('#rb .rp').count()==1;await b.click('#rb .rp');await b.wait_for_timeout(200);await ok(b);await W(b,1000)
    # 신고 목록: 관리자만, 신고당한 사람과 신고한 사람 이름은 안 나간다
    r=await safe(a,t,'list');assert len(r[1])==2 and '도윤' not in json.dumps([q for q in r[1] if q['kind']=='post'],ensure_ascii=False),r;assert (await safe(b,t,'list'))[1]==[] and (await safe(b,t,'load'))[1]['n']==0
    pid=(await safe(a,t,'list'))[1][0]['id'];assert (await safe(b,t,'del',pid))[0]==400
    peo={q['name']:q['id'] for q in await sql('select id,name from public.people')};await sql(f"update public.people set role='admin' where id='{peo['주아']}'");z=(await safe(b,t,'list'))[1];assert [q['kind'] for q in z]==['comment'],z   # 자기 신고는 관리자여도 안 보인다
    await a.reload();await W(a,2000);await shut(a);await board(a);await a.click('[data-a=reports]');await W(a);s=await a.inner_text('#rl');assert '개인정보' in s and '제 번호가 있어요 <b>' in s and '나쁜 글' in s;await k.shot(a,'shots/safe4.png')
    d=a.locator('#rl [data-a^=del]').first;await d.click();assert len(await sql('select id from public.posts'))==2;await d.click();await W(a,1200);assert len(await sql('select id from public.posts'))==1 and '이미 지워졌어요' in await a.inner_text('#rl');await a.click('#rl [data-a^=ok]');await W(a);assert '확인할 신고가 없어요' in await a.inner_text('#rl') and not await sql('select id from hj.reports');await shut(a)
    # 차단한 사람이 부르면 알림이 안 간다. 풀면 다시 간다
    await sql('delete from public.push_out');n=lambda:sql("select to_users from public.push_out where kind='mention'")
    pg=(await sql(f"select id from public.pages where space_id='{t}'"))[0]['id'];wr=lambda g,v:g.evaluate("([t,p,v])=>fetch('/rest/v1/rpc/hj_write',{method:'POST',headers:{Authorization:'Bearer '+JSON.parse(localStorage.getItem('stub')).access_token},body:JSON.stringify({p_token:t,p_act:'post',p_id:p,p_val:v})}).then(r=>r.status)",[t,pg,v])
    assert await wr(b,'@도윤 야')==200;assert not await n();await wr(b,'@도윤 @희성 야');assert len((await n())[0]['to_users'])==1
    await c.click('nav [data-a=band]');await c.click(f'[data-a="info|{peo["주아"]}"]');await W(c,300);assert '차단한 사람' in await c.inner_text('#sheet');await k.shot(c,'shots/safe5.png');await c.click('[data-do=unblock]');await W(c,900);assert '차단한 사람' not in await c.inner_text('#sheet');await sql('delete from public.push_out');await wr(b,'@도윤 야');assert len(await n())==1
    await c.click('[data-a^="block|"]');await W(c,300);await ok(c);await W(c,900);assert len(await sql('select 1 from hj.blocks'))==1
    # 권한
    for act,i,d,e in(('report',peo['희성'],{'kind':'person','why':'x'},400),('report',peo['희성'],{'kind':'person','why':'spam'},200),('report',peo['도윤'],{'kind':'person','why':'spam'},400),('block',peo['도윤'],{},400),('report','nope',{'kind':'post','why':'spam'},400)): r=await safe(c,t,act,i,d);assert r[0]==e,(act,i,d,r)
    assert (await safe(a,t,'load'))[1]['n']==0   # 리더 신고는 리더한테 안 보인다
    m=await k.join(854,'만든이');await sql("insert into hj.makers values('00000000-0000-4000-8000-000000000854')");await m.click('[data-a=newteam]');await m.fill('#xt','다른밴드');await ok(m);await W(m);tm=await m.evaluate("localStorage.getItem('hj-cur')");r=(await safe(m,tm,'list'))[1];assert len(r)==1 and r[0]['band']=='새벽밴드',r   # 앱 만든 사람한테는 보인다
    assert (await safe(m,t,'list'))[1]['message']=='no_access'
    await m.goto(k.U+'terms.html');assert '올리면 안 되는 것' in await m.inner_text('body');await k.shot(m,'shots/safe6.png')
    assert await c.evaluate('document.documentElement.scrollWidth===innerWidth');assert not k.errs,k.errs;print('safe OK')
asyncio.run(main())
