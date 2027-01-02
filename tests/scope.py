"""공개 범위(나만·내 밴드·모두), 사람 찾기, 관리자가 이름 바꾸기, 회식, 카카오맵 링크."""
import json
from datetime import date, timedelta
from kit import *
async def rpc(g,f,**a):
  return await g.evaluate("([f,a])=>fetch('/rest/v1/rpc/'+f,{method:'POST',headers:{Authorization:'Bearer '+JSON.parse(localStorage.getItem('stub')).access_token},body:JSON.stringify(a)}).then(async r=>[r.status,await r.json()])",[f,a])
async def main():
  async with K(8123) as k:
    ok=lambda g:g.click('#sheet [value=ok]');W=lambda g,n=700:g.wait_for_timeout(n);T=lambda g:g.evaluate("localStorage.getItem('hj-cur')")
    async def tab(g,t): await W(g,400);await g.click(f'nav [data-a={t}]');await W(g,400)
    async def scope(g,**s):
      await g.click('#mef')
      for f,v in s.items(): await g.check(f'#sc-{f}-{v}',force=True)
      await ok(g);await g.wait_for_selector('#sheet',state='hidden');await W(g)
    a=await k.join(931,'희성');await a.click('[data-a=newteam]');await a.fill('#xt','합동공연');await ok(a);await W(a,900);await a.click('[data-do=invite]');l=(await k.clip(a)).split('\n')[-1]
    b=await k.join(932,'주아',l,w=320,dark=True);await b.click('#jf .b');await W(b,900)
    d=await k.join(933,'남');await d.click('[data-a=newteam]');await d.fill('#xt','딴 밴드');await ok(d);await W(d,900);tk=await T(a)
    see=lambda: rpc(a,'hj_load',p_token=tk)
    # 전에 가입해서 아직 안 고른 사람: 나만 보인다
    await rpc(b,'hj_save_profile',p_name='주아',p_photo='',p_data={'scope':{}});await b.reload();await W(b,1500)
    await b.click('#mef');assert not await b.locator('[name=sc-phone]:checked').count() and await b.locator('[name=sc-phone]').count()==2;await b.fill('#fullName','김주아');await b.fill('#school','한빛고');await b.fill('#phone','010-0000-0000');await b.fill('#instagram','@jua..x');await ok(b);await W(b);assert '인스타그램' in await b.inner_text('#cl')
    await b.fill('#instagram','@jua_test');await b.locator('.scp').first.scroll_into_view_if_needed();await k.shot(b,'shots/s1.png');assert await b.evaluate('document.documentElement.scrollWidth===innerWidth');await ok(b);await W(b,900)
    s=json.dumps((await see())[1],ensure_ascii=False);assert not any(x in s for x in ['010-0000','한빛고','jua_test','scope']),'나만'
    assert (await rpc(d,'hj_find',p_name='주아'))[1]==[]
    # 내 밴드: 우리 밴드 사람은 보고 남은 못 본다. 고른 항목만
    await scope(b,phone='band');i=[p['info'] for p in (await see())[1]['people'] if p['name']=='주아'][0];assert i=={'phone':'010-0000-0000'},i
    assert (await rpc(d,'hj_find',p_name='주아'))[1]==[];assert (await rpc(d,'hj_load',p_token=tk))[1]['message']=='no_access'
    await scope(b,info='band',instagram='band');await W(a);await tab(a,'band');assert '한빛고' in await k.text(a)
    await a.click('[data-a=contacts]');t=await a.inner_text('#cts');assert '010-0000-0000' in t and '@jua_test' in t;await a.fill('#cq','희성');await W(a,200);assert '주아' not in await a.inner_text('#cts');await a.fill('#cq','한빛');await W(a,200);assert '주아' in await a.inner_text('#cts');await k.shot(a,'shots/s2.png');await a.click('#sheet [data-do=close]')
    await a.click('.tapme:has-text("주아")');t=await a.inner_text('#sheet');assert '김주아' in t and '@jua_test' in t;await a.click('#sheet [data-do=close]')
    # 모두: 정확한 이름으로만 찾는다. 모두로 연 항목만
    await scope(b,instagram='all');r=(await rpc(d,'hj_find',p_name='주아'))[1];assert len(r)==1 and r[0]['name']=='주아' and r[0]['info']=={'instagram':'jua_test'} and set(r[0])=={'name','info','pid','photo'},r
    assert (await rpc(d,'hj_find',p_name='주'))[1]==[] and (await rpc(d,'hj_find',p_name='%'))[1]==[] and (await rpc(d,'hj_find',p_name='김주아'))[1]==[]
    await scope(b,info='all');await tab(d,'band');await d.click('[data-a=find]');await d.fill('#fq','김주아');await ok(d);await W(d);t=await d.inner_text('#fr');assert '한빛고' in t and '010-0000' not in t;await k.shot(d,'shots/s3.png');await d.fill('#fq','없는사람');await ok(d);await W(d);assert '찾은 사람이 없어요' in await d.inner_text('#fr');await d.click('#sheet [data-do=close]')
    # 로그인 안 한 사람, 엉뚱한 값, 예전 앱(공개 범위 없이 저장)
    st=await a.evaluate("fetch('/rest/v1/rpc/hj_find',{method:'POST',body:JSON.stringify({p_name:'주아'})}).then(r=>r.status)");assert st>=400,st
    base={'p_name':'주아','p_photo':''};x=(await rpc(b,'hj_save_profile',**base,p_data={'phone':'010-0000-0000','fullName':'김주아'}))[1];assert x['scope']=={'info':'all','phone':'band','instagram':'all'} and x['instagram']=='jua_test',x
    x=(await rpc(b,'hj_save_profile',**base,p_data={'phone':'010-0000-0000','scope':{'phone':'public','info':'','x':'all'}}))[1];assert x['scope']=={},x
    s=json.dumps((await see())[1]);assert '010-0000' not in s and 'jua_test' not in s
    # 관리자가 이름 바꾸기: 다른 밴드와 가입 이름은 그대로
    ob=(await rpc(b,'hj_create',p_team='주아 밴드'))[1]['id'];me=(await rpc(b,'hj_load',p_token=tk))[1]['me']['id'];lead=(await see())[1]['me']['id']
    assert (await rpc(b,'hj_rename_member',p_token=tk,p_person=lead,p_val='바꿈'))[1]['message']=='not_allowed';assert (await rpc(d,'hj_rename_member',p_token=tk,p_person=me,p_val='바꿈'))[1]['message']=='no_access'
    await tab(a,'home');await tab(a,'band');await a.click(f'[data-a="person|{me}"]');await a.click(f'[data-a="part|{me}"]');await a.fill('#rn','희성');await ok(a);await W(a);assert '이미 있는' in await a.inner_text('#cl');await a.fill('#rn','주아 건반');await ok(a);await W(a,900)
    assert '주아 건반' in await k.text(a);assert (await rpc(b,'hj_load',p_token=ob))[1]['me']['name']=='주아' and (await rpc(b,'hj_me'))[1]['profile']['name']=='주아'
    # 회식은 곡이 없고, 장소는 카카오맵으로
    await tab(a,'home');await a.click('main .b[data-a=event]');await a.check('[name=kind][value="회식"]',force=True);assert await a.is_hidden('#sf');await a.fill('#ed',str(date.today()+timedelta(days=1)));await a.fill('#ep','떡볶이집');await ok(a);await W(a,900);await tab(a,'home');assert '회식' in await a.inner_text('.next');h=await a.get_attribute('.maplink','href');assert h.startswith('https://map.kakao.com/link/search/%EB%96%A1'),h
    q=await a.eval_on_selector_all('.next .maplink','x=>x.map(e=>[e.textContent,e.href,e.getBoundingClientRect().height])');assert [x[0] for x in q]==['카카오맵','네이버지도'] and q[1][1].startswith('https://map.naver.com/p/search/%EB%96%A1'),q
    await tab(a,'cal');await W(a,400);await a.locator('main [data-do=ev]').first.click();await W(a,500);assert await a.locator('.next .maplink').count()==2;await k.shot(a,'shots/s5.png');
    await k.shot(a,'shots/s4.png')
    assert not k.errs,k.errs;print('scope OK')
asyncio.run(main())
