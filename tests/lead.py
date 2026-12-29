from kit import *
async def main():
  async with K(8123) as k:
    a=await k.join(71,'희성');await a.click('[data-a=newteam]');await a.fill('#xt','양도 밴드');await a.click('#sheet [value=ok]');await a.wait_for_timeout(900)
    await a.click('[data-a=leave]');print('혼자일 때 나가기:',(await a.inner_text('#sheet'))[:40]);await a.click('#sheet [data-do=close]')
    await a.click('[data-do=invite]');l=(await k.clip(a)).split('\n')[-1];b=await k.join(72,'주아',l);await b.click('#jf .b');await b.wait_for_timeout(900);await a.wait_for_timeout(500)
    await a.click('[data-a=leave]');print('리더 나가기:',(await a.inner_text('#sheet')).replace('\n',' '));await k.shot(a,'shots/h1.png');await a.click('#sheet [data-do=close]')
    await a.click('[data-a=team]');await k.shot(a,'shots/h2.png');await a.click('[data-a=handover]');await a.click('#sheet [data-do=sure]');await a.wait_for_timeout(200);print('확인:',(await a.inner_text('#sheet')).replace('\n',' '));await a.click('#sheet [data-do=act]');await a.wait_for_timeout(900)
    print((await k.text(a))[:160].replace('\n',' '),'|',await a.inner_text('#toast'));await b.click('nav [data-a=band]');print((await k.text(b))[:160].replace('\n',' '))
asyncio.run(main())
