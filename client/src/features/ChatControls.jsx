import {useEffect,useRef,useState} from 'react';
import {Archive,ArchiveRestore,ArrowDown,Check,Ellipsis,Pin,PinOff,Pencil,MessageSquare} from 'lucide-react';
import {Dialog} from '../ui';
import {api} from '../api';

export function Progress({stage}){
  const [seconds,setSeconds]=useState(0);
  useEffect(()=>{
    const start=performance.now();
    const timer=setInterval(()=>setSeconds(Math.floor((performance.now()-start)/1000)),1000);
    return ()=>clearInterval(timer);
  },[]);
  return <div className="live-progress">
    <span className="pulse-dots" aria-hidden="true"><i/><i/><i/></span>
    <span role="status">{stage}</span><span aria-hidden="true">{seconds}s</span>
  </div>;
}

export function ToLatest({transcript,count}){
  const [away,setAway]=useState(false);
  useEffect(()=>{
    const last=transcript.current?.lastElementChild;
    if(!last||!window.IntersectionObserver)return;
    const watch=new IntersectionObserver(([entry])=>{
      setAway(!entry.isIntersecting&&entry.boundingClientRect.top>0);
    },{rootMargin:'0px 0px -135px'});
    watch.observe(last);
    return ()=>watch.disconnect();
  },[transcript,count]);
  return away&&<button type="button" className="to-latest" aria-label="Jump to latest answer" title="Jump to latest answer"
    onClick={()=>{
      const node=transcript.current?.lastElementChild;
      node?.focus({preventScroll:true});
      node?.scrollIntoView({block:'center',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
    }}><ArrowDown size={18}/></button>;
}

export function HistoryRow({row,current,disabled,archived,open,refresh}){
  const [menu,setMenu]=useState(false);
  const [title,setTitle]=useState('');
  const [renaming,setRenaming]=useState(false);
  const [saving,setSaving]=useState(false);
  const [error,setError]=useState('');
  const request=useRef(null);
  useEffect(()=>()=>request.current?.abort(),[]);
  function close(){if(!saving){setMenu(false);setRenaming(false);setError('');}}
  async function save(data){
    if(disabled||saving)return;
    const controller=new AbortController();
    request.current=controller;
    setSaving(true);setError('');
    try{
      await api('/chats/'+encodeURIComponent(row.id),{method:'PATCH',signal:controller.signal,data});
      if(controller.signal.aborted)return;
      const updated=current?await api('/chats/'+encodeURIComponent(row.id),{signal:controller.signal}):null;
      if(controller.signal.aborted)return;
      setMenu(false);setRenaming(false);refresh(updated);
    }catch(e){if(!controller.signal.aborted)setError(e.message);}
    finally{if(!controller.signal.aborted)setSaving(false);}
  }
  return <div className={'history-row'+(current?' current':'')}>
    <button className="row-title" type="button" title={row.title} disabled={disabled} onClick={open}
      aria-current={current?'page':undefined}>{row.pinned?<Pin size={14} aria-label="Pinned"/>:<MessageSquare size={14}/>} {row.title}</button>
    <button className="row-more" type="button" aria-haspopup="dialog" aria-label={'Options for '+row.title}
      title="Conversation options" disabled={disabled} onClick={()=>{setTitle(row.title);setMenu(true);}}><Ellipsis size={17}/></button>
    {menu&&<Dialog title="Conversation options" close={close}>
      <div className="row-actions">
        {renaming?<form onSubmit={e=>{e.preventDefault();if(title.trim())save({title:title.trim()});}}>
          <label>New chat title<input autoFocus required maxLength={256} value={title} onChange={e=>setTitle(e.target.value)}/></label>
          <button disabled={saving||!title.trim()}><Check size={16}/>Save name</button>
        </form>:<>
          <strong>{row.title}</strong>
          <button disabled={saving} onClick={()=>setRenaming(true)}><Pencil size={16}/>Rename</button>
          <button disabled={saving} onClick={()=>save({pinned:!row.pinned})}>{row.pinned?<PinOff size={16}/>:<Pin size={16}/>}{row.pinned?'Unpin':'Pin'}</button>
          <button disabled={saving} onClick={()=>save({archived:!archived})}>{archived?<ArchiveRestore size={16}/>:<Archive size={16}/>}{archived?'Restore':'Archive'}</button>
        </>}
        {saving&&<small role="status">Saving…</small>}
        {error&&<p role="alert">{error}</p>}
      </div>
    </Dialog>}
  </div>;
}
