import {useState} from 'react';
import {Link, useLocation} from 'react-router-dom';
import {ArrowRight} from 'lucide-react';
import {api} from './api';
import useResource from './useResource';
import {Brand,ErrorState} from './ui';

export function AuthScreen({register=false,onSession}) {
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState('');
  const location=useLocation();
  const policy=useResource('/auth/registration');
  if(register && policy.data?.open===false) return <main className="auth-content"><div className="auth-form">
    <Brand to="/"/><h1>Private workspace</h1><p>Registration is closed. Ask your workspace administrator for an account.</p>
    <Link to="/login">Sign in</Link></div></main>;
  async function submit(e) {
    e.preventDefault(); if(busy)return;
    const data=Object.fromEntries(new FormData(e.currentTarget));
    if(register && new TextEncoder().encode(data.password).length>72){setError('Use a password of at most 72 UTF-8 bytes.');return;}
    setBusy(true);setError('');
    try {
      const user=await api('/auth/'+(register?'register':'login'),{method:'POST',data});
      onSession(user);
    } catch(err){setError(err.message);} finally{setBusy(false);}
  }
  return <main className="auth-content chat-auth"><form className="auth-form" onSubmit={submit}>
    <Brand to="/"/>
    <h1>{register?'Create an account':'Sign in'}</h1>
    {import.meta.env.VITE_PRIVATE_DEMO==='true' && <p>Private demo · Use invented examples only. Chats may disappear on restart. Answers use published source notes.</p>}
    <p>Ask about Indian law and check the original sources.</p>
    <label>Username<input name="username" autoComplete="username" required maxLength={254}/></label>
    <label>Password<input name="password" type="password" autoComplete={register?'new-password':'current-password'} required minLength={register?8:1}/></label>
    {register && <small>8 characters minimum, 72 UTF-8 bytes maximum.</small>}
    {error && <ErrorState message={error}/>}
    <button className="primary" disabled={busy}>{busy?'Please wait…':register?'Register':'Sign in'} <ArrowRight size={16}/></button>
    {(register || policy.data?.open!==false)&&<Link state={location.state} to={register?'/login':'/register'}>{register?'Use an existing account':'Create an account'}</Link>}</form>
    <footer>Private pilot · Use redacted questions only. Verify answers with a qualified professional.</footer>
    </main>;
}
