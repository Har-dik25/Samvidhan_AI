import {useEffect,useState} from 'react';
import {Link,NavLink,useLocation} from 'react-router-dom';
import {ArrowRight,ArrowUpRight,BookOpen,Bookmark,FolderOpen,Landmark,Menu,Scale,Search,ShieldCheck,RefreshCw} from 'lucide-react';
import {Brand,Dialog} from './ui';
import './site.css';

const guides=[
  ['Starting out','How do I start my first research question?','Open the assistant and enter the Act and provision if you know them. Include an applicable date for a historical question. The answer shows when more context or reviewed evidence is needed.','/app/assistant','Open assistant'],
  ['Research','Where can I verify a citation?','Select the citation in an answer to read the cited excerpt. Open the source reader for the version, locator, effective dates and official publication.','/app/library','Browse statutes'],
  ['Research','Why did my search return no evidence?','The pilot includes selected official excerpts awaiting human review. An empty result means the available material did not support this lookup. It does not mean that no law applies. You can check whether the research service is ready.','/status','Check service status'],
  ['Matter files','How do I keep separate cases organized?','Create a matter, review the intake details, then use its conversations, facts and notes, and preparation tasks. You choose any task dates yourself.','/app/matters','Open matters'],
  ['Research','Which answer method is fastest?','Choose Tools, then Source notes only to skip model calls. Select sources asks Ollama to match a note. Write and check takes longer because a changed draft goes through another model check.','/app/assistant','Choose a method'],
  ['Research','How can I compare answers?','Use Ask again or Edit and resubmit. Open Compare versions on the later reply to see both answers. Branch from here starts a separate saved conversation in the same matter.','/app/assistant','Open assistant'],
  ['Research','How do I save only certain answers?','Bookmark the replies you need. In Chat actions, choose Print or save a PDF, then include bookmarked answers and their questions. Always check the preview for private details.','/app/assistant','Open assistant'],
  ['Matter files','Can I export an editable memo?','Open a saved conversation, choose Edit cited memo, and review the text. Save a revision or use Preview export to download Markdown. Downloaded files remain on your device.','/app','Find a conversation'],
  ['Account','How do I sign out on another device?','Open Settings, then Sessions. Revoke the session you want to close. Signing out also clears the private interface in other tabs of this browser.','/app/settings/sessions','Manage sessions'],
  ['Research','How can I report an incorrect source?','Open the passage in the source reader and select Report a source issue. Choose the issue type. Include a comment only if you want to share it.','/app/library','Open the library']
];
const stops=[
  {name:'Research',icon:Search,title:'Find the applicable provision',text:'Search statutory excerpts by Act, section, jurisdiction and date. Inspect the original wording before saving a passage.',path:'/app/research',action:'Open legal search'},
  {name:'Organize',icon:FolderOpen,title:'Build a private matter file',text:'Keep conversations, your own case notes and preparation tasks together. Return to a saved conversation as your research develops.',path:'/app/matters',action:'Open matter files'},
  {name:'Write',icon:Bookmark,title:'Carry the evidence into a memo',text:'Open a saved conversation and choose Edit cited memo. Rework the text, check the source versions and preview your Markdown export.',path:'/app',action:'Open research desk'}
];
const nav=[['/','Overview'],['/tour','Product tour'],['/help','Help centre'],['/status','Status']];
function Navigation({close}){return <nav aria-label="Public navigation">{nav.map(([path,title])=><NavLink key={path} end to={path} onClick={close}>{title}</NavLink>)}</nav>;}
function Layout({user,children}){
  const [menu,setMenu]=useState(false);
  return <div className="public-site"><a className="skip" href="#site-main">Skip to content</a>
    <header className="site-top"><Brand to="/"/><div className="wide-links"><Navigation/></div><div className="site-account"><Link className="action" to={user?'/app':'/login'}>{user?'Research desk':'Sign in'}<ArrowUpRight size={15}/></Link><button className="menu-button" aria-label="Open site navigation" onClick={()=>setMenu(true)}><Menu size={19}/></button></div></header>
    <main id="site-main" tabIndex="-1">{children}</main><footer className="site-footer"><div><Brand to="/"/><p>Indian legal research and matter management.</p></div>
    <nav aria-label="Resources"><Link to="/tour">Product tour</Link><Link to="/help">Help centre</Link><Link to="/status">Service status</Link></nav>
    <nav aria-label="Policies"><Link to="/privacy">Privacy</Link><Link to="/terms">Terms of use</Link><Link to={user?'/app/settings/sessions':'/login'}>Your account</Link></nav></footer>
    {menu&&<Dialog title="Site navigation" close={()=>setMenu(false)}><Navigation close={()=>setMenu(false)}/></Dialog>}</div>;
}
function Journal(){return <div className="journal-stage" aria-hidden="true"><div className="journal-shadow"/><div className="journal"><div className="journal-edge"/><div className="cover-rule"><Landmark size={50} strokeWidth={1}/><div>Legal Research<br/><i>Journal</i></div><span>Samvidhan AI</span></div></div></div>;}
function Landing({user}){
  return <><section className="site-hero"><div><p className="kicker">Indian legal research</p><h1>From statute<br/>to <em>case file.</em></h1>
    <p className="site-lead">Trace a provision to its source. Keep the passages, questions and notes for each matter together in one private workspace.</p>
    <div className="site-actions"><Link className="action primary" to={user?'/app':'/register'}>{user?'Open workspace':'Create an account'}<ArrowRight size={17}/></Link><Link className="text-action" to="/tour">Explore the workspace <ArrowUpRight size={15}/></Link></div></div><Journal/></section>
    <section className="site-section"><div className="section-intro"><h2>The research workflow</h2><Link to="/tour">Take the tour <ArrowRight size={15}/></Link></div>
    <div className="feature-spread">{stops.map(({name,icon:Icon,title,text,path})=><Link to={path} key={name}><Icon size={23}/><h3>{title}</h3><p>{text}</p><ArrowUpRight size={17}/></Link>)}</div></section>
    <section className="trust-strip"><ShieldCheck size={31}/><div><h2>Your work stays account-scoped</h2><p>Access to matters, conversations and saved sources requires a signed-in session. You decide when to export a copy.</p></div><Link to="/privacy">Workspace privacy <ArrowRight size={15}/></Link></section></>;
}
function Tour(){
  const [step,setStep]=useState(0),stop=stops[step],Icon=stop.icon;
  return <section className="site-section inner-page"><p className="kicker">Product tour</p><h1>A research matter,<br/><em>from start to finish.</em></h1>
    <div className="tour-layout"><nav aria-label="Tour steps">{stops.map((s,i)=><button key={s.name} aria-current={step===i?'step':undefined} onClick={()=>setStep(i)}>{s.name}<ArrowRight size={16}/></button>)}</nav>
    <article className="tour-card" aria-live="polite"><Icon size={32}/><h2>{stop.title}</h2><p>{stop.text}</p><div className="site-actions"><Link className="action primary" to={stop.path}>{stop.action}</Link>{step<stops.length-1&&<button onClick={()=>setStep(step+1)}>Next step</button>}</div></article></div></section>;
}
function Help(){
  const [query,setQuery]=useState(''),[topic,setTopic]=useState('All topics');
  const results=guides.filter(([group,...fields])=>(topic==='All topics'||group===topic)&&fields.slice(0,2).join(' ').toLowerCase().includes(query.trim().toLowerCase()));
  return <section className="site-section inner-page"><p className="kicker">Support</p><h1>Help centre</h1><div className="help-filters"><label>Search guides<input type="search" value={query} placeholder="Try citations, tasks or sessions" onChange={e=>setQuery(e.target.value)}/></label><label>Topic<select value={topic} onChange={e=>setTopic(e.target.value)}>{['All topics',...new Set(guides.map(g=>g[0]))].map(g=><option key={g}>{g}</option>)}</select></label></div>
    <div className="guide-list">{results.map(([,title,text,path,action])=><details key={title}><summary>{title}</summary><p>{text}</p><Link to={path}>{action} <ArrowRight size={14}/></Link></details>)}{!results.length&&<p role="status">No matching guides. <button onClick={()=>{setQuery('');setTopic('All topics');}}>Clear filters</button></p>}</div></section>;
}
function ServiceStatus(){
  const [attempt,setAttempt]=useState(0),[report,setReport]=useState(null);
  useEffect(()=>{const controller=new AbortController();const base=(import.meta.env.VITE_API_BASE_URL||'/api').replace(/\/$/,'');
    let coverage;
    async function check(path){try{const r=await fetch(base+'/health/'+path,{signal:controller.signal,cache:'no-store'});const data=await r.json();if(path==='ready')coverage=data;if(r.ok&&data.status===(path==='live'?'live':'ready'))return 'Available';if(r.status===503&&data.status==='unavailable')return 'Unavailable';return 'Check failed';}catch{return 'Check failed';}}
    const timer=setTimeout(()=>controller.abort(),8000);
    let active=true;
    Promise.all([check('live'),check('ready')]).then(([service,research])=>{if(active)setReport({attempt,service,research,coverage,time:new Date()});}).finally(()=>clearTimeout(timer));
    return()=>{active=false;clearTimeout(timer);controller.abort();};
  },[attempt]);
  const current=report?.attempt===attempt?report:null;
  return <section className="site-section inner-page"><p className="kicker">System information</p><h1>Service status</h1><p>Live checks from this browser show whether the API is responding and which legal sources are available.</p><div className="status-list" role="status">{[['Workspace API',current?.service],['Legal research',current?.research]].map(([name,value])=><div key={name}><strong>{name}</strong><span>{value||'Checking…'}</span></div>)}</div>
    {current?.research==='Available'&&current.coverage&&<p>{current.coverage.official_passages} official publication excerpts · {current.coverage.approved_passages} human-reviewed passages. {current.coverage.official_passages>0&&'Coverage is limited. Check the cited PDF for exceptions and later amendments. Date-specific answers require reviewed versions.'}</p>}
    {current?.research==='Unavailable'&&<p>{current.coverage?.reason==='index'?'The required search index is offline.':'No eligible legal sources are loaded. Research will resume when sources are available.'}</p>}
    {current&&<small>Last checked {current.time.toLocaleTimeString()}</small>}<button disabled={!current} onClick={()=>setAttempt(v=>v+1)}><RefreshCw size={15}/> Check again</button></section>;
}
const policy={
  privacy:['Workspace privacy','Account access','A server-side session controls access to your matters, notes and saved conversations. Use Settings → Sessions to review or revoke sessions.','Browser storage and exports','Document extraction runs in your browser. If you choose to send passages, the selected text and question go to the workspace server and its Ollama service, outside chat history. Ollama may use your question, recent cited topics and publication excerpts to match sources and compose explanations. Choose Source notes only to skip AI processing for research questions. For five minutes the server may reuse a numeric source choice for the same new-chat question and account. The cache stores a digest and selection, without question text. Temporary chats bypass it. Browser preferences include language and keyboard settings. Downloaded research memos stay on your device. Sign out after using a shared computer.'],
  terms:['Terms of use','Using the research assistant','The workspace provides Indian legal research tools. Explanations and translations are unofficial and may contain errors. Check the cited publication, effective date and applicability before relying on an excerpt.','Human review','You control the facts, notes, task dates and memos you enter. A qualified professional should review case-specific conclusions.']
};
export default function Site({page,user}){
  const {pathname}=useLocation();
  useEffect(()=>{window.scrollTo(0,0);},[pathname]);
  const content=policy[page];
  return <Layout user={user}>{page==='home'?<Landing user={user}/>:page==='tour'?<Tour/>:page==='help'?<Help/>:page==='status'?<ServiceStatus/>:content?<article className="site-section inner-page policy"><h1>{content[0]}</h1><h2>{content[1]}</h2><p>{content[2]}</p><h2>{content[3]}</h2><p>{content[4]}</p></article>:<section className="site-section inner-page"><h1>Page not found</h1><p>This address does not lead to an available page.</p><Link className="action primary" to="/">Return home</Link></section>}</Layout>;
}
export function Welcome(){
  const choices=[['Research a provision','Start with an Act, section or legal question.','/app/assistant',BookOpen],['Open a matter file','Create a private file for notes, tasks and research.','/app/matters',FolderOpen],['Explore the desk','Browse your workspace and current corpus coverage.','/app',Scale]];
  return <section className="page"><p className="eyebrow">Getting started</p><h1>Where would you like to begin?</h1><div className="action-grid">{choices.map(([name,text,path,Icon])=><Link className="action-tile" to={path} key={path}><Icon/><strong>{name}</strong><small>{text}</small></Link>)}</div><Link to="/help">Read the workspace guides</Link></section>;
}
