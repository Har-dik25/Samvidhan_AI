import {officialUrl} from '../officialUrl';
import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import useResource from '../useResource';
import { api } from '../api';

const readerPath = (id) => '/app/sources/' + encodeURIComponent(id);
const actPath = (id) => '/app/library/' + encodeURIComponent(id);
const countLabel = (n, word) => n + ' ' + word + (n === 1 ? '' : 's');

function Notice({ resource, name }) {
  if (resource.loading) return <p role="status">Loading {name}…</p>;
  if (!resource.error) return null;
  return <div role="alert"><p>{resource.errorStatus === 404 ? 'This record is unavailable.' : resource.error}</p>
    <button type="button" onClick={resource.reload}>Try again</button></div>;
}

function SourceCard({ source }) {
  return <article className="result-card">
    <h3><Link to={readerPath(source.citation_id)}>{source.title} · {source.section}</Link></h3>
    <p className="muted">{[source.jurisdiction, source.locator, source.effective_from && 'Effective from ' + source.effective_from].filter(Boolean).join(' · ')}</p>
    <p>{source.text?.length > 300 ? source.text.slice(0, 300) + '…' : source.text}</p>
  </article>;
}

function Pager({ offset, limit, total, move }) {
  if (total <= limit) return null;
  return <nav aria-label="Result pages" className="pagination">
    <button disabled={!offset} onClick={() => move(Math.max(0, offset - limit))}>Previous</button>
    <span>{offset + 1}–{Math.min(total, offset + limit)} of {total}</span>
    <button disabled={offset + limit >= total} onClick={() => move(offset + limit)}>Next</button>
  </nav>;
}

export function Library() {
  const resource = useResource('/library');
  const [filter, setFilter] = useState('');
  const acts = resource.data?.acts || [];
  const visible = acts.filter(a => a.title.toLowerCase().includes(filter.trim().toLowerCase()));
  return <section className="research-page"><div className="page-heading"><h1>Statute library</h1></div>
    <p>Browse legislation and judgments. Check the edition and court order before relying on a passage.</p>
    <Notice resource={resource} name="statute library" />
    {resource.data && <><label>Find an Act<input type="search" value={filter} onChange={e => setFilter(e.target.value)} /></label>
      <div className="result-list">{visible.map(act => <article className="result-card" key={act.act_id}>
        <h2><Link to={actPath(act.act_id)}>{act.title}</Link></h2>
        <p>{act.type==='judgment'?'Judgment':'Statute'} · {countLabel(act.passage_count, 'passage')} · {countLabel(act.versions.length, 'version')}</p>
      </article>)}</div>
      {!visible.length && <p className="empty-state">{acts.length ? 'No Act matches this title.' : 'No Acts have available passages in this library yet.'}</p>}
    </>}
  </section>;
}

function ActContents({ act }) {
  const [version, setVersion] = useState('');
  const [find, setFind] = useState('');
  const [offset, setOffset] = useState(0);
  const selected = act.sources.filter(s => (!version || s.version_id === version) &&
    (s.section + ' ' + s.text).toLowerCase().includes(find.trim().toLowerCase()));
  return <><h1>{act.title}</h1>
    <div className="filter-row"><label>Version<select value={version} onChange={e => { setVersion(e.target.value); setOffset(0); }}>
      <option value="">All recorded versions</option>{act.versions.map(v => {
        const passage = act.sources.find(s => s.version_id === v);
        return <option key={v} value={v}>{passage?.effective_from || passage?.edition || 'Undated'} · {v.slice(0, 12)}</option>;
      })}</select></label>
      <label>Find a section or phrase<input type="search" value={find} onChange={e => { setFind(e.target.value); setOffset(0); }} /></label></div>
    <h2>{act.type==='judgment'?'Court order':'Statutory excerpts'}</h2>
    {selected.length ? <><p>{countLabel(selected.length, 'passage')}</p><div className="result-list">
      {selected.slice(offset, offset + 20).map(s => <SourceCard key={s.citation_id} source={s} />)}</div>
      <Pager offset={offset} limit={20} total={selected.length} move={setOffset} /></> :
      <p className="empty-state">No provisions match these filters.</p>}
  </>;
}

export function ActReader() {
  const { actId } = useParams();
  const resource = useResource('/library/' + encodeURIComponent(actId));
  return <section className="research-page"><Link to="/app/library">Statute library</Link>
    <Notice resource={resource} name="Act" />
    {resource.data && <ActContents key={actId} act={resource.data} />}</section>;
}

const blankSearch = { sort:'relevance', query: '', section: '', act_id: '', jurisdiction: '', category: '', as_of_date: '' };
const labels = { query: 'Search terms', section: 'Provision', act_id: 'Act', jurisdiction: 'Jurisdiction', category: 'Category', as_of_date: 'Applicable date' };

export function Search() {
  const library = useResource('/library');
  const [draft, setDraft] = useState(blankSearch);
  const [submitted, setSubmitted] = useState(null);
  const results = useResource(submitted ? '/research/search' : null, submitted);
  function update(key, value) { setDraft(current => ({ ...current, [key]: value })); }
  function search(e) {
    e.preventDefault();
    const terms = Object.fromEntries(Object.entries(draft).map(([k,v]) => [k, v.trim()]).filter(([,v]) => v));
    setSubmitted({ ...terms, offset: 0, limit: 20 });
  }
  const active = Object.entries(submitted || {}).filter(([k]) => k in labels);
  return <section className="research-page"><h1>Legal research</h1>
    <form onSubmit={search}><label>Search terms<input type="search" maxLength={500} value={draft.query}
      placeholder="Search published legal text" onChange={e => update('query', e.target.value)} /></label>
      <div className="filter-row"><label>Act<select aria-label="Act" value={draft.act_id} onChange={e => update('act_id', e.target.value)}>
        <option value="">All legal sources</option>{library.data?.acts.map(a => <option key={a.act_id} value={a.act_id}>{a.title}</option>)}</select></label>
        <label>Provision<input value={draft.section} maxLength={128} placeholder="Section or article" onChange={e => update('section', e.target.value)} /></label>
        <label>Applicable date<input type="date" value={draft.as_of_date} onChange={e => update('as_of_date', e.target.value)} /></label>
        <label>Jurisdiction<input value={draft.jurisdiction} maxLength={128} onChange={e => update('jurisdiction', e.target.value)} /></label>
        <label>Order by<select value={draft.sort} onChange={e=>update('sort',e.target.value)}><option value="relevance">Relevance</option><option value="title">Act title</option><option value="effective_from_desc">Newest effective date</option></select></label><label>Category<input value={draft.category} maxLength={128} onChange={e => update('category', e.target.value)} /></label>
      </div>
      <div className="page-actions"><button className="primary">Search</button>
        <button type="button" onClick={() => { setDraft(blankSearch); setSubmitted(null); }}>Clear all</button></div>
    </form>
    {library.error && <Notice resource={library} name="available Acts" />}
    {submitted && <><h2>Results</h2>{active.length > 0 && <ul className="filter-chips" aria-label="Applied filters">
      {active.map(([key, value]) => <li key={key}>{labels[key]} · {key === 'act_id' ? library.data?.acts.find(a => a.act_id === value)?.title || value : value}</li>)}</ul>}
      <Notice resource={results} name="results" />{results.data && <>
        <p role="status">{results.data.total ? countLabel(results.data.total, 'passage') : 'No passages match this search. Coverage is limited to the available editions.'}</p>
        <div className="result-list">{results.data.sources.map(s => <SourceCard key={s.citation_id} source={s} />)}</div>
        <Pager offset={submitted.offset} limit={submitted.limit} total={results.data.total} move={offset => setSubmitted({ ...submitted, offset })} />
      </>}</>}
  </section>;
}

function Highlight({ text, find }) {
  const query = find.trim();
  if (!query) return text;
  const pattern = query.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const parts = text.split(new RegExp('(' + pattern + ')', 'gi'));
  return parts.map((part, index) => index % 2 ? <mark key={index}>{part}</mark> : part);
}

function Correction({ citationId }) {
  const [category, setCategory] = useState('incorrect_citation');
  const [comment, setComment] = useState('');
  const [consent, setConsent] = useState(false);
  const [status, setStatus] = useState('');
  const [error, setError] = useState('');
  async function submit(e) {
    e.preventDefault();
    setError(''); setStatus('sending');
    try {
      await api('/corrections', { method: 'POST', data: { category, citation_id: citationId, comment: comment.trim() || undefined, consent } });
      setStatus('sent'); setComment(''); setConsent(false);
    } catch (err) { setError(err.message); setStatus(''); }
  }
  return <details><summary>Report a source issue</summary>
    {status === 'sent' ? <p role="status">Your correction report was submitted.</p> :
      <form onSubmit={submit}><label>Issue type<select value={category} onChange={e => setCategory(e.target.value)}>
        <option value="incorrect_citation">Incorrect citation</option><option value="interpretation">Interpretation</option>
        <option value="outdated">Outdated version</option><option value="coverage">Missing coverage</option>
        <option value="accessibility">Accessibility</option><option value="other">Other</option></select></label>
        <label>Comment (optional)<textarea maxLength={500} placeholder="Describe the source issue without including client information."
          value={comment} onChange={e => setComment(e.target.value)} /></label>
        {comment.trim() && <label><input type="checkbox" required checked={consent} onChange={e => setConsent(e.target.checked)} />Include my comment in this report.</label>}
        <button disabled={status === 'sending'}>Submit report</button>{error && <p role="alert">{error}</p>}
      </form>}
  </details>;
}

function PassageReader({ source }) {
  const [find, setFind] = useState('');
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const url = officialUrl(source.source_url);
  async function save() {
    setError(''); setSaving(true);
    try {
      await api('/saved', { method: 'POST', data: { citation_id: source.citation_id } });
      setSaved(true); setMessage('Citation saved.');
    } catch (err) { setError(err.message); } finally { setSaving(false); }
  }
  async function copy() {
    setError('');
    const citation = [source.title, source.section, source.locator, source.version_id && 'Version ' + source.version_id,
      source.effective_from && 'Effective from ' + source.effective_from, source.effective_to && 'Ends before ' + source.effective_to,
      url].filter(Boolean).join(' · ');
    try { await navigator.clipboard.writeText(citation); setMessage('Citation copied.'); }
    catch { setError('Clipboard unavailable. Select the citation details below to copy them.'); }
  }
  return <><Link to={actPath(source.act_id)}>{source.title}</Link>
    <h1>{source.section || 'Source passage'}</h1>
    <div className="page-actions"><button type="button" onClick={save} disabled={saved || saving}>{saved ? 'Saved' : saving ? 'Saving…' : 'Save citation'}</button>
      <button type="button" onClick={copy}>Copy citation</button>{url && <a href={url} rel="noopener noreferrer" target="_blank">Open official source ↗</a>}</div>
    {message && <p role="status">{message}</p>}{error && <p role="alert">{error}</p>}
    <h2>Original passage</h2>
    <label>Find in passage<input type="search" maxLength={200} value={find} onChange={e => setFind(e.target.value)} /></label>
    {find.trim() && !source.text.toLowerCase().includes(find.trim().toLowerCase()) && <p role="status">No match in this passage.</p>}
    <blockquote className="reader-text" style={{ whiteSpace: 'pre-wrap' }}><Highlight text={source.text} find={find} /></blockquote>
    <h2>Citation details</h2><dl className="source-meta">
      <dt>{source.type==='judgment'?'Judgment':'Act'}</dt><dd>{source.title}</dd><dt>Jurisdiction</dt><dd>{source.jurisdiction || 'Unavailable'}</dd>
      <dt>Source location</dt><dd>{source.locator || 'Unavailable'}</dd>
      <dt>{source.edition ? 'Normalized excerpt offsets' : 'Source characters'}</dt><dd>{source.source_span ? source.source_span.start + ' to ' + source.source_span.end + ' (end exclusive)' : 'Unavailable'}</dd>
      {source.edition ? <><dt>Publication date or edition</dt><dd>{source.edition} · Applicability unverified</dd></> : <><dt>Effective from</dt><dd>{source.effective_from || 'Unavailable'}</dd>
      <dt>Effective until (exclusive)</dt><dd>{source.effective_to || 'No recorded end date'}</dd></>}
      <dt>Version</dt><dd>{source.version_id || 'Unavailable'}</dd>
    </dl>
    {!url && <p>Official source link unavailable.</p>}
    <Correction citationId={source.citation_id} />
  </>;
}

export function SourceReader() {
  const { citationId } = useParams();
  const source = useResource('/sources/' + encodeURIComponent(citationId));
  return <section className="research-page"><Notice resource={source} name="source passage" />
    {source.data && <PassageReader key={citationId} source={source.data} />}</section>;
}

export function Saved() {
  const resource = useResource('/saved');
  const [removing, setRemoving] = useState(null);
  const [error, setError] = useState('');
  async function remove(id) {
    setRemoving(id); setError('');
    try { await api('/saved/' + encodeURIComponent(id), { method: 'DELETE' }); resource.reload(); }
    catch (err) { setError(err.message); } finally { setRemoving(null); }
  }
  return <section className="research-page"><h1>Saved citations</h1>
    <Notice resource={resource} name="saved citations" />{error && <p role="alert">{error}</p>}
    {resource.data && (resource.data.saved.length ? <div className="result-list">{resource.data.saved.map(item =>
      <div className="saved-item" key={item.id}>{item.source ? <SourceCard source={item.source} /> :
        <p>This citation is no longer available in the statute library.</p>}
        {item.matter_id && <Link to={'/app/matters/' + encodeURIComponent(item.matter_id) + '/overview'}>Open linked matter</Link>}
        <button disabled={removing !== null} type="button" aria-label={'Remove saved citation ' + (item.source?.section || item.id)}
          onClick={() => remove(item.id)}>{removing === item.id ? 'Removing…' : 'Remove bookmark'}</button>
      </div>)}</div> : <p className="empty-state">Save a passage from the <Link to="/app/library">statute library</Link> to find its citation here.</p>)}
  </section>;
}
