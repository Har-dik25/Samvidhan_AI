import {useEffect,useRef,useState} from 'react';
import {Routes,Route,NavLink,Navigate,useLocation,useParams,useNavigate} from 'react-router-dom';
import {Moon,Sun,SquarePen,Settings as Gear,Menu,PanelLeftClose,LogOut,Keyboard} from 'lucide-react';
import {api} from './api';
import {Brand,Dialog,ErrorState} from './ui';
import {createChatDrafts} from './features/chatDrafts';
import Assistant from './features/Assistant';
import Settings from './features/Settings';

function AssistantRoute({drafts}){const {chatId}=useParams(),location=useLocation();return <Assistant key={chatId||location.key} chatId={chatId} drafts={drafts}/>;}
function MenuLinks({after}){
  return <nav aria-label="Chat navigation">
    <NavLink aria-label="New chat" to="/app/assistant" end onClick={after}><SquarePen size={18}/><span>New chat</span></NavLink>
    {after&&<NavLink aria-label="Settings" to="/app/settings/preferences" onClick={after}><Gear size={18}/><span>Settings</span></NavLink>}
  </nav>;
}
const defaults={theme:'light',size:'standard',width:'244',enterSend:'true'};
function preferences(){const values={...defaults};try{for(const key of Object.keys(values)) values[key]=localStorage.getItem('samvidhan.'+key)||values[key];}catch{/* Storage is optional. */}return values;}
export default function Shell({user,onLogout}){
  const [drafts]=useState(createChatDrafts);
  useEffect(()=>{
    const sweep=setInterval(drafts.prune,60000);
    return ()=>{clearInterval(sweep);drafts.clear();};
  },[drafts]);
  const [prefs,setPrefs]=useState(preferences),[drawer,setDrawer]=useState(false),[compact,setCompact]=useState(false);
  const [commands,setCommands]=useState(false),[error,setError]=useState(''),[leaving,setLeaving]=useState(false);
  const location=useLocation(),navigate=useNavigate(),main=useRef(null);
  const lastPath=useRef(location.pathname);
  useEffect(()=>{if(lastPath.current!==location.pathname)main.current?.focus();lastPath.current=location.pathname;},[location.pathname]);
  function change(key,value){setPrefs(old=>({...old,[key]:value}));try{localStorage.setItem('samvidhan.'+key,value);}catch{/* Preference lasts for this visit. */}}
  async function logout(){await api('/auth/logout',{method:'POST'});onLogout();navigate('/login',{replace:true});}
  async function handleLogout(){setLeaving(true);try{await logout();}catch(e){setError(e.message);setLeaving(false);}}
  const settingsPage=location.pathname.startsWith('/app/settings/');
  return <div className={'shell '+(compact?'compact ':'')+(prefs.size==='large'?'large-text':'')} data-theme={prefs.theme==='dark'?'dark':'light'} style={{'--rail':Math.min(280,Math.max(216,Number(prefs.width)||244))+'px'}}>
    <a href="#workspace-main" className="skip">Skip to content</a>
    <aside className="rail"><Brand to="/app/assistant"/><MenuLinks/><div id="rail-history"/>
      <div className="profile"><NavLink to="/app/settings/preferences" aria-label="Settings" title="Settings">
        <span className="initial">{user.username?.slice(0,1).toUpperCase()}</span>
        <span className="account">{user.username}</span><Gear size={17}/></NavLink></div></aside>
    <div className="workspace-body"><header className="topbar"><button className="mobile-toggle icon" aria-label="Open navigation" onClick={()=>setDrawer(true)}><Menu/></button><button className="desktop-toggle icon" aria-label={compact?'Expand navigation':'Collapse navigation'} onClick={()=>setCompact(!compact)}><PanelLeftClose size={18}/></button>
      <div className="breadcrumb">{settingsPage?<strong>Settings</strong>:<div id="answer-method"/>}</div>
      <div id="chat-actions"/>
      <button className="icon switch-theme" aria-label={prefs.theme==='dark'?'Use light mode':'Use dark mode'}
        title="Switch theme" onClick={()=>change('theme',prefs.theme==='dark'?'light':'dark')}>{prefs.theme==='dark'?<Sun size={18}/>:<Moon size={18}/>}</button>
      <button className="icon" aria-label="Keyboard shortcuts" title="Keyboard shortcuts" onClick={()=>setCommands(true)}><Keyboard size={18}/></button>
      <button className="icon" aria-label="Sign out" title="Sign out" disabled={leaving} onClick={handleLogout}><LogOut size={18}/></button></header>
      {error&&<ErrorState message={error}/>}
      <main ref={main} id="workspace-main" tabIndex="-1"><Routes>
        <Route path="assistant" element={<AssistantRoute drafts={drafts}/>}/>
        <Route path="assistant/:chatId" element={<AssistantRoute drafts={drafts}/>}/>
        <Route path="settings/:tab" element={<Settings prefs={prefs} change={change} user={user} logout={logout}/>}/>
        <Route path="*" element={<Navigate replace to="/app/assistant"/>}/>
      </Routes></main></div>
    {drawer&&<Dialog title="Chat navigation" close={()=>setDrawer(false)}><MenuLinks after={()=>setDrawer(false)}/></Dialog>}
    {commands&&<Dialog title="Keyboard shortcuts" close={()=>setCommands(false)}>
      <p>Use ⌘ on Mac in place of Ctrl.</p>
      <dl className="keyboard-guide">{[['Chat commands','/'],['Search chats','Ctrl K'],['New chat','Ctrl Shift O'],['Focus composer','Ctrl Shift L'],['New line','Shift Enter'],['Close dialog','Esc']].map(([name,key])=>
        <div key={name}><dt>{name}</dt><dd><kbd>{key}</kbd></dd></div>)}</dl>
    </Dialog>}
    </div>;
}
