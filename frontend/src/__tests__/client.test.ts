import {afterEach,describe,it,expect,vi} from 'vitest';
import {z} from 'zod';
import {get} from '../api/client';
afterEach(()=>{vi.unstubAllGlobals();vi.unstubAllEnvs();vi.useRealTimers()});
describe('GET API client',()=>{
 it('requires API URL',async()=>{vi.stubEnv('VITE_API_BASE_URL','');await expect(get('/x',z.string(),new AbortController().signal)).rejects.toThrow('VITE_API_BASE_URL')});
 it('validates response structure',async()=>{vi.stubEnv('VITE_API_BASE_URL','https://example.com');vi.stubGlobal('fetch',vi.fn().mockResolvedValue(new Response('{}')));await expect(get('/x',z.string(),new AbortController().signal)).rejects.toThrow('định dạng')});
 it('retries server failures twice',async()=>{vi.stubEnv('VITE_API_BASE_URL','https://example.com');const f=vi.fn().mockResolvedValue(new Response('',{status:503}));vi.stubGlobal('fetch',f);await expect(get('/x',z.string(),new AbortController().signal)).rejects.toThrow('503');expect(f).toHaveBeenCalledTimes(3)});
 it('does not retry client failures',async()=>{vi.stubEnv('VITE_API_BASE_URL','https://example.com');const f=vi.fn().mockResolvedValue(new Response('',{status:404}));vi.stubGlobal('fetch',f);await expect(get('/x',z.string(),new AbortController().signal)).rejects.toThrow('404');expect(f).toHaveBeenCalledTimes(1)});
 it('allows a slow cold-start response beyond the former 15-second limit',async()=>{
  vi.useFakeTimers();vi.stubEnv('VITE_API_BASE_URL','https://example.com');
  vi.stubGlobal('fetch',vi.fn((_url,{signal})=>new Promise((resolve,reject)=>{
   const timer=setTimeout(()=>resolve(new Response('"ready"')),30000);
   signal.addEventListener('abort',()=>{clearTimeout(timer);reject(new DOMException('Aborted','AbortError'))});
  })));
  const result=expect(get('/x',z.string(),new AbortController().signal)).resolves.toBe('ready');
  await vi.advanceTimersByTimeAsync(30000);await result;
 });
 it('retries its own timeout but does not retry user cancellation',async()=>{
  vi.useFakeTimers();vi.stubEnv('VITE_API_BASE_URL','https://example.com');
  const f=vi.fn().mockImplementationOnce((_url,{signal})=>new Promise((_resolve,reject)=>{
   signal.addEventListener('abort',()=>reject(new DOMException('Aborted','AbortError')));
  })).mockResolvedValueOnce(new Response('"ready"'));vi.stubGlobal('fetch',f);
  const result=expect(get('/x',z.string(),new AbortController().signal)).resolves.toBe('ready');
  await vi.advanceTimersByTimeAsync(90000);await result;expect(f).toHaveBeenCalledTimes(2);
  const caller=new AbortController();const cancelled=vi.fn((_url,{signal})=>new Promise((_resolve,reject)=>{
   signal.addEventListener('abort',()=>reject(new DOMException('Aborted','AbortError')));
  }));vi.stubGlobal('fetch',cancelled);
  const cancellation=expect(get('/x',z.string(),caller.signal)).rejects.toThrow('Aborted');caller.abort();await cancellation;
  expect(cancelled).toHaveBeenCalledTimes(1);
 });
});
