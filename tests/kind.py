from kit import *
import re
async def main():
  async with K(8123) as k:
    async def tab(g,t): await g.wait_for_timeout(380);await g.click(f'nav [data-a={t}]')
    ok=lambda g:g.click('#sheet [value=ok]');W=lambda g,n=600:g.wait_for_timeout(n);T=lambda s:re.sub(r'\s+',' ',s);shut=lambda g:g.click('#sheet [data-do=close]')
    async def rpc(g,f,a): return await g.evaluate("([f,a])=>fetch('/rest/v1/rpc/'+f,{method:'POST',headers:{Authorization:'Bearer '+JSON.parse(localStorage.getItem('stub')).access_token},body:JSON.stringify({p_token:localStorage.getItem('hj-cur'),...a})}).then(async r=>r.status+' '+(await r.text()).slice(0,70))",[f,a])
    docs=lambda g:g.evaluate("fetch('/rest/v1/rpc/hj_load',{method:'POST',headers:{Authorization:'Bearer '+JSON.parse(localStorage.getItem('stub')).access_token},body:JSON.stringify({p_token:localStorage.getItem('hj-cur')})}).then(r=>r.json())")
    a=await k.join(91,'희성');await a.click('[data-a=newteam]');await a.fill('#xt','종류');await a.select_option('#xp','건반');await ok(a);await W(a,900);await a.click('[data-do=invite]');l=(await k.clip(a)).split('\n')[-1]
    b=await k.join(92,'주아',l,dark=True);await b.select_option('#jpt','드럼');await b.click('#jf .b');await W(b,900)
    # 회의 매주 4번
    await tab(a,'home');await a.click('.b[data-a=event] >> nth=0');await a.click('.pick:has-text("회의")');print('회의면 곡 칸 숨김',await a.is_hidden('#sf'),'직접 칸 숨김',await a.is_hidden('#ktw'));await a.fill('#ed','2027-01-05');await a.click('.mo summary');await a.fill('#er','4');await k.shot(a,'shots/k1.png');await ok(a);await W(a);print(await a.inner_text('#toast'));await k.shot(a,'shots/k2.png',True)
    await tab(a,'home');print('홈',T(await a.inner_text('.next'))[:130]);await k.shot(a,'shots/k3.png',True);await a.click('[data-do=kakao]');print('카톡',T(await k.clip(a)))
    # 직접 적기
    await a.click('.more[data-a=event]');await a.click('.pick:has-text("직접 적기")');await ok(a);print('이름 빈칸 막힘',await a.evaluate("document.querySelector('#sheet').open"));await a.fill('#kt','버스킹');await a.fill('#ed','2027-01-12');r=await a.inner_text('#cl');await ok(a);await W(a);print('겹침',r)
    await tab(a,'home');await a.click('.more[data-a=event]');print('종류 기억',[x for x in await a.locator('[name=kind]+span').all_inner_texts()]);await shut(a)
    # 반복 고치기
    ev=lambda d:sorted((e['date'],e.get('title',''),e['start'],e['place'],e.get('memo','')) for e in d['docs']['events'].values())
    async def ed(date): await tab(a,'cal');await a.evaluate("0");cur=(await a.inner_text('.cal ~ .row h2, .row h2 >> nth=0'))
    await tab(a,'home');items=a.locator('.list [data-do=ev]:has-text("회의")');await items.first.click();await W(a);await a.click('.next [data-a^=event]');await a.click('.pick:has-text("이날부터 뒤로")');await a.fill('#es','18:00');await a.fill('#ee','19:00');await a.fill('#ed','2027-01-13');await k.shot(a,'shots/k4.png',True);await ok(a);await W(a);print('뒤로 고치기',await a.inner_text('#toast'));[print('  ',x) for x in ev(await docs(a))]
    await tab(a,'home');await a.locator('.list [data-do=ev]:has-text("회의")').first.click();await W(a);await a.click('.next [data-a^=event]');await a.click('.pick:has-text("전부")');await a.click('#sheet [data-do=kill]');await W(a);print('전부 지우기',await a.inner_text('#toast'),len(ev(await docs(a))));await a.click('#toast button');await W(a);print('되돌리기',len(ev(await docs(a))))
    # 곡, 공연, 잠금
    await tab(a,'song');await a.click('.b[data-a=song]');await a.fill('#st','곡1');await ok(a);await tab(a,'gig');await a.click('.b[data-a=gig]');await a.fill('#gt','공연1');await ok(a);await W(a);await a.click('[data-a=additem]');await a.click('#sheet .pick');await ok(a);await W(a)
    await tab(b,'home');print('잠그기 전 멤버 고치기 버튼',await b.locator('.next [data-a^=event]').count());await b.click('.next [data-a^=event]')
    await tab(a,'band');await a.click('[data-a=team]');await a.click('#lk');await k.shot(a,'shots/k5.png',True);await ok(a);await W(a,900)
    await b.fill('#ep','몰래');await ok(b);await W(b,900);print('열어 둔 창 저장',await b.inner_text('#toast'),'몰래' in str(await docs(b)))
    await tab(b,'home');print('잠근 뒤 버튼',await b.locator('.next [data-a^=event]').count());await b.click('.seg button >> nth=0');await W(b);print('참석은 됨',await b.locator('.seat.yes').count());await tab(b,'gig');print('공연 고치기/빼기',await b.locator('[data-a^="gig|"],[data-do=rm],[data-a=additem]').count());await k.shot(b,'shots/k6.png')
    await b.click('[data-a=todo]');await b.fill('#tt','멀티탭');await ok(b);await W(b);print('챙길 것은 됨',await b.locator('.todo label').count())
    d=await docs(b);eid,gid,sid=list(d['docs']['events'])[0],list(d['docs']['gigs'])[0],list(d['docs']['songs'])[0];iid=d['docs']['gigs'][gid]['items'][0]['id']
    print('서버',await rpc(b,'hj_patch',{'p_col':'events','p_id':eid,'p_data':{'place':'x'}}),await rpc(b,'hj_put',{'p_col':'songs','p_id':sid,'p_data':{}}),await rpc(b,'hj_item',{'p_col':'gigs','p_id':gid,'p_val':'items:del','p_data':{'id':iid}}),await rpc(b,'hj_put',{'p_col':'bands','p_id':'all','p_data':{'lock':False}}))
    await tab(b,'song');await b.click('.b[data-a=song]');await b.fill('#st','주아곡');await ok(b);await W(b);await b.click('.sg .go:has-text("주아곡")');print('내 곡은 고침',await b.locator('#sheet [data-a^="song|"]:has-text("곡 정보")').count());await ok(b)
    # 이름
    await tab(b,'home');await b.click('.more[data-a=poll]');await ok(b);await W(b);await b.locator('#pg i').first.click();await W(b);await tab(b,'band');await b.click('[data-a^="part|"]');await b.fill('#rn','희성');await ok(b);await W(b);print('겹치는 이름',await b.inner_text('#cl'));await b.fill('#rn','김주아');await k.shot(b,'shots/k7.png');await ok(b);await W(b,1200);d=await docs(b);print('바뀜',d['me']['name'],list(list(d['docs']['polls'].values())[0]['votes']),[t['who'] for t in d['docs']['gigs'][gid]['todo']]);await tab(b,'home');print('참석 이어짐',await b.locator('.seat.yes:has-text("김주아")').count());await W(a);await tab(a,'band');print('다른 사람 화면','김주아' in await k.text(a))
    print('남의 밴드',await rpc(b,'hj_rename',{'p_token':'00000000-0000-4000-8000-000000000001','p_val':'x'}))
    d=await k.page(99,'x');await d.click('[data-do=look]');await W(d);await tab(d,'cal');await d.click('[data-do=mon][data-a="1"]');await k.shot(d,'shots/k8.png',True)
asyncio.run(main())
