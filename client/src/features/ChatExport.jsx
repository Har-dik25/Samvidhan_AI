import {useState} from 'react';
import {createPortal} from 'react-dom';
import {Dialog} from '../ui';

import {downloadMemo,renderMemo} from './chatMemo';

export function ExportPreview({chat,close}){
  const [scope,setScope]=useState('all');
  const content=renderMemo(chat,scope);
  const hasSaved=chat.messages.some(m=>m.role==='assistant'&&m.bookmarked);
  return <Dialog title="Print or save a PDF" close={close}>
    <p>Check the preview for identifying details. A downloaded or printed copy leaves the workspace.</p>
    {hasSaved&&<label>Include<select aria-label="Include" value={scope} onChange={e=>setScope(e.target.value)}>
      <option value="all">Full conversation</option>
      <option value="saved">Bookmarked answers and their questions</option>
    </select></label>}
    <div className="toolbar">
      <button onClick={()=>window.print()}>Print / Save PDF</button>
      <button onClick={()=>downloadMemo(content)}>Download preview</button>
    </div>
    <pre className="memo-content">{content}</pre>
    {createPortal(<section aria-hidden="true" className="print-memo"><pre>{content}</pre></section>,document.body)}
  </Dialog>;
}
