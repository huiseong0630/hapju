"""신규 프로필, 수정·삭제, 팀과 계정 사이의 공개 범위 확인."""
import asyncio
import json
import os
from kit import K


async def rpc(page, name, **args):
    return await page.evaluate("""async ([name,args])=>{
        const token=JSON.parse(localStorage.stub).access_token;
        const r=await fetch('/rest/v1/rpc/'+name, {
          method:'POST',headers:{Authorization:'Bearer '+token},body:JSON.stringify(args)
        });
        if (!r.ok) throw Error(await r.text());
        return r.json();
    }""", [name, args])


async def main():
    async with K(int(os.getenv('PORT', '8123'))) as k:
        a = await k.page(801, '리듬', w=320, dark=True)
        await a.click('.gate [data-do=step][data-a=up]')
        await a.click('[data-do=oauth][data-a="google|up"]')
        await a.fill('#pn1', '리듬')
        await a.select_option('#defaultPart', '드럼')
        await a.fill('#fullName', '테스트사용자')
        await a.fill('#profileAge', '19')
        await a.fill('#school', '테스트학교')
        await a.select_option('#gender', '기타')
        await a.fill('#phone', '010-0000-0000')
        assert await a.evaluate('document.documentElement.scrollWidth===innerWidth')
        await a.click('#pf .b:not([type])')
        await a.click('[data-a=newteam]')
        assert await a.input_value('#xp') == '드럼'
        await a.fill('#xt', '연습실')
        await a.click('#sheet [value=ok]')
        await a.wait_for_selector('nav [data-a=band]')
        await a.click('nav [data-a=band]')
        await a.click('[data-do=invite]')
        link = (await k.clip(a)).splitlines()[-1]
        b = await k.join(802, '코드', url=link)
        await b.click('#jf .b')
        await b.wait_for_selector('nav [data-a=band]')
        aid = await a.evaluate("localStorage.getItem('hj-cur')")
        shared = await rpc(b, 'hj_load', p_token=aid)
        assert any(m['name']=='리듬' and m['part']=='드럼' for m in shared['people'])
        # 가입할 때 고른 '내 밴드만'대로 같은 밴드 사람한테 보인다
        assert '010-0000-0000' in json.dumps(shared) and '테스트사용자' in json.dumps(shared, ensure_ascii=False)
        assert 'school' not in (await rpc(b, 'hj_me'))['profile']
        for key, value, err in [('age','13','bad_age'), ('phone','wrong','bad_phone'), ('part','unknown','bad_profile')]:
            failed = await rpc(a, 'hj_save_profile', p_name='새이름', p_photo='', p_data={key:value})
            assert failed['err']==err
        await a.reload()
        await a.click('#mef')
        for selector, expected in [('pn1','리듬'),('fullName','테스트사용자'),('school','테스트학교'),
                                   ('profileAge','19'),('gender','기타'),('phone','010-0000-0000'),('defaultPart','드럼')]:
            assert await a.input_value('#'+selector)==expected
        await a.fill('#phone', '')
        await a.fill('#pn1', '기타리듬')
        await a.select_option('#defaultPart', '통기타')
        await a.click('#sheet [value=ok]')
        await a.wait_for_selector('#sheet', state='hidden')
        updated = (await rpc(a, 'hj_me'))['profile']
        assert updated['name']=='기타리듬' and updated['part']=='통기타'
        assert 'phone' not in updated and updated['school']=='테스트학교'
        assert not k.errs
        print('profile OK')


asyncio.run(main())
