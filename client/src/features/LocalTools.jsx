import { useEffect, useRef, useState } from 'react';

export function LocalReader({text}) {
  const locale=/[\u0900-\u097f]/.test(text)?'hi':'en';
  const [voice, setVoice] = useState(null);
  const [reading, setReading] = useState(false);
  useEffect(() => {
    const speech = window.speechSynthesis;
    if (!speech) return;
    function refresh() {
      setVoice(speech.getVoices().find(v=>v.localService && v.lang.startsWith(locale)) || null);
    }
    refresh();
    speech.addEventListener('voiceschanged', refresh);
    return () => {
      speech.removeEventListener('voiceschanged', refresh);
      speech.cancel();
    };
  }, [locale]);
  if (!voice) return null;
  return <button onClick={()=>{
    const speech = window.speechSynthesis;
    speech.cancel();
    if (reading) {setReading(false); return;}
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.voice = voice;
    utterance.onend = utterance.onerror = () => setReading(false);
    setReading(true);
    speech.speak(utterance);
  }}>{reading ? 'Stop reading' : 'Read aloud'}</button>;
}


export function Dictate({onText,language,disabled}) {
  const [recording,setRecording]=useState(false);
  const [ready,setReady]=useState(false);
  const [error,setError]=useState('');
  const recognizer=useRef(null);
  const Recognition=window.SpeechRecognition || window.webkitSpeechRecognition;
  const lang=language==='hi'?'hi-IN':'en-IN';
  useEffect(()=>{
    if(!Recognition?.available || !('processLocally' in Recognition.prototype)) return;
    let alive=true;
    Recognition.available({langs:[lang],processLocally:true}).then(status=>{
      if(alive)setReady(status==='available');
    }).catch(()=>{if(alive)setReady(false);});
    return ()=>{
      alive=false;
      const r=recognizer.current;
      if(r){ r.onresult=r.onend=r.onerror=null; r.abort(); recognizer.current=null; }
    };
  },[lang, Recognition]);
  if (!ready) return null;
  function toggle(){
    if(recording){recognizer.current?.stop();return;}
    setError('');
    try{
      const r=new Recognition();
      r.lang=lang; r.processLocally=true;
      if(r.processLocally!==true)throw Error();
      r.continuous=false;r.interimResults=false;
      r.onresult=e=>{if(e.results[0]?.isFinal)onText(e.results[0][0].transcript);};
      r.onerror=()=>setError('Could not transcribe locally. Check your microphone and language pack.');
      r.onend=()=>{setRecording(false);recognizer.current=null;};
      recognizer.current=r;r.start();setRecording(true);
    }catch{setRecording(false);setError('On-device dictation is unavailable.');}
  }
  return <><button type="button" disabled={disabled&&!recording} onClick={toggle}>
    {recording?'Stop recording':'Dictate on device'}</button>
    {recording&&<span role="status">Recording on device. Review the transcript before sending.</span>}
    {error&&<span role="alert">{error}</span>}</>;
}