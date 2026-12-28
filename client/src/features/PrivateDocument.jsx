import { useEffect, useRef, useState } from 'react';
import { api } from '../api';
import { extractDocument } from './documentText';

function shortlist(blocks, question) {
  const tokens=[...new Set(question.toLowerCase().match(/[\p{L}\p{M}\d]{3,}/gu)||[])]
    .filter(t=>!['what','where','which','the','this','does','when','are','can','how','about','for','and'].includes(t));
  return blocks.map((b,index)=>({index,score:tokens.filter(t=>b.text.toLowerCase().includes(t)).length}))
    .sort((a,b)=>b.score-a.score).slice(0,5).map(item=>blocks[item.index]);
}

export function DocumentLookup({available,panelRef}) {
  const [doc,setDoc]=useState(null),[query,setQuery]=useState(''),[question,setQuestion]=useState('');
  const [lang,setLang]=useState('eng'),[answer,setAnswer]=useState(null);
  const [stage,setStage]=useState(''),[error,setError]=useState('');
  const input=useRef(null), active=useRef(null);
  useEffect(()=>()=>active.current?.abort(),[]);
  function stop(){
    active.current?.abort(); active.current=null; setStage('');
  }
  function clear(){
    stop(); setDoc(null); setQuery(''); setQuestion(''); setAnswer(null); setError('');
    input.current.value='';
  }
  async function load(file){
    clear();
    if (!file) return;
    const c=new AbortController();
    active.current=c; setStage('Opening file…');
    try {
      const data=await extractDocument(file,lang,c.signal,m=>{if(!c.signal.aborted)setStage(m);});
      if(!c.signal.aborted)setDoc({...data,name:file.name});
    } catch(e) {
      if(!c.signal.aborted)setError(e.message || 'File could not be read. Try another copy.');
    } finally {if(active.current===c)stop();}
  }
  const blocks=doc?.excerpts||[];
  const matches=query.trim()?blocks.filter(b=>b.text.toLowerCase().includes(query.trim().toLowerCase())):blocks;
  const candidates=question.trim()?shortlist(blocks,question):[];
  async function ask(){
    const c=new AbortController();active.current=c;setStage('Checking the selected passages…');setError('');setAnswer(null);
    try{
      const reply=await api('/assistant/document',{method:'POST',signal:c.signal,
        data:{question,passages:candidates.map(b=>b.text)}});
      if(!c.signal.aborted)setAnswer(reply.choice?candidates[reply.choice-1]:false);
    }catch(e){if(!c.signal.aborted)setError(e.message);}
    finally{if(active.current===c)stop();}
  }
  return <details ref={panelRef} className="card" onDragOver={e=>e.preventDefault()} onDrop={e=>{
    e.preventDefault(); e.currentTarget.open=true; if(!stage)load(e.dataTransfer.files[0]);
  }}>
    <summary>Read a private document</summary>
    <p>Drop or choose a PDF, DOCX, PNG, JPEG, TXT or Markdown file. Up to 8 MB and 40 PDF pages. Extraction runs here in your browser.</p>
    <div className="toolbar"><label>Scan language<select disabled={!!stage} value={lang} onChange={e=>setLang(e.target.value)}>
      <option value="eng">English</option><option value="hin">Hindi</option></select></label>
      <label>Choose a document<input ref={input} type="file" accept=".pdf,.docx,.png,.jpg,.jpeg,.txt,.md" disabled={!!stage} onChange={e=>load(e.target.files[0])}/></label></div>
    {stage&&<p role="status">{stage} <button type="button" onClick={stop}>Cancel</button></p>}
    {error&&<p role="alert">{error}</p>}
    {doc&&<>
      <p><strong>{doc.name}</strong> · {blocks.length} passages <button onClick={clear}>Clear document</button></p>
      {doc.scanned&&<p role="alert">OCR can misread names, numbers and dates. Check against the original. {doc.empty>0&&doc.empty+' scans had no readable text.'}</p>}
      <label>Find exact words<input type="search" value={query} onChange={e=>setQuery(e.target.value)}/></label>
      <p role="status">{matches.length} passages{matches.length>5?' · Showing the first five':''}</p>
      {matches.slice(0,5).map(b=><blockquote key={b.label} style={{overflowWrap:'anywhere'}}><strong>{b.label}</strong><p>{b.text}</p></blockquote>)}
      {available&&<><label>Ask about this file<input maxLength={500} disabled={!!stage} value={question}
        onChange={e=>{setQuestion(e.target.value);setAnswer(null);}}/></label>
        {candidates.length>0&&<>
          <p>Only the question and these {candidates.length} passages go to the workspace server and its Ollama service when you click Send. They are excluded from chat history.</p>
          {candidates.map(b=><details key={b.label}><summary>{b.label}</summary><p style={{overflowWrap:'anywhere'}}>{b.text}</p></details>)}
          <button type="button" disabled={!!stage} onClick={ask}>Send passages to Ollama</button>
          {answer===false&&<p role="status">No supporting passage found in this selection.</p>}
          {answer&&<blockquote style={{overflowWrap:'anywhere'}}><strong>Possible answer · {answer.label}</strong><p>{answer.text}</p></blockquote>}
        </>}
      </>}
    </>}
  </details>;
}
