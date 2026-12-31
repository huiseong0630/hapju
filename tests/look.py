"""에이전트 세 명이 고친 것: 달력 넘기기, 내 정보 저장, 누르는 칸, 공연 당일 오늘 탭."""
import os,json
from datetime import date, timedelta
from kit import *
async def main():
  O=os.environ.get('OUT','shots/scene');os.makedirs(O,exist_ok=True)
  async with K(8123) as k:
    ok=lambda g:g.click('#sheet [value=ok]');W=lambda g,n=900:g.wait_for_timeout(n)
    async def rpc(g,f,**a): return await g.evaluate("([f,a])=>fetch('/rest/v1/rpc/'+f,{method:'POST',headers:{Authorization:'Bearer '+JSON.parse(localStorage.getItem('stub')).access_token},body:JSON.stringify({p_token:localStorage.getItem('hj-cur'),...a})}).then(async r=>[r.status,await r.json().catch(()=>null)])",[f,a])
    put=lambda g,c,i,d,**x:rpc(g,'hj_put',p_col=c,p_id=i,p_data=d,**x);D=lambda x:str(date.today()+timedelta(days=x))
    async def shut(g):
      if await g.evaluate("document.querySelector('#sheet').open"): await g.keyboard.press('Escape');await W(g,300)
    async def mk(n,nm,t): g=await k.join(n,nm);await g.click('[data-a=newteam]');await g.fill('#xt',t);await ok(g);await W(g);await g.click('[data-do=invite]');return g,(await k.clip(g)).split('\n')[-1],await g.evaluate("localStorage.getItem('hj-cur')")
    a,la,ta=await mk(1,'희성','중앙고 밴드부');b,lb,tb=await mk(2,'주아','한빛밴드');P=['보컬','일렉기타','베이스','드럼','건반','보컬','통기타'];ms=[]
    for i,n in enumerate(['도윤','하준','서연','민재','지우']): g=await k.join(3+i,n,la);await g.click('#jf .b:not([type])');await W(g,500);await rpc(g,'hj_part',p_person=None,p_val=P[i]);ms.append(g)
    await rpc(a,'hj_part',p_person=None,p_val='건반');await rpc(b,'hj_part',p_person=None,p_val='보컬')
    M=lambda *l:[{'id':'z'+n,'name':n,'part':''} for n in l]
    await put(a,'bands','t1',{'name':'새벽팀','color':'red','members':M('희성','도윤','하준','민재')});await put(a,'bands','t2',{'name':'노을팀','color':'blue','members':M('희성','서연','지우','민재')})
    S=[('밤 산책','t1',254),('첫차','t1',221),('소나기','t1',243),('창가 자리','t1',198),('불꽃','t2',262),('종이비행기','t2',231),('늦은 답장','t2',245),('여름 끝','t2',207),('우리 노래','all',290)]
    ids={n:'z'+n for n in ['희성','도윤','하준','서연','민재','지우']}
    for i,(t,bd,s) in enumerate(S): await put(a,'songs',f's{i}',{'title':t,'artist':['달빛정류장','파란대문','느린오후'][i%3],'band':bd,'sec':s,'key':['Am','C','G','E'][i%4],'bpm':[92,120,136][i%3],'ready':{ids['희성']:(i%3)+1,ids['도윤']:i%4}})
    for i,(t,s) in enumerate([('유리창',236),('파도 소리',251),('마지막 버스',228),('새 운동화',204)]): await put(b,'songs',f'w{i}',{'title':t,'band':'all','sec':s})
    E=lambda d,s,e,**x:{'band':'all','date':d,'start':s,'end':e,'place':'홍대 그루브 합주실','title':'','att':{},'songs':[],**x}
    at=lambda *v:{ids[n]:x for n,x in zip(['희성','도윤','하준','서연','민재'],v) if x}
    for i in range(8): await put(a,'events',f'e{i}',E(D(2+7*i),'15:00','17:00',rep='r',songs=['s8','s0'] if not i else [],fee=30000,att=at('yes','yes','late:30','no') if not i else {}))
    await put(a,'events','x1',E(D(4),'18:00','20:00',band='t1',place='학교 음악실'));await put(a,'events','x2',E(D(5),'18:00','19:30',band='t2',place='학교 음악실'));await put(a,'events','x3',E(D(12),'19:00','21:00',title='회식',place='떡볶이집'));await put(a,'events','old',E(D(-5),'15:00','17:00'))
    await put(a,'polls','p1',{'band':'all','bands':['all'],'mode':'range','from':D(6),'to':D(12),'h0':10,'h1':22,'step':30,'votes':{ids['도윤']:{'cells':'0'*26+'1'*8+'0'*30}},'places':['홍대 그루브 합주실','학교 음악실']})
    await put(ms[1],'notices','n1',{'text':'토요일 합주 때 악보 뽑아 오기. 1인당 5,000원 걷어요','by':'하준','at':1798600000000,'read':{ids['도윤']:1}});await put(a,'notices','n0',{'text':'앰프 케이블 두 개 새로 샀어요','by':'희성','at':1798400000000,'read':{i:1 for i in ids.values()}})
    I=lambda n,t:{'id':f'g{n}','song':n,'title':t}
    G={'title':'겨울 합동공연','start':'18:00','venue':'학교 강당','limit':60,'bands':['all'],'todo':[{'id':'a','t':'드럼 스틱','who':'민재'},{'id':'b','t':'멀티탭','done':True}]}
    items=[I(f's{i}',S[i][0]) for i in(0,1,2,3)]+[{'id':'c1','title':'팀 교체','sec':180}]+[I(f's{i}',S[i][0]) for i in(4,5,6,7)]+[{'id':'c2','title':'쉬는 시간','sec':600},I('s8',S[8][0])]
    async def seed(gid,d):
      await put(a,'gigs',gid,{**G,'date':d,'items':items});c=(await rpc(a,'hj_gig_code',p_id=gid))[1];v=(await rpc(b,'hj_gig_join',p_code=c))[1];await rpc(b,'hj_visit',p_id=v,p_val='items:add',p_data=[{'id':f'x{i}{gid}','sid':f'w{i}'} for i in range(4)])
      for j,at_ in enumerate(['c1']): pass
      it=(await rpc(a,'hj_load'))[1]['docs']['gigs'][gid]['items'];w=[x['id'] for x in it if x.get('sid')];await rpc(a,'hj_item',p_col='gigs',p_id=gid,p_val='items:sort',p_data=['gs0','gs1','gs2','gs3','c1',*w,'c2','gs4','gs5','gs6','gs7','gs8']);return v
    vg=await seed('g1',D(16))
    for i in range(6): r=await rpc(ms[i%5],'hj_write',p_act='post',p_id=(await rpc(a,'hj_board'))[1]['pages'][0]['id'] if i else '',p_val=['베이스 앰프 고장 난 듯','이거 커버 어때 https://youtu.be/dQw4w9WgXcQ','토욜 끝나고 떡볶이 갈 사람','조명 색 정하자','@희성 건반 스탠드 있어?','단체복 검정으로 할까'][i])
    async def tabg(g,t): await g.click(f'nav [data-a={t}]');await W(g,600)
    # 달력: 같은 자리를 연달아 눌러도 계속 다음 달로
    await a.goto(k.U);await W(a,1600);await shut(a);await tabg(a,'cal');z=await a.locator('[data-do=mon][data-a="1"]').bounding_box();m=date.today().month
    for i in range(1,5):
      await a.mouse.click(z['x']+z['width']/2,z['y']+z['height']/2);await W(a,300);t=await a.inner_text('#v h1');assert t.startswith(f'{(m+i-1)%12+1}월'),(i,t)
    await a.click('[data-do=mon][data-a="0"]');await W(a,300);assert (await a.inner_text('#v h1')).startswith(f'{m}월')
    # 내 정보: 저장이 처음부터 보인다
    await a.click('#mef');await W(a,500);z=await a.locator('#sheet [value=ok]').bounding_box();assert 0<z['y'] and z['y']+z['height']<=844,z;await k.shot(a,'shots/look1.png');await shut(a);await W(a,300)  # 창을 닫고 0.35초는 아래 탭이 안 눌린다
    # 누르는 곳 44px
    await tabg(a,'home');q=await a.eval_on_selector_all('.next .lk,.next .maps a','l=>l.map(e=>[e.textContent,e.getBoundingClientRect().height])');assert q and all(x[1]>=44 for x in q),q
    # 공연 당일: 안 챙긴 것을 누르면 챙길 것으로, 무대 모드는 지금 팀부터
    await rpc(a,'hj_patch',p_col='gigs',p_id='g1',p_data={'date':D(0),'start':'00:00'});await a.reload();await W(a,1800);await shut(a);await tabg(a,'home');assert '안 챙긴 것: 드럼 스틱(민재)' in await a.inner_text('#v');await a.click('[data-do=gtodo]');await W(a,700)
    z=await a.locator('.todo').first.bounding_box();assert await a.evaluate("hjT('U.tab')")=='gig' and 0<z['y']<800,z
    await tabg(a,'home');await a.click('main [data-do=stage]');await W(a,500);assert '밤 산책' in await a.inner_text('#stage');await a.keyboard.press('Escape');await W(a,600)
    await tabg(a,'gig');await a.click('text=공연 시작');await W(a,1900);n=await a.evaluate("hjT(\"nowAt(S.gigs.g1,runs(S.gigs.g1))\")");print('지금',n)
    await a.locator('main [data-do=gnow]').first.click();await W(a,1900);await tabg(a,'home');n=await a.evaluate("hjT(\"nowAt(S.gigs.g1,runs(S.gigs.g1))\")");want=await a.evaluate("hjT(\"S.songs[its(S.gigs.g1)[runs(S.gigs.g1)[nowAt(S.gigs.g1,runs(S.gigs.g1))].f].song]?.title||its(S.gigs.g1)[runs(S.gigs.g1)[nowAt(S.gigs.g1,runs(S.gigs.g1))].f].title\")");print('지금',n,want)
    await a.click('main [data-do=stage]');await W(a,600);t=await a.inner_text('#stage');assert n>=1 and want in t,(n,want,t);await k.shot(a,'shots/look2.png')
    assert not k.errs,k.errs;print('look OK')
asyncio.run(main())
