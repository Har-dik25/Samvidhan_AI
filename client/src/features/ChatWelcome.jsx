import {useState} from 'react';
import {BookOpen, FileSignature, Landmark, RefreshCw, ShieldCheck, ScrollText, BriefcaseBusiness, Scale, HandCoins, Users} from 'lucide-react';

const groups = [
  [[Landmark,'Rights','Explain Article 21'],[FileSignature,'Contracts','What makes a contract valid?'],[ScrollText,'Information','How do I file an RTI?']],
  [[ShieldCheck,'Consumer rights','Consumer complaint deadline'],[Scale,'Legal aid','Who can get free legal aid?'],[Users,'Business','What is a partnership at will?']],
  [[BookOpen,'Evidence','What is primary evidence?'],[HandCoins,'Property','Compare TPA 122 and 123'],[BriefcaseBusiness,'Arbitration','What is an arbitration agreement?']]
];

export function Starters({onChoose,disabled}){
  const [page,setPage]=useState(0);
  return <section className="prompt-deck" aria-label="Suggested questions">
    <div className="deck-heading">
      <button type="button" onClick={()=>setPage(v=>(v+1)%groups.length)}><RefreshCw size={14}/>More ideas</button>
    </div>
    <div className="prompt-row" aria-live="polite" aria-atomic="true">
      {groups[page].map(([Icon,topic,question])=><button type="button" key={question} disabled={disabled}
        aria-label={question} title={topic} onClick={()=>onChoose(question)}>
        <Icon size={17}/>{question}
      </button>)}
    </div>
  </section>;
}

function Wing(){
  return <g>
    <path d="M88 95V68h87v27M84 68h91v-4H84zM94 64V53h73v11M91 53h77M91 50h77"/>
    {Array.from({length:9},(_,i)=><path key={i} transform={'translate('+(94+i*9)+' 0)'} d="M0 95V75q2.5-5 5 0v20M3 56v5"/>)}
    <path d="M108 50v-5h20v5m-19-5q0-10 9-11 9 1 9 11m-9-11v-5M78 98h88m-71-7h68"/>
    <path d="M79 97V73m0 12-8-8m8 4 6-7M49 98V83m0 8-5-5" />
    <path fill="currentColor" opacity=".2" d="M87 92Q64 96 59 87Q39 96 32 85Q33 73 47 74Q53 61 65 69Q79 52 91 69Q102 83 87 92Z"/>
    <path d="M18 98h58M29 89q-3-13 12-13 9-15 21-5 6-12 17-9 16 4 14 21M8 101h33"/>
  </g>;
}

export function Court(){
  return <svg viewBox="0 0 420 108" className="court-art" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.45" strokeLinecap="round" strokeLinejoin="round">
    <circle cx="210" cy="65" r="58" stroke="none" fill="#eabe77" opacity=".31"/>
    <path d="M62 47h34m-20-5h26m200-11h41m-26 5h43M126 20q6-1 10 4 4-7 11-6m125 6q5-1 8 3 4-6 10-5"/>
    <Wing/><g transform="translate(420 0) scale(-1 1)"><Wing/></g>
    <path d="M210 4v9m-5 1h10l3 5h-16zM179 46q2-22 31-27 29 5 31 27M191 46q1-20 19-27 18 7 19 27M203 46q0-18 7-27 7 9 7 27"/>
    <path d="M174 46h72v4h-72zM180 50v11m60-11v11m-76 0h92l-4 5h-84zM170 66v29h80V66"/>
    {Array.from({length:10},(_,i)=><path key={i} d={'M'+(183+i*6)+' 53v5'}/>)}
    {[174,184,194,221,231,241].map(x=><path key={x} transform={'translate('+x+' 0)'} d="M0 67h5v3H0zm1 3v22h3V70m-4 22h5v3H0z"/>)}
    <path d="M202 95V81a8 8 0 0 1 16 0v14m-8-21v21M164 95h92v3h-92zM159 98h102v3H159zM55 101h310M125 105h170"/>
  </svg>;
}
