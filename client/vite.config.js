import { prepareDocumentAssets } from './document-assets.mjs';
import { fileURLToPath } from 'node:url';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import process from 'node:process';

prepareDocumentAssets(fileURLToPath(new URL('.', import.meta.url)));

export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/api': {
    target: process.env.API_PROXY_TARGET || 'http://127.0.0.1:8000',
    rewrite: path => path.replace(/^\/api(?=\/)/, '')
  } } }
});
