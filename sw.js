// ref:sd26da0f2967ff © 2026 الأستاذ سعيد
const CACHE='said-v123';
// 151.289: حدّ لعدد الملفات المخزَّنة، فلا ينمو الكاش بلا نهاية. غلاف التطبيق ومكتبات Firebase لا تُحذف.
const MAX_FILES=250;
const keep=u=>u.pathname.includes('/firebasejs/')||(u.origin===self.location.origin&&/\/(index\.html|manifest\.json|icon-[\w-]+\.png)?$/.test(u.pathname));
// يحفظ الملف، ويحذف نسخه القديمة (المسار نفسه برقم ?v= آخر)، ثم الأقدم إن تجاوز العدد الحدّ
async function store(r,res){
  const c=await caches.open(CACHE),u=new URL(r.url||r,self.location);await c.put(r,res);
  let k=(await c.keys()).map(q=>[q,new URL(q.url)]);
  if(u.searchParams.has('v')){const old=k.filter(([,x])=>x.origin===u.origin&&x.pathname===u.pathname&&x.search!==u.search&&x.searchParams.has('v'));await Promise.all(old.map(([q])=>c.delete(q)));k=k.filter(e=>!old.includes(e));}
  const extra=k.filter(([,x])=>!keep(x));
  await Promise.all(extra.slice(0,Math.max(0,extra.length-MAX_FILES)).map(([q])=>c.delete(q)));
}
const SHELL=['./','./index.html','./manifest.json','./icon-192.png','./icon-512.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(CACHE).then(c=>c.addAll(SHELL)).then(()=>self.skipWaiting()));});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==CACHE).map(x=>caches.delete(x)))).then(()=>self.clients.claim()));});
self.addEventListener('fetch',e=>{
  const r=e.request;
  if(r.method!=='GET')return;
  const u=new URL(r.url);
  // Firebase: always live, never cached
  if(u.hostname.includes('firebase')||u.hostname.includes('googleapis'))return;
  if(r.mode==='navigate'){
    // 151.284: لا يُحفظ مكان index.html إلا التطبيق نفسه؛ الدروس والصفحة العامة q.html تُحفظ بعنوانها
    const isApp=/\/(index\.html)?$/.test(u.pathname);
    e.respondWith(fetch(r,{cache:'no-cache'}).then(res=>{if(res&&res.ok){const c=res.clone();caches.open(CACHE).then(x=>x.put(isApp?'./index.html':r,c));}return res;}).catch(()=>isApp?caches.match('./index.html'):caches.match(r).then(h=>h||caches.match('./index.html'))));
    return;
  }
  // قائمة الحزم: الشبكة أولًا، ونسخة واحدة بلا ?v= تكفي دون اتصال
  if(u.origin===self.location.origin&&u.pathname.endsWith('/assets/packs/index.json')){
    const key=u.origin+u.pathname;
    e.respondWith(fetch(r).then(res=>{if(res&&res.ok)e.waitUntil(store(key,res.clone()).catch(()=>{}));return res;}).catch(()=>caches.match(key).then(h=>h||Response.error())));
    return;
  }
  // other files (icons, scripts, images): cache first, then network
  e.respondWith(caches.match(r).then(h=>h||fetch(r).then(res=>{
    if(res&&(res.status===200||res.type==='opaque')){const c=res.clone();e.waitUntil(store(r,c).catch(()=>{}));}
    return res;}).catch(()=>h)));
});
// ===== التنبيهات (Web Push): تصل والتطبيق مغلق =====
self.addEventListener('push',e=>{
  let d={};
  try{d=e.data?e.data.json():{};}catch(x){d={body:e.data?e.data.text():''};}
  const title=d.title||'قسم الأستاذ سعيد';
  e.waitUntil(self.registration.showNotification(title,{body:d.body||'',icon:'./icon-192.png',badge:'./icon-192.png',dir:'rtl',lang:'ar',tag:d.tag||'said',renotify:true,data:{url:d.url||'./'}}));
});
self.addEventListener('notificationclick',e=>{
  e.notification.close();
  const u=(e.notification.data&&e.notification.data.url)||'./';
  e.waitUntil(self.clients.matchAll({type:'window',includeUncontrolled:true}).then(l=>{
    for(const c of l){if('focus' in c)return c.focus();}
    return self.clients.openWindow(u);
  }));
});
