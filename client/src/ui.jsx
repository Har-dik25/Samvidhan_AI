import { useEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
import { Scale, X, AlertCircle } from 'lucide-react';

export function Brand({ to = '/app' }) {
  return <Link to={to} className="brand" aria-label="Samvidhan AI home"><span className="brand-mark"><Scale size={24}/></span><span>Samvidhan <b>AI</b></span></Link>;
}
export function ErrorState({message, retry}) {
  return <div className="error-box" role="alert"><AlertCircle size={18}/><span>{message}</span>{retry && <button onClick={retry}>Retry</button>}</div>;
}
export function Dialog({title,children,close}) {
  const ref = useRef(null);
  useEffect(() => {
    const dialog = ref.current;
    const opener = document.activeElement;
    dialog.showModal();
    return () => {dialog.close(); opener?.focus();};
  }, []);
  return <dialog ref={ref} aria-label={title} onCancel={e=>{e.preventDefault();close();}}>
    <div className="dialog-heading"><h2>{title}</h2><button aria-label="Close dialog" onClick={close}><X size={18}/></button></div>{children}</dialog>;
}
