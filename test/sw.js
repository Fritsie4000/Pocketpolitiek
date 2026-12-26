// Pocketpolitiek als app: altijd eerst het nieuwste van internet, en zonder internet de laatst opgeslagen versie.
const KLUIS='pp-15', BASIS=['./','../fonts/schibsted-400.woff2','../fonts/schibsted-600.woff2','../fonts/schibsted-700.woff2','../fonts/schibsted-800.woff2','app/blok-192.png'];
self.addEventListener('install',e=>{ e.waitUntil(caches.open(KLUIS).then(c=>c.addAll(BASIS)).then(()=>self.skipWaiting())); });
self.addEventListener('activate',e=>{ e.waitUntil(caches.keys().then(l=>Promise.all(l.filter(k=>k!==KLUIS).map(k=>caches.delete(k)))).then(()=>self.clients.claim())); });
self.addEventListener('fetch',e=>{ const r=e.request, u=new URL(r.url); if(r.method!=='GET'||u.origin!==location.origin) return;
  const sleutel=r.mode==='navigate'&&!/\/(wet|embed)\//.test(u.pathname)?new Request('./'):new Request(u.origin+u.pathname);
  if(/\.(woff2|png|jpg)$/.test(u.pathname)){ e.respondWith(caches.match(sleutel).then(h=>h||fetch(r).then(a=>{ if(a.ok&&/woff2|png/.test(u.pathname)){ const k=a.clone(); caches.open(KLUIS).then(c=>c.put(sleutel,k)); } return a; }))); return; }
  // Vraag altijd na of er iets nieuwers is, zodat niemand een oude versie blijft zien.
  e.respondWith(fetch(r.mode==='navigate'?new Request(r.url,{cache:'no-cache',credentials:'same-origin'}):r).then(a=>{ if(a.ok){ const k=a.clone(); caches.open(KLUIS).then(c=>c.put(sleutel,k)); } return a; }).catch(()=>caches.match(sleutel).then(h=>h||Response.error()))); });
