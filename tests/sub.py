import asyncio,base64,json
from urllib.parse import urlparse,parse_qs
from playwright.async_api import async_playwright
U='http://localhost:8123/';ID=lambda n:'00000000-0000-4000-8000-%012d'%n
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(args=['--no-sandbox'])
    async def pg(u,n,name):
      c=await b.new_context(viewport={'width':390,'height':844},color_scheme='dark' if n%2 else 'light');await c.grant_permissions(['clipboard-read','clipboard-write']);g=await c.new_page();g.set_default_timeout(6000);g.on('pageerror',lambda e:print('ERR',name,e))
      async def goo(r):
        q={k:v[0] for k,v in parse_qs(urlparse(r.request.url).query).items()};pl=base64.b64encode(json.dumps({'sub':ID(n),'nonce':q['nonce'],'name':name,'email':f'u{n}@t.kr'}).encode()).decode()
        await r.fulfill(status=200,content_type='text/html',body=f"<script>location.replace({json.dumps(q['redirect_uri']+f'#id_token=x.{pl}.y&state='+q['state'])})</script>")
      await c.route('https://accounts.google.com/**',goo);await g.goto(u);await g.wait_for_timeout(500)
      await g.click('.gate [data-do=step][data-a=up]');await g.click('[data-do=oauth]');await g.wait_for_timeout(900);await g.fill('#pn1',name);await g.click('#pf .b:not([type])');await g.wait_for_timeout(600);return g
    tx=lambda g,n=400:g.evaluate("n=>document.querySelector('#v').innerText.replace(/\\n+/g,' ').slice(0,n)",n)
    toast=lambda g:g.inner_text('#toast')
    ok=lambda g:g.click('#sheet [value=ok]')
    shot=lambda g,n:g.screenshot(path=f'shots/s-{n}.png',full_page=True)
    A=await pg(U,31,'희성');await shot(A,'0');await A.click('[data-a=newteam]');await A.wait_for_timeout(200);await A.screenshot(path='shots/s-1.png');await A.fill('#xt','겨울 연합');await A.select_option('#xp','건반');await ok(A);await A.wait_for_timeout(900)
    print('1 만든 직후',await tx(A));print('  창 안 뜸',not await A.evaluate("document.querySelector('#sheet').open"));await shot(A,'2')
    await A.click('[data-do=invite]');link=(await A.evaluate('navigator.clipboard.readText()')).split('\n')[-1]
    await A.click('nav [data-a=home]');await A.click('[data-a=event]');print('2 하위 팀 없을 때 고르기 칸',await A.locator('#sheet legend:has-text("누가")').count());await A.fill('#ed','2027-01-05');await A.fill('#ep','B룸');await ok(A);await A.wait_for_timeout(500)
    await A.click('nav [data-a=home]');print('  전체 합주',(await tx(A))[:120])
    await A.click('nav [data-a=band]');await A.click('[data-a=team]');await A.click('[data-do=addrow]');await A.locator('.mrow input').last.fill('주아');await A.wait_for_timeout(200);await A.screenshot(path='shots/s-3.png');await ok(A);await A.wait_for_timeout(500);print('3 미리 적기',(await tx(A))[:90])
    await A.click('nav [data-a=home]');await A.locator('.seat:has-text("주아")').click();await A.wait_for_timeout(600);await A.click('#sheet [data-do=att][data-a$=yes]');await A.wait_for_timeout(300)
    B=await pg(link,32,'주아');print('4 들어가기',await tx(B));await B.screenshot(path='shots/s-4.png');await B.select_option('#jpt','드럼');await B.click('#jf .b');await B.wait_for_timeout(900)
    print('  이어짐(가요 유지)',await B.locator('.seat.yes:has-text("주아")').count(),'파트 드럼',await B.locator('.seat[aria-label^="주아, 드럼"]').count());await B.click('.seg button:has-text("늦어요")');await B.wait_for_timeout(500);print('  내 참석 바꾸기',repr(await toast(B)),await B.locator('.seat.late').count())
    C=await pg(link,33,'도윤');await C.click('#jf .b');await C.wait_for_timeout(800);print('5 미리 안 적힌 사람 좌석',await C.locator('.seat:has-text("도윤")').count());await C.click('.seg button:has-text("갈게요")');await C.wait_for_timeout(500);print('  참석',repr(await toast(C)),await C.locator('.seat.yes').count())
    await C.click('nav [data-a=band]');print('  멤버는 팀 만들기 없음',await C.locator('[data-a=band].b,[data-a=team],[data-do=invite]').count());await C.click('[data-a^="part|"]');await C.click('.pick:has-text("베이스")');await ok(C);await C.wait_for_timeout(500);print('  내 파트',await C.locator('.ppl li:has-text("도윤")').inner_text())
    await A.wait_for_timeout(300);await A.click('nav [data-a=band]');await A.click('.b[data-a=band]');await A.fill('#bn','리듬팀');await A.click('.mk label:has-text("주아")');await A.click('.mk label:has-text("도윤")');await A.wait_for_timeout(200);await A.screenshot(path='shots/s-5.png');await ok(A);await A.wait_for_timeout(400);await shot(A,'6');print('  밴드 탭',(await tx(A,200)));print('6 하위 팀',(await tx(A,500)).split('하위 팀')[1][:70])
    await A.click('nav [data-a=home]');await A.click('.more[data-a=event]');await A.wait_for_timeout(200);await A.screenshot(path='shots/s-7.png');await A.click('.pick:has-text("리듬팀")');await A.fill('#ed','2027-01-05');await A.fill('#es','16:00');await A.fill('#ee','18:00');print('7 겹침',await A.inner_text('#cl'));await ok(A);await A.wait_for_timeout(500);await shot(A,'8')
    await A.click('nav [data-a=home]');await A.click('.more[data-a=poll]');await A.click('.pick:has-text("리듬팀")');await ok(A);await A.wait_for_timeout(500);print('8 시간표 대상',(await tx(A))[:60],'| 아직:',await A.locator('text=아직 안 칠한 사람').inner_text())
    await C.wait_for_timeout(500);await C.click('nav [data-a=home]');await C.click('.list [data-do=poll] >> nth=0');await C.wait_for_timeout(200);await C.locator('#pg i').first.click();await C.wait_for_timeout(400);print('  도윤 칠하기',await C.locator('#pg i.me').count(),repr(await toast(C)))
    # 다른 밴드
    await C.click('nav [data-a=band]');await C.click('[data-a=newteam]');await C.fill('#xt','아이엔디');await ok(C);await C.wait_for_timeout(900);await C.click('nav [data-a=home]');print('9 다른 밴드에서',await tx(C));await C.click('[data-a=event] >> nth=0');await C.fill('#ed','2027-01-05');await C.fill('#es','15:30');await C.fill('#ee','17:00');print('  경고',await C.inner_text('#cl'));await ok(C);await C.wait_for_timeout(500);await shot(C,'9')
    await C.click('nav [data-a=home]');await shot(C,'10');await C.click('[data-do=swap] >> nth=0');await C.wait_for_timeout(900);print('  눌러서 이동',(await tx(C))[:200])
    # 강퇴, 팀 지우기
    await A.click('nav [data-a=band]');await A.click('.ppl li:has-text("도윤") [data-a^=person]');await A.wait_for_timeout(200);await A.screenshot(path='shots/s-11.png');await A.click('[data-do=sure][data-a^=kick]');await A.click('[data-do=act]');await A.wait_for_timeout(800);print('10 내보낸 뒤',(await tx(A,500)))
    await A.click('.b[data-a^="band|"]');await A.click('[data-do=kill]');await A.wait_for_timeout(300);print('  확인창',(await A.inner_text('#sheet')).replace('\n',' '));await A.screenshot(path='shots/s-12.png');await ok(A);await A.wait_for_timeout(400);await A.click('nav [data-a=home]');print('11 팀 지운 뒤',await tx(A))
    print('넘침',[await g.evaluate('document.documentElement.scrollWidth-innerWidth') for g in(A,B,C)]);await b.close()
asyncio.run(main())
