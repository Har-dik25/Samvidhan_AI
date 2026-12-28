import {useEffect,useState} from 'react';
import {api} from '../api';

// Search terms belong in the POST body, never in a shareable or logged URL.
export default function useChatHistory(enabled,scope,archived,query,revision){
  const [page,setPage]=useState(0);
  const [retry,setRetry]=useState(0);
  const [result,setResult]=useState(null);
  const key=JSON.stringify([scope,archived,query,revision,page,retry]);
  useEffect(()=>{
    if(!enabled)return;
    const controller=new AbortController();
    const timer=setTimeout(async()=>{
      try{
        const data=await api('/history/search',{method:'POST',signal:controller.signal,
          data:{query,archived,matter_id:scope,offset:page*25}});
        if(!controller.signal.aborted)setResult({...data,key});
      }catch(err){
        if(!controller.signal.aborted)setResult({key,error:err.message});
      }
    },query?200:0);
    return ()=>{clearTimeout(timer);controller.abort();};
  },[enabled,scope,archived,query,page,key]);
  const ready=enabled&&result?.key===key;
  return {
    loading:!ready,rows:ready?result.chats||[]:[],error:ready?result.error:null,
    page,hasMore:ready&&result.has_more,setPage,reload:()=>setRetry(x=>x+1)
  };
}
