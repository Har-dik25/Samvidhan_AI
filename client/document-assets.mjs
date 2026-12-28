import { copyFileSync, mkdirSync } from 'node:fs';
import { basename, resolve } from 'node:path';

export function prepareDocumentAssets(root) {
  const target = resolve(root, 'public/document-tools');
  mkdirSync(target, {recursive:true});
  for (const item of [
    'tesseract.js/dist/worker.min.js',
    'tesseract.js-core/tesseract-core-lstm.wasm.js',
    'pdfjs-dist/build/pdf.worker.min.mjs',
    ...['eng','hin'].map(lang => '@tesseract.js-data/'+lang+'/4.0.0_best_int/'+lang+'.traineddata.gz')
  ]) copyFileSync(resolve(root,'node_modules',item),resolve(target,basename(item)));
}
