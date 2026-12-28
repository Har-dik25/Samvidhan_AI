export function renderMemo(chat,scope){
  const lines=['Research memo · Draft for human review',''];
  if(scope==='all')lines.unshift(chat.title,'');
  const seen=new Set();
  chat.messages.forEach((m,index)=>{
    if(m.role!=='assistant'||(scope==='saved'&&!m.bookmarked))return;
    const question=chat.messages[index-1];
    if(question?.role==='user')lines.push('Question',String(question.content||''),'');
    lines.push('Answer',String(m.content||''),'');
    (Array.isArray(m.sources)?m.sources:[]).forEach((source,i)=>{
      const key=source.citation_id;
      if(!key)return;
      lines.push('['+(i+1)+'] '+[source.title,source.section,source.locator].filter(Boolean).join(' · '),
        source.source_url||'');
      if(!seen.has(key)){
        lines.push('Version '+(source.version_id||'unavailable'));
        seen.add(key);
      }
    });
    lines.push('');
  });
  return lines.join('\n');
}

export function downloadMemo(content) {
  const url=URL.createObjectURL(new Blob([content],{type:'text/plain;charset=utf-8'}));
  const anchor=document.createElement('a');
  anchor.href=url;
  anchor.download='research-memo.txt';
  anchor.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}

export function exportChat(chat){
  downloadMemo(renderMemo(chat,'all'));
}

