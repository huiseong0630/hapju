"""글꼴을 둘로 나눈다: 화면 문구와 흔한 이름에 쓰는 글자(-a), 나머지(-b, 그 글자가 화면에 나올 때만 받는다).
화면 문구를 많이 바꿨을 때만 다시 돌린다. pip install fonttools brotli 뒤에 python3 tests/fonts/split.py"""
import re,os
from fontTools.ttLib import TTFont
from fontTools import subset
here=os.path.dirname(os.path.abspath(__file__));root=os.path.join(here,'../..');at=lambda f:os.path.join(root,f)
strip=lambda s:re.sub(r'U\+[0-9A-F]+(-[0-9A-F]+)?,?','',s)
txt=strip(''.join(open(at(f)).read() for f in('index.html','privacy.html','tests/site/login.html','tests/site/fake.js')))
names='김이박최정강조윤장임한오서신권황안송류전홍고문양손배백허유남심노하곽성차주우구민진지엄채원천방공현함변염여추도소석선설마길연위표명기반왕금옥육인맹제모탁국어은편용예경봉사부가나다라바아자카타파준민서윤도하시우지호현건율재원승유환희태규빈찬혁영수연아은채예린솔별슬기람결온새봄겨울여름가을바다산들해달빛하늘누리보라'
common='안녕하세요그런데저는나는너는우리같이합주연습공연일정시간장소학교음악실노래곡기타드럼베이스보컬건반피아노리허설앰프스틱케이블악보파트코드박자템포오늘내일모레주말평일월화수목금토일오전오후늦을것같아요갈게못가요미안좋아감사합니다확인했어요부탁드려요괜찮은데될까ㅋㅎㅠㅜㅇㄱㄴㄷㄹㅁㅂㅅㅈㅊㅌㅍ'
for w in('Regular','SemiBold'):
    n={'Regular':'paperlogy-4Regular','SemiBold':'paperlogy-6SemiBold'}[w];src=os.path.join(here,n+'.woff2');c=set(TTFont(src).getBestCmap())
    core={u for u in c if u<0x3000 or 0xFF00<=u}|({ord(x) for x in txt+names+common}&c);rest=c-core
    for tag,us in(('a',core),('b',rest)):
        o=subset.Options();o.flavor='woff2';o.layout_features=['*'];o.notdef_outline=True;o.name_IDs=['*'];o.hinting=True
        g=TTFont(src);s=subset.Subsetter(o);s.populate(unicodes=us);s.subset(g);g.flavor='woff2';g.save(at(f'{n}-{tag}.woff2'));print(n,tag,len(us),os.path.getsize(at(f'{n}-{tag}.woff2')))
def rng(us):
    us=sorted(us);o=[];a=b=us[0]
    for u in us[1:]+[None]:
        if u is not None and u==b+1:b=u;continue
        o.append(f'U+{a:X}'+(f'-{b:X}' if b>a else ''));a=b=u
    return ','.join(o)
for f in('index.html','privacy.html'):
    s=open(at(f)).read();s,k=re.subn(r'unicode-range:[^}]*',lambda m:'unicode-range:'+rng(rest),s);assert k==2,(f,k);open(at(f),'w').write(s)
