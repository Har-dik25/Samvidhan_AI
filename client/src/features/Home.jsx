import {Link} from 'react-router-dom';
import {ArrowRight, Bookmark, BookOpen, FolderOpen, MessageSquareText, Search, Scale} from 'lucide-react';
import useResource from '../useResource';
import {ErrorState} from '../ui';

export default function Home({user,guided}) {
  const dash=useResource('/dashboard');
  const caps=useResource('/capabilities');
  return <div className="page dashboard"><div className="page-heading"><div><p className="eyebrow">Private workspace</p><h1>Research desk</h1></div><span className="account-pill">{user.username}</span></div>
    {guided && <section className="panel guidance"><h2>Research guide</h2><ol><li>Choose the Act and provision, or describe the subject.</li><li>Add an applicable date when researching an earlier version.</li><li>Read the original passage and its limitations before relying on the answer.</li></ol></section>}
    <section className="hero"><div><h2>Start a legal inquiry</h2><p>Find a provision, check its applicable version and read the passage behind the answer.</p><Link className="action ivory" to="/app/assistant">New research <ArrowRight size={16}/></Link></div><Scale aria-hidden="true" className="hero-scale" strokeWidth={0.9}/></section>
    <div className="action-grid">{[[BookOpen,'Statute library','Browse statutory excerpts','/app/library'],[FolderOpen,'Matter files','Organize case research','/app/matters'],[Bookmark,'Saved sources','Revisit cited passages','/app/saved']].map(([Icon,title,description,to])=><Link className="action-tile" key={to} to={to}><Icon size={21}/><strong>{title}</strong><small>{to==='/app/saved' && dash.data ? dash.data.saved_count+' saved citations' : description}</small></Link>)}</div>
    {dash.error?<ErrorState message={dash.error} retry={dash.reload}/>:!dash.data?<p role="status">Loading recent work…</p>:<div className="desk-grid"><section className="panel"><h2>Recent conversations</h2>{dash.data.chats.length?dash.data.chats.map(c=><Link className="list-link" key={c.id} to={'/app/assistant/'+c.id}><MessageSquareText size={17}/>{c.title}<ArrowRight size={14}/></Link>):<p className="muted">Your first saved conversation will appear here.</p>}</section>
    <section className="panel"><h2>Open matters</h2>{dash.data.matters.length?dash.data.matters.map(m=><Link className="list-link" key={m.id} to={'/app/matters/'+m.id+'/overview'}><FolderOpen size={17}/>{m.name}</Link>):<Link to="/app/matters">Create your first matter <ArrowRight size={13}/></Link>}</section></div>}
    <section className="coverage"><Search size={20}/><div><h3>Corpus coverage</h3>{caps.error?<ErrorState message={caps.error} retry={caps.reload}/>:<p>{caps.data?caps.data.approved_passages==null?'Review status unavailable.':caps.data.official_passages+' official publication excerpts · '+caps.data.approved_passages+' human-reviewed passages.':'Checking coverage…'}</p>}</div></section></div>;
}
