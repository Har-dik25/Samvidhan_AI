import {useState} from 'react';
import {Link,useParams,useNavigate} from 'react-router-dom';
import {Plus,FolderOpen,ArrowRight} from 'lucide-react';
import {api} from '../api';
import useResource from '../useResource';
import {Dialog,ErrorState} from '../ui';
import Assistant from './Assistant';
import {TaskList} from './Notebook';

const empty={name:'',matter_type:'',jurisdiction:'',event_date:'',facts:'',notes:''};
function Editor({initial=empty,save,close,creating}) {
  const [form,setForm]=useState(()=>Object.fromEntries(Object.keys(empty).map(k=>[k,initial[k]||''])));
  const [review,setReview]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState('');
  function field(key,title,max,area=false,type='text') {
    const props={value:form[key],required:key==='name',maxLength:max,onChange:e=>setForm({...form,[key]:e.target.value})};
    return <label>{title}{area?<textarea {...props}/>:<input {...props} type={type}/>}</label>;
  }
  async function submit(e){e.preventDefault();if(!form.name.trim()){setError('Enter a matter name.');return;}if(!review){setReview(true);return;}
    setBusy(true);try{await save({...form,name:form.name.trim(),event_date:form.event_date||null});}catch(err){setError(err.message);setBusy(false);}}
  return <Dialog title={review?'Review matter details':creating?'Create a matter':'Edit matter'} close={()=>{if(!busy)close();}}><form onSubmit={submit}>
    {review?<dl className="meta">{Object.entries(form).filter(([,v])=>v).map(([k,v])=><div key={k}><dt>{({name:'Name',matter_type:'Matter type',jurisdiction:'Jurisdiction',event_date:'Material date',facts:'User-entered facts',notes:'Private notes'})[k]}</dt><dd>{v}</dd></div>)}</dl>:<>
    {field('name','Matter name',160)}<div className="field-grid">{field('matter_type','Matter type (optional)',100)}{field('jurisdiction','Jurisdiction (optional)',100)}</div>
    {field('event_date','Material date (optional)',10,false,'date')}{field('facts','User-entered facts (optional)',5000,true)}{field('notes','Private notes (optional)',20000,true)}</>}
    {error&&<ErrorState message={error}/>}<div className="toolbar">{review&&<button type="button" disabled={busy} onClick={()=>setReview(false)}>Back to editing</button>}
    <button className="primary" disabled={busy}>{busy?'Saving…':review?creating?'Create matter':'Save changes':'Review details'}</button></div></form></Dialog>;
}
export function MatterIndex(){
  const [archived,setArchived]=useState(false),[creating,setCreating]=useState(false),[filter,setFilter]=useState('');
  const list=useResource('/matters?archived='+archived);const nav=useNavigate();
  const matches=(list.data?.matters||[]).filter(m=>m.name.toLowerCase().includes(filter.toLowerCase()));
  return <div className="page"><div className="page-heading"><div><p className="eyebrow">Workspace</p><h1>Matter files</h1></div><button className="primary" onClick={()=>setCreating(true)}><Plus size={16}/>New matter</button></div>
    <div className="toolbar"><label>Find a matter<input type="search" value={filter} onChange={e=>setFilter(e.target.value)}/></label><label>Status<select value={String(archived)} onChange={e=>setArchived(e.target.value==='true')}><option value="false">Active</option><option value="true">Archived</option></select></label></div>
    {list.error?<ErrorState message={list.error} retry={list.reload}/>:!list.data?<p role="status">Loading matters…</p>:<div className="panel">{matches.length?matches.map(m=><Link className="list-link" to={'/app/matters/'+m.id+'/overview'} key={m.id}><FolderOpen size={18}/><strong>{m.name}</strong><span>{m.jurisdiction}</span><ArrowRight size={15}/></Link>):<p>No matching matters.</p>}</div>}
    {creating&&<Editor creating close={()=>setCreating(false)} save={async data=>{const m=await api('/matters',{method:'POST',data});nav('/app/matters/'+m.id+'/overview');}}/>}</div>;
}
export function MatterPage(){
  const {matterId,tab}=useParams();
  const path='/matters/'+encodeURIComponent(matterId);const source=useResource(path);const nav=useNavigate();
  const [editing,setEditing]=useState(false),[del,setDel]=useState(false),[error,setError]=useState(''),[busy,setBusy]=useState(false);
  const m=source.data;
  async function mutate(method,data){setBusy(true);setError('');try{await api(path,{method,data});setDel(false);if(method==='DELETE')nav('/app/matters');else source.reload();}catch(err){setError(err.message);}finally{setBusy(false);}}
  if(source.error)return <ErrorState message={source.error} retry={source.reload}/>;
  if(!m)return <p role="status">Opening matter…</p>;
  const base='/app/matters/'+encodeURIComponent(matterId)+'/';
  return <div className="page matter-page"><Link to="/app/matters">All matters</Link><div className="page-heading"><h1>{m.name}</h1><span className="badge">{m.archived?'Archived':'Active matter'}</span></div>
    <nav className="tabs" aria-label="Matter sections">{[['overview','Overview'],['chat','Conversations'],['notes','Facts & notes'],['tasks','Tasks']].map(([key,title])=><Link key={key} aria-current={tab===key?'page':undefined} to={base+key}>{title}</Link>)}</nav>
    {tab==='tasks'?<TaskList matterId={matterId}/>:tab==='chat'?<Assistant key={matterId} matterId={matterId}/>:tab==='overview'||tab==='notes'?<section className="panel">
      {tab==='notes'?<><h2>User-entered facts</h2><p className="preserve">{m.facts||'No facts recorded.'}</p><h2>Private notes</h2><p className="preserve">{m.notes||'No notes recorded.'}</p></>:<><h2>Matter details</h2><dl className="meta">{[['Type',m.matter_type],['Jurisdiction',m.jurisdiction],['Material date',m.event_date]].map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v||'Unspecified'}</dd></div>)}</dl></>}
      <div className="toolbar"><button onClick={()=>setEditing(true)}>Edit matter</button><button disabled={busy} onClick={()=>mutate('PATCH',{archived:!m.archived})}>{m.archived?'Restore matter':'Archive matter'}</button><button className="danger" onClick={()=>setDel(true)}>Delete matter</button></div></section>:<p>Unknown matter section.</p>}
    {error&&<ErrorState message={error}/>}
    {editing&&<Editor initial={m} close={()=>setEditing(false)} save={async data=>{await api(path,{method:'PATCH',data});setEditing(false);source.reload();}}/>}
    {del&&<Dialog title="Delete matter?" close={()=>{if(!busy)setDel(false);}}><p>Deleting this matter also removes its saved conversations. This action is permanent.</p>{error&&<ErrorState message={error}/>}<button disabled={busy} onClick={()=>setDel(false)}>Cancel</button><button disabled={busy} className="danger" onClick={()=>mutate('DELETE')}>Delete permanently</button></Dialog>}</div>;
}
