import {useState} from 'react';
import {Link,useParams} from 'react-router-dom';
import {api} from '../api';
import useResource from '../useResource';
import {ErrorState} from '../ui';

export function TaskList({matterId}){
  const path='/matters/'+encodeURIComponent(matterId)+'/tasks';
  const resource=useResource(path);
  const [busy,setBusy]=useState(false),[error,setError]=useState('');
  async function act(fn){setBusy(true);setError('');try{await fn();resource.reload();}catch(err){setError(err.message);}finally{setBusy(false);}}
  return <section className="panel"><h2>Preparation tasks</h2>
    <form onSubmit={e=>{e.preventDefault();const form=e.currentTarget;const fields=Object.fromEntries(new FormData(form));act(async()=>{
      await api(path,{method:'POST',data:{title:fields.title,due_date:fields.date||null}});form.reset();
    });}}><label>Task<input name="title" required maxLength={256}/></label><label>Due date you confirmed (optional)<input name="date" type="date"/></label><button className="primary" disabled={busy}>Add task</button></form>
    {error&&<ErrorState message={error}/>}
    {resource.error?<ErrorState message={resource.error} retry={resource.reload}/>:!resource.data?<p role="status">Loading tasks…</p>:!resource.data.tasks.length?<p>No preparation tasks recorded.</p>:
    <ul>{resource.data.tasks.map(t=><li key={t.id}><label><input type="checkbox" checked={Boolean(t.completed)} disabled={busy} onChange={e=>act(()=>api(path+'/'+t.id,{method:'PATCH',data:{completed:e.target.checked}}))}/>{t.title}{t.due_date?' · '+t.due_date:''}</label></li>)}</ul>}</section>;
}

function initialText(chat){
  const lines=['# '+chat.title,'','Research memo · Draft for human review',''];
  for(const m of chat.messages){lines.push(m.role==='user'?'## Question':'## Research excerpt',String(m.content||''),'');
    for(const s of m.sources||[])lines.push([s.title,s.section,s.locator,s.version_id,s.source_url].filter(Boolean).join(' · '),'');}
  return lines.join('\n');
}
function Editor({memo,chat,path}){
  const [text,setText]=useState(memo.content??initialText(chat));
  const [versions,setVersions]=useState(memo.versions),[version,setVersion]=useState(memo.version);
  const [preview,setPreview]=useState(false),[dirty,setDirty]=useState(false),[busy,setBusy]=useState(false),[status,setStatus]=useState(''),[error,setError]=useState('');
  async function save(){setBusy(true);setError('');try{const result=await api(path,{method:'POST',data:{content:text,expected_version:versions[0]||0}});
    setVersion(result.version);setVersions([result.version,...versions]);setStatus('Revision saved.');setDirty(false);
  }catch(err){setError(err.message);}finally{setBusy(false);}}
  async function select(v){if(dirty&&!window.confirm('Discard unsaved edits and open this revision?'))return;
    setBusy(true);try{const result=await api(path+'?version='+v);setVersion(result.version);setText(result.content);setDirty(false);setStatus('');setError('');}catch(err){setError(err.message);}finally{setBusy(false);}}
  function download(){const url=URL.createObjectURL(new Blob([text],{type:'text/markdown;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='research-memo.md';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
  return <section className="page"><Link to={'/app/assistant/'+chat.id}>Back to conversation</Link><h1>Research memo</h1>
    <p>Review the wording, cited versions and any confidential details before exporting.</p>
    <div className="toolbar">{versions.length>0&&<label>Saved revision<select disabled={busy} value={version} onChange={e=>select(e.target.value)}>{versions.map(v=><option value={v} key={v}>Revision {v}</option>)}</select></label>}
    <button onClick={()=>setPreview(!preview)}>{preview?'Edit memo':'Preview export'}</button></div>
    {preview?<pre className="memo-preview">{text}</pre>:<label>Editable Markdown<textarea rows={16} value={text} maxLength={100000} disabled={busy} onChange={e=>{setText(e.target.value);setDirty(true);setStatus('');}}/></label>}
    <div className="toolbar"><button disabled={busy||!text.trim()||(!dirty&&version>0)} onClick={save} className="primary">Save revision</button>{preview&&<button onClick={download}>Download Markdown</button>}</div>
    <p role="status">{status||(dirty?'Unsaved edits':'')}</p>{error&&<ErrorState message={error}/>}</section>;
}
export function Notebook(){const {draftId}=useParams();const path='/chats/'+encodeURIComponent(draftId);const chat=useResource(path),memo=useResource(path+'/memo');
  if(chat.error||memo.error)return <ErrorState message={chat.error||memo.error} retry={()=>{chat.reload();memo.reload();}}/>;
  return chat.data&&memo.data?<Editor key={draftId} chat={chat.data} memo={memo.data} path={path+'/memo'}/>:<p role="status">Opening research memo…</p>;
}
