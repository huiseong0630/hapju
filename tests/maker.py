from kit import *
# 앱 만든 사람: 역할은 멤버로 보이고 리더 기능은 된다. 남이 리더인 밴드에서는 그냥 멤버다
async def main():
  async with K(8123) as k:
    W=lambda g,t=900:g.wait_for_timeout(t)
    async def sql(g,q):
      r=await g.evaluate("async q=>{const r=await fetch('/sql',{method:'POST',body:q});return [r.status,await r.text()]}",q);assert r[0]==200,r;return json.loads(r[1])
    a=await k.join(71,'희성');await a.click('[data-a=newteam]');await a.fill('#xt','만든 밴드');await a.click('#sheet [value=ok]');await W(a)
    await a.click('[data-do=invite]');l=(await k.clip(a)).split('\n')[-1]
    b=await k.join(72,'주아',l);await b.click('#jf .b');await W(b);c=await k.join(73,'도윤',l);await c.click('#jf .b');await W(c)
    ids={x['name']:x for x in await sql(a,"select p.name,p.id,p.user_id,p.space_id from public.people p join public.spaces s on s.id=p.space_id where s.name='만든 밴드'")}
    who={a:'희성',b:'주아',c:'도윤'};me={g:ids[n]['user_id'] for g,n in who.items()};sp=ids['희성']['space_id']
    async def r(g,f,**x):
      if f!='hj_me': x={'p_token':sp,**x}
      o=await g.evaluate("async([f,x,u])=>{const r=await fetch('/rest/v1/rpc/'+f,{method:'POST',headers:{authorization:'Bearer '+u},body:JSON.stringify(x)}),t=await r.text();return [r.ok,t]}",[f,x,me[g]])
      try: v=json.loads(o[1]) if o[1] else None
      except ValueError: v=o[1]
      return ['ok',v] if o[0] else ['err',v['message'] if isinstance(v,dict) and 'message' in v else v]
    async def load(g): return (await r(g,'hj_load'))[1]
    pg=(await r(a,'hj_page',p_act='add',p_id='',p_val='시험'))[1]
    assert (await r(b,'hj_page',p_act='del',p_id=pg,p_val=''))[0]=='err'
    # 만든 사람이지만 리더가 만든 사람이 아니면 멤버
    await sql(a,f"insert into hj.makers values('{ids['주아']['user_id']}')")
    await b.reload();await W(b,1200);x=(await load(b))['me'];assert x['role']=='member' and not x['maker'],x
    assert (await r(b,'hj_admin',p_act='kick',p_person=ids['도윤']['id'],p_val=None))[0]=='err'
    # 리더도 만든 사람이면 된다
    await sql(a,f"insert into hj.makers values('{ids['희성']['user_id']}')")
    await b.reload();await W(b,1200);x=(await load(b))['me'];assert x['role']=='owner' and x['maker'],x
    assert (await r(b,'hj_me'))[1]['teams'][0]['role']=='owner'
    assert [p['role'] for p in (await load(c))['people'] if p['name']=='주아']==['member']
    assert (await r(b,'hj_page',p_act='del',p_id=pg,p_val=''))[0]=='ok'
    assert (await r(b,'hj_admin',p_act='owner',p_person=ids['도윤']['id'],p_val=None))==['err','not_allowed']
    assert (await r(b,'hj_admin',p_act='kick',p_person=ids['희성']['id'],p_val=None))==['err','not_allowed']
    assert (await r(b,'hj_admin',p_act='role',p_person=ids['도윤']['id'],p_val='admin'))[0]=='ok'
    assert (await r(b,'hj_admin',p_act='role',p_person=ids['도윤']['id'],p_val='member'))[0]=='ok'
    assert (await r(b,'hj_rename_member',p_person=ids['도윤']['id'],p_val='도윤2'))[0]=='ok'
    assert (await r(c,'hj_admin',p_act='role',p_person=ids['주아']['id'],p_val='admin'))[0]=='err'
    # 화면: 목록에는 아무 표시가 없고, 프로필에 들어가면 개발자 배지가 보인다. 양도 버튼은 없다
    await c.reload();await W(c,1200);await c.click('nav [data-a=band]');await W(c,400);x=await c.locator('li:has(button.who:has-text("주아"))').first.inner_text();assert '리더' not in x and '관리자' not in x and '개발자' not in x,x
    await c.click('button.who:has-text("주아")');await W(c,400);assert '개발자' in await c.inner_text('#sheet');await k.shot(c,'shots/mk1.png')
    await b.click('nav [data-a=band]');await W(b,400);await k.shot(b,'shots/mk2.png');await b.click('[data-a=team]');await W(b,400);assert not await b.locator('#sheet [data-a=handover]').count();await b.click('#sheet [data-do=close]');await W(b,400)
    await b.click('[data-a=leave]');await W(b,400);assert '양도' not in await b.inner_text('#sheet');await b.click('#sheet [data-do=close]')
    assert (await r(b,'hj_admin',p_act='leave',p_person=None,p_val=None))[0]=='ok'
    print('maker OK')
asyncio.run(main())
