"""화면 비교용. 자료가 쌓인 밴드를 만들어 탭마다 찍는다. OUT=폴더 python3 tests/scene.py (서버를 먼저 켠다)"""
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
    async def go(g,name,tabs='home cal song gig board band'.split(),dark=False):
      await g.goto(k.U);await W(g,1600);await shut(g)
      for t in tabs:
        if await g.locator(f'nav [data-a={t}]').count(): await g.click(f'nav [data-a={t}]');await W(g,700);await k.shot(g,f'{O}/{name}-{t}.png');await k.shot(g,f'{O}/{name}-{t}-full.png',True);open(f'{O}/{name}-{t}.html','w').write(await g.evaluate("()=>{const d=document.documentElement.cloneNode(true);d.querySelectorAll('script').forEach(x=>x.remove());return '<!doctype html>'+d.outerHTML}"));print(name,t,'높이',await g.evaluate('document.documentElement.scrollHeight'))
    await go(a,'leader');await go(ms[1],'member',['home','gig']);await go(b,'guest',['home','gig'])
    await rpc(a,'hj_patch',p_col='gigs',p_id='g1',p_data={'date':D(0),'start':'00:00'});await go(a,'dday-leader',['home','gig']);await go(ms[1],'dday-member',['home','gig'])
    # 작은 폰, 어두운 화면, 막 시작한 밴드
    for g in(a,ms[1]): await g.emulate_media(color_scheme='dark');await g.set_viewport_size({'width':320,'height':568})
    await rpc(a,'hj_patch',p_col='gigs',p_id='g1',p_data={'date':D(16),'start':'18:00'});await go(a,'small',['home','gig','cal','song']);await go(ms[1],'small-member',['home'])
    c,lc,_=await mk(20,'새리더','새밴드');await go(c,'empty-leader',['home','gig','song']);d=await k.join(21,'새멤버',lc);await d.click('#jf .b:not([type])');await W(d);await go(d,'empty-member',['home'])
    await a.set_viewport_size({'width':1100,'height':800});await a.emulate_media(color_scheme='light');await go(a,'wide',['home','gig'])
asyncio.run(main())
