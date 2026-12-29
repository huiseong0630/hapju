import sys
from playwright.sync_api import sync_playwright as P
from PIL import Image
t=sys.argv[1] if len(sys.argv)>1 else 'a'
with P() as p:
  b=p.chromium.launch(args=['--no-sandbox'])
  for w,h,k in[(390,844,'m'),(1280,900,'d')]:
    g=b.new_page(viewport={'width':w,'height':h});g.on('pageerror',lambda e:print('ERR',e));g.goto('http://localhost:8123/');g.wait_for_timeout(900);g.click('[data-do=look]');g.wait_for_timeout(400);fs=[]
    def s(n,full=True):
      g.wait_for_timeout(450);f=f'shots/ui-{t}-{k}-{n}.png';g.screenshot(path=f,full_page=full);fs.append(f)
    s('home')
    for x in('cal','song','gig','band'):
      g.click(f'nav [data-a={x}]');s(x)
    if g.locator('main [data-do=gig]').count():
      g.click('nav [data-a=gig]');g.locator('main [data-do=gig]').first.click();s('set')
    g.click('nav [data-a=home]');g.locator('.b[data-do=poll]').first.click();s('poll')
    g.click('nav [data-a=home]');g.locator('main [data-a=event]').first.click();s('sheet',False)
    print(k,'넘침',g.evaluate('document.documentElement.scrollWidth-innerWidth'))
    im=[Image.open(f) for f in fs]
    if k=='d': im=[i.resize((i.width//2,i.height//2)) for i in im]
    H=min(1900,max(i.height for i in im));o=Image.new('RGB',(sum(i.width+12 for i in im),H),'#777');x=0
    for i in im:o.paste(i,(x,0));x+=i.width+12
    if k=='d':
      m=len(im)//2+len(im)%2;wd=652;A=Image.new('RGB',(wd*4,H*2),'#777')
      for j,i in enumerate(im):A.paste(i.crop((0,0,i.width,min(H,i.height))),((j%4)*wd,(j//4)*H))
      o=A
    o.save(f'shots/ui-{t}-{k}.png')
