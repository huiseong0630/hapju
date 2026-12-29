import asyncio,base64,json,sys
from urllib.parse import urlparse,parse_qs
from playwright.async_api import async_playwright
U='http://localhost:8123/'
ID=lambda n:'00000000-0000-4000-8000-%012d'%n
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(args=['--no-sandbox'])
    async def pg(u,n,name,w=390):
      c=await b.new_context(viewport={'width':w,'height':844});await c.grant_permissions(['clipboard-read','clipboard-write']);g=await c.new_page();g.set_default_timeout(6000);g.on('pageerror',lambda e:print('ERR',name,e))
      g.who=[n,name]
      async def goo(r):
        q={k:v[0] for k,v in parse_qs(urlparse(r.request.url).query).items()}
        if g.who[0]=='cancel': h='error=access_denied&state='+q['state']
        else:
          pl=base64.b64encode(json.dumps({'sub':ID(g.who[0]),'nonce':q['nonce'],'name':g.who[1],'email':f'u{g.who[0]}@t.kr'}).encode()).decode();h=f"id_token=x.{pl}.y&state={q['state']}"
        await r.fulfill(status=200,content_type='text/html',body=f"<script>location.replace({json.dumps(q['redirect_uri']+'#'+h)})</script>")
      await c.route('https://accounts.google.com/**',goo);await c.route('https://x.test/**',lambda r:r.fulfill(path='../icon-180.png'))
      await g.goto(u);await g.wait_for_timeout(500);return g
    tx=lambda g:g.evaluate("document.querySelector('#v').innerText.replace(/\\n+/g,' ').slice(0,90)")
    async def go(g,w): await g.click(f'.gate [data-do=step][data-a={w}]');await g.click('[data-do=oauth]');await g.wait_for_timeout(900)
    async def toast(g): await g.wait_for_timeout(250);return await g.inner_text('#toast')
    async def rpc(g,f,a): return await g.evaluate("([f,a])=>fetch('/rest/v1/rpc/'+f,{method:'POST',headers:{Authorization:'Bearer '+(JSON.parse(localStorage.getItem('stub')||'{}').access_token||'')},body:JSON.stringify(a)}).then(async r=>[r.status,(await r.text()).slice(0,90)])",[f,a])
    A=await pg(U,'cancel','희성');print('1 첫 화면',await tx(A));await A.screenshot(path='shots/l1.png')
    await go(A,'in');print('2 취소',await tx(A));A.who=[1,'윤희성'];await A.click('[data-do=oauth]');await A.wait_for_timeout(900);print('3 가입 안 한 계정으로 로그인',await tx(A));await A.screenshot(path='shots/l2.png')
    await A.click('[data-a=prof]');print('4 이름칸',await A.input_value('#pn1'));await A.set_input_files('#phf','drag.png' if 0 else '../icon-180.png');await A.wait_for_timeout(400);await A.screenshot(path='shots/l3.png');await A.click('#pf .b:not([type])');await A.wait_for_timeout(600);print('5 가입 뒤',await tx(A),await A.evaluate('window.UP'));await A.screenshot(path='shots/l4.png')
    await A.click('.gate [data-a=newteam]');await A.fill('#xt','겨울 연합');await A.click('#sheet [value=ok]');await A.wait_for_timeout(900);print('6 만든 뒤',await tx(A))
    await A.click('[data-do=sheet][data-a=band]');await A.fill('#bn','앤드');await A.locator('[name=mk]').first.check();await A.click('[data-do=addrow]');await A.locator('.mrow input').first.fill('주아');await A.click('#sheet [value=ok]');await A.wait_for_timeout(300)
    await A.click('nav [data-a=band]');await A.click('[data-do=invite]');t=await A.evaluate('navigator.clipboard.readText()');link=t.split('\n')[-1];print('7 초대',t.replace(link,'').replace('\n','/'))
    B=await pg(link,2,'Jua Kim Long Name');print('8 초대로 옴',await tx(B));await go(B,'up');print('9 이름칸(긴 구글이름은 비움)',repr(await B.input_value('#pn1')));await B.fill('#pn1','주아');await B.click('#pf .b:not([type])');await B.wait_for_timeout(600);print('10',await tx(B),'골라짐',await B.input_value('#jname'));await B.screenshot(path='shots/l5.png');await B.click('#jf .b');await B.wait_for_timeout(700)
    await B.click('nav [data-a=band]');await A.wait_for_timeout(500);print('11 A 인원',await A.locator('.ppl li').count(),'사진',await A.locator('.ppl img').count());await A.screenshot(path='shots/l6.png',full_page=True)
    C=await pg(link,3,'도둑');await go(C,'up');await C.fill('#pn1','주아');await C.click('#pf .b:not([type])');await C.wait_for_timeout(500);await C.click('#jf .b');await C.wait_for_timeout(300);print('12 같은 이름',await C.inner_text('#jerr'));await C.fill('#jname','말썽');await C.click('#jf .b');await C.wait_for_timeout(700)
    team=await A.evaluate("localStorage.getItem('hj-cur')")
    D=await pg(U,4,'남');print('13 로그인 없이',await rpc(D,'hj_load',{'p_token':team}),await rpc(D,'hj_create',{'p_team':'x'}));await go(D,'up');await D.click('#pf .b:not([type])');await D.wait_for_timeout(400);print('   남의 팀',await rpc(D,'hj_load',{'p_token':team}),await rpc(D,'hj_put',{'p_token':team,'p_col':'songs','p_id':'z','p_data':{}}))
    await D.click('[data-a=paste]');await D.fill('#pl','안녕 이거 '+link+' 들어와');await D.click('#sheet [value=ok]');await D.wait_for_timeout(700);print('14 붙여넣기',await tx(D))
    print('   멤버 권한',await rpc(B,'hj_put',{'p_token':team,'p_col':'bands','p_id':'zz','p_data':{}}),await rpc(B,'hj_admin',{'p_token':team,'p_act':'team','p_val':'x'}))
    await A.wait_for_timeout(500);await A.click('.ppl li:has-text("말썽") [data-a^=person]');await A.wait_for_timeout(300);await A.click('[data-do=sure][data-a^=kick]');await A.click('[data-do=act]');await C.wait_for_timeout(900);print('15 추방',await tx(C));await C.click('[data-do=todemo]');await C.wait_for_timeout(700);print('   처음으로',await tx(C))
    # 로그아웃 → 로그인
    await A.click('#mef');await A.screenshot(path='shots/l7.png');await A.click('[data-do=logout]');await A.wait_for_timeout(700);print('16 로그아웃',await tx(A));await go(A,'in');print('17 재로그인',await tx(A));await A.click('nav [data-a=band]');await A.wait_for_timeout(200)
    await A.click('#mef');await A.click('[data-a=bye]');await A.click('#sheet [value=ok]');await A.wait_for_timeout(300);print('18 팀장 탈퇴 막힘',await A.inner_text('#cl'));await A.click('#sheet [data-do=close]')
    await B.click('#mef');await B.fill('#pn1','주아아');await B.click('#sheet [value=ok]');print('19 이름 변경',await toast(B));await B.click('#mef');await B.click('[data-a=bye]');await B.click('#sheet [value=ok]');await B.wait_for_timeout(800);print('   탈퇴',await tx(B));await go(B,'in');print('   다시',await tx(B))
    # 옛 자리
    E=await pg(U+'#'+'a'*24,5,'가나');await go(E,'up');await E.click('#pf .b:not([type])');await E.wait_for_timeout(500);await E.click('#jf .b');await E.wait_for_timeout(300);print('20 옛 이름',await E.inner_text('#jerr'));await E.fill('#jpin','0000');await E.click('#jf .b');await E.wait_for_timeout(300);print('  ',await E.inner_text('#jerr'));await E.fill('#jpin','1234');await E.click('#jf .b');await E.wait_for_timeout(700);await E.click('nav [data-a=band]');print('   이어받음',await E.locator('.ppl .tape').all_inner_texts())
    F=await pg(U,1,'윤희성',1200);await F.screenshot(path='shots/l8.png');await F.click('[data-do=look]');print('21 구경',await tx(F));await F.click('#note [data-do=begin]');await F.wait_for_timeout(300);print('  ',await tx(F));await go(F,'up');print('22 이미 가입',await toast(F),'|',await tx(F))
    print('넘침',[await g.evaluate('document.documentElement.scrollWidth-innerWidth') for g in(A,B,D,E,F)]);await b.close()
asyncio.run(main())
