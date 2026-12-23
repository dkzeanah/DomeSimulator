// Cloud persistence for books.studio's existing layout schema and manuscript editor.
// Final PDFs are built by the book's own renderer through the restricted bridge.
import { requireOwner } from './auth';
import { type Ctx, HttpError, body, json, nowIso, text } from './http';
import { randomToken, sameString } from './crypto';
import { audit, getSetting, setSetting } from './ops';
import defaults from '../_data/book-layout-defaults.json';
import api from './routes';

function bucket(ctx: Ctx) {
  if (!ctx.env.PRIVATE) throw new HttpError(503, 'Private book storage is not connected.');
  return ctx.env.PRIVATE;
}
const slug = (s: unknown) => {
  const value = String(s || '');
  if (!/^[a-z0-9][a-z0-9-]{0,79}$/.test(value)) throw new HttpError(400, 'Use letters, numbers and dashes for the book key.');
  return value;
};
async function project(ctx: Ctx, key: string) {
  const p = await ctx.env.DB.prepare('SELECT * FROM book_projects WHERE key=?').bind(key).first<any>();
  if (!p) throw new HttpError(404, 'No such book.');
  return p;
}
async function documents(ctx: Ctx, key: string) {
  return (await ctx.env.DB.prepare('SELECT * FROM book_documents WHERE book_key=? ORDER BY path').bind(key).all<any>()).results;
}
async function readDocument(ctx: Ctx, d: any) {
  const object = await bucket(ctx).get(d.object_key);
  if (!object) throw new HttpError(503, 'This revision is temporarily unavailable.');
  return object.text();
}
async function readTokens(ctx: Ctx): Promise<Record<string, string>> {
  const key = await getSetting(ctx, 'books.tokens_object');
  if (key) {
    const object = await bucket(ctx).get(key);
    if (!object) throw new HttpError(503, 'The computed book figures are temporarily unavailable.');
    return object.json<Record<string, string>>();
  }
  return JSON.parse(await getSetting(ctx, 'books.tokens') || '{}');
}
function validateLayout(d: any) {
  if (d?.schema !== 1 || !d.styles || !Array.isArray(d.pages) || d.pages.length > 1000) throw new HttpError(400, 'Not a version-1 Book Studio layout.');
  for (const k of ['w','h']) if (!Number.isFinite(d.page?.[k]) || d.page[k] < 1 || d.page[k] > 40) throw new HttpError(400, 'Page size must be between 1 and 40 inches.');
  for (const style of Object.values(d.styles) as any[]) {
    if (!style || !/^[a-zA-Z0-9 ,._-]+$/.test(style.font || '') || !/^#[a-fA-F0-9]{3,8}$/.test(style.colour || '')
      || !['left','center','right','justify'].includes(style.align) || !Number.isFinite(style.size) || style.size <= 0 || style.size > 500) throw new HttpError(400, 'Invalid book text style.');
  }
  const ids = new Set<string>();
  for (const p of d.pages) {
    if (!p.id || ids.has(p.id) || !Array.isArray(p.frames)) throw new HttpError(400, 'Pages need unique IDs and frames.');
    ids.add(p.id);
    for (const f of p.frames) {
      if (!['text','image','shape'].includes(f.kind) || !['x','y','w','h'].every(k => Number.isFinite(f[k]))) throw new HttpError(400, 'Invalid frame geometry.');
      if (f.kind === 'text' && !d.styles[f.style]) throw new HttpError(400, 'The frame names an unknown text style.');
      if (f.kind === 'image' && ((f.fit && !['cover','contain','fill'].includes(f.fit)) || (f.focus && !/^\d+(?:\.\d+)?% \d+(?:\.\d+)?%$/.test(f.focus)))) throw new HttpError(400, 'Invalid picture crop.');
      if (f.kind === 'image' && f.src && !String(f.src).startsWith('/api/admin/books/assets/') && !/^assets\/[a-zA-Z0-9_./-]+$/.test(f.src)) throw new HttpError(400, 'Use an image from the book library.');
    }
  }
  return d;
}
async function saveDocument(ctx: Ctx, key: string, path: string, title: string, value: string, expected: number | null) {
  if (value.length > 1_000_000) throw new HttpError(400, 'This chapter or layout is too large.');
  const old = await ctx.env.DB.prepare('SELECT * FROM book_documents WHERE book_key=? AND path=?').bind(key, path).first<any>();
  if (old && expected !== old.revision) throw new HttpError(409, 'This book changed in another window. Reload before saving; your text is still here.');
  const revision = (old?.revision || 0) + 1, id = old?.id || randomToken(15), stamp = nowIso();
  const objectKey = `books/revisions/${id}/${revision}-${randomToken(8)}.txt`;
  await bucket(ctx).put(objectKey, value);
  const words = value.trim() ? value.trim().split(/\s+/).length : 0;
  const update = old ? ctx.env.DB.prepare('UPDATE book_documents SET revision=?,object_key=?,words=?,updated_at=? WHERE id=? AND revision=?')
    .bind(revision, objectKey, words, stamp, id, expected)
    : ctx.env.DB.prepare('INSERT INTO book_documents(id,book_key,path,title,revision,object_key,words,updated_at) VALUES(?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING')
      .bind(id, key, path, title, revision, objectKey, words, stamp);
  const result = await ctx.env.DB.batch([update,
    ctx.env.DB.prepare(`INSERT INTO book_revisions(document_id,revision,object_key,saved_at,saved_by)
      SELECT id,revision,object_key,?,? FROM book_documents WHERE id=? AND object_key=?`)
      .bind(stamp, ctx.user?.id || null, id, objectKey),
    ctx.env.DB.prepare("UPDATE book_projects SET title=CASE WHEN kind='layout' THEN ? ELSE title END,updated_at=? WHERE key=?").bind(title, stamp, key),
  ]);
  if (!result[0].meta.changes) throw new HttpError(409, 'Another save won. Reload before saving.');
  return { id, revision, saved: true, words };
}
async function snapshot(ctx: Ctx, key: string) {
  const p = await project(ctx, key), docs = await documents(ctx, key);
  return { ...p, documents: await Promise.all(docs.map(async d => ({ path: d.path, title: d.title, revision: d.revision, text: await readDocument(ctx, d) }))),
    assets: (await ctx.env.DB.prepare('SELECT id,name,mime_type FROM book_assets ORDER BY created_at').all()).results };
}

api.get('/admin/books', async ctx => {
  requireOwner(ctx);
  return json({ projects: (await ctx.env.DB.prepare(`SELECT p.*,(SELECT COUNT(*) FROM book_documents d WHERE d.book_key=p.key) documents
    FROM book_projects p ORDER BY updated_at DESC`).all()).results,
    builds: (await ctx.env.DB.prepare('SELECT id,book_key,status,log,artifact_key,created_at FROM book_builds ORDER BY created_at DESC LIMIT 30').all()).results,
    rendererConfigured: Boolean(ctx.env.BOOK_BUILDER_TOKEN), storageConfigured: Boolean(ctx.env.PRIVATE) });
});
api.post('/admin/books/import', async ctx => {
  requireOwner(ctx);
  const b = await body(ctx), list = Array.isArray(b.books) ? b.books : [];
  if (!list.length || list.length > 50) throw new HttpError(400, 'Choose a Book Studio source bundle.');
  const imported: string[] = [];
  for (const item of list as any[]) {
    const key = slug(item.key), title = text(item, 'title', { max: 200, required: true })!;
    const existing = await ctx.env.DB.prepare('SELECT kind FROM book_projects WHERE key=?').bind(key).first<{ kind: string }>();
    const kind = item.kind === 'layout' ? 'layout' : 'manuscript';
    const docs = kind === 'layout' ? [{ path: 'layout.json', title, text: JSON.stringify(validateLayout(item.layout)) }] : item.documents;
    if (!Array.isArray(docs) || docs.length > 1000 || docs.some((d: any) => typeof d.text !== 'string' || d.text.length > 1_000_000 || typeof d.path !== 'string' || d.path.includes('..'))) throw new HttpError(400, 'Invalid book documents.');
    if (existing && existing.kind !== kind) throw new HttpError(409, 'An existing book has a different document format. Choose another key.');
    if (!existing) await ctx.env.DB.prepare('INSERT INTO book_projects(key,title,kind,source_key,created_at,updated_at) VALUES(?,?,?,?,?,?)')
      .bind(key, title, kind, item.source_key || key, nowIso(), nowIso()).run();
    for (const d of docs) {
      if (await ctx.env.DB.prepare('SELECT 1 FROM book_documents WHERE book_key=? AND path=?').bind(key, d.path).first()) continue;
      await saveDocument(ctx, key, d.path, String(d.title || d.path).slice(0, 200), d.text, null);
    }
    imported.push(key);
  }
  if (b.tokens && typeof b.tokens === 'object') {
    const key = `books/tokens/${randomToken(15)}.json`;
    await bucket(ctx).put(key, JSON.stringify({ ...await readTokens(ctx), ...b.tokens }), { httpMetadata: { contentType: 'application/json' } });
    await setSetting(ctx, 'books.tokens_object', key);
  }
  await audit(ctx, 'books.import', 'books', { imported });
  return json({ imported }, 201);
});
api.get('/admin/books/:key/export', async ctx => {
  requireOwner(ctx);
  const p = await snapshot(ctx, ctx.params.key);
  const book = p.kind === 'layout' ? { ...p, layout: JSON.parse(p.documents[0].text) } : p;
  return new Response(JSON.stringify({ schema: 1, books: [book] }, null, 2), { headers: {
    'Content-Type': 'application/json', 'Cache-Control': 'no-store', 'Content-Disposition': `attachment; filename="${slug(p.key)}-source.json"`,
  } });
});
api.get('/admin/books/documents/:id/revisions', async ctx => {
  requireOwner(ctx);
  return json({ revisions: (await ctx.env.DB.prepare('SELECT revision,saved_at,saved_by FROM book_revisions WHERE document_id=? ORDER BY revision DESC').bind(ctx.params.id).all()).results });
});
api.post('/admin/books/documents/:id/restore', async ctx => {
  requireOwner(ctx);
  const b = await body(ctx), d = await ctx.env.DB.prepare('SELECT * FROM book_documents WHERE id=?').bind(ctx.params.id).first<any>();
  const r = await ctx.env.DB.prepare('SELECT object_key FROM book_revisions WHERE document_id=? AND revision=?').bind(ctx.params.id, Number(b.revision)).first<any>();
  if (!d || !r) throw new HttpError(404, 'No such revision.');
  return json(await saveDocument(ctx, d.book_key, d.path, d.title, await readDocument(ctx, r), Number(b.expectedRevision)));
});
api.get('/admin/books/documents/:id/revisions/:revision', async ctx => {
  requireOwner(ctx);
  const r = await ctx.env.DB.prepare('SELECT object_key FROM book_revisions WHERE document_id=? AND revision=?').bind(ctx.params.id, Number(ctx.params.revision)).first<any>();
  if (!r) throw new HttpError(404, 'No such revision.');
  return new Response(await readDocument(ctx, r), { headers: { 'Content-Type': 'text/plain; charset=utf-8', 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff' } });
});
api.get('/admin/books/:key/documents', async ctx => { requireOwner(ctx); return json({ documents: await documents(ctx, ctx.params.key) }); });

api.get('/admin/books/studio/books', async ctx => {
  requireOwner(ctx);
  const all = (await ctx.env.DB.prepare('SELECT * FROM book_projects ORDER BY created_at').all<any>()).results;
  const layouts = [];
  for (const p of all.filter(p => p.kind === 'layout')) {
    const d = JSON.parse(await readDocument(ctx, (await documents(ctx, p.key))[0]));
    layouts.push({ slug: p.key, title: p.title, pages: d.pages.length, w: d.page.w, h: d.page.h });
  }
  return json({ layouts, importable: [], manuscripts: all.filter(p => p.kind === 'manuscript').map(p => ({ key: p.key, title: p.title, by: 'Zeanah Lab', engine: 'the original book renderer', build: 'a new versioned proof', status: 'private draft' })) });
});
api.post('/admin/books/studio/layout', async ctx => {
  requireOwner(ctx);
  const b = await body(ctx), title = text(b, 'title', { max: 200, required: true })!;
  const key = slug(String(b.slug || title).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''));
  if (await ctx.env.DB.prepare('SELECT 1 FROM book_projects WHERE key=?').bind(key).first()) throw new HttpError(409, 'A book with that name already exists.');
  const layout = validateLayout({ schema: 1, title, page: { w: Number(b.w || 8.5), h: Number(b.h || 11), margin: 0.6, bleed: 0.125, paper: '#ffffff' }, styles: defaults,
    pages: Array.from({ length: Math.min(100, Math.max(1, Number(b.pages || 2))) }, () => ({ id: randomToken(8), name: '', frames: [] })) });
  await ctx.env.DB.prepare("INSERT INTO book_projects(key,title,kind,created_at,updated_at) VALUES(?,?,'layout',?,?)").bind(key, title, nowIso(), nowIso()).run();
  await saveDocument(ctx, key, 'layout.json', title, JSON.stringify(layout), null);
  return json({ slug: key }, 201);
});
api.get('/admin/books/studio/layout/:key', async ctx => {
  requireOwner(ctx);
  const d = (await documents(ctx, ctx.params.key))[0];
  if (!d) throw new HttpError(404, 'No such layout.');
  return new Response(await readDocument(ctx, d), { headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store', ETag: String(d.revision) } });
});
api.put('/admin/books/studio/layout/:key', async ctx => {
  requireOwner(ctx);
  const d = validateLayout(await body(ctx));
  const result = await saveDocument(ctx, ctx.params.key, 'layout.json', d.title, JSON.stringify(d), Number(ctx.request.headers.get('If-Match')));
  return new Response(JSON.stringify(result), { headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store', ETag: String(result.revision) } });
});
api.get('/admin/books/studio/chapters', async ctx => {
  requireOwner(ctx);
  const docs = await documents(ctx, ctx.url.searchParams.get('book') || '');
  return json({ chapters: docs.map(d => ({ path: d.path, title: d.title, words: d.words, folder: d.path.split('/').slice(0, -1).join('/') })), latest: null });
});
api.get('/admin/books/studio/chapter', async ctx => {
  requireOwner(ctx);
  const d = await ctx.env.DB.prepare('SELECT * FROM book_documents WHERE book_key=? AND path=?').bind(ctx.url.searchParams.get('book'), ctx.url.searchParams.get('path')).first<any>();
  if (!d) throw new HttpError(404, 'No such chapter.');
  return json({ text: await readDocument(ctx, d), revision: d.revision });
});
api.put('/admin/books/studio/chapter', async ctx => {
  requireOwner(ctx);
  const b = await body(ctx), key = slug(b.book), path = text(b, 'path', { max: 400, required: true })!;
  const d = await ctx.env.DB.prepare('SELECT title FROM book_documents WHERE book_key=? AND path=?').bind(key, path).first<any>();
  if (!d) throw new HttpError(404, 'No such chapter.');
  if (typeof b.text !== 'string') throw new HttpError(400, 'Chapter text is required.');
  return json(await saveDocument(ctx, key, path, d.title, b.text, Number(b.revision)));
});
api.post('/admin/books/studio/fill', async ctx => {
  requireOwner(ctx);
  const tokens = await readTokens(ctx);
  return json({ text: String((await body(ctx)).text || '').replace(/\{\{([^}]+)\}\}/g, (match, name) => tokens[name] ?? match) });
});

api.get('/admin/books/studio/library', async ctx => {
  requireOwner(ctx);
  const rows = (await ctx.env.DB.prepare('SELECT * FROM book_assets WHERE name LIKE ? ORDER BY created_at DESC LIMIT 500')
    .bind(`%${(ctx.url.searchParams.get('text') || '').slice(0, 100)}%`).all<any>()).results;
  return json(rows.map(a => ({ name: a.name, key: a.id, file: `/api/admin/books/assets/${a.id}`, source: a.source_path, origin: 'owner', version: 1, category: 'book-library' })));
});
api.post('/admin/books/studio/library/upload', async ctx => {
  requireOwner(ctx);
  const b = await body(ctx), name = text(b, 'name', { max: 200, required: true })!, ext = String(b.ext || '').toLowerCase();
  const types: Record<string, string> = { png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg', webp: 'image/webp', svg: 'image/svg+xml' };
  if (!types[ext] || typeof b.data !== 'string' || b.data.length > 14_000_000) throw new HttpError(400, 'Choose a PNG, JPEG, WebP or SVG under 10 MB.');
  let data: Uint8Array;
  try { data = Uint8Array.from(atob(b.data), c => c.charCodeAt(0)); } catch { throw new HttpError(400, 'Invalid picture data.'); }
  if (ext === 'svg') {
    const s = new TextDecoder().decode(data);
    if (!/<svg\b/i.test(s) || /<(?:script|foreignObject|iframe|object|embed|style)\b|\bon\w+\s*=|javascript:|url\s*\(/i.test(s)
      || /(?:href|src)\s*=\s*["'](?!#)/i.test(s)) throw new HttpError(400, 'SVGs must be self-contained, without scripts, styles or external links.');
  }
  const id = randomToken(15), key = `books/assets/${id}.${ext}`;
  await bucket(ctx).put(key, data, { httpMetadata: { contentType: types[ext] } });
  const source = b.sourcePath ? String(b.sourcePath) : null;
  if (source && (!/^[a-zA-Z0-9_./-]+$/.test(source) || source.includes('..') || source.startsWith('/'))) throw new HttpError(400, 'Invalid source picture path.');
  await ctx.env.DB.prepare('INSERT INTO book_assets(id,name,source_path,object_key,mime_type,created_at) VALUES(?,?,?,?,?,?)')
    .bind(id, name, source, key, types[ext], nowIso()).run();
  return json({ name, file: `/api/admin/books/assets/${id}`, key: id }, 201);
});
api.post('/admin/books/studio/library/svg', async ctx => {
  requireOwner(ctx);
  const b = await body(ctx), svg = text(b, 'svg', { max: 1_500_000, required: true })!;
  const data = btoa(Array.from(new TextEncoder().encode(svg), n => String.fromCharCode(n)).join(''));
  const request = new Request(ctx.url.toString(), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: b.name, ext: 'svg', data }) });
  return api.match('POST', '/admin/books/studio/library/upload')!.handler({ ...ctx, request });
});
api.get('/admin/books/assets/:id', async ctx => {
  requireOwner(ctx);
  return serveAsset(ctx);
});
async function serveAsset(ctx: Ctx) {
  const a = await ctx.env.DB.prepare('SELECT * FROM book_assets WHERE id=?').bind(ctx.params.id).first<any>();
  const object = a ? await bucket(ctx).get(a.object_key) : null;
  if (!object) throw new HttpError(404, 'No such picture.');
  return new Response(object.body, { headers: { 'Content-Type': a.mime_type, 'Cache-Control': 'private, max-age=3600',
    'Content-Security-Policy': "default-src 'none'; sandbox", 'X-Content-Type-Options': 'nosniff' } });
}
api.get('/admin/books/studio/pictures', async ctx => {
  requireOwner(ctx);
  const d = await ctx.env.DB.prepare('SELECT * FROM book_documents WHERE book_key=? AND path=?').bind(ctx.url.searchParams.get('book'), ctx.url.searchParams.get('path')).first<any>();
  if (!d) return json([]);
  const words = await readDocument(ctx, d), pics = [...words.matchAll(/!\[([^\]]*)\]\(([^\s)]+)(?:\s+[^)]*)?\)/g)];
  return json(pics.map((m, index) => ({ index, alt: m[1], name: m[1] || m[2], file: m[2], src: m[2], asset: m[2], kind: 'markdown' })));
});
api.post('/admin/books/studio/picture/swap', async ctx => {
  requireOwner(ctx);
  const b = await body(ctx), d = await ctx.env.DB.prepare('SELECT * FROM book_documents WHERE book_key=? AND path=?').bind(b.book, b.path).first<any>();
  if (!d || typeof b.asset !== 'string' || !b.asset.startsWith('/api/admin/books/assets/')) throw new HttpError(400, 'Choose a chapter and a library picture.');
  let at = 0;
  const value = (await readDocument(ctx, d)).replace(/!\[([^\]]*)\]\(([^\s)]+)(?:\s+[^)]*)?\)/g,
    (match, alt) => at++ === Number(b.index) ? `![${String(b.alt || alt).replace(/[\[\]]/g, '')}](${b.asset})` : match);
  return json(await saveDocument(ctx, d.book_key, d.path, d.title, value, Number(b.revision)));
});
async function queueBuild(ctx: Ctx, key: string, layout?: unknown) {
  if (!ctx.env.BOOK_BUILDER_TOKEN) throw new HttpError(409, 'The book renderer is not connected yet. Your draft can still be saved and exported.');
  const p = await snapshot(ctx, key);
  if (layout) p.documents = [{ path: 'layout.json', title: p.title, revision: p.documents[0]?.revision || 1, text: JSON.stringify(validateLayout(layout)) }];
  const id = randomToken(15), snapshotKey = `books/builds/${id}/source.json`;
  await bucket(ctx).put(snapshotKey, JSON.stringify(p));
  const renderer = ctx.env.BOOK_BUILD_MODE === 'cloud' ? 'cloud' : 'local';
  await ctx.env.DB.prepare('INSERT INTO book_builds(id,book_key,snapshot_key,created_at,updated_at,renderer) VALUES(?,?,?,?,?,?)').bind(id, key, snapshotKey, nowIso(), nowIso(), renderer).run();
  await audit(ctx, 'books.build', `book:${key}`, { job: id });
  return { id, queued: true, path: 'A new proof is queued. Its progress is on Book management.' };
}
api.post('/admin/books/studio/layout/:key/export', async ctx => { requireOwner(ctx); return json(await queueBuild(ctx, ctx.params.key, (await body(ctx)).doc)); });
api.post('/admin/books/studio/build', async ctx => { requireOwner(ctx); return json(await queueBuild(ctx, slug((await body(ctx)).book))); });
api.get('/admin/books/studio/build', async ctx => {
  requireOwner(ctx);
  const j = await ctx.env.DB.prepare('SELECT * FROM book_builds WHERE book_key=? ORDER BY created_at DESC LIMIT 1').bind(ctx.url.searchParams.get('book')).first<any>();
  return json({ state: !j ? 'idle' : j.status === 'done' || j.status === 'failed' ? j.status : 'running', log: j?.log || 'Waiting for the book renderer.',
    url: j?.artifact_key ? `/api/admin/books/proofs/${j.id}` : null });
});
api.get('/admin/books/proofs/:id', async ctx => {
  requireOwner(ctx);
  const j = await ctx.env.DB.prepare('SELECT artifact_key FROM book_builds WHERE id=?').bind(ctx.params.id).first<any>();
  const object = j?.artifact_key ? await bucket(ctx).get(j.artifact_key) : null;
  if (!object) throw new HttpError(404, 'This proof is not ready.');
  return new Response(object.body, { headers: { 'Content-Type': 'application/pdf', 'Cache-Control': 'no-store',
    'Content-Disposition': `inline; filename="proof-${ctx.params.id}.pdf"`, 'X-Content-Type-Options': 'nosniff' } });
});
api.post('/admin/books/:key/publish', async ctx => {
  requireOwner(ctx);
  const b = await body(ctx);
  const build = await ctx.env.DB.prepare("SELECT * FROM book_builds WHERE id=? AND book_key=? AND status='done'").bind(b.buildId, ctx.params.key).first<any>();
  const product = await ctx.env.DB.prepare("SELECT slug FROM products WHERE slug=? AND kind='digital' AND slug!='sample'").bind(b.product).first<any>();
  if (!build?.artifact_key || !product || !ctx.env.BOOKS) throw new HttpError(409, 'Choose a finished proof and a digital book.');
  const proof = await bucket(ctx).get(build.artifact_key);
  if (!proof) throw new HttpError(503, 'The proof is temporarily unavailable.');
  const key = `editions/${product.slug}/${build.id}.pdf`;
  // A release is append-only. Point the product at its new edition; retain every old one.
  if (!await ctx.env.BOOKS.head(key)) await ctx.env.BOOKS.put(key, proof.body, { httpMetadata: { contentType: 'application/pdf' } });
  await ctx.env.DB.prepare("UPDATE products SET file_key=?,status='live' WHERE slug=?").bind(key, product.slug).run();
  await audit(ctx, 'books.publish', `product:${product.slug}`, { build: build.id, key });
  return json({ published: true, product: product.slug });
});
function builder(ctx: Ctx) {
  const token = ctx.request.headers.get('Authorization')?.replace(/^Bearer /, '') || '';
  if (!ctx.env.BOOK_BUILDER_TOKEN || !sameString(token, ctx.env.BOOK_BUILDER_TOKEN)) throw new HttpError(401, 'Not the book renderer.');
}
api.post('/book-builder/claim', async ctx => {
  builder(ctx);
  const renderer = (await body(ctx)).renderer === 'cloud' ? 'cloud' : 'local';
  const row = await ctx.env.DB.prepare(`UPDATE book_builds SET status='running',lease_until=?,updated_at=?
    WHERE id=(SELECT id FROM book_builds WHERE renderer=? AND (status='queued' OR (status='running' AND lease_until<?)) ORDER BY created_at LIMIT 1)
    RETURNING id,book_key,snapshot_key`).bind(nowIso(4 * 60 * 60_000), nowIso(), renderer, nowIso()).first<any>();
  return json({ job: row ? { id: row.id, book: row.book_key } : null });
});
api.get('/book-builder/pending', async ctx => {
  builder(ctx);
  const renderer = ctx.url.searchParams.get('renderer') === 'cloud' ? 'cloud' : 'local';
  const row = await ctx.env.DB.prepare("SELECT 1 FROM book_builds WHERE renderer=? AND (status='queued' OR (status='running' AND lease_until<?)) LIMIT 1").bind(renderer,nowIso()).first();
  return json({ pending: Boolean(row) });
});
api.get('/book-builder/jobs/:id/source', async ctx => {
  builder(ctx);
  const row = await ctx.env.DB.prepare('SELECT snapshot_key FROM book_builds WHERE id=?').bind(ctx.params.id).first<any>();
  const object = row ? await bucket(ctx).get(row.snapshot_key) : null;
  if (!object) throw new HttpError(404, 'No such build.');
  return new Response(object.body, { headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });
});
api.get('/book-builder/assets/:id', async ctx => { builder(ctx); return serveAsset(ctx); });
api.put('/book-builder/jobs/:id/pdf', async ctx => {
  builder(ctx);
  const row = await ctx.env.DB.prepare("SELECT id,artifact_key FROM book_builds WHERE id=? AND status='running'").bind(ctx.params.id).first<any>();
  if (!row || row.artifact_key) throw new HttpError(409, 'This build cannot accept another proof.');
  const bytes = await ctx.request.arrayBuffer();
  if (bytes.byteLength > 90_000_000 || new TextDecoder().decode(bytes.slice(0, 5)) !== '%PDF-') throw new HttpError(400, 'Send a PDF under 90 MB.');
  const key = `books/proofs/${ctx.params.id}-${randomToken(8)}.pdf`;
  await bucket(ctx).put(key, bytes, { httpMetadata: { contentType: 'application/pdf' } });
  const r = await ctx.env.DB.prepare("UPDATE book_builds SET artifact_key=?,updated_at=? WHERE id=? AND status='running' AND artifact_key IS NULL").bind(key, nowIso(), ctx.params.id).run();
  if (!r.meta.changes) throw new HttpError(409, 'A proof is already filed for this build.');
  return json({ ok: true });
});
api.post('/book-builder/jobs/:id/result', async ctx => {
  builder(ctx);
  const b = await body(ctx), status = b.status === 'done' ? 'done' : 'failed';
  const r = await ctx.env.DB.prepare("UPDATE book_builds SET status=?,log=?,updated_at=? WHERE id=? AND status='running' AND (?='failed' OR artifact_key IS NOT NULL)")
    .bind(status, String(b.log || '').slice(-20000), nowIso(), ctx.params.id, status).run();
  if (!r.meta.changes) throw new HttpError(409, 'Upload the proof before completing this build.');
  return json({ ok: true });
});
