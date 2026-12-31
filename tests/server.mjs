import {PGlite} from '@electric-sql/pglite';import {pgcrypto} from '@electric-sql/pglite/contrib/pgcrypto';import http from 'http';import fs from 'fs';
const db=new PGlite({extensions:{pgcrypto}});
await db.exec("create schema extensions;create extension pgcrypto schema extensions;create role anon;create role authenticated;create schema auth;grant usage on schema auth to public;create table auth.users(id uuid primary key,email text);create function auth.uid() returns uuid language sql stable as $$select nullif(current_setting('request.uid',true),'')::uuid$$;");
await db.exec(fs.readFileSync('../db/001_spaces.sql','utf8'));
await db.exec("insert into spaces(code) values('"+'a'.repeat(24)+"'); insert into docs(space_id,col,id,data) select id,'bands','b1','{\"name\":\"테스트밴드\",\"color\":\"red\",\"members\":[{\"id\":\"m1\",\"name\":\"가나\",\"part\":\"건반\"},{\"id\":\"m2\",\"name\":\"다라\",\"part\":\"드럼\"}]}' from spaces;");
await db.exec(fs.readFileSync('../db/002_team.sql','utf8'));await db.exec("insert into people(space_id,name,role,pin) select id,'가나','owner',extensions.crypt('1234',extensions.gen_salt('bf',4)) from spaces where code='"+'a'.repeat(24)+"'");await db.exec(fs.readFileSync('../db/003_login.sql','utf8'));await db.exec(fs.readFileSync('../db/005_parts.sql','utf8'));await db.exec(fs.readFileSync('../db/006_qa.sql','utf8'));await db.exec(fs.readFileSync('../db/007_lock_rename.sql','utf8'));
await db.exec(fs.readFileSync('../db/008_profile.sql','utf8'));
await db.exec(fs.readFileSync('../db/009_poll_size.sql','utf8'));
await db.exec(fs.readFileSync('../db/010_board.sql','utf8'));
await db.exec(fs.readFileSync('../db/011_scope_rename.sql','utf8'));
await db.exec(fs.readFileSync('../db/012_push.sql','utf8'));
await db.exec(fs.readFileSync('../db/014_board_more.sql','utf8'));
await db.exec(fs.readFileSync('../db/015_fixes.sql','utf8'));
await db.exec(fs.readFileSync('../db/016_gig_guests.sql','utf8'));
await db.exec(fs.readFileSync('../db/017_makers.sql','utf8'));
await db.exec(fs.readFileSync('../db/018_gig_day.sql','utf8'));
await db.exec(fs.readFileSync('../db/019_activity.sql','utf8'));
await db.exec(fs.readFileSync('../db/020_safety.sql','utf8'));
// 다른 시험은 약관에 이미 동의한 사람으로 시작한다. 동의 자체는 safe.py에서 본다
await db.exec("create function hj.t_agree() returns trigger language plpgsql security definer as $$begin insert into hj.agrees(user_id,ver) values(new.id,1) on conflict do nothing;return null;end$$;create trigger t_agree after insert on auth.users for each row execute function hj.t_agree();");
await db.exec('grant usage on schema public to anon,authenticated');console.log('migrated');
const T={'.js':'text/javascript','.html':'text/html;charset=utf-8','.woff2':'font/woff2'},S=new Map();
const STUB=`window.supabase={createClient:()=>{const g=()=>JSON.parse(localStorage.getItem('stub')||'null'),dec=t=>JSON.parse(decodeURIComponent(escape(atob(t.split('.')[1]))));return{
auth:{getSession:async()=>({data:{session:g()}}),signInWithIdToken:async({token,nonce})=>{const c=dec(token);const h=[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(nonce)))].map(x=>x.toString(16).padStart(2,'0')).join('');if(h!==c.nonce)return{error:{message:'nonce'}};await fetch('/user?id='+c.sub);localStorage.setItem('stub',JSON.stringify({access_token:c.sub,user:{email:c.email,user_metadata:{name:c.name,picture:c.picture}}}));return{}},signOut:async()=>localStorage.removeItem('stub')},
storage:{from:()=>({list:async()=>({data:[]}),remove:async()=>({}),upload:async(p,b)=>{window.UP=[p,b.size,b.type];return{}},getPublicUrl:p=>({data:{publicUrl:'https://x.test/'+p}})})},
channel:n=>{let cb;const c={on:(a,b,f)=>(cb=f,c),subscribe:f=>{c.es=new EventSource('/sse?c='+n);c.es.onmessage=()=>cb();c.es.onopen=()=>f&&f('SUBSCRIBED')},send:()=>fetch('/bc?c='+n+'&x='+Math.random()),unsubscribe:()=>c.es.close()};return c}}}}`;
let q=Promise.resolve();
http.createServer((r,s)=>{const u=new URL(r.url,'http://x');
 if(u.pathname==='/sse'){const c=u.searchParams.get('c');s.writeHead(200,{'content-type':'text/event-stream'});s.write(':\n\n');(S.get(c)||S.set(c,new Set()).get(c)).add(s);r.on('close',()=>S.get(c).delete(s));return}
 if(u.pathname==='/bc'){for(const x of S.get(u.searchParams.get('c'))||[])x.write('data: 1\n\n');return s.end()}
 if(u.pathname==='/sql'){let b='';r.on('data',d=>b+=d);r.on('end',()=>{q=q.then(()=>db.query(b)).then(o=>s.end(JSON.stringify(o.rows)),e=>{s.statusCode=400;s.end(e.message)})});return}
 if(u.pathname==='/user'){q=q.then(()=>db.query('insert into auth.users(id) values($1) on conflict do nothing',[u.searchParams.get('id')])).then(()=>s.end());return}
 if(u.pathname==='/supabase.js'){s.setHeader('content-type','text/javascript');return s.end(STUB)}
 if(u.pathname.startsWith('/rest/v1/rpc/')){let b='';r.on('data',d=>b+=d);r.on('end',()=>{q=q.then(async()=>{const f=u.pathname.split('/').pop().replace(/\W/g,''),a=JSON.parse(b),k=Object.keys(a);try{const o=await db.transaction(async t=>{const uid=(r.headers.authorization||'').slice(7);await t.query("select set_config('request.uid',$1,true)",[uid]);await t.query('set local role '+(uid?'authenticated':'anon'));return t.query(`select public.${f}(${k.map((x,i)=>`${x.replace(/\W/g,'')} => $${i+1}${x==='p_data'?'::jsonb':x==='p_person'?'::uuid':x==='p_off'?'::boolean':'::text'}`)}) r`,k.map(x=>x==='p_data'?JSON.stringify(a[x]):a[x]))});s.setHeader('content-type','application/json');s.end(JSON.stringify(o.rows[0].r===''?null:o.rows[0].r))}catch(e){s.statusCode=400;s.end(JSON.stringify({message:e.message}))}})});return}
 const p='..'+(u.pathname==='/'?'/index.html':u.pathname);if(!fs.existsSync(p)){s.statusCode=404;return s.end()}let d=fs.readFileSync(p);if(p.endsWith('.html'))d=d.toString().replace('<title>','<script>window.HJ_API=""</script><title>').replace("window.HJ_API||","window.HJ_API??").replace(/\n\}\s*<\/script>/,m=>'\nwindow.hjT=x=>eval(x);'+m);s.setHeader('content-type',T[p.slice(p.lastIndexOf('.'))]||'text/plain');s.end(d)}).listen(+process.env.PORT||8123,'127.0.0.1',()=>console.log('up'));
