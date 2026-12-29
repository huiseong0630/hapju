"""달력 3개월의 양 끝, 주 이동, 저장·다시 열기, 요일 모드를 확인한다."""
import asyncio
from datetime import date, timedelta
import os
from kit import K


async def main():
    async with K(int(os.getenv('PORT', '8123'))) as k:
        p = await k.join(810, '시계', w=320, h=640)
        await p.click('.gate [data-a=newteam]')
        await p.fill('#xt', '세 달 합주')
        await p.click('#sheet [value=ok]')
        await p.wait_for_selector('nav [data-a=band]')
        await p.wait_for_timeout(400)  # 팝업을 닫은 직후 350ms 동안 하단 탭 연속 터치를 막는다.
        await p.click('nav [data-a=home]')
        await p.click('.more[data-a=poll]')
        for start, end in [('2026-12-29', '2027-03-28'), ('2027-01-31','2027-04-30'),
                           ('2027-11-30','2028-02-29'), ('2028-02-29','2028-05-28'),
                           ('2028-05-01','2028-07-31')]:
            await p.fill('#pf', start)
            await p.click('[data-do=maxPeriod]')
            assert await p.input_value('#pt') == end
            assert await p.get_attribute('#pt', 'max') == end
            await p.fill('#pt', str(date.fromisoformat(end) + timedelta(days=1)))
            assert not await p.locator('#pt').evaluate('el=>el.checkValidity()')
            assert '3개월' in await p.inner_text('#cl')
        await p.click('#sheet [value=ok]')
        assert await p.is_visible('#sheet')
        await p.fill('#pt', '2028-04-30')
        assert not await p.locator('#pt').evaluate('el=>el.checkValidity()')
        await p.click('[data-do=maxPeriod]')
        assert '92일' in await p.inner_text('#rangeCount')
        await p.select_option('#p0', '0')
        await p.select_option('#p1', '24')
        await p.click('#sheet [value=ok]')
        await p.wait_for_selector('#pollWeek')
        assert await p.locator('#pollWeek option').count() == 14
        await p.locator('#pg i').first.click()
        await p.select_option('#pollWeek', '13')
        assert await p.locator('#pg .hd').count() == 1
        assert await p.locator('#pg i').count() == 48
        assert await p.locator('[data-do=pg][data-a="1"]').is_disabled()
        assert await p.evaluate('document.documentElement.scrollWidth===innerWidth')
        async with p.expect_response(lambda r: r.url.endswith('/hj_patch')) as saved:
            await p.locator('#pg i').last.click()
        assert (await saved.value).ok
        await p.reload()
        await p.click('.list [data-do=poll]')
        assert await p.locator('#pg i').first.evaluate('el=>el.classList.contains("me")')
        await p.select_option('#pollWeek', '13')
        assert await p.locator('#pg i').last.evaluate('el=>el.classList.contains("me")')
        await p.click('#v [data-do=tab][data-a=home]')
        await p.click('.more[data-a=poll]')
        await p.fill('#pf', '')
        await p.check('#md-w')
        await p.click('#sheet [value=ok]')
        await p.wait_for_selector('#pg')
        assert await p.locator('#pg .hd').count() == 7
        assert not await p.locator('#pollWeek').count()
        assert not k.errs
        print('period OK')


asyncio.run(main())
