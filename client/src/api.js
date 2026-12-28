const base = (import.meta.env?.VITE_API_BASE_URL || '/api').replace(/\/$/, '');
let expectedUser = null;
export function setSessionUser(user) { expectedUser = user?.user_id ?? null; }

const failures = {
  401: 'Please sign in again.',
  403: 'Access to this resource is restricted.',
  404: 'This resource is unavailable.',
  409: 'This record has changed. Reload it before trying again.',
  413: 'The request is too large.',
  422: 'Check the fields and try again.',
  429: 'Too many requests.',
  503: 'The service is temporarily unavailable.'
};

async function request(path, { method = 'GET', data, signal } = {}) {
  const response = await fetch(base + path, {
    method, credentials: 'include', cache: 'no-store', signal,
    headers: {
      ...(method === 'GET' ? {} : {'Content-Type': 'application/json', 'X-Requested-With': 'SamvidhanAI'}),
      ...(expectedUser === null ? {} : {'X-Workspace-User': String(expectedUser)})
    },
    body: data === undefined ? undefined : JSON.stringify(data)
  });
  if (response.ok) return response;
  if (response.status === 401 && !['/auth/me','/auth/register','/auth/login'].includes(path)) {
    window.dispatchEvent(new Event('session-expired'));
  }
  const detail = await response.json().catch(() => ({}));
  const retryAfter = response.headers.get('Retry-After');
  let message = response.status < 500 && typeof detail.detail === 'string'
    ? detail.detail : failures[response.status] || 'The request could not be completed.';
  if (response.status === 429 && /^\d+$/.test(retryAfter || '')) message += ' Retry after ' + retryAfter + ' seconds.';
  const error = new Error(message);
  error.status = response.status;
  error.requestId = response.headers.get('X-Request-ID');
  throw error;
}

export async function api(path, options) {
  const response = await request(path, options);
  return response.status === 204 ? null : response.json();
}

export async function readResearchStream(stream, onEvent) {
  if (!stream) throw new Error('Research returned an empty response.');
  const reader = stream.getReader();
  const decoder = new TextDecoder('utf-8', { fatal: true });
  let pending = '';
  try {
    for (;;) {
      const { done, value } = await reader.read();
      pending += decoder.decode(value, { stream: !done });
      let boundary;
      while ((boundary = /\r?\n\r?\n/.exec(pending))) {
        const frame = pending.slice(0, boundary.index);
        pending = pending.slice(boundary.index + boundary[0].length);
        const lines = frame.split(/\r?\n/).filter(line => line === 'data' || line.startsWith('data:'));
        if (!lines.length) continue;
        let event;
        try { event = JSON.parse(lines.map(line => line.slice(5).replace(/^ /, '')).join('\n')); }
        catch { throw new Error('The research stream contained an unreadable event.'); }
        if (!event || typeof event.type !== 'string') throw new Error('The research stream contained an invalid event.');
        if (event.type === 'error') throw new Error('Research failed before it could finish.');
        if (event.type === 'done') {
          if (typeof event.answer !== 'string' || !Array.isArray(event.citations) ||
              !['answered', 'partial', 'needs_clarification', 'insufficient_evidence'].includes(event.status)) {
            throw new Error('The final research response was incomplete.');
          }
          return event;
        }
        onEvent?.(event);
      }
      if (pending.length > 4_000_000) throw new Error('The research event exceeded the supported size.');
      if (done) throw new Error('The connection closed before a final answer arrived.');
    }
  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}

export async function research(data, signal, onEvent) {
  const controller = new AbortController();
  const stop = () => controller.abort();
  const timeout = setTimeout(() => controller.abort(new Error('Research timed out. Your question is ready to retry.')), 200000);
  if (signal?.aborted) stop();
  signal?.addEventListener('abort', stop, {once: true});
  try {
    const response = await request('/stream', { method: 'POST', data, signal: controller.signal });
    return await readResearchStream(response.body, onEvent);
  } finally {
    clearTimeout(timeout);
    signal?.removeEventListener('abort', stop);
  }
}
