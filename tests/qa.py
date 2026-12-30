from kit import *
async def main():
  async with K(8123) as k:
    async def tab(g,t): await g.wait_for_timeout(380);await g.click(f'nav [data-a={t}]')
    ok=lambda g:g.click('#sheet [value=ok]');W=lambda g,n=500:g.wait_for_timeout(n);cl=lambda g:g.inner_text('#cl');to=lambda g:g.inner_text('#toast');opn=lambda g:g.evaluate("document.querySelector('#sheet').open")
    async def step(n,f):
      try: print(n,await f)
      except Exception as e:
        import re;print('실패',n,re.sub(r'\s+',' ',str(e))[:420])
        for g in(a,b,c): await g.evaluate("document.querySelector('#sheet').open&&document.querySelector('#sheet').close()")
    a=await k.join(81,'희성');await a.click('[data-a=newteam]');await a.fill('#xt','   ');await ok(a);await W(a);print('빈칸 밴드 막힘',await opn(a));await a.fill('#xt','큐에이');await a.evaluate("()=>{const f=document.querySelector('#sheet form'),b=f.querySelector('[value=ok]');b.click();b.click()}");await W(a,1000);print('두 번 눌러도 밴드 수',await a.locator('[data-do=swap]').count()+1)
    await a.click('[data-do=invite]');l=(await k.clip(a)).split('\n')[-1]
    b=await k.join(82,'주아',l,dark=True);await b.click('#jf .b');await W(b,900);c=await k.join(83,'도윤',l);await c.click('#jf .b');await W(c,900)
    async def team(n,m):
      await tab(a,'band');await a.click('.b[data-a=band]');await a.fill('#bn',n)
      for x in m: await a.click(f'.mk label:has-text("{x}")')
      await ok(a);await W(a)
    await team('재즈',['희성','주아']);await team('펑크',['주아','도윤']);print('보컬 자동 지정 없음','보컬' not in await k.text(a))
    async def s1():
      await a.click('.b[data-a=band]');await a.fill('#bn','재즈');await a.click('.mk label:has-text("희성")');await ok(a);r=await cl(a);await a.click('#sheet [data-do=close]');return r
    await step('같은 이름 팀',s1())
    async def song(g,t,team,**x):
      await tab(g,'song');await g.click('.b[data-a=song]');await g.click(f'#sheet .pick:has-text("{team}")');await g.fill('#st',t)
      for q,v in x.items(): await g.fill('#'+q,v)
      await ok(g);await W(g)
    await song(a,'재즈곡','재즈',sl='4분 5초',su='drive.google.com/abc');await song(a,'펑크곡','펑크',sl='225');await song(a,'전체곡','밴드 전체',sl='3:00');print('곡',(await k.text(a)).replace('\n',' ')[:200])
    async def s2():
      await tab(a,'home');await a.click('[data-a=event]');await a.click('#sheet .pick:has-text("밴드 전체")') if 0 else None
      await a.click('#sheet .pick:has-text("재즈") >> nth=0');await a.click('#sheet .pick:has-text("펑크") >> nth=0');await a.fill('#ed','2027-01-09');await a.fill('#es','22:00');await a.fill('#ee','00:00');n=await a.locator('#so .pick').count()
      await a.click('.mo summary');await a.fill('#ef','50001');await ok(a);await W(a);await tab(a,'home');t=(await k.text(a)).replace('\n',' ')[:170];await k.shot(a,'shots/q1.png',True);return n,t
    await step('두 팀 한 건, 밤 12시',s2())
    async def s3():
      await W(b);await tab(b,'home');await a.click('.next [data-a^=event]');await b.click('.next [data-a^=event]');await b.evaluate("document.querySelector('.mo').open=true");await b.fill('#em','B메모');await ok(b);await W(b,700);await a.fill('#ep','C룸');await ok(a);await W(a,700);return (await a.inner_text('.next .say')).replace('\n',' '),(await a.inner_text('.next')).count('C룸')
    await step('동시 수정 둘 다 남음',s3())
    async def s4():
      await tab(a,'home');await tab(c,'home');await c.click('.next [data-a^=event]');await a.click('.next [data-a^=event]');await a.click('#sheet [data-do=kill]');await W(c,900);await c.fill('#ep','유령');await ok(c);await W(c,500);r=await to(c);assert await c.input_value('#ep')=='유령';await c.keyboard.press('Escape');await W(c,500);await tab(c,'home');return r,(await k.text(c))[:14]
    await step('지운 합주 안 살아남',s4())
    async def s5():
      await tab(a,'gig');await a.click('[data-a=gig].b');await a.fill('#gt','공연');await ok(a);await W(a);await a.click('[data-a=additem]')
      for x in await a.locator('#sheet .pick').all(): await x.click()
      await ok(a);await W(a,800);await tab(b,'gig');await tab(c,'gig');n=await b.locator('#set li').count();await a.click('[data-do=oe]');await b.click('[data-do=oe]');await W(a,300)
      h=await a.locator('#set .h').first.bounding_box();await a.locator('#set .h').first.scroll_into_view_if_needed();h=await a.locator('#set .h').first.bounding_box();first=await a.locator('#set .ti').first.inner_text()
      await a.mouse.move(h['x']+8,h['y']+20);await a.mouse.down();await a.mouse.move(h['x']+8,h['y']+140,steps=6);await b.click('#set li:nth-child(2) .x');await W(b,600);await a.mouse.up();await W(a,900)
      return n,first,await a.locator('#set .ti').all_inner_texts(),await b.locator('#set .ti').all_inner_texts()
    await step('끄는 중 남이 빼기',s5())
    async def s6():
      for g,t in((a,'A멘트'),(b,'B멘트')): await g.click('[data-a=addgap]');await g.fill('#at',t)
      await asyncio.gather(ok(a),ok(b));await W(a,1000);return await a.locator('#set .ti').all_inner_texts()
    await step('동시 추가 둘 다',s6())
    async def s7():
      await tab(a,'song');await a.click('.sg .go >> nth=0');await a.click('[data-a^="song|"]');await a.click('#sheet [data-do=kill]');await W(a,600);await tab(a,'gig');return await a.locator('#set .ti').all_inner_texts()
    await step('지운 곡은 셋리스트에서 빠짐',s7())
    async def s8():
      await a.context.route('**/rest/v1/rpc/**',lambda r:r.abort());await tab(a,'home');await a.click('[data-a=notice]');await a.fill('#nt','오프라인 공지');await ok(a);await W(a,600);n=await a.inner_text('#note');await k.shot(a,'shots/q2.png');await a.context.unroute('**/rest/v1/rpc/**');await W(a,5500);await W(b,500);await tab(b,'home');return n,await a.evaluate("document.querySelector('#note').hidden"),'오프라인 공지' in await k.text(b)
    await step('끊겼다 이어짐',s8())
    async def s9():
      await tab(a,'song');await tab(a,'cal');await a.go_back();await W(a,300);x=await a.inner_text('nav [aria-current]');await a.click('.b[data-a=song]');await a.go_back();await W(a,400);return x,await opn(a),await a.inner_text('nav [aria-current]'),a.url
    await step('뒤로 가기',s9())
    async def s10():
      await a.click('#mef');await a.set_input_files('#phf',files=[{'name':'x.png','mimeType':'image/png','buffer':b'no'}]);await W(a,400);await k.shot(a,'shots/q3.png');r=await a.evaluate("(()=>{const r=document.querySelector('#toast').getBoundingClientRect();return document.elementFromPoint(r.x+20,r.y+20)?.closest('#toast')?'보임':'가림'})()");await a.click('[data-a=bye]');await ok(a);await W(a);r=r,await cl(a);await a.click('#sheet [data-do=close]');return r
    await step('창 위 알림, 탈퇴 막힘',s10())
    async def s11():
      await tab(a,'home');await a.click('.b[data-a=event] >> nth=0');await a.fill('#ed','2027-02-06');await ok(a);await W(a);await tab(a,'home');await a.click('.more[data-a=event]');await a.fill('#ed','2027-01-30');await a.evaluate("document.querySelector('.mo').open=true");await a.fill('#er','3');r=await cl(a);await a.click('#sheet [data-do=close]');return r
    await step('반복 둘째 주 겹침',s11())
    async def s12():
      await tab(c,'band');await c.click('[data-a=leave]');await ok(c);await W(c,900);await tab(a,'band');return (await k.text(c))[:30],'도윤' in await k.text(a)
    await step('나가면 명단에서 빠짐',s12())
    async def s13():
      await tab(a,'band');await a.click('[data-a=leave]');await a.click('#sheet [data-do=sure]');await a.click('#sheet [data-do=act]');await W(a,1200);return (await a.inner_text('#sheet')).replace('\n',' ')[:60]
    await step('양도하고 이어서 나가기',s13())
    async def s14():
      d=await k.page(90,'구경',w=320,h=568,dark=True);await d.click('[data-do=look]');await W(d);await k.shot(d,'shots/q4.png');await tab(d,'gig');await d.click('[data-do=stage]');await W(d);await k.shot(d,'shots/q5.png');bb=await d.locator('#stage [data-do=st]').last.bounding_box();await d.click('[data-do=offstage]');await tab(d,'home');await d.click('main [data-do=poll]');await W(d);await k.shot(d,'shots/q6.png');await tab(d,'song');await d.click('.b[data-a=song]');await W(d);await k.shot(d,'shots/q7.png');return bb
    await step('320px 무대 버튼',s14())
asyncio.run(main())
