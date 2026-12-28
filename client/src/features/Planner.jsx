import {useState} from 'react';
import {Link} from 'react-router-dom';
import {api} from '../api';
import useResource from '../useResource';
import {ErrorState} from '../ui';

export default function Planner(){
  const [completed,setCompleted]=useState(false),[offset,setOffset]=useState(0);
  const [pending,setPending]=useState(false),[error,setError]=useState('');
  const list=useResource('/planner?completed='+completed+'&offset='+offset);
  async function toggle(t){
    setPending(true);setError('');
    try{await api('/matters/'+encodeURIComponent(t.matter_id)+'/tasks/'+encodeURIComponent(t.id),{method:'PATCH',data:{completed:!completed}});
      if(offset&&list.data.tasks.length===1)setOffset(offset-30);else list.reload();
    }catch(e){setError(e.message);}finally{setPending(false);}
  }
  return <section className="page"><div className="page-heading"><div><p className="eyebrow">Matter preparation</p><h1>Task planner</h1></div><Link className="action" to="/app/matters">Open matter files</Link></div>
    <p>Tasks from your active matters, ordered by the due dates you entered.</p>
    <div className="toolbar" aria-label="Task filters">{[false,true].map(v=><button key={String(v)} aria-pressed={completed===v} className={completed===v?'primary':''} onClick={()=>{setCompleted(v);setOffset(0);setError('');}}>{v?'Completed':'Open tasks'}</button>)}</div>
    {error&&<ErrorState message={error}/>}
    {list.error?<ErrorState message={list.error} retry={list.reload}/>:!list.data?<p role="status">Loading tasks…</p>:<div className="panel">{!list.data.tasks.length?<p>No {completed?'completed':'open'} tasks. Add a preparation task from a matter’s Tasks tab.</p>:list.data.tasks.map(t=><article className="list-link planner-row" key={t.id}><div><h3>{t.title}</h3><Link to={'/app/matters/'+encodeURIComponent(t.matter_id)+'/tasks'}>{t.matter_name}</Link></div><div><small>{t.due_date?'Due '+t.due_date:'No due date'}</small><button disabled={pending} onClick={()=>toggle(t)}>{completed?'Reopen':'Mark complete'}</button></div></article>)}
    {(offset>0||list.data.has_more)&&<div className="toolbar"><button disabled={offset===0} onClick={()=>setOffset(offset-30)}>Previous</button><button disabled={!list.data.has_more} onClick={()=>setOffset(offset+30)}>Next</button></div>}</div>}</section>;
}
