import {useEffect,useState} from 'react';
import {BrowserRouter,Routes,Route,Navigate,useLocation} from 'react-router-dom';
import {api,setSessionUser} from './api';
import {AuthScreen} from './Public';

import {ErrorState} from './ui';
import Shell from './Shell';
import './workspace.css';
import './chat.css';

const privateKeys=['lmr_messages','samvidhan_messages','lmr_matters','lmr_pins'];
const tabKey=crypto.randomUUID();
function Session() {
  const [user,setUser]=useState(undefined);
  const [error,setError]=useState('');
  const [attempt,retry]=useState(0);
  const [legacy,setLegacy]=useState(()=>{try{return privateKeys.some(k=>localStorage.getItem(k)!==null);}catch{return false;}});
  const location=useLocation();
  useEffect(()=>{
    const controller=new AbortController();
    try{localStorage.removeItem('lmr_auth');}catch{/* Storage may be disabled. */}
    setSessionUser(null);
    api('/auth/me',{signal:controller.signal}).then(u=>{if(!controller.signal.aborted){setSessionUser(u);setUser(u);}}).catch(e=>{
      if(controller.signal.aborted)return;
      if(e.status===401)setUser(null);else setError(e.message);
    });
    function expire(){setSessionUser(null);setUser(null);}
    const channel=typeof BroadcastChannel==='function'?new BroadcastChannel('samvidhan-session'):null;
    if(channel)channel.onmessage=e=>{if(e.data!==tabKey){setSessionUser(null);setUser(undefined);retry(a=>a+1);}};
    window.addEventListener('session-expired',expire);
    return ()=>{controller.abort();channel?.close();window.removeEventListener('session-expired',expire);};
  },[attempt]);
  function changeSession(next){
    setSessionUser(next);setUser(next);
    if(typeof BroadcastChannel==='function'){const channel=new BroadcastChannel('samvidhan-session');channel.postMessage(tabKey);channel.close();}
  }
  useEffect(()=>{
    const title=location.pathname==='/register'?'Create an account':!user?'Sign in':location.pathname.startsWith('/app/settings/')?'Settings':'Chat';
    document.title=title+' · Samvidhan AI';
  },[user,location.pathname]);
  if(legacy)return <main className="info"><h1>Previous browser workspace</h1><p>This browser holds research without a recorded account owner. Back up the browser profile first if you need it.</p><button onClick={()=>{privateKeys.forEach(k=>localStorage.removeItem(k));setLegacy(false);}}>Clear old browser research and continue</button></main>;
  if(user===undefined)return <main className="info">{error?<ErrorState message={error} retry={()=>{setError('');retry(a=>a+1);}}/>:<p role="status">Opening workspace…</p>}</main>;
  return <Routes>
    {['login','register'].map(path=><Route key={path} path={path} element={user?<Navigate replace to={typeof location.state?.from==='string' && /^\/app(?:\/|$)/.test(location.state.from)?location.state.from:'/app/assistant'}/>:<AuthScreen key={path} register={path==='register'} onSession={changeSession}/>}/>)}
    <Route path="/app/*" element={user?<Shell key={user.user_id} user={user} onLogout={()=>changeSession(null)}/>:<Navigate replace to="/login" state={{from:location.pathname}}/>}/>
    <Route path="*" element={<Navigate replace to={user?"/app/assistant":"/login"}/>}/>
  </Routes>;
}
export default function App(){return <BrowserRouter><Session/></BrowserRouter>;}
