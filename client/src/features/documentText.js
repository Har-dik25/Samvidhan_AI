const tools = location.origin + '/document-tools/';
const limit = 600000;
const decode = bytes => new TextDecoder('utf-8',{fatal:true}).decode(bytes);

async function word(bytes) {
  const {unzipSync} = await import('fflate');
  const files = unzipSync(bytes, {filter:entry => entry.name === 'word/document.xml' && entry.originalSize <= 4000000});
  const data = files['word/document.xml'];
  if (!data || data.length > 4000000) throw Error('This Word document is too large or has no body.');
  const xml = decode(data);
  if (/<!DOCTYPE|<!ENTITY/i.test(xml)) throw Error('Unsupported Word markup.');
  const doc = new DOMParser().parseFromString(xml,'application/xml');
  if (doc.querySelector('parsererror')) throw Error('Unreadable Word document.');
  const ns = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main';
  return Array.from(doc.getElementsByTagNameNS(ns,'p'), (paragraph,index) => ({
    label:'Paragraph '+(index+1),
    text:Array.from(paragraph.getElementsByTagNameNS(ns,'t'), n=>n.textContent).join('')
  }));
}

export async function extractDocument(file, lang, signal, progress) {
  if (!file || file.size > 8*1024*1024 || !file.size) throw Error('Choose a non-empty file up to 8 MB.');
  const bytes = new Uint8Array(await file.arrayBuffer());
  signal.throwIfAborted();
  const type = file.name.split('.').pop().toLowerCase();
  let worker, task;
  const dispose = () => { worker?.terminate(); task?.destroy(); worker=null; task=null; };
  signal.addEventListener('abort', dispose, {once:true});
  async function scan(canvas, label) {
    progress('Reading '+label+' with OCR…');
    if (!worker) {
      const {createWorker} = await import('tesseract.js');
      signal.throwIfAborted();
      worker = await createWorker(lang,1,{
        workerPath:tools+'worker.min.js', workerBlobURL:false, cacheMethod:'none',
        corePath:tools+'tesseract-core-lstm.wasm.js', langPath:tools,
        logger:m=>{if (!signal.aborted && m.status==='recognizing text') progress(label+' · OCR '+Math.round(m.progress*100)+'%');}
      });
    }
    signal.throwIfAborted();
    const {data} = await worker.recognize(canvas);
    return {label,text:data.text,ocr:true};
  }
  try {
    let blocks=[];
    if (['txt','md'].includes(type)) {
      const text=decode(bytes);
      if (text.includes('\u0000') || text.length>limit) throw Error('Choose a shorter UTF-8 text file.');
      blocks=text.split(/\r?\n/).map((line,i)=>({label:'Line '+(i+1),text:line}));
    } else if (type==='docx') blocks=await word(bytes);
    else if (['jpg','jpeg','png'].includes(type)) {
      if (!(bytes[0]===137 && bytes[1]===80 || bytes[0]===255 && bytes[1]===216)) throw Error('Choose a PNG or JPEG image.');
      const image=await createImageBitmap(file);
      try {
        if (image.width*image.height>12000000) throw Error('Image exceeds 12 megapixels.');
        const canvas=document.createElement('canvas');
        canvas.width=image.width; canvas.height=image.height;
        canvas.getContext('2d').drawImage(image,0,0);
        blocks=[await scan(canvas,'Image 1')];
      } finally {image.close();}
    } else if (type==='pdf') {
      const pdf=await import('pdfjs-dist');
      pdf.GlobalWorkerOptions.workerSrc=tools+'pdf.worker.min.mjs';
      signal.throwIfAborted();
      task=pdf.getDocument({data:bytes,isEvalSupported:false,useWasm:false,enableXfa:false,maxImageSize:12000000});
      const doc=await task.promise;
      if(doc.numPages>40) throw Error('Split this PDF into files of up to 40 pages.');
      let total=0;
      for(let n=1;n<=doc.numPages;n++){
        signal.throwIfAborted();
        progress('Reading page '+n+' of '+doc.numPages+'…');
        const page=await doc.getPage(n);
        const content=await page.getTextContent();
        const text=content.items.map(item=>item.str||'').join(' ').trim();
        const label='Page '+n;
        if(text) blocks.push({label,text});
        else {
          const base=page.getViewport({scale:1});
          const viewport=page.getViewport({scale:Math.min(2,2200/Math.max(base.width,base.height))});
          const canvas=document.createElement('canvas');
          canvas.width=Math.ceil(viewport.width);canvas.height=Math.ceil(viewport.height);
          await page.render({canvas,canvasContext:canvas.getContext('2d'),viewport}).promise;
          blocks.push(await scan(canvas,label));
        }
        page.cleanup();
        total+=blocks.at(-1).text.length;
        if(total>limit) throw Error('Document exceeds 600,000 characters.');
      }
    } else throw Error('Unsupported file format.');
    signal.throwIfAborted();
    if (blocks.length>20000 || blocks.reduce((n,b)=>n+b.text.length,0)>limit) throw Error('Split this document into smaller files.');
    const excerpts=blocks.flatMap(b=>{
      const parts=[];
      for(let start=0;start<b.text.length;start+=700) {
        const text=b.text.slice(start,start+700);
        if(text.trim()) parts.push({...b,text,label:b.label+(b.text.length>700?' · characters '+(start+1)+'–'+(start+text.length):'')});
      }
      return parts;
    });
    if(!excerpts.length) throw Error('No readable text found. Check the file or OCR language.');
    return {excerpts,scanned:blocks.some(b=>b.ocr),empty:blocks.filter(b=>!b.text.trim()&&b.ocr).length};
  } finally {signal.removeEventListener('abort',dispose);dispose();}
}
