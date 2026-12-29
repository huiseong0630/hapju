/* 알림만 맡는다. 화면은 저장해 두지 않아서 늘 최신으로 열린다 */
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(clients.claim()));
self.addEventListener('push',e=>{let m={};try{m=e.data.json()}catch{}e.waitUntil(self.registration.showNotification(m.t||'합주언제',{body:m.b||'',tag:m.g,renotify:!!m.g,icon:'icon-512.png',badge:'badge.png',data:{s:m.s}}))});
self.addEventListener('notificationclick',e=>{e.notification.close();const s=e.notification.data?.s||'',u=new URL('./'+(s?'?t='+s:''),self.registration.scope).href;
 e.waitUntil(clients.matchAll({type:'window',includeUncontrolled:true}).then(l=>{const c=l.find(x=>x.url.startsWith(self.registration.scope)&&!x.url.includes('privacy'));if(!c)return clients.openWindow(u);c.postMessage({t:s});return c.focus()}))});
