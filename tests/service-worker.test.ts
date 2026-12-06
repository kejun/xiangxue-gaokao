import {afterAll, beforeAll, describe, expect, it, vi} from 'vitest';
import {execFileSync} from 'node:child_process';
import {mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import {runInNewContext} from 'node:vm';

let directory:string,worker:string;
beforeAll(()=>{
  directory=mkdtempSync(join(tmpdir(),'xiangxue-sw-'));
  mkdirSync(join(directory,'dist/assets'),{recursive:true});
  writeFileSync(join(directory,'dist/index.html'),'<html>向学</html>');
  writeFileSync(join(directory,'dist/assets/app.js'),'console.log("app")');
  execFileSync(process.execPath,[resolve('scripts/build-sw.mjs')],{cwd:directory,timeout:5000});
  worker=readFileSync(join(directory,'dist/sw.js'),'utf8');
});
afterAll(()=>rmSync(directory,{recursive:true,force:true}));

function harness(scope:string){
  const stores=new Map<string,Map<string,Response>>();
  const listeners=new Map<string,(event:any)=>void>();
  const key=(request:string|{url:string})=>typeof request==='string'?request:request.url;
  const fetch=vi.fn(async(_request:unknown):Promise<Response>=>{throw new TypeError('offline')});
  const caches={
    open:async(name:string)=>{
      if(!stores.has(name))stores.set(name,new Map());
      const entries=stores.get(name)!;
      return {
        addAll:async(urls:string[])=>{for(const url of urls)entries.set(url,new Response(url))},
        match:async(request:string|{url:string})=>entries.get(key(request))?.clone(),
        put:async(request:string|{url:string},response:Response)=>{entries.set(key(request),response)}
      };
    },
    keys:async()=>[...stores.keys()],
    delete:async(name:string)=>stores.delete(name)
  };
  runInNewContext(worker,{URL,Response,caches,fetch,location:new URL(scope),self:{
    registration:{scope},skipWaiting:async()=>{},clients:{claim:async()=>{}},
    addEventListener:(type:string,listener:(event:any)=>void)=>listeners.set(type,listener)
  }});
  async function dispatch(type:string,properties:Record<string,unknown>={}){
    const pending:Promise<unknown>[]=[];let response:Promise<Response>|undefined;
    listeners.get(type)!({...properties,waitUntil:(promise:Promise<unknown>)=>pending.push(promise),respondWith:(promise:Promise<Response>)=>{response=promise}});
    const result=await response;
    await Promise.all(pending);
    return result;
  }
  const request=(url:string,mode='cors',method='GET')=>dispatch('fetch',{request:{url,mode,method}});
  return {stores,fetch,dispatch,request};
}

describe('generated service worker',()=>{
  it.each(['https://example.test/','https://example.test/xiangxue-gaokao/'])('precaches and reloads offline within %s',async scope=>{
    const app=harness(scope);await app.dispatch('install');
    const files=[...app.stores.values()][0];
    expect([...files.keys()].sort()).toEqual([scope+'assets/app.js',scope+'index.html']);
    expect(await (await app.request(scope,'navigate'))!.text()).toBe(scope+'index.html');
    expect(await (await app.request(scope+'assets/app.js'))!.text()).toBe(scope+'assets/app.js');
    expect((await app.request(scope+'assets/missing.js'))!.type).toBe('error');
  });

  it('keeps other applications caches when activating a new version',async()=>{
    const app=harness('https://example.test/xiangxue-gaokao/');await app.dispatch('install');
    const retained=[...app.stores.keys(),'xiangxue-%2F-other','xiangxue-%2Fother%2F-old','another-app'];
    for(const name of retained)if(!app.stores.has(name))app.stores.set(name,new Map());
    app.stores.set('xiangxue-%2Fxiangxue-gaokao%2F-old',new Map());
    await app.dispatch('activate');
    expect([...app.stores.keys()].sort()).toEqual(retained.sort());
  });

  it('does not intercept other paths, origins or methods',async()=>{
    const app=harness('https://example.test/xiangxue-gaokao/');
    for(const url of ['https://example.test/other/','https://example.test/xiangxue-gaokao-other/','https://other.test/xiangxue-gaokao/']){
      expect(await app.request(url,'navigate')).toBeUndefined();
    }
    expect(await app.request('https://example.test/xiangxue-gaokao/','cors','POST')).toBeUndefined();
    expect(app.fetch).not.toHaveBeenCalled();
    expect(app.stores.size).toBe(0);
  });

  it('saves successful responses for later offline requests in its own cache',async()=>{
    const scope='https://example.test/xiangxue-gaokao/',app=harness(scope);
    await app.dispatch('install');
    app.fetch.mockResolvedValueOnce(new Response('current data'));
    expect(await (await app.request(scope+'data/core.json'))!.text()).toBe('current data');
    expect(await (await app.request(scope+'data/core.json'))!.text()).toBe('current data');
  });
});
