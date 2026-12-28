import {useEffect, useState} from 'react';
import {api} from './api';
export default function useResource(path,body) {
  const [attempt,setAttempt] = useState(0);
  const [result,setResult] = useState(null);
  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    api(path,{signal:controller.signal,...(body?{method:'POST',data:body}:{})}).then(data => {
      if (!controller.signal.aborted) setResult({path,body,attempt,data});
    }).catch(error => {if (!controller.signal.aborted) setResult({path,body,attempt,error:error.message,errorStatus:error.status});});
    return () => controller.abort();
  },[path,body,attempt]);
  const current = result?.path === path && result.body === body && result.attempt === attempt ? result : {};
  return {...current, loading:Boolean(path && !current.data && !current.error), reload:()=>setAttempt(a=>a+1)};
}
