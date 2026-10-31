import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const rootDir = path.resolve(__dirname, '..');

const monacoPurifyPath = path.join(
  rootDir,
  'node_modules/monaco-editor/esm/vs/base/browser/dompurify/dompurify.js'
);
const dompurifySourcePath = path.join(
  rootDir,
  'node_modules/dompurify/dist/purify.es.mjs'
);

function patchMonacoDOMPurify() {
  if (!fs.existsSync(monacoPurifyPath)) {
    console.log('[patch-monaco] monaco-editor dompurify.js not found, skipping patch.');
    return;
  }

  if (!fs.existsSync(dompurifySourcePath)) {
    console.warn('[patch-monaco] dompurify/dist/purify.es.mjs not found, skipping patch.');
    return;
  }

  const monacoContent = fs.readFileSync(monacoPurifyPath, 'utf8');
  if (monacoContent.includes('DOMPurify 3.4.17') && !monacoContent.includes('sourceMappingURL')) {
    console.log('[patch-monaco] monaco-editor is already patched to DOMPurify 3.4.17.');
    return;
  }

  let patchedContent = fs.readFileSync(dompurifySourcePath, 'utf8');
  // Strip sourceMappingURL to avoid missing sourcemap lookup warnings
  patchedContent = patchedContent.replace(/\/\/#\s*sourceMappingURL=.*$/m, '').trimEnd() + '\n';
  fs.writeFileSync(monacoPurifyPath, patchedContent, 'utf8');
  console.log('[patch-monaco] Successfully patched monaco-editor bundled DOMPurify to 3.4.17.');
}

patchMonacoDOMPurify();
