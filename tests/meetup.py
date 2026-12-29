"""회식 추가, 장소 검색과 지도 저장, 검색 실패 시 직접 입력."""
import asyncio
import os
from datetime import date, timedelta
from kit import K


async def main():
    async with K(int(os.getenv('PORT','8123'))) as k:
        a = await k.join(822, '건반', w=320, dark=True)
        await a.click('.gate [data-a=newteam]')
        await a.fill('#xt','모임팀')
        await a.click('#sheet [value=ok]')
        await a.wait_for_selector('[data-do=invite]')
        await a.wait_for_timeout(400)
        await a.click('nav [data-a=home]')
        await a.route('https://www.openstreetmap.org/**',lambda r:r.fulfill(body='map'))
        async def places(r):
            await r.fulfill(headers={'Access-Control-Allow-Origin':'*'},json={'features':[{
                'properties':{'name':'테스트 식당','city':'서울','street':'예시로'},
                'geometry':{'coordinates':[126.97,37.55]}}]})
        await a.route('https://photon.komoot.io/**',places)
        await a.click('.more[data-a=event]')
        await a.check('[name=kind][value="회식"]')
        assert await a.is_hidden('#sf')
        await a.fill('#ed',str(date.today()+timedelta(days=1)))
        await a.fill('#ep','테스트')
        await a.press('#ep','Enter')
        await a.click('#foundPlaces button')
        assert await a.input_value('#ep')=='테스트 식당'
        assert 'marker=37.55%2C126.97' in await a.get_attribute('#chosenPlace iframe','src')
        assert await a.evaluate('document.documentElement.scrollWidth===innerWidth')
        async with a.expect_response(lambda r:r.url.endswith('/hj_put')) as res:
            await a.click('#sheet [value=ok]')
        assert (await res.value).ok
        await a.reload()
        await a.wait_for_selector('.next')
        assert '회식' in await a.inner_text('.next')
        await a.click('[data-a^="map|"]')
        assert '서울 예시로' in await a.inner_text('.mapped')
        assert '37.55,126.97' in await a.get_attribute('.mapped a','href')
        await a.click('#sheet [value=ok]')
        await a.click('[data-do=kakao]')
        assert 'map.kakao.com/link/map/' in await k.clip(a)
        await a.click('.next [data-a^="event|"]')
        await a.fill('#ep','일반 장소')
        assert not await a.locator('.mapped').count()
        await a.route('https://photon.komoot.io/**',lambda r:r.abort())
        await a.click('[data-do=searchPlace]')
        await a.wait_for_selector('#foundPlaces:has-text("직접 입력")')
        async with a.expect_response(lambda r:r.url.endswith('/hj_patch')) as res:
            await a.click('#sheet [value=ok]')
        assert (await res.value).ok
        await a.reload()
        await a.wait_for_selector('.next')
        assert '일반 장소' in await a.inner_text('.next')
        assert not await a.locator('[data-a^="map|"]').count()
        assert not k.errs
        print('meetup OK')


asyncio.run(main())
