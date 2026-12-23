// Local-only review server with disposable SQLite/R2 fixtures. No production secrets.
import http from 'node:http';
import { DatabaseSync } from 'node:sqlite';
import { build } from 'esbuild';
import { mkdtemp, readFile, readdir, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { resolve, join, extname, sep } from 'node:path';
import { pathToFileURL } from 'node:url';

const site = resolve(import.meta.dirname, '..'), dist = join(site, 'dist'), port = Number(process.env.OWNER_APPS_PREVIEW_PORT || 8794);
const origin = `http://127.0.0.1:${port}`, temp = await mkdtemp(join(tmpdir(), 'owner-app-preview-')), db = new DatabaseSync(':memory:');
class Statement {
  constructor(sql, values = []) { this.sql = sql; this.values = values; }
  bind(...values) { return new Statement(this.sql, values); }
  async first(column) { const row = db.prepare(this.sql).get(...this.values); return column ? row?.[column] ?? null : row ?? null; }
  async all() { return { results: db.prepare(this.sql).all(...this.values), success: true }; }
  runSync() { const r = db.prepare(this.sql).run(...this.values); return { success: true, meta: { changes: Number(r.changes), last_row_id: Number(r.lastInsertRowid) } }; }
  async run() { return this.runSync(); }
}
const objects = new Map();
const privateBucket = {
  async put(key, value) { objects.set(key, new Uint8Array(await new Response(value).arrayBuffer())); },
  async get(key) { const value = objects.get(key); if (!value) return null; return { body: value, size: value.length,
    async text() { return new TextDecoder().decode(value); }, async json() { return JSON.parse(new TextDecoder().decode(value)); } }; },
  async head(key) { return objects.has(key) ? { size: objects.get(key).length } : null; },
};
for (const name of (await readdir(join(site, 'migrations'))).filter(n => n.endsWith('.sql')).sort()) db.exec(await readFile(join(site, 'migrations', name), 'utf8'));
const outfile = join(temp, 'api.mjs');
await build({ stdin: { contents: `export {onRequest} from './functions/api/[[path]].ts';export {onRequest as guard} from './functions/admin/_middleware.ts';export {hashPassword} from './functions/_lib/crypto';export {storeIncoming} from './functions/_lib/mail_store';`, resolveDir: site, loader: 'ts' }, bundle: true, platform: 'node', format: 'esm', outfile, logLevel: 'silent' });
const { onRequest, guard, hashPassword, storeIncoming } = await import(pathToFileURL(outfile).href);
const env = { DB: { prepare: sql => new Statement(sql), async batch(stmts) { db.exec('BEGIN'); try { const r = stmts.map(s => s.runSync()); db.exec('COMMIT'); return r; } catch (e) { db.exec('ROLLBACK'); throw e; } } },
  PRIVATE: privateBucket, BOOKS: privateBucket, ADMIN_EMAILS: 'owner@example.test', SESSION_SECRET: 'local-preview-only', PUBLIC_URL: origin, TEST_CHECKOUT: '1' };
db.prepare('INSERT INTO users(email,password_hash,display_name,role,created_at,updated_at) VALUES(?,?,?,?,?,?)').run('owner@example.test', await hashPassword('preview-owner-password'), 'Donovan', 'admin', new Date().toISOString(), new Date().toISOString());
async function api(path, body, cookie = '', method = 'POST', headers = {}) {
  const request = new Request(origin + '/api' + path, { method, headers: { 'Content-Type': 'application/json', Origin: origin, Cookie: cookie, ...headers }, body: body === undefined ? undefined : JSON.stringify(body) });
  const response = await onRequest({ request, env, waitUntil() {} });
  if (!response.ok) throw new Error(path + ': ' + await response.text());
  return response;
}
const signedIn = await api('/login', { login: 'owner@example.test', password: 'preview-owner-password' });
const cookie = signedIn.headers.get('Set-Cookie').split(';')[0];
const source = JSON.parse(await readFile(join(site, 'private/book-studio-with-pictures.json'), 'utf8').catch(() => readFile(join(site, 'private/book-studio-source.json'), 'utf8')));
await api('/admin/books/import', { books: source.books, tokens: source.tokens }, cookie);
for (const asset of source.assets || []) {
  try { await api('/admin/books/studio/library/upload', asset, cookie); } catch (e) { console.error('Picture import:', e.message); }
}
await api('/admin/promos', { product: 'the-40-hour-cabin', priceKey: 'gift', maxUses: 10, note: 'Local preview fixture' }, cookie);
await api('/admin/campaigns', { name: 'The next chapter', identity: 'donovan', subject: 'An update from the workshop', body: 'Hi {{name}},\n\nA new edition is taking shape. Here is what changed this week.\n\nDonovan' }, cookie);
db.prepare("INSERT INTO subscribers(email,name,marketing_consent,status,source,first_source,created_at) VALUES('reader@example.test','A reader',1,'confirmed','sample','sample',?)").run(new Date().toISOString());
await storeIncoming(env, 'admin@zeanahlab.com', 'reader@example.test', new TextEncoder().encode('From: A reader <reader@example.test>\r\nTo: admin@zeanahlab.com\r\nSubject: A question about the next edition\r\nMessage-ID: <preview@example.test>\r\nContent-Type: text/plain; charset=utf-8\r\n\r\nHi Donovan,\r\n\r\nI have been reading the book and would love to hear more about the next edition.\r\n\r\nThanks!').buffer);
const mime = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.woff2': 'font/woff2' };
async function staticResponse(request) {
  const path = decodeURIComponent(new URL(request.url).pathname);
  let file = resolve(dist, '.' + path + (path.endsWith('/') ? 'index.html' : ''));
  if (!file.startsWith(dist + sep)) return new Response('Not found', { status: 404 });
  let bytes;
  try { bytes = await readFile(file); } catch { file = join(dist, 'index.html'); bytes = await readFile(file); }
  return new Response(bytes, { headers: { 'Content-Type': mime[extname(file)] || 'application/octet-stream' } });
}
const server = http.createServer(async (req, res) => {
  try {
    const chunks = []; for await (const chunk of req) chunks.push(chunk);
    const bytes = Buffer.concat(chunks), request = new Request(origin + req.url, { method: req.method, headers: req.headers, body: ['GET','HEAD'].includes(req.method) ? undefined : bytes });
    const context = { request, env, waitUntil() {}, next: () => staticResponse(request) };
    const response = new URL(request.url).pathname.startsWith('/api/') ? await onRequest(context) : await guard(context);
    res.writeHead(response.status, Object.fromEntries(response.headers)); res.end(Buffer.from(await response.arrayBuffer()));
  } catch (e) { console.error(e); res.writeHead(500); res.end('Local preview error'); }
});
server.listen(port, '127.0.0.1', () => console.log(`${origin}/admin/apps\nLocal-only login: owner@example.test / preview-owner-password`));
async function cleanup() { server.close(); db.close(); await rm(temp, { recursive: true, force: true }); process.exit(0); }
process.on('SIGINT', cleanup); process.on('SIGTERM', cleanup);
