import {useState} from 'react';
import {Link,useParams} from 'react-router-dom';
import {api} from '../api';
import useResource from '../useResource';
import {ErrorState,Dialog} from '../ui';

export default function Settings({user,prefs,change,logout}) {
  const {tab}=useParams();
  const sessions=useResource(tab==='sessions'?'/auth/sessions':null);
  const [target,setTarget]=useState(null),[error,setError]=useState(''),[pending,setPending]=useState(false);
  async function revoke(){setPending(true);setError('');try{
    if(target.current)await logout();else{await api('/auth/sessions/'+encodeURIComponent(target.id),{method:'DELETE'});sessions.reload();}
    setTarget(null);
  }catch(err){setError(err.message);}finally{setPending(false);}}
  return <div className="page"><p className="eyebrow">Account</p><h1>Settings</h1><nav className="tabs" aria-label="Settings sections">{['preferences','privacy','sessions'].map(t=><Link to={'/app/settings/'+t} key={t} aria-current={t===tab?'page':undefined}>{t}</Link>)}</nav>
    {tab==='preferences'?<section className="panel preferences"><h2>Chat preferences</h2><label>Theme<select aria-label="Theme" value={prefs.theme} onChange={e=>change('theme',e.target.value)}><option value="light">Light</option><option value="dark">Dark</option></select></label>
    <label>Reading size<select value={prefs.size} onChange={e=>change('size',e.target.value)}><option value="standard">Standard</option><option value="large">Large</option></select></label>
    <label>Send shortcut<select value={prefs.enterSend} onChange={e=>change('enterSend',e.target.value)}><option value="true">Enter sends, Shift+Enter adds a line</option><option value="false">Use the send button</option></select></label>
    <label>Desktop navigation width<input type="range" min="216" max="280" step="8" value={prefs.width} onChange={e=>change('width',e.target.value)}/></label>
    </section>:tab==='privacy'?<section className="panel"><h2>Private workspace</h2><p>Signed in as <strong>{user.username}</strong>. Your saved chats and citations belong to this account. Exported files stay on the device where you download them.</p><p>Temporary chats stay out of saved history. Questions still go to the server for processing. Use redacted text only.</p></section>:tab==='sessions'?<section className="panel"><h2>Active sessions</h2>{sessions.error?<ErrorState message={sessions.error} retry={sessions.reload}/>:!sessions.data?<p role="status">Loading sessions…</p>:sessions.data.sessions.map(s=><div className="list-link" key={s.id}><div><strong>{s.current?'This session':'Other session'}</strong><small>Expires {new Date(s.expires_at).toLocaleString()}</small></div><button onClick={()=>setTarget(s)}>Revoke</button></div>)}</section>:<p>Unknown settings section.</p>}
    {target&&<Dialog title="Revoke session?" close={()=>{if(!pending)setTarget(null);}}><p>This signs out the selected session.</p>{error&&<ErrorState message={error}/>}<button disabled={pending} onClick={()=>setTarget(null)}>Cancel</button><button disabled={pending} onClick={revoke}>Revoke session</button></Dialog>}</div>;
}
