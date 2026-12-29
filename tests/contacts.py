"""공유 동의, 관리자 권한, 밴드 표시 이름과 계정 이름의 분리."""
import asyncio
import os
from kit import K


async def rpc(page, method, deny=False, **params):
    data = await page.evaluate("""async ([name, args]) => {
      const r = await fetch('/rest/v1/rpc/'+name, {method:'POST',
        headers:{Authorization:'Bearer '+JSON.parse(localStorage.stub).access_token},
        body:JSON.stringify(args)})
      return [r.status, await r.json()]
    }""", [method, params])
    assert data[0] == (400 if deny else 200), (method, data[0])
    return data[1]


async def main():
    async with K(int(os.getenv('PORT','8123'))) as k:
        a = await k.join(820, '리더')
        await a.click('.gate [data-a=newteam]')
        await a.fill('#xt', '합주팀')
        await a.click('#sheet [value=ok]')
        await a.click('[data-do=invite]')
        link = (await k.clip(a)).splitlines()[-1]
        b = await k.join(821, '기타', url=link, w=320, dark=True)
        await b.click('#jf .b')
        await b.wait_for_selector('nav [data-a=band]')
        t = await b.evaluate("localStorage.getItem('hj-cur')")
        owner, member = (await rpc(b,'hj_load',p_token=t))['people']
        other = (await rpc(b,'hj_create',p_team='다른 팀'))['id']
        await b.reload()
        await b.click('#mef')
        await b.fill('#fullName','비공개이름')
        await b.fill('#instagram','@local_band_test')
        await b.fill('#phone','010-0000-0000')
        await b.click('#sheet [value=ok]')
        await b.wait_for_selector('#sheet',state='hidden')
        assert 'phone' not in (await rpc(a,'hj_contacts',p_token=t))[1]
        await b.click('#mef')
        assert await b.input_value('#instagram')=='local_band_test'
        await b.check('[name=phoneShare] >> nth=0')
        await b.check('[name=igShare] >> nth=0')
        await b.click('#sheet [value=ok]')
        await b.wait_for_selector('#sheet',state='hidden')
        assert 'phone' not in (await rpc(b,'hj_contacts',p_token=other))[0]
        assert (await rpc(b,'hj_contacts',deny=True,p_token=t))['message']=='admin_only'
        assert (await rpc(b,'hj_rename_member',deny=True,p_token=t,p_person=owner['id'],p_val='새이름'))['message']=='not_allowed'
        assert 'phone' not in str(await rpc(a,'hj_load',p_token=t))
        await a.click('[data-a=contacts]')
        await a.wait_for_selector('#contactList a[href^="tel:"]')
        assert 'local_band_test' in await a.inner_text('#contactList')
        assert '비공개이름' not in await a.inner_text('#contactList')
        await a.click('#sheet [value=ok]')
        await rpc(b,'hj_put',p_token=t,p_col='polls',p_id='p',p_data={
            'bands':['all'],'mode':'range','from':'2028-01-01','days':1,'step':30,
            'h0':10,'h1':11,'votes':{'기타':{'cells':'01'}}})
        await a.click('[data-a="person|'+member['id']+'"]')
        await a.click('[data-a="part|'+member['id']+'"]')
        await a.fill('#rn','기타장')
        await a.click('#sheet [value=ok]')
        await a.wait_for_selector('#sheet',state='hidden')
        assert (await rpc(b,'hj_load',p_token=t))['docs']['polls']['p']['votes']=={'기타장':{'cells':'01'}}
        assert (await rpc(b,'hj_me'))['profile']['name']=='기타'
        assert (await rpc(b,'hj_load',p_token=other))['me']['name']=='기타'
        assert (await rpc(a,'hj_rename_member',p_token=t,p_person=member['id'],p_val='리더'))['err']=='taken'
        assert (await rpc(a,'hj_rename_member',deny=True,p_token=t,p_person=(await rpc(b,'hj_load',p_token=other))['me']['id'],p_val='외부'))['message']=='no_person'
        await b.click('#mef')
        await b.uncheck('[name=phoneShare] >> nth=0')
        await b.click('#sheet [value=ok]')
        await b.wait_for_selector('#sheet',state='hidden')
        contact=(await rpc(a,'hj_contacts',p_token=t))[1]
        assert 'phone' not in contact and contact['instagram']=='local_band_test'
        await rpc(a,'hj_admin',p_token=t,p_act='role',p_person=member['id'],p_val='admin')
        assert len(await rpc(b,'hj_contacts',p_token=t))==2
        assert (await rpc(b,'hj_rename_member',deny=True,p_token=t,p_person=owner['id'],p_val='변경'))['message']=='not_allowed'
        await rpc(a,'hj_admin',p_token=t,p_act='role',p_person=member['id'],p_val='member')
        assert (await rpc(b,'hj_contacts',deny=True,p_token=t))['message']=='admin_only'
        assert not k.errs
        print('contacts OK')


asyncio.run(main())
