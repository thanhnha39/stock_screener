import {useEffect,useState} from 'react';
import {z} from 'zod';
import {get} from './client';
const cache=new Map<string,{time:number;data:unknown}>();
export function refreshApiData(){cache.clear();window.dispatchEvent(new Event('market-data-updated'));}
export function useApi<T>(path:string|null,schema:z.ZodType<T>){
 const [state,setState]=useState<{data?:T;error?:string;loading:boolean}>({loading:true}); const [version,setVersion]=useState(0);
 useEffect(()=>{const refresh=()=>setVersion(v=>v+1);window.addEventListener('market-data-updated',refresh);return()=>window.removeEventListener('market-data-updated',refresh);},[]);
 useEffect(()=>{if(!path){setState({loading:false});return;}const c=new AbortController();const old=cache.get(path);
 if(old&&Date.now()-old.time<300000&&version===0){setState({data:old.data as T,loading:false});return;}
 setState({loading:true});get(path,schema,c.signal).then(data=>{cache.set(path,{data,time:Date.now()});setState({data,loading:false});}).catch(e=>{if(!c.signal.aborted)setState({error:e.name==='AbortError'?'Máy chủ phản hồi quá thời gian chờ.':e.message,loading:false});});return()=>c.abort();
 },[path,schema,version]);
 return {...state,refetch:()=>setVersion(v=>v+1)};
}
