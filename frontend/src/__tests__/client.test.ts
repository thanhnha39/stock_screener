import {afterEach,describe,it,expect,vi} from 'vitest';
import {z} from 'zod';
import {get} from '../api/client';
afterEach(()=>{vi.unstubAllGlobals();vi.unstubAllEnvs()});
describe('GET API client',()=>{
 it('requires API URL',async()=>{vi.stubEnv('VITE_API_BASE_URL','');await expect(get('/x',z.string(),new AbortController().signal)).rejects.toThrow('VITE_API_BASE_URL')});
 it('validates response structure',async()=>{vi.stubEnv('VITE_API_BASE_URL','https://example.com');vi.stubGlobal('fetch',vi.fn().mockResolvedValue(new Response('{}')));await expect(get('/x',z.string(),new AbortController().signal)).rejects.toThrow('định dạng')});
 it('retries server failures twice',async()=>{vi.stubEnv('VITE_API_BASE_URL','https://example.com');const f=vi.fn().mockResolvedValue(new Response('',{status:503}));vi.stubGlobal('fetch',f);await expect(get('/x',z.string(),new AbortController().signal)).rejects.toThrow('503');expect(f).toHaveBeenCalledTimes(3)});
 it('does not retry client failures',async()=>{vi.stubEnv('VITE_API_BASE_URL','https://example.com');const f=vi.fn().mockResolvedValue(new Response('',{status:404}));vi.stubGlobal('fetch',f);await expect(get('/x',z.string(),new AbortController().signal)).rejects.toThrow('404');expect(f).toHaveBeenCalledTimes(1)});
});
