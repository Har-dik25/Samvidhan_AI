import { cpSync, mkdirSync, writeFileSync } from 'node:fs';

const api = process.env.RENDER_API_ORIGIN || '';
if (!/^https:\/\/[a-z0-9][a-z0-9-]*\.onrender\.com$/.test(api)) {
  throw new Error('Set RENDER_API_ORIGIN to the HTTPS Render service origin without a trailing slash');
}
const output = '.vercel/output';
mkdirSync(output, {recursive: true});
cpSync('client/dist', output + '/static', {recursive: true});
const routes = [
  {src: '/(.*)', headers: {
    'X-Content-Type-Options': 'nosniff',
    'Referrer-Policy': 'no-referrer',
    'X-Frame-Options': 'DENY',
    'Content-Security-Policy': "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; font-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
  }, continue: true},
  {src: '/api/(.*)', dest: api + '/$1', headers: {'Cache-Control': 'private, no-store'}},
  {handle: 'filesystem'},
  {src: '/(.*)', dest: '/index.html'}
];
writeFileSync(output + '/config.json', JSON.stringify({version: 3, routes}, null, 2));
