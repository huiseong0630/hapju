"""공개 범위 둘, 바뀐 약관 알림, 숨기기, 팔로우, 작업물. 볼 수 없는 사람이 서버에 직접 물어도 안 나오는지까지."""
import io,wave,struct
from PIL import Image
from kit import *
ID=lambda n:'00000000-0000-4000-8000-%012d'%n
async def main():
  async with K(8123) as k:
    W=lambda g,n=900:g.wait_for_timeout(n);ok=lambda g:g.click('#sheet [value=ok]')
    async def shut(g):
      for _ in range(3):
        if await g.evaluate("document.querySelector('#sheet').open"): await g.keyboard.press('Escape');await W(g,450)
    async def sql(q): return await a.evaluate("q=>fetch('/sql',{method:'POST',body:q}).then(async r=>r.ok?r.json():Promise.reject(await r.text()))",q)
    async def rpc(g,f,**d): return await g.evaluate("([f,d])=>fetch('/rest/v1/rpc/'+f,{method:'POST',headers:{Authorization:'Bearer '+JSON.parse(localStorage.getItem('stub')||'{}').access_token},body:JSON.stringify(d)}).then(async r=>[r.status,await r.json().catch(()=>0)])",[f,d])
    my=lambda g,act,i='',**d:rpc(g,'hj_my',p_act=act,p_id=i,p_data=d)
    async def sign(g,p): return (await g.evaluate("p=>fetch('/storage/v1/sign',{method:'POST',headers:{Authorization:'Bearer '+JSON.parse(localStorage.getItem('stub')).access_token},body:JSON.stringify({paths:[p]})}).then(r=>r.json())",p))[0].get('signedUrl')
    async def team(g,n):
      await g.click('[data-a=newteam]');await g.fill('#xt',n);await ok(g);await W(g);await g.click('[data-do=invite]');l=(await k.clip(g)).split('\n')[-1];await shut(g);return l
    # 가입: 처음부터 내 밴드만, 바뀐 약관 알림은 안 뜬다
    a=await k.page(861,'희성');await a.click('.gate [data-do=step][data-a=up]');await a.click('[data-do=oauth]');await W(a);await a.fill('#pn1','희성');await a.fill('#school','중앙고');await a.fill('#phone','010-1111-2222')
    assert await a.is_checked('#sc-su-band');assert '나만' not in await a.inner_text('#pf');await k.shot(a,'shots/w0.png',True);await a.click('#pf .b:not([type])');await W(a)
    link=await team(a,'새벽밴드');t1=await a.evaluate("localStorage.getItem('hj-cur')")
    async def mk(n,nm,l=None,**kw):
      g=await k.join(n,nm,l,**kw)
      if l: await g.click('#jf .b:not([type])');await W(g,1500)
      await shut(g);return g
    b=await mk(862,'주아',link,dark=True,w=320);d=await mk(864,'남남');l2=await team(d,'노을밴드');c=await mk(863,'도윤',link)
    await c.goto(l2);await W(c,1200);await c.click('#jf .b:not([type])');await W(c,1500);await shut(c)   # 도윤은 두 밴드
    t2=await d.evaluate("localStorage.getItem('hj-cur')");pid={q['name']:q['pid'] for q in await sql('select name,pid from public.profiles')}
    async def info(g,t): return next(q['info'] for q in (await rpc(g,'hj_load',p_token=t))[1]['people'] if q['name']=='희성')
    assert (await info(b,t1))['phone']=='010-1111-2222' and await a.evaluate("!document.querySelector('#sheet').open")
    # 전에 가입한 사람: 나만이던 건 그대로 숨고, 알림이 뜨고, 고른 것만 열린다
    await sql(f"update hj.agrees set ver=1 where user_id='{ID(861)}'");await sql(f"update public.profiles set scope='{{}}' where user_id='{ID(861)}'");assert await info(b,t1)=={}
    await a.reload();await W(a,3200);s=await a.inner_text('#sheet');assert '바뀌었어요' in s and '이름, 학교' in s and '전화번호' in s and '인스타그램' not in s,s;await k.shot(a,'shots/w1.png')
    await a.click('#sheet [data-do=close]');await a.reload();await W(a,3200);assert '바뀌었어요' in await a.inner_text('#sheet')   # 나중에를 누르면 다음에 또
    await a.click('label:has(#sc-info-band)');await ok(a);await W(a);i=await info(b,t1);assert i.get('school')=='중앙고' and 'phone' not in i,i
    await a.reload();await W(a,3000);assert not await a.evaluate("document.querySelector('#sheet').open")
    # 내 정보: 안 고른 항목은 저장해도 안 열린다
    await a.click('#mef');await W(a,400);assert '아직 안 골라서' in await a.inner_text('#sheet');await ok(a);await W(a);assert 'phone' not in await info(b,t1);await a.click('#mef');await W(a,400);await a.click('label:has(#sc-phone-all)');await k.shot(a,'shots/w2.png');await ok(a);await W(a);assert (await info(b,t1))['phone']
    # 작업물: 음원(내 밴드만), 사진(모두), 영상
    buf=io.BytesIO();w=wave.open(buf,'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(b''.join(struct.pack('<h',int(8000*((i//20)%2*2-1))) for i in range(8000)));w.close()
    im=io.BytesIO();Image.new('RGB',(3000,2000),(40,110,90)).save(im,'JPEG',exif=b'Exif\x00\x00'+b'II*\x00\x08\x00\x00\x00\x01\x00\x0f\x01\x02\x00\x04\x00\x00\x00CAM\x00\x00\x00\x00\x00')
    async def board(g,tab='band'): await g.click('nav [data-a=board]');await W(g,300);await (g.click('[data-do=bt][data-a="1"]') if await g.locator('[data-do=bt][data-a="1"]').count() else W(g,1));await W(g,700);await g.click(f'[data-do=wtab][data-a={tab}]');await W(g,800)
    async def up(g,name,mime,data,title,scope='band',body=''):
      await g.click('main [data-a=work]');await W(g,300);await g.set_input_files('#wf',{'name':name,'mimeType':mime,'buffer':data});await W(g,900);await g.fill('#wt',title);await g.fill('#wb',body);await g.click(f'label:has(#sc-wk-{scope})');await ok(g);await W(g,1600);assert not await g.evaluate("document.querySelector('#sheet').open"),await g.inner_text('#sheet')
    await board(a);await k.shot(a,'shots/w3.png');await a.click('main [data-a=work]');await W(a,300);await k.shot(a,'shots/w4.png');await ok(a);await shut(a)
    await up(a,'밤산책 데모.wav','audio/wav',buf.getvalue(),'밤 산책 건반 데모','band','2절 코드만 바꿔 봤어요');await up(a,'x.jpg','image/jpeg',im.getvalue(),'합주실','all')
    gps=b'\x00'*4000+b'\xa9xyz\x00\x12\x15\xc7+37.5665+126.9780/'+b'moov'+b'com.apple.quicktime.location.ISO6709data+37.5665+126.9780+035.123/'+b'\x01'*500+b'3.14-22.5';await up(a,'IMG_1.MOV','video/quicktime',gps,'커버 영상')
    ws={q['title']:q for q in await sql('select * from hj.works')};assert all(q['ready'] for q in ws.values()) and len(ws)==3
    P={n:q['path'] for n,q in ws.items()};u=await sign(a,P['커버 영상']);v=bytes(await a.evaluate("u=>fetch(u).then(r=>r.arrayBuffer()).then(b=>[...new Uint8Array(b)])",u));assert len(v)==len(gps) and b'37.5665' not in v and b'126.97' not in v and b'+00.0000+000.0000/' in v and v.endswith(b'3.14-22.5')   # 위치만 지운다
    u=await sign(a,P['합주실']);v=bytes(await a.evaluate("u=>fetch(u).then(r=>r.arrayBuffer()).then(b=>[...new Uint8Array(b)])",u));z=Image.open(io.BytesIO(v));assert max(z.size)==1600 and not z.getexif(),z.size
    # 누가 보나. 화면 말고 서버에 바로 묻는다
    titles=lambda l:sorted(q['title'] for q in l)
    async def sees(g,n='희성'):
      r=await my(g,'who',pid[n]);l=titles(r[1]['works']) if r[0]==200 else None
      return l,{n for n,p in P.items() if await sign(g,p)}
    A=sorted(P);assert (await sees(b))==(A,set(P));assert (await sees(d))==(['합주실'],{'합주실'})
    await board(b);x=await b.inner_text('#v');assert all(n in x for n in A),x;await W(b,600);assert await b.evaluate("document.querySelector('#v .wim').naturalWidth")==1600;await k.shot(b,'shots/w5.png')
    await b.locator('.post:has-text("데모") [data-do=wplay]').click();await W(b,900);assert await b.evaluate("(()=>{const x=document.querySelector('#dock audio');return x&&x.duration>.9})()");await k.shot(b,'shots/w6.png');await b.click('[data-do=undock]')
    # 사람 숨기기
    assert (await my(a,'hide',pid['주아'],kind='person'))[0]==200;assert (await sees(b))==([],set()) and await info(b,t1)=={};assert (await sees(c))[0]==A
    assert not (await my(b,'feed','band'))[1];await my(a,'show',pid['주아'],kind='person');assert (await sees(b))[0]==A
    # 밴드 숨기기: 노을밴드(남남, 도윤). 도윤은 새벽밴드도 같이 하지만 안 보인다. 희성이 노을밴드에 들어가 있을 때
    await a.goto(l2);await W(a,1200);await a.click('#jf .b:not([type])');await W(a,1500);await shut(a);assert (await sees(d))[0]==A
    await a.click('#mef');await W(a,400);await a.click('#sheet [data-a=hides]');await W(a,700);await a.click('[aria-label="노을밴드 숨기기"]');await W(a,800);assert '숨기는 중' in await a.inner_text('#hdl');await k.shot(a,'shots/w7.png');await shut(a)
    assert (await sees(d))==([],set()) and (await sees(c))==([],set()) and await info(c,t1)=={} and (await sees(b))[0]==A
    assert not (await rpc(d,'hj_find',p_name='희성'))[1];await my(a,'show',t2,kind='band');assert (await rpc(d,'hj_find',p_name='희성'))[1]
    r=await my(b,'hide',t2,kind='band');assert r[0]==400,r   # 나랑 상관없는 밴드는 이름도 못 캔다
    # 팔로우
    await rpc(a,'hj_admin',p_token=t2,p_act='leave');assert (await sees(d))[0]==['합주실']
    await d.click('nav [data-a=band]');await W(d,300)
    await d.evaluate("hjT(\"open('find')\")");await d.fill('#fq','희성');await ok(d);await W(d,600);await d.click('#fr [data-a^=prof]');await W(d,900);await d.click('[data-do=pact][data-a=follow]');await W(d,900);assert '팔로워 1' in await d.inner_text('#pr') and '팔로우 그만하기' in await d.inner_text('#pr');await W(d,400);await k.shot(d,'shots/w8.png');await shut(d)
    await board(d,'follow');x=await d.inner_text('#v');assert '합주실' in x and '데모' not in x,x
    await a.goto(k.U);await W(a,1800);await shut(a);await board(a);await a.click('main [data-a="prof|me"]');await W(a,900);await k.shot(a,'shots/w9.png');await a.click('[data-a="fl|by"]');await W(a,600);assert '남남' in await a.inner_text('#fll');await shut(a)
    r=await my(d,'list','by');assert r[1]==[];r=await my(d,'follow',pid['남남']);assert r[0]==400
    # 차단하면 팔로우도 풀리고 서로 안 보인다
    await my(a,'block',pid['남남']);assert (await sql('select count(*)::int n from hj.follows'))[0]['n']==0 and (await sees(d))==([],set()) and (await my(d,'follow',pid['희성']))[0]==400;await my(a,'unblock',pid['남남'])
    # 뚫어 보기: 예약 없이 올리기, 남의 폴더, 남의 것 지우기와 고치기, 로그인 없이
    put=lambda g,p:g.evaluate("p=>fetch('/storage/v1/object/works/'+p,{method:'POST',headers:{Authorization:'Bearer '+JSON.parse(localStorage.getItem('stub')).access_token,'Content-Type':'audio/mpeg'},body:'x'}).then(r=>r.status)",p)
    assert await put(d,ID(864)+'/a.mp3')==400 and await put(d,ID(861)+'/a.mp3')==400
    n=(await my(d,'new',title='x',scope='all',kind='audio',ext='mp3',size=9,mime='audio/mpeg'))[1];assert not await sign(b,n['path']) and await put(d,n['path'])==200;assert not await sign(b,n['path']);await my(d,'done',n['id']);assert await sign(b,n['path'])
    for act in('del','edit','done'): assert (await my(d,act,ws['합주실']['id'],title='해킹',scope='all'))[0]==400,act
    await d.evaluate("p=>fetch('/storage/v1/remove',{method:'POST',headers:{Authorization:'Bearer '+JSON.parse(localStorage.getItem('stub')).access_token},body:JSON.stringify({paths:[p]})})",P['합주실']);assert await sign(a,P['합주실'])
    for bad in(dict(kind='audio',ext='exe',size=9),dict(kind='video',ext='mp4',size=50000001),dict(kind='link',link='javascript:alert(1)'),dict(kind='photo',ext='jpg',size=5,scope='none')): r=await my(d,'new',**{**dict(title='x',scope='all',mime=''),**bad});assert r[0]==400,(bad,r)
    an=await k.page(0,'x');assert await an.evaluate("fetch('/rest/v1/rpc/hj_my',{method:'POST',body:JSON.stringify({p_act:'start'})}).then(r=>r.status)")==400
    # 한도: 내 공간, 전체 공간, 이번 달 양
    await sql(f"insert into storage.objects(bucket_id,name,metadata) values('works','{ID(864)}/big.mp4','{{\"size\":149999990}}')");r=await my(d,'new',title='x',scope='all',kind='audio',ext='mp3',size=99);assert r[1]['message']=='my_full',r
    await sql("insert into storage.objects(bucket_id,name,metadata) values('works','zz/big.mp4','{\"size\":800000000}')");r=await my(b,'new',title='x',scope='all',kind='audio',ext='mp3',size=900);assert r[1]['message']=='all_full',r;await sql("delete from storage.objects where name like '%big.mp4'")
    await sql("update hj.meter set bytes=3500000000");assert not await sign(b,P['합주실']);await b.reload();await W(b,1800);await shut(b);await board(b);await W(b,500);assert '이번 달에 파일을' in await b.inner_text('#v');await sql("update hj.meter set bytes=0")
    # 링크, 고치기, 신고해서 앱 만든 사람이 지우기, 지우면 파일도 없어지기
    await board(a);await a.click('main [data-a=work]');await a.fill('#wl','https://youtu.be/dQw4w9WgXcQ?si=abc');await a.fill('#wt','긴 연습');await ok(a);await W(a,1200);assert '긴 연습' in await a.inner_text('#v') and await a.locator('#v .post:has-text("긴 연습") a, #v .post:has-text("긴 연습") button').count()>=2
    await a.locator('.post:has-text("데모") [data-a^="work|"]').click();await a.fill('#wt','데모 고침');await ok(a);await W(a,900);assert '데모 고침' in await a.inner_text('#v')
    await board(b);await b.locator('.post:has-text("합주실") [data-a^="report|work"]').click();await W(b,300);await ok(b);await W(b,800);assert not (await rpc(a,'hj_safe',p_token=t1,p_act='list'))[1]   # 올린 리더한테 안 보인다
    m=await mk(865,'만든이');await team(m,'개발');await sql(f"insert into hj.makers values('{ID(865)}')");tm=await m.evaluate("localStorage.getItem('hj-cur')");q=(await rpc(m,'hj_safe',p_token=tm,p_act='list'))[1];assert len(q)==1 and q[0]['name']=='희성' and q[0]['body']=='합주실',q;assert (await rpc(m,'hj_safe',p_token=tm,p_act='del',p_id=q[0]['id']))[0]==200
    assert len(await sql('select * from hj.trash'))==1;await a.reload();await W(a,2500);await shut(a);assert not await sql('select * from hj.trash') and not await sql(f"select 1 from storage.objects where name='{P['합주실']}'")   # 다음에 열 때 파일까지
    await board(a);x=a.locator('.post:has-text("커버 영상") [data-do=wdel]');await x.click();await x.click();await W(a,1200);assert '커버 영상' not in await a.inner_text('#v') and not await sql(f"select 1 from storage.objects where name='{P['커버 영상']}'") and not await sql('select * from hj.trash')
    for g in(b,a): assert await g.evaluate('document.documentElement.scrollWidth===innerWidth')
    await d.evaluate("hjT('dropWorks()')");await W(d,500);assert not await sql(f"select 1 from storage.objects where name like '{ID(864)}%'")
    assert not k.errs,k.errs;print('works OK')
asyncio.run(main())
