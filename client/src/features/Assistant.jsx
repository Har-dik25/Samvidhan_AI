import {HistoryRow, Progress, ToLatest} from './ChatControls';
import {Court, Starters} from './ChatWelcome';
import {exportChat} from './chatMemo';
import {ExportPreview} from './ChatExport';
import {officialUrl} from '../officialUrl';
import useChatHistory from './useChatHistory';
import { createPortal } from 'react-dom';
import { Copy, Pencil, RotateCcw, ArrowUpRight, ChevronDown, Square, List, Bookmark, Paperclip, Search, ThumbsUp, ThumbsDown, Pin, GitBranch, MessageSquareDashed, ArrowUp, History, SlidersHorizontal, SquarePen, X } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {Dialog,ErrorState} from '../ui';
import {DocumentLookup} from './PrivateDocument';
import {Dictate, LocalReader} from './LocalTools';
import useResource from '../useResource';
import { api, research } from '../api';

const statuses = {
  answered: 'Supported statutory excerpt',
  partial: 'In brief · Partial coverage',
  needs_clarification: 'Clarification needed',
  insufficient_evidence: 'Insufficient evidence'
};

const methods=[
  {id:'fast',label:'Select sources',description:'Ollama selects a source. Read its plain-language note and original text.'},
  {id:'ollama',label:'Write and check',description:'Ollama rewrites the note. Failed checks return the source note instead.'},
  {id:'notes',label:'Source notes only',description:'Look up publication notes directly without asking the model.'}
];

function MethodPicker({model,busy,mode,change}){
  const [open,setOpen]=useState(false);
  const active=methods.find(item=>item.id===(model?.available?mode:'notes'));
  return <>
    <button className="method-trigger" type="button" disabled={busy} aria-label={'Answer method · '+active.label}
      aria-haspopup="dialog" onClick={()=>setOpen(true)}>{active.label}<ChevronDown size={15}/></button>
    {open&&<Dialog title="Answer method" close={()=>setOpen(false)}>
      <p>{model?.available?'Local model · '+model.model:'Ollama is unavailable. You can still search published sources.'}</p>
      <div className="method-list">{methods.map(item=>
        <button key={item.id} type="button" aria-pressed={active.id===item.id}
          disabled={busy||(!model?.available&&item.id!=='notes')}
          onClick={()=>{change(item.id);setOpen(false);}}>
          <strong>{item.label}</strong><small>{item.description}</small>
        </button>)}</div>
      <p>All methods use the same limited catalog. Human legal review is pending.</p>
    </Dialog>}
  </>;
}

function AnswerText({message, select}) {
  const content = typeof message.content === 'string' ? message.content : '';
  const [main,original,after]=message.composition==='selected'?content.split(/\n\nOriginal wording\n(“[\s\S]*?” \[\d+\])/):[content];
  return <><p>{main.split(/(\[\d+\])/g).map((part,i) => {
    const index = /^\[(\d+)\]$/.exec(part);
    const source = index && message.sources?.[Number(index[1])-1];
    return source?.citation_id ? <button className="inline-cite" key={i} aria-label={'Read citation '+index[1]}
      onClick={()=>select(source.citation_id)}>{part}</button> : part;
  })}</p>{original&&<details><summary>Original wording</summary><blockquote>{original}</blockquote></details>}{after&&<p>{after.trim()}</p>}</>;
}

function Evidence({id}) {
  const result=useResource(id?'/sources/'+encodeURIComponent(id):null);
  const source=result.data;
  const official=officialUrl(source?.source_url);
  return <><h2>Evidence dossier</h2>{!id?<p>Select a citation in an answer to inspect its source.</p>:result.error?<ErrorState message={result.error} retry={result.reload}/>:!source?<p role="status">Opening source…</p>:<>
    <h3>{source.title}</h3><p>{source.section} · {source.locator}</p><blockquote>{source.text}</blockquote>
    <small>Version {source.version_id}. Effective from {source.effective_from||'unavailable'}{source.effective_to?' until '+source.effective_to:''}.</small>
    {official&&<a href={official} target="_blank" rel="noopener noreferrer">Open cited page</a>}
    </>}</>;
}

const scopePath = id => id ? '/matters/' + encodeURIComponent(id) + '/chats' : '/chats';
function ScopedAssistant({ matterId, chatId, onBusy, drafts }) {
  const navigate = useNavigate();
  const [chat, setChat] = useState(null);
  const [scope, setScope] = useState(matterId || null);
  const [scopeName, setScopeName] = useState('');
  const [archived, setArchived] = useState(false);
  const [filter, setFilter] = useState('');
  const [text, setText] = useState('');
  const [language,setLanguage]=useState(()=>{
    try {return localStorage.getItem('samvidhan.answerLanguage')||'auto';}
    catch {return 'auto';}
  });
  const [style, setStyle] = useState('simple');
  const [compose,setCompose]=useState(()=>{
    try {return localStorage.getItem('samvidhan.compose')!=='off';} catch {return true;}
  });
  const [fast,setFast]=useState(()=>{try{return localStorage.getItem('samvidhan.fast')!=='off';}catch{return true;}});
  const [temporary,setTemporary]=useState(false);
  const [historyOpen,setHistoryOpen]=useState(false);
  const [optionsOpen,setOptionsOpen]=useState(false);
  const [model, setModel] = useState(null);
  const [pending,setPending]=useState('');
  const currentTurn=useRef(null);
  const [preview, setPreview] = useState('');
  const [sourcePreview,setSourcePreview]=useState(null);
  const [findOpen,setFindOpen]=useState(false);
  const [findText,setFindText]=useState('');
  const [position,setPosition]=useState(0);
  const transcript=useRef(null);
  const filePanel=useRef(null);
  const [exportOpen,setExportOpen]=useState(false);
  const [bookmarksOpen,setBookmarksOpen]=useState(false);
  const [revisionOf,setRevisionOf]=useState(null);
  const [compare,setCompare]=useState(null);
  const [outlineOpen,setOutlineOpen]=useState(false);
  const [commandIndex,setCommandIndex]=useState(0);
  const answerCount=chat?.messages?.length||0;
  useEffect(()=>{
    if(!answerCount)return;
    const index=answerCount-2;
    transcript.current?.children[Math.max(index,0)]?.scrollIntoView({block:'start'});
  },[answerCount]);
  function openFile(){
    if(!filePanel.current)return;
    filePanel.current.open=true;
    filePanel.current.scrollIntoView({block:'center'});
    filePanel.current.querySelector('summary')?.focus();
  }
  function jumpTo(index){
    setOutlineOpen(false);
    setBookmarksOpen(false);
    setCompare(null);
    requestAnimationFrame(()=>{
      const message=transcript.current?.children[index];
      message?.scrollIntoView({block:'center'});
      message?.focus({preventScroll:true});
    });
  }
  const [asOf, setAsOf] = useState('');
  const [jurisdiction, setJurisdiction] = useState('');
  const [acts, setActs] = useState([]);
  const [act, setAct] = useState('');
  const [enterSends, setEnterSends] = useState(() => {
    try { return localStorage.getItem('samvidhan.enterSend') !== 'false'; }
    catch { return true; }
  });
  const [load, setLoad] = useState('loading');
  const [attempt, setAttempt] = useState(0);
  const [stage, setStage] = useState('');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [unsaved, setUnsaved] = useState(false);
  const [conflict, setConflict] = useState(false);
  const [rename, setRename] = useState(null);
  const active = useRef(null);
  const editor = useRef(null);
  const [citation,setCitation]=useState(null);
  const [sheet,setSheet]=useState(false);
  function selectCitation(id){setCitation(id);if(window.matchMedia('(max-width:1150px)').matches)setSheet(true);}
  useEffect(()=>{
    const input=editor.current;
    if(!input)return;
    input.style.height='auto';
    input.style.height=Math.min(input.scrollHeight,200)+'px';
  },[text,load]);
  const busy = Boolean(stage) || load !== 'ready';

  useEffect(() => {
    if (!unsaved) return;
    function beforeUnload(event) { event.preventDefault(); event.returnValue = ''; }
    window.addEventListener('beforeunload', beforeUnload);
    return () => window.removeEventListener('beforeunload', beforeUnload);
  }, [unsaved]);

  useEffect(() => {
    const controller = new AbortController();
    const options = {signal: controller.signal};
    async function open() {
      const current = chatId ? await api('/chats/' + encodeURIComponent(chatId), options) : null;
      const id = current?.matter_id || matterId || null;
      if (matterId && current && current.matter_id !== matterId) throw new Error('Conversation unavailable in this matter.');
      const matter=id?await api('/matters/'+encodeURIComponent(id),options):null;
      if (controller.signal.aborted) return;
      if(current && !attempt){
        const restored=drafts?.read(current);
        if(restored){setText(restored);setNotice('Unsent draft restored from this tab.');}
      }
      setChat(current); setScope(id); setScopeName(matter?.name || 'Your'); setConflict(false); setUnsaved(false);
      setArchived(Boolean(current?.archived)); setLoad('ready');
    }
    open().catch(err => {
      if (!controller.signal.aborted) { setError(err.message); setLoad('failed'); }
    });
    function refreshModel(){
      api('/assistant/model',options).then(data=>{
        if(!controller.signal.aborted)setModel(data);
      }).catch(()=>{if(!controller.signal.aborted)setModel({available:false});});
    }
    refreshModel();
    window.addEventListener('focus',refreshModel);
    api('/library', options).then(data => {
      if (!controller.signal.aborted) setActs(data.acts);
    }).catch(() => {});
    return () => {window.removeEventListener('focus',refreshModel);controller.abort(); active.current?.abort();};
  }, [matterId, chatId, attempt, drafts]);

  useEffect(() => {
    onBusy?.(Boolean(stage));
    return () => onBusy?.(false);
  }, [onBusy, stage]);

  useEffect(()=>{
    if(pending)currentTurn.current?.scrollIntoView({block:'nearest'});
  },[pending]);

  useEffect(()=>{
    if(!temporary && chatId && chat?.id===chatId && load==='ready' && revisionOf===null)
      drafts?.save(chat,text);
  },[temporary,chatId,chat,text,load,revisionOf,drafts]);

  async function action(label, work) {
    if (active.current) return;
    const controller = new AbortController();
    active.current = controller;
    setStage(label); setError(''); setNotice('');
    try { await work(controller.signal); }
    catch (err) {
      if (controller.signal.aborted) setNotice('Research stopped. Your question is ready to retry.');
      else setError(err.message);
    } finally {
      setPending('');
      setPreview(''); setSourcePreview(null);
      active.current = null;
      setStage('');
    }
  }

  async function persist(next, signal) {
    let saved;
    try {
      saved = await api(scopePath(scope), {method: 'POST', signal,
        data: {chat_id: next.id, title: next.title, messages: next.messages, expected_revision: next.revision ?? 0}});
    } catch (err) {
      if (err.status !== 409) throw err;
      const latest = await api('/chats/' + encodeURIComponent(next.id), {signal});
      if (latest.title !== next.title || JSON.stringify(latest.messages) !== JSON.stringify(next.messages)) {
        setConflict(true);
        throw err;
      }
      saved = latest;
    }
    if (signal.aborted) return;
    setUnsaved(false);
    const stored = {...next, id: saved.id, revision: saved.revision};
    setChat(stored); historyPage.setPage(0);
    if (chatId !== saved.id) navigate('/app/assistant/' + encodeURIComponent(saved.id), {replace: true});
  }

  function submit(event, question = text.trim(), prior = revisionOf) {
    event.preventDefault();
    if (!question || busy || unsaved || chat?.archived) return;

    if(commands.length && question===text.trim() && event.currentTarget.tagName==='FORM'){
      runCommand(commands[commandIndex%commands.length][0]);return;
    }
    setPending(question);
    action('Researching…', async signal => {
      const answer = await research({query: question, style, language, extractive:fast, reuse_selection:!temporary && !chatId, compose:compose && Boolean(model?.available), matter_id: scope, jurisdiction: jurisdiction.trim() || null,
        as_of_date: asOf || null, act_id: act || null, chat_id: chatId || null}, signal, event => {
        if (event.type === 'source_preview') setSourcePreview({content:event.content,sources:event.citations});
        if (event.type === 'progress') setStage(event.content);
        if (event.type === 'sources') setStage('Receiving cited passages…');
        if (event.type === 'token') { setStage('Receiving answer…'); setPreview(value => value + event.content); }
      });
      if (signal.aborted) return;
      setPending('');
      setPreview(''); setSourcePreview(null);
      const parent=Number.isInteger(prior)&&chat?.messages?.[prior]?.role==='assistant'?prior:null;
      const messages = [...(chat?.messages || []), {role: 'user', content: question},
        {role: 'assistant', previousAnswer:parent, content: answer.answer, status: answer.status, sources: answer.citations,
          composition:answer.composition, reused:Boolean(answer.metrics?.reused_selection), suggestions:answer.suggestions, model_status: answer.model_status, answer_id: answer.answer_id, corpus_version: answer.corpus_version}];
      const next = {...chat, title: chat?.title || question.slice(0, 100),
        id: chatId || crypto.randomUUID(), matter_id: scope, messages};
      setChat(next); setText('');setRevisionOf(null);
      if(temporary) return;
      setUnsaved(true); setStage('Saving conversation…');
      await persist(next, signal);
    });
  }

  function changeArchiveView() {
    historyPage.setPage(0);
    setArchived(!archived);
  }

  function updateChat(data) {
    action('Updating conversation…', async signal => {
      await api('/chats/' + encodeURIComponent(chat.id), {method: 'PATCH', data, signal});
      const next = await api('/chats/' + encodeURIComponent(chat.id), {signal});
      setChat(next); setRename(null);
      historyPage.setPage(0);
      if ('archived' in data) setArchived(data.archived);
      setNotice('Conversation updated.');
    });
  }

  function editQuestion(question, prior=null) {
    if(text.trim()&&text!==question&&!window.confirm('Replace your current draft question?'))return;
    setRevisionOf(prior);
    setText(question);
    editor.current?.focus();
  }

  function bookmark(index){
    if(!chat||temporary||busy||unsaved||chat.archived)return;
    const messages=chat.messages.map((m,i)=>i===index?{...m,bookmarked:!m.bookmarked}:m);
    action('Updating bookmarks…',async signal=>{
      await persist({...chat,messages},signal);
      setNotice(messages[index].bookmarked?'Answer bookmarked in this chat.':'Bookmark removed.');
    });
  }

  function rate(index, value) {
    if(!chat||temporary||busy||unsaved||chat.archived) return;
    const messages=chat.messages.map((message,i)=>i===index
      ? {...message,rating:message.rating===value?null:value} : message);
    action('Saving rating…',async signal=>{
      await persist({...chat,messages},signal);
      setNotice(messages[index].rating?'Rating saved in this chat.':'Rating cleared.');
    });
  }

  function branch(index) {
    if(!chat || temporary || busy || unsaved || text || chat.archived) return;
    action('Creating branch…', async signal => {
      const saved=await api(scopePath(scope), {method:'POST',signal,data:{
        title:('Branch · '+chat.title).slice(0,256),messages:chat.messages.slice(0,index+1)
      }});
      navigate('/app/assistant/'+encodeURIComponent(saved.id));
    });
  }

  useEffect(()=>{
    function shortcuts(event){
      if(!(event.ctrlKey||event.metaKey)||event.repeat||event.isComposing||
         document.querySelector('dialog[open]'))return;
      const key=event.key.toLowerCase();
      if(event.shiftKey&&key==='o'&&!busy&&!unsaved&&!text&&!scope){
        event.preventDefault();navigate('/app/assistant');
      }else if(key==='k'){
        event.preventDefault();setHistoryOpen(true);
      }else if(event.shiftKey&&key==='l'&&!busy&&!chat?.archived){
        event.preventDefault();editor.current?.focus();
      }
    }
    document.addEventListener('keydown',shortcuts);
    return ()=>document.removeEventListener('keydown',shortcuts);
  },[busy,unsaved,scope,text,navigate,chat?.archived]);

  const bookmarks=(chat?.messages||[]).flatMap((m,i)=>m.role==='assistant'&&m.bookmarked===true?[i]:[]);
  const term=findText.trim().toLocaleLowerCase();
  const matches=term?(chat?.messages||[]).flatMap((m,i)=>typeof m.content==='string'&&m.content.toLocaleLowerCase().includes(term)?[i]:[]):[];
  const target=matches[position];
  useEffect(()=>{
    if(target!==undefined)transcript.current?.children[target]?.scrollIntoView({block:'center'});
  },[target]);
  function closeFind(){setFindOpen(false);setFindText('');setPosition(0);}
  const historyPage=useChatHistory(load==='ready',scope,archived,filter,chat?.revision);
  const filtered=historyPage.rows;
  const chatSlot=document.getElementById('chat-actions');
  const methodSlot=document.getElementById('answer-method');
  const rail=document.getElementById('rail-history');
  const history=<div className="chat-history">
    <input autoFocus={historyOpen} aria-label="Search chats" type="search" placeholder="Search chats and replies" maxLength={256} value={filter} onChange={e=>{historyPage.setPage(0);setFilter(e.target.value);}}/>
    <div className="history-label">{archived?'Archived chats':'Recent chats'}</div>
    {filtered.map(row=><HistoryRow key={row.id} row={row} current={row.id===chatId}
      disabled={busy||unsaved} archived={archived}
      open={()=>{setHistoryOpen(false);navigate('/app/assistant/'+encodeURIComponent(row.id));}}
      refresh={updated=>{
        if(updated?.id===chatId){
          setChat(updated);
          setRename(null);
          setArchived(Boolean(updated.archived));
        }
        historyPage.reload();
      }}/>)}
    {historyPage.loading?<small role="status">Finding chats…</small>:historyPage.error?
      <ErrorState message={historyPage.error} retry={historyPage.reload}/>:!filtered.length&&<small>{filter?'No matches':'No chats here'}</small>}
    {historyPage.page>0&&<button onClick={()=>historyPage.setPage(n=>n-1)}>Previous chats</button>}
    {historyPage.hasMore&&<button onClick={()=>historyPage.setPage(n=>n+1)}>More chats</button>}
    <button type="button" disabled={busy||unsaved} onClick={changeArchiveView}>{archived?'View recent chats':'View archived chats'}</button>
  </div>;
  function runCommand(command){
    setText('');
    setCommandIndex(0);setRevisionOf(null);
    if(command==='search')setHistoryOpen(true);
    if(command==='find')setFindOpen(true);
    if(command==='tools')setOptionsOpen(true);
    if(command==='attach')openFile();
    if(command==='temporary')setTemporary(true);
    if(command==='questions')setOutlineOpen(true);
  }
  const commands=[
    ['search','Search chats'], ['attach','Read a document'], ['tools','Answer settings'],
    ...(!chat&&!temporary&&!scope?[['temporary','Start temporary chat']]:[]),
    ...(chat?[['find','Find in chat']]:[]), ...(answerCount>2?[['questions','Jump to question']]:[])
  ].filter(([name])=>text.startsWith('/') && ('/'+name).startsWith(text.toLowerCase()));
  const empty=!chat?.messages?.length&&!pending;
  return <div className={'assistant-grid chat-layout '+(citation?'inspecting ':'')+(empty?'empty':'')}><section className="assistant research" aria-label="Legal research assistant">
    {methodSlot&&createPortal(<MethodPicker model={model} busy={busy} mode={compose?(fast?'fast':'ollama'):'notes'}
      change={mode=>{
        setFast(mode==='fast');setCompose(mode!=='notes');
        try{
          localStorage.setItem('samvidhan.fast',mode==='fast'?'on':'off');
          localStorage.setItem('samvidhan.compose',mode==='notes'?'off':'on');
        }catch{/* Tab only */}
      }}/>,methodSlot)}
    {chatSlot&&createPortal(<div className="chat-head">
      <button className="icon" aria-label="Chat history" title="Search chats (Ctrl+K)" onClick={()=>setHistoryOpen(true)}><History size={18}/></button>
      {!chat&&!scope&&<button className="icon temp-toggle" aria-label="Temporary chat" title="Temporary chat" disabled={busy} aria-pressed={temporary} onClick={()=>setTemporary(!temporary)}><MessageSquareDashed size={17}/><span>Temporary</span></button>}
      {bookmarks.length>0&&<button className="icon" title="Bookmarked answers" aria-label="Bookmarked answers" onClick={()=>setBookmarksOpen(true)}><Bookmark size={17}/><span className="bookmark-count">{bookmarks.length}</span></button>}
      {answerCount>2&&<button className="icon" aria-label="Jump to question" title="Jump to question" onClick={()=>setOutlineOpen(true)}><List size={18}/></button>}
      {chat&&<button className="icon" title="Find in chat"  aria-label="Find in chat" onClick={()=>findOpen?closeFind():setFindOpen(true)}><Search size={17}/></button>}

      {!empty&&<button className="icon" title="New conversation (Ctrl+Shift+O)"  aria-label="New conversation" disabled={busy||unsaved} onClick={()=>{setText('');setChat(null);navigate('/app/assistant');}}><SquarePen size={18}/></button>}
    </div>,chatSlot)}
    <h1 className={empty?'sr-only':'thread-title'}>{temporary?'Temporary chat':chat?.title || (scope?scopeName:'New chat')}</h1>
    {temporary&&<p className="chat-foot">This chat stays out of history. Each question is sent separately to the server. Leave or reload to clear it.</p>}
    {exportOpen&&chat&&<ExportPreview chat={chat} close={()=>setExportOpen(false)}/>}
    {temporary&&chat&&<div className="toolbar"><button onClick={()=>exportChat(chat)}>Download chat</button><button onClick={()=>setExportOpen(true)}>Print or save a PDF</button></div>}
    {bookmarksOpen&&<Dialog title="Bookmarked answers" close={()=>setBookmarksOpen(false)}>
      <div className="bookmark-list">{bookmarks.map(i=><button key={i} onClick={()=>jumpTo(i)}>
        {String(chat.messages[i-1]?.content||'Answer').slice(0,90)}
        <small>{String(chat.messages[i].content).slice(0,150)}</small>
      </button>)}</div>
    </Dialog>}
    {compare&&<Dialog title="Answer versions" close={()=>setCompare(null)}>
      {compare.map((index,i)=><section key={index} className="version">
        <h3>{i?'Later answer':'Earlier answer'}</h3>
        <strong>{String(chat.messages[index-1]?.content||'')}</strong>
        <p>{String(chat.messages[index]?.content||'')}</p>
        <button onClick={()=>jumpTo(index)}>Go to {i?'later':'earlier'} answer</button>
      </section>)}
    </Dialog>}
    {outlineOpen&&<Dialog title="Jump to question" close={()=>setOutlineOpen(false)}>
      <div className="question-list">{chat.messages.map((message,i)=>message.role==='user'&&
        <button key={i} onClick={()=>jumpTo(i)}>{message.content}</button>)}</div>
    </Dialog>}
    {historyOpen&&<Dialog title={scopeName+' chats'} close={()=>setHistoryOpen(false)}>{history}</Dialog>}
    {rail&&!historyOpen&&load==='ready'&&createPortal(history,rail)}
    {load === 'loading' && <p role="status">Opening conversations…</p>}
    {load === 'failed' && <button onClick={() => {setLoad('loading'); setError(''); setAttempt(x => x + 1);}}>Retry loading</button>}
    {load === 'ready' && <>
      {chat && !temporary && <details className="chat-tools"><summary>Chat actions</summary><div className="toolbar">
        <button disabled={busy||unsaved} onClick={()=>updateChat({pinned:!chat.pinned})}><Pin size={15}/>{chat.pinned?'Unpin chat':'Pin chat'}</button>
        {rename === null ? <button disabled={busy || unsaved} onClick={() => setRename(chat.title)}>Rename</button> :
          <form onSubmit={e => {e.preventDefault(); if (rename.trim()) updateChat({title: rename.trim()});}}>
            <label>Conversation title<input value={rename} required maxLength={256} onChange={e => setRename(e.target.value)} /></label>
            <button disabled={busy}>Save title</button><button type="button" onClick={() => setRename(null)}>Cancel</button>
          </form>}
        <button disabled={busy || unsaved} onClick={() => updateChat({archived: !chat.archived})}>{chat.archived ? 'Restore conversation' : 'Archive conversation'}</button>
        <button disabled={busy || unsaved} onClick={() => {
          if (window.confirm('Permanently delete this conversation?')) action('Deleting conversation…', async signal => {
            await api('/chats/' + encodeURIComponent(chat.id), {method: 'DELETE', signal}); drafts?.save(chat,''); navigate('/app/assistant', {replace: true});
          });
        }}>Delete conversation</button>
        <button onClick={() => exportChat(chat)}>Download chat</button>
        <button onClick={()=>setExportOpen(true)}>Print or save a PDF</button>
      </div></details>}
      {empty&&<div className="chat-welcome">
        <Court/>
        <h2>What can I help you with?</h2>
        <p>Explore Indian law, compare provisions or read a document.</p>
      </div>}
      {chat?.messages?.length>4&&<button className="jump-chat" onClick={()=>editor.current?.focus()} disabled={busy||unsaved||chat.archived}>Jump to composer</button>}
      {findOpen&&<div className="find-message" role="search" aria-label="Find in conversation">
        <input autoFocus type="search" aria-label="Find message" value={findText} onChange={e=>{setFindText(e.target.value);setPosition(0);}}
          onKeyDown={e=>{if(e.key==='Escape')closeFind();else if(e.key==='Enter'&&matches.length)setPosition((position+(e.shiftKey?-1:1)+matches.length)%matches.length);}}/>
        <span role="status">{matches.length?position+1:0} / {matches.length}</span>
        <button disabled={!matches.length} onClick={()=>setPosition((position+matches.length-1)%matches.length)}>Previous</button>
        <button disabled={!matches.length} onClick={()=>setPosition((position+1)%matches.length)}>Next</button>
        <button aria-label="Close search" onClick={closeFind}><X size={15}/></button>
      </div>}
      <div ref={transcript} className="transcript" role="log" aria-label="Conversation">{(chat?.messages || []).map((message, index) =>
        <article key={index} tabIndex={-1} data-match={target===index} className={message.role==='user'?'turn-question':'turn-answer'}><h2>{message.role === 'user' ? 'Your question' : statuses[message.status] || 'Research answer'}</h2>
          {message.composition==='selected' && <small>{message.reused?'Reused local source match':'Ollama selected the source'} · Publication notes</small>}
          {message.composition==='unchanged' && <small>Source note · No wording changes</small>}
          {message.composition==='abstained' && <small>Local model could not confirm relevance</small>}
          {message.composition==='generated' && <small>Local AI explanation · Automated source check</small>}
          {message.composition==='rejected' && <small>The draft failed a source check. Showing the source notes.</small>}
          {message.composition==='unavailable' && <small>Local generation unavailable. Showing the source notes.</small>}
          {message.model_status==='matched'  && <small>Matched by local AI · Check relevance</small>}
          {message.model_status==='fallback' && <small>Local AI unavailable · Source lookup only</small>}
          <AnswerText message={message} select={selectCitation}/>
          {message.role === 'user' ? <><button className="turn-control" title="Copy question" disabled={busy} onClick={()=>action('Copying question…', async()=>{
              await navigator.clipboard.writeText(message.content); setNotice('Question copied.');
            })}><Copy size={15}/><span className="sr-only">Copy question</span></button><button className="turn-control" title="Edit and resubmit" disabled={busy || unsaved || chat.archived} onClick={() => editQuestion(message.content,index+1)}><Pencil size={15}/><span className="sr-only">Edit and resubmit</span></button></> :
            <><LocalReader text={message.content}/><button className="turn-control" title="Copy answer" disabled={busy} onClick={() => action('Copying answer…', async () => {
              const links=(message.sources||[]).flatMap((source,i)=>{
                const url=officialUrl(source.source_url);
                return url ? ['['+(i+1)+'] '+[source.title,source.section,url].filter(Boolean).join(' · ')] : [];
              });
              await navigator.clipboard.writeText([message.content,...links].join('\n\n'));
              setNotice(links.length?'Answer and source links copied.':'Answer copied.');
            })}><Copy size={16}/><span className="sr-only">Copy answer</span></button>
            {(Array.isArray(message.sources) ? message.sources : []).filter(s=>s?.citation_id).map((source,i)=>
              <button key={source.citation_id} onClick={()=>selectCitation(source.citation_id)}>{i+1}. {source.section||source.title}</button>)}</>}
            {message.role==='assistant'&&Number.isInteger(message.previousAnswer)&&message.previousAnswer>=0&&message.previousAnswer<index&&chat.messages[message.previousAnswer]?.role==='assistant'&&
              <button onClick={()=>setCompare([message.previousAnswer,index])}>Compare versions</button>}
            {message.role==='assistant'&&!temporary&&!chat.archived&&<button className="turn-control" title="Bookmark answer" aria-pressed={message.bookmarked===true} disabled={busy||unsaved} onClick={()=>bookmark(index)}><Bookmark size={16} fill={message.bookmarked?'currentColor':'none'}/><span className="sr-only">{message.bookmarked?'Remove bookmark':'Bookmark answer'}</span></button>}
            {message.role==='assistant'&&!temporary&&!chat.archived&&<span className="ratings" role="group" aria-label="Private rating">
              {['helpful','unhelpful'].map(value=><button key={value} type="button" aria-label={value==='helpful'?'Helpful':'Not helpful'}
                title="Save this rating privately in the chat" aria-pressed={message.rating===value} disabled={busy||unsaved} onClick={()=>rate(index,value)}>
                {value==='helpful'?<ThumbsUp size={14}/>:<ThumbsDown size={14}/>}</button>)}
            </span>}
            {message.role==='assistant'&&!temporary&&!chat.archived&&
              <button disabled={busy||unsaved||Boolean(text)} className="turn-control" title="Branch from here" onClick={()=>branch(index)}><GitBranch size={16}/><span className="sr-only">Branch from here</span></button>}
            {message.role==='assistant' && index===chat.messages.length-1 && chat.messages[index-1]?.role==='user' && !chat.archived &&
              <button className="turn-control" title="Ask again" disabled={busy || unsaved || Boolean(text)} onClick={e=>submit(e,chat.messages[index-1].content,index)}><RotateCcw size={16}/><span className="sr-only">Ask again</span></button>}
          {message.role==='assistant' && index===chat.messages.length-1 && !chat.archived && message.suggestions?.length>0 &&
            <div className="followups" aria-label="Follow-up questions">{message.suggestions.map(({label,query})=>
              <button key={query} disabled={busy || unsaved || Boolean(text)} onClick={e=>submit(e,query)}>{label}<ArrowUpRight size={15}/></button>)}</div>}
        </article>)}</div>
      {pending && <div ref={currentTurn} className="transcript current-turn">
        <article className="turn-question"><h2>Your question</h2><p>{pending}</p></article>
        <article className="turn-answer" aria-busy="true">
          <Progress stage={stage}/>
          {sourcePreview&&!preview&&<div className="source-preview">
            <strong>Source notes · Relevance check pending</strong>
            <AnswerText message={sourcePreview} select={selectCitation}/>
          </div>}
          {preview && <p>{preview}</p>}

        </article>
      </div>}
      {!chat?.archived && <form className="card composer" onSubmit={submit}>
        {answerCount>2&&!pending&&<ToLatest transcript={transcript} count={answerCount}/>}
        {revisionOf!==null&&<div className="revision-line">Editing a question · Earlier answers will be kept
          <button type="button" disabled={busy} onClick={()=>{setText('');setRevisionOf(null);}}>Cancel edit</button>
        </div>}
        {commands.length>0&&<span role="status" className="sr-only">{commands[commandIndex%commands.length][1]}. Use arrow keys to choose, or Escape to close.</span>}
        {commands.length>0&&<div className="quick-actions" role="group" aria-label="Chat commands">
          {commands.map(([command,label],i)=><button key={command} className={i===commandIndex%commands.length?'highlighted':''} type="button" disabled={busy||unsaved}
            onClick={()=>runCommand(command)}><kbd>/{command}</kbd> {label}</button>)}
        </div>}
        <label className="chat-input"><span className="sr-only">Research question</span><textarea ref={editor} rows={2} required value={text} maxLength={4000} disabled={busy || unsaved}
          placeholder="Ask a legal question…" onChange={e => {setText(e.target.value);setCommandIndex(0);}}
          onKeyDown={e => {
            if(commands.length && !e.nativeEvent.isComposing && ['ArrowDown','ArrowUp'].includes(e.key)){
              e.preventDefault();
              setCommandIndex(i=>(i+(e.key==='ArrowUp'?-1:1)+commands.length)%commands.length);
              return;
            }
            if(e.key==='Escape' && commands.length){e.preventDefault();setText('');return;}
            if (enterSends && e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
              e.preventDefault(); e.currentTarget.form.requestSubmit();
            }
          }} /></label>
        <div className="composer-bar">
          <button type="button" title="Open private document reader" aria-label="Open private document reader" onClick={openFile}><Paperclip size={17}/></button>
          <button type="button" aria-expanded={optionsOpen} onClick={()=>setOptionsOpen(!optionsOpen)}><SlidersHorizontal size={17}/>Tools</button>
          {language!=='auto'&&<small>{({hi:'Hindi + English',hinglish:'Hinglish + English',en:'English'})[language]}</small>}
                    <Dictate key={language} disabled={busy||unsaved} language={language}
            onText={words=>setText(old=>(old+' '+words).trim().slice(0,4000))}/>

          {!pending&&!text&&<button type="button" className="slash-open" title="Chat commands" aria-label="Chat commands" onClick={()=>{setText('/');editor.current?.focus();}}>/</button>}
          {pending?<button key="stop" className="send" type="button" aria-label="Stop generating" onClick={event=>{
            event.preventDefault();
            active.current?.abort();
          }}><Square size={15} fill="currentColor"/></button>:
          <button key="send" type="submit" className="send" aria-label={commands.length?'Run command':'Send question'} title={commands.length?'Run command':'Send question'} disabled={busy||unsaved||!text.trim()}><ArrowUp size={20}/></button>}
        </div>
        {optionsOpen&&<div className="chat-options">        <div className="toolbar">
          <label>Answer style<select value={style} disabled={busy} onChange={e=>setStyle(e.target.value)}>
            <option value="simple">Simple</option><option value="detailed">Detailed with source</option>
            <option value="student">Student</option><option value="advocate">Advocate</option>
          </select></label>
          <label>Language<select value={language} disabled={busy} onChange={e=>{
            setLanguage(e.target.value);
            try { localStorage.setItem('samvidhan.answerLanguage',e.target.value); } catch { /* Session only */ }
          }}>
            <option value="auto">Automatic</option><option value="en">English</option>
            <option value="hi">Hindi + English</option><option value="hinglish">Hinglish + English</option>
          </select></label>
          <small>{model?.available && compose ? 'Local AI · ' + model.model : 'Source lookup'}</small>
        </div>

          <div className="toolbar"><label>Act<select value={act} onChange={e => setAct(e.target.value)}>
            <option value="">All available Acts</option>
            {acts.map(item => <option key={item.act_id} value={item.act_id}>{item.title}</option>)}</select></label>
            <label>Jurisdiction<input maxLength={128} value={jurisdiction} onChange={e => setJurisdiction(e.target.value)} /></label>
            <label>As-of date<input type="date" value={asOf} onChange={e => setAsOf(e.target.value)} /></label></div>
          <label><input type="checkbox" checked={enterSends} onChange={e => {
            setEnterSends(e.target.checked);
            try { localStorage.setItem('samvidhan.enterSend', String(e.target.checked)); }
            catch { /* Browser preferences may be disabled. */ }
          }} />Enter sends. Shift+Enter starts a new line.</label>
        </div>}
      </form>}
      {empty&&<Starters disabled={busy} onChoose={editQuestion}/>}
      <DocumentLookup panelRef={filePanel} available={model?.available}/>
      <div className="chat-foot">Leave out personal details. Verify cited sources before relying on an answer.</div>
      {unsaved && !stage && <p>This answer is available in this tab. {conflict ?
        <button onClick={() => {
          if (window.confirm('Reload the server conversation and discard this unsaved answer? Download the chat first to keep a copy.')) {
            setError(''); setLoad('loading'); setAttempt(x => x + 1);
          }
        }}>Reload saved conversation</button> :
        <button onClick={() => action('Saving conversation…', signal => persist(chat, signal))}>Retry save</button>}</p>}
    </>}
    {error && <p role="alert">{error}</p>}
    {!pending && (stage || notice) && <p role="status">{stage || notice}</p>}
  </section>{citation&&<aside className="evidence-panel"><button className="icon" aria-label="Close citation" onClick={()=>setCitation(null)}><X size={17}/></button><Evidence key={citation} id={citation}/></aside>}
  {sheet&&<Dialog title="Source details" close={()=>setSheet(false)}><Evidence key={citation} id={citation}/></Dialog>}</div>;
}

export default function Assistant(props) {
  return <ScopedAssistant key={JSON.stringify([props.matterId, props.chatId])} {...props} />;
}
