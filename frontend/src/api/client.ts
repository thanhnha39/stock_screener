import {z} from 'zod';
export async function get<T>(path:string,schema:z.ZodType<T>,signal:AbortSignal):Promise<T>{
 const base=import.meta.env.VITE_API_BASE_URL;
 if(!base) throw new Error('Chưa cấu hình VITE_API_BASE_URL.');
 for(let attempt=0;attempt<3;attempt++){
  const controller=new AbortController(); const cancel=()=>controller.abort(); signal.addEventListener('abort',cancel); if(signal.aborted) controller.abort();
  // Render Free can take longer to wake than an ordinary API response.
  let timedOut=false;
  const timer=setTimeout(()=>{timedOut=true;controller.abort();},attempt===0?90000:30000);
  try{
   const r=await fetch(base.replace(/\/$/,'')+path,{signal:controller.signal});
   if(!r.ok){ if(r.status>=500&&attempt<2) continue; throw new Error(`Máy chủ trả lỗi HTTP ${r.status}.`); }
   const parsed=schema.safeParse(await r.json());
   if(!parsed.success){console.error(parsed.error);throw new Error('Dữ liệu từ máy chủ không đúng định dạng.');}
   return parsed.data;
  }catch(e){if(signal.aborted)throw e;if(timedOut){if(attempt<2)continue;throw new Error('Máy chủ đang khởi động hoặc phản hồi chậm. Vui lòng bấm Thử lại.');}if(e instanceof TypeError&&attempt<2)continue;throw e instanceof Error?e:new Error('Không kết nối được backend.');}
  finally{clearTimeout(timer);signal.removeEventListener('abort',cancel);}
 }
 throw new Error('Không kết nối được backend.');
}
