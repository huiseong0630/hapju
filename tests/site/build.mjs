// 테스트 주소용 앱을 만든다: node tests/site/build.mjs <나올 폴더> <이름표>
// 서버 대신 브라우저 안 PostgreSQL(PGlite)에 db/*.sql을 돌린다. 진짜 서버에는 아무것도 안 보낸다.
import fs from 'fs';import path from 'path';import crypto from 'crypto';import {fileURLToPath} from 'url';
const here=path.dirname(fileURLToPath(import.meta.url)),root=path.join(here,'../..'),[out,label='테스트']=process.argv.slice(2);
fs.mkdirSync(out,{recursive:true});
const put=(s,a,b)=>{if(s.split(a).length!==2)throw Error('index.html에서 못 찾음: '+a);return s.replace(a,()=>b)};
const sql=[`create schema extensions;create extension pgcrypto schema extensions;create role anon;create role authenticated;create schema auth;grant usage on schema auth to public;create table auth.users(id uuid primary key,email text);create function auth.uid() returns uuid language sql stable as $$select nullif(current_setting('request.uid',true),'')::uuid$$;`,
 ...fs.readdirSync(path.join(root,'db')).filter(f=>f.endsWith('.sql')&&!/^(004|013|022)/.test(f)).sort().map(f=>fs.readFileSync(path.join(root,'db',f),'utf8')),'grant usage on schema public to anon,authenticated;'];
const hash=crypto.createHash('sha256').update(sql.join('\n')).digest('hex').slice(0,10),ver=JSON.parse(fs.readFileSync(path.join(root,'tests/package.json'))).dependencies['@electric-sql/pglite'].replace(/^\D/,'');
let h=fs.readFileSync(path.join(root,'index.html'),'utf8').replace(/<script>if\(location\.host==='huiseong0630\.github\.io'\)[^\n]*<\/script>\n?/,'');
h=put(h,"'https://accounts.google.com/o/oauth2/v2/auth?'","'login.html?'");h=put(h,"'https://kauth.kakao.com/oauth/authorize?'","'login.html?kakao=1&'");
const cfg=JSON.stringify({label,hash,ver}).replace(/</g,'\\u003c');
h=put(h,'<title>합주언제</title>',`<script>window.HJT=${cfg}</script><script src="fake.js"></script><title>[테스트] 합주언제</title>`);
fs.writeFileSync(path.join(out,'index.html'),h);fs.writeFileSync(path.join(out,'sql.json'),JSON.stringify(sql));
for(const f of['fake.js','login.html'])fs.copyFileSync(path.join(here,f),path.join(out,f));
for(const f of fs.readdirSync(root))if(/\.(woff2|png)$|^manifest\.json$|^(privacy|terms)\.html$/.test(f))fs.copyFileSync(path.join(root,f),path.join(out,f));
console.log('만들었어요',out,label,hash);
