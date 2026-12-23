// Publish the existing Book Studio UI, rather than keeping a second designer in the site.
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { resolve } from 'node:path';
const site = resolve(import.meta.dirname, '..'), source = resolve(site, '../books/studio/static');
const out = resolve(site, 'public/admin/books/editor');
await mkdir(out, { recursive: true });
for (const name of ['studio.js','studio.css']) await writeFile(resolve(out, name), await readFile(resolve(source, name)));
let html = await readFile(resolve(source, 'studio.html'), 'utf8');
html = html.replaceAll('/studio/static/', '/admin/books/editor/').replace('<script src="/admin/books/editor/studio.js">', '<script src="/admin/books/editor/config.js"></script><script src="/admin/books/editor/studio.js">')
  .replace('href="/studio/proof"', 'href="/admin/books"').replace('>Proof Desk</a>', '>Book management</a>');
// Local-only assistants/proof pins require local services. Keep the online UI focused on
// the same page designer, chapter editor, picture library and the real render queue.
html = html.replace('Illustrate from words', 'Add a picture').replace('</head>', `<style>
  [data-tab="agent"],[data-tab="msagent"],[data-tab="notes"],#v-proof,#ill-deepseek,#ill-claude,#nt-agent {display:none!important}
  label:has(#ill-desc),label:has(#ill-w),label:has(#ill-h),#ill-size {display:none!important}
  .top{height:auto;min-height:48px;flex-wrap:wrap;padding:8px} .brand{font-size:14px}
  @media(max-width:900px){main{grid-template-columns:160px 1fr 240px}.zoom,.hist{display:none}}
  </style></head>`);
await writeFile(resolve(out, 'index.html'), html);
await writeFile(resolve(out, 'config.js'), 'window.BOOK_STUDIO_CONFIG={remote:true,apiBase:"/api/admin/books/studio"};\n');
console.log('Book Studio assets prepared from books/studio/static');
