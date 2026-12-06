import{readdir,readFile,writeFile}from'node:fs/promises';import{createHash}from'node:crypto';
async function walk(p){return(await Promise.all((await readdir(p,{withFileTypes:true})).filter(e=>e.name!=='sw.js').map(e=>e.isDirectory()?walk(p+'/'+e.name):p+'/'+e.name))).flat()}
const files=(await walk('dist')).sort(),digest=createHash('sha256');
for(const f of files)digest.update(f.slice(5)).update(await readFile(f));
const version=digest.digest('hex').slice(0,12),urls=files.map(f=>f.slice(5));
await writeFile('dist/sw.js',`const SCOPE=new URL(self.registration.scope);
const PREFIX='xiangxue-'+encodeURIComponent(SCOPE.pathname)+'-';
const CACHE=PREFIX+${JSON.stringify(version)},FILES=${JSON.stringify(urls)}.map(path=>new URL(path,SCOPE).href);
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(FILES)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith(PREFIX)&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{
  const u=new URL(e.request.url);
  if(u.origin!==SCOPE.origin||!u.pathname.startsWith(SCOPE.pathname)||e.request.method!=='GET')return;
  e.respondWith((async()=>{
    const cache=await caches.open(CACHE);
    try{
      const response=await fetch(e.request);
      if(response.ok)e.waitUntil(cache.put(e.request,response.clone()));
      return response;
    }catch{
      return await cache.match(e.request)||(e.request.mode==='navigate'?await cache.match(new URL('index.html',SCOPE).href):undefined)||Response.error();
    }
  })());
});`);
console.log('Offline cache:',files.length,'assets');
