// Real migrations and API handlers. No Cloudflare, Resend or customer mail is contacted.
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { mkdtemp, readFile, readdir, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { build } from 'esbuild';

const site = resolve(import.meta.dirname, '..'), temp = await mkdtemp(join(tmpdir(), 'zeanah-owner-apps-'));
const db = new DatabaseSync(':memory:');
let checks = 0;
const check = (value, label) => { assert.ok(value, label); console.log('PASS ' + label); checks++; };
class Statement {
  constructor(sql, args = []) { this.sql = sql; this.args = args; }
  bind(...args) { return new Statement(this.sql, args); }
  async first(column) { const row = db.prepare(this.sql).get(...this.args); return column ? row?.[column] ?? null : row ?? null; }
  async all() { return { results: db.prepare(this.sql).all(...this.args), success: true }; }
  execute() { const r = db.prepare(this.sql).run(...this.args); return { success: true, meta: { changes: Number(r.changes), last_row_id: Number(r.lastInsertRowid) } }; }
  async run() { return this.execute(); }
}
function memoryBucket() {
  const values = new Map();
  return { values,
    async put(key, value) { values.set(key, new Uint8Array(await new Response(value).arrayBuffer())); },
    async head(key) { const v = values.get(key); return v ? { size: v.byteLength } : null; },
    async get(key) { const v = values.get(key); if (!v) return null; return { body: v, size: v.byteLength,
      async text() { return new TextDecoder().decode(v); }, async json() { return JSON.parse(new TextDecoder().decode(v)); }, async arrayBuffer() { return v.buffer.slice(v.byteOffset, v.byteOffset + v.byteLength); } }; },
  };
}
try {
  for (const name of (await readdir(join(site, 'migrations'))).filter(n => n.endsWith('.sql')).sort()) db.exec(await readFile(join(site, 'migrations', name), 'utf8'));
  const output = join(temp, 'api.mjs');
  await build({ stdin: { contents: `export {onRequest} from './functions/api/[[path]].ts'; export {storeIncoming} from './functions/_lib/mail_store'; export {onRequest as productionRequest} from './functions/admin/production/[[path]].ts';`, resolveDir: site, loader: 'ts' }, bundle: true, platform: 'node', format: 'esm', outfile: output, logLevel: 'silent' });
  const { onRequest, storeIncoming, productionRequest } = await import(pathToFileURL(output).href);
  const storage = memoryBucket(), books = memoryBucket();
  await books.put('the-40-hour-cabin.pdf', '%PDF-1.7\nfixture\n%%EOF');
  const env = { DB: { prepare: sql => new Statement(sql), async batch(statements) {
    db.exec('BEGIN'); try { const results = statements.map(s => s.execute()); db.exec('COMMIT'); return results; } catch (e) { db.exec('ROLLBACK'); throw e; }
  } }, PRIVATE: storage, BOOKS: books, SESSION_SECRET: 'owner-app-fixture-only', ADMIN_EMAILS: 'owner@example.test', MAILER_TOKEN: 'fixture-mailer', TEST_CHECKOUT: '1', PUBLIC_URL: 'https://fixture.test' };
  async function session(address, role = 'member') {
    const row = db.prepare('INSERT INTO users(email,password_hash,display_name,role,created_at,updated_at) VALUES(?,?,?,?,?,?) RETURNING id').get(address, 'x', address, role, new Date().toISOString(), new Date().toISOString());
    const token = 'session-' + row.id, hash = [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(token)))].map(x => x.toString(16).padStart(2, '0')).join('');
    db.prepare("INSERT INTO sessions(token_hash,user_id,created_at,expires_at) VALUES(?,?,?,'2999-01-01T00:00:00Z')").run(hash, row.id, new Date().toISOString());
    return 'zl_sid=' + token;
  }
  const owner = await session('owner@example.test'), manager = await session('manager@example.test', 'manager'), member = await session('member@example.test');
  async function cloud(cookie, method = 'GET', origin = 'https://fixture.test') {
    return productionRequest({ env, request: new Request('https://fixture.test/admin/production/director', { method,
      headers: { Cookie: cookie, Origin: origin, Authorization: 'must-not-forward', 'X-Studio-Owner': 'forged-owner' } }) });
  }
  check((await cloud('')).status === 302, 'cloud studio redirects anonymous visitors to sign-in');
  check((await cloud(manager)).status === 403 && (await cloud(member)).status === 403, 'cloud owner workspace excludes managers and customers');
  check((await cloud(owner)).status === 503, 'cloud studio accurately reports pending compute activation');
  let forwarded;
  env.PRODUCTION_STUDIO_KEY = 'fixture-service-only';
  env.PRODUCTION_STUDIO = { async fetch(request) { forwarded = request; return new Response('fixture studio'); } };
  check((await cloud(owner)).status === 200 && forwarded.headers.get('X-Studio-Owner') === '1'
    && !forwarded.headers.has('Cookie') && !forwarded.headers.has('Authorization'), 'private service receives verified identity without browser credentials');
  check((await cloud(owner,'POST','https://attacker.test')).status === 403, 'cloud studio rejects cross-origin writes');
  delete env.PRODUCTION_STUDIO;
  delete env.PRODUCTION_STUDIO_KEY;
  async function call(method, path, payload, cookie = '', headers = {}) {
    const binary = payload instanceof Uint8Array;
    const request = new Request('https://fixture.test/api' + path, { method, headers: { Origin: 'https://fixture.test',
      ...(payload !== undefined ? { 'Content-Type': binary ? 'application/pdf' : 'application/json' } : {}), ...(cookie ? { Cookie: cookie } : {}), ...headers },
      body: payload === undefined ? undefined : binary || typeof payload === 'string' ? payload : JSON.stringify(payload) });
    const response = await onRequest({ request, env, waitUntil() {} });
    return { response, data: () => response.json() };
  }
  const mailer = { Authorization: 'Bearer fixture-mailer' };
  let sends = [];
  globalThis.fetch = async (url, options) => {
    assert.equal(url, 'https://api.resend.com/emails', 'No unexpected external requests');
    sends.push({ body: JSON.parse(options.body), headers: options.headers });
    return Response.json({ id: 'resend-fixture-' + sends.length });
  };

  for (const path of ['/admin/mail/status', '/admin/books', '/admin/mail/settings', '/admin/list']) {
    check((await call('GET', path)).response.status === 401, path + ' requires login');
    check((await call('GET', path, undefined, manager)).response.status === 403, path + ' excludes managers');
    check((await call('GET', path, undefined, member)).response.status === 403, path + ' excludes members');
  }
  const mime = ['From: Test Sender <sender@example.test>', 'Reply-To: replies@example.test', 'To: admin@zeanahlab.com', 'Subject: Fixture inbox', 'Message-ID: <inbox-fixture@example.test>',
    'MIME-Version: 1.0', 'Content-Type: multipart/mixed; boundary="fixture"', '', '--fixture', 'Content-Type: text/html; charset=utf-8', '',
    '<p>Hello owner</p><script>parent.alert(1)</script><img src="https://tracker.example.test/pixel">', '--fixture', 'Content-Type: text/plain; name="note.txt"',
    'Content-Disposition: attachment; filename="note.txt"', 'Content-Transfer-Encoding: base64', '', 'dGVzdA==', '--fixture--', ''].join('\r\n');
  const raw = new TextEncoder().encode(mime).buffer;
  const mailId = await storeIncoming(env, 'admin@zeanahlab.com', 'sender@example.test', raw);
  await storeIncoming(env, 'admin@zeanahlab.com', 'sender@example.test', raw);
  check(db.prepare('SELECT COUNT(*) n FROM mail_messages').get().n === 1, 'duplicate incoming delivery stores one message');
  let r = await call('GET', '/admin/mail/messages', undefined, owner);
  check((await r.data()).messages[0].subject === 'Fixture inbox', 'owner can search and list incoming mail');
  r = await call('GET', '/admin/mail/messages/' + mailId, undefined, owner);
  const message = await r.data();
  check(message.reply_to === 'replies@example.test', 'incoming Reply-To is available for the compose form');
  check(message.attachments.length === 1 && message.hasHtml, 'MIME body and attachment metadata are available');
  check((await call('GET', '/admin/mail/messages/' + mailId + '/html', undefined, owner)).response.headers.get('Content-Security-Policy').includes("default-src 'none'"), 'email HTML blocks scripts, external trackers and forms');
  check((await call('GET', message.attachments[0].url.replace('/api', ''), undefined, owner)).response.headers.get('Content-Disposition').startsWith('attachment'), 'attachments download without executing in the website origin');
  check((await call('GET', message.attachments[0].url.replace('/api', ''))).response.status === 401, 'attachments require owner authentication');
  await call('PATCH', '/admin/mail/messages/' + mailId, { unread: false, archived: true }, owner);
  check((await (await call('GET', '/admin/mail/messages?folder=archive', undefined, owner)).data()).messages.length === 1, 'archiving is reversible and messages remain readable');
  r = await call('POST', '/admin/mail/send', { to: 'sender@example.test', subject: 'Re: Fixture inbox', message: 'Here is my reply.', replyToId: mailId }, owner);
  check(r.response.status === 201, 'reply enters the existing outgoing queue');
  const replyId = (await r.data()).id;
  check(JSON.parse(db.prepare('SELECT reply_headers FROM outbox WHERE id=?').get(replyId).reply_headers)['In-Reply-To'] === '<inbox-fixture@example.test>', 'reply carries original threading headers');
  const queuedBeforeInvalid = db.prepare('SELECT COUNT(*) n FROM outbox').get().n;
  check((await call('POST', '/admin/mail/send', { to: 'sender@example.test', subject: 'Invalid schedule', message: 'Do not send', sendAt: 'invalid' }, owner)).response.status === 400
    && db.prepare('SELECT COUNT(*) n FROM outbox').get().n === queuedBeforeInvalid, 'invalid compose input cannot accidentally queue mail');
  r = await call('POST', '/admin/mail/send', { to: 'later@example.test', subject: 'Later', message: 'Scheduled fixture', sendAt: '2999-01-01T00:00:00Z' }, owner);
  const laterId = (await r.data()).id;
  const leased = await (await call('GET', '/mailer/outbox', undefined, '', mailer)).data();
  check(leased.messages.some(m => m.id === replyId) && !leased.messages.some(m => m.id === laterId), 'scheduled mail is not leased before its time');
  await call('POST', `/admin/mail/outbox/${laterId}/cancel`, {}, owner);
  check(db.prepare('SELECT status FROM outbox WHERE id=?').get(laterId).status === 'cancelled', 'waiting messages can be cancelled');

  db.prepare("INSERT INTO subscribers(email,name,marketing_consent,status,source,created_at) VALUES('optin@example.test','Reader',1,'confirmed','fixture',?)").run(new Date().toISOString());
  r = await call('POST', '/admin/campaigns', { name: 'Fixture promotion', identity: 'donovan', subject: 'Fixture offer', body: 'Hello {{name}}, a fixture promotion.' }, owner);
  const campaign = (await r.data()).id;
  check((await call('POST', `/admin/campaigns/${campaign}/queue`, {}, owner)).response.status === 409, 'promotions cannot go through Cloudflare when Resend is disconnected');
  const secret = 'whsec_' + btoa('fixture-webhook-key');
  check((await call('PATCH', '/admin/mail/settings', { apiKey: 'invalid', postalAddress: 'Do not save' }, owner)).response.status === 400
    && !db.prepare("SELECT value FROM settings WHERE key='mail.postal_address'").get(), 'invalid connection input cannot partially save settings');
  r = await call('PATCH', '/admin/mail/settings', { apiKey: 're_fixture_only', webhookSecret: secret, postalAddress: 'Fixture mailing address' }, owner);
  check(r.response.status === 200, 'owner can connect promotional sending and its postal footer');
  check(!db.prepare("SELECT value FROM settings WHERE key='mail.secret.RESEND_API_KEY'").get().value.includes('re_fixture_only'), 'provider API key is encrypted at rest');
  const visibleSettings = await (await call('GET', '/admin/mail/settings', undefined, owner)).data();
  check(visibleSettings.connected && !JSON.stringify(visibleSettings).includes('re_fixture_only'), 'saved provider secrets are never returned to the browser');
  const preview = await (await call('GET', `/admin/campaigns/${campaign}/preview`, undefined, owner)).data();
  check(preview.recipients === 1 && preview.ready, 'batch preview counts only confirmed consenting recipients');
  check((await call('POST', `/admin/campaigns/${campaign}/queue`, {}, owner)).response.status === 200, 'connected promotion queues its opted-in segment');
  const marketing = (await (await call('GET', '/mailer/outbox', undefined, '', mailer)).data()).messages.find(m => m.kind === 'campaign');
  r = await call('POST', '/mailer/marketing', { id: marketing.id }, '', mailer);
  const delivered = await r.data();
  check(delivered.status === 'sent' && sends.length === 1, 'promotions use the Resend transport');
  check(sends[0].body.headers['List-Unsubscribe-Post'] === 'List-Unsubscribe=One-Click' && sends[0].body.text.includes('Fixture mailing address'), 'promotions carry unsubscribe controls and the postal footer');
  check(sends[0].headers['Idempotency-Key'] === `zl-outbox-${marketing.id}`, 'provider retries use a stable idempotency key');
  await call('POST', '/mailer/report', { results: [{ id: marketing.id, ...delivered }] }, '', mailer);
  db.prepare('UPDATE subscribers SET marketing_consent=0 WHERE email=?').run('optin@example.test');
  db.prepare("UPDATE outbox SET status='sending' WHERE id=?").run(marketing.id);
  const withdrawn = await (await call('POST', '/mailer/marketing', { id: marketing.id }, '', mailer)).data();
  check(withdrawn.status === 'cancelled' && sends.length === 1, 'withdrawn consent is checked again immediately before promotional delivery');
  const event = JSON.stringify({ type: 'email.bounced', data: { email_id: delivered.messageId } });
  check((await call('POST', '/mail/resend-webhook', event)).response.status === 400, 'unsigned bounce reports cannot suppress a subscriber');
  const timestamp = String(Math.floor(Date.now() / 1000)), eventId = 'fixture-event';
  const hmacKey = await crypto.subtle.importKey('raw', new TextEncoder().encode('fixture-webhook-key'), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  const signature = btoa(String.fromCharCode(...new Uint8Array(await crypto.subtle.sign('HMAC', hmacKey, new TextEncoder().encode(`${eventId}.${timestamp}.${event}`)))));
  const webhookHeaders = { 'svix-id': eventId, 'svix-timestamp': timestamp, 'svix-signature': 'v1,' + signature };
  check((await call('POST', '/mail/resend-webhook', event, '', webhookHeaders)).response.status === 200, 'signed bounce report is accepted');
  await call('POST', '/mail/resend-webhook', event, '', webhookHeaders);
  check(db.prepare("SELECT COUNT(*) n FROM mail_webhook_receipts WHERE id=?").get(eventId).n === 1 && db.prepare("SELECT reason FROM suppressions WHERE email='optin@example.test'").get().reason === 'bounced', 'bounce suppression and webhook retries are recorded');

  check((await call('POST', '/admin/promos', { product: 'the-40-hour-cabin', priceKey: 'gift' }, manager)).response.status === 403, 'managers cannot create owner gift codes');
  r = await call('POST', '/admin/promos', { product: 'the-40-hour-cabin', priceKey: 'gift', maxUses: 1 }, owner);
  const code = (await r.data()).code;
  check((await call('POST', '/checkout', { product: 'the-40-hour-cabin', promoCode: code, ownerCopy: true, email: 'owner@example.test' }, owner)).response.status === 400
    && db.prepare('SELECT uses FROM promo_codes WHERE code=?').get(code).uses === 0, 'owner-copy requests cannot also consume a gift code');
  check(r.response.status === 201 && code.length >= 8, 'owner creates an unpredictable limited-use free-book code');
  check((await call('POST', '/checkout', { product: 'the-40-hour-cabin', price: 'gift', email: 'gift@example.test' })).response.status === 404, 'free gift price cannot be selected without a code');
  r = await call('POST', '/checkout', { product: 'the-40-hour-cabin', promoCode: code, email: 'gift@example.test' });
  const gift = await r.data();
  check(r.response.status === 201 && gift.gift && gift.url.startsWith('/thanks/'), 'a valid code bypasses card checkout and produces the normal receipt');
  const giftOrder = db.prepare("SELECT * FROM orders WHERE provider='gift'").get();
  check(giftOrder.status === 'paid' && giftOrder.amount_cents === 0 && db.prepare('SELECT uses FROM promo_codes WHERE code=?').get(code).uses === 1, 'gift use is reserved once and the order costs zero');
  check((await call('GET', gift.url.replace('/thanks/', '/orders/').replace('?', '/download?'))).response.status === 200, 'gift recipient can download the real book through its receipt key');
  check((await call('POST', '/checkout', { product: 'the-40-hour-cabin', promoCode: code, email: 'other-gift@example.test' })).response.status === 400, 'exhausted gift code cannot grant another copy');
  check(sends.length === 1, 'gift and account messages never call the promotional provider');

  for (let i = 0; i < 105; i++) db.prepare("INSERT INTO subscribers(email,status,source,created_at) VALUES(?,'unconfirmed','pagination-fixture',?)").run(`page-${String(i).padStart(3,'0')}@example.test`, new Date().toISOString());
  const firstPage = await (await call('GET', '/admin/list?status=unconfirmed&q=page-', undefined, owner)).data();
  const nextPage = await (await call('GET', '/admin/list?status=unconfirmed&q=page-&before=' + firstPage.next, undefined, owner)).data();
  check(firstPage.subscribers.length === 100 && nextPage.subscribers.length === 5
    && new Set([...firstPage.subscribers,...nextPage.subscribers].map(s => s.id)).size === 105, 'subscriber pagination and search can reach the full list');
  check(firstPage.total > 105 && firstPage.counts.unconfirmed >= 105, 'subscriber totals count the database rather than one page');
  const tieTime = '2026-12-09T12:00:00.000Z';
  for (let i = 0; i < 51; i++) db.prepare('INSERT INTO mail_messages(id,mailbox,from_email,to_email,subject,preview,received_at,object_key) VALUES(?,?,?,?,?,?,?,?)').run('page-' + String(i).padStart(3,'0'), 'admin@zeanahlab.com', 'pages@example.test','admin@zeanahlab.com','pagination-fixture','',tieTime,'unused');
  const mailPage = await (await call('GET','/admin/mail/messages?q=pagination-fixture',undefined,owner)).data();
  const mailNext = await (await call('GET','/admin/mail/messages?q=pagination-fixture&before='+encodeURIComponent(mailPage.next),undefined,owner)).data();
  check(mailPage.messages.length === 50 && mailNext.messages.length === 1, 'mail pagination does not skip messages received at the same time');

  await call('POST', '/admin/books/studio/layout', { title: 'Fixture layout', pages: 2 }, owner);
  r = await call('GET', '/admin/books/studio/layout/fixture-layout', undefined, owner);
  const layout = await r.data(), layoutRevision = r.response.headers.get('ETag');
  layout.title = 'Revised fixture layout';
  check((await call('PUT','/admin/books/studio/layout/fixture-layout',layout,owner,{'If-Match':layoutRevision})).response.status === 200
    && db.prepare("SELECT title FROM book_projects WHERE key='fixture-layout'").get().title === layout.title, 'layout revisions save and update their book title');
  layout.pages[0].frames.push({ kind: 'image', x: 0, y: 0, w: 1, h: 1, src: 'https://external.example.test/tracker.png' });
  check((await call('PUT','/admin/books/studio/layout/fixture-layout',layout,owner,{'If-Match':'2'})).response.status === 400, 'layout images must come from the private book library');

  r = await call('POST', '/admin/books/import', { books: [{ key: 'complete', source_key: 'complete', title: 'Fixture manuscript', kind: 'manuscript', documents: [{ path: 'books/the-40-hour-cabin/manuscript/fixture.md', title: 'Fixture chapter', text: '# Original\n\nA fixture chapter.' }] }] }, owner);
  check(r.response.status === 201, 'existing book manuscript bundle imports privately');
  const computedTokens = { 'fixture.value': 'actual computed fixture', 'fixture.large': 'x'.repeat(165000) };
  check((await call('POST', '/admin/books/import', { books: [{key:'complete',title:'Fixture manuscript',documents:[]}],tokens:computedTokens }, owner)).response.status === 201
    && db.prepare("SELECT value FROM settings WHERE key='books.tokens_object'").get().value.startsWith('books/tokens/'), 'large computed token tables stay in private R2 rather than D1 SQL');
  check((await (await call('POST','/admin/books/studio/fill',{text:'Value: {{fixture.value}}'},owner)).data()).text === 'Value: actual computed fixture', 'book previews resolve their canonical computed tokens');
  const chapterPath = '/admin/books/studio/chapter?book=complete&path=books%2Fthe-40-hour-cabin%2Fmanuscript%2Ffixture.md';
  const chapter = await (await call('GET', chapterPath, undefined, owner)).data();
  const save = { book: 'complete', path: 'books/the-40-hour-cabin/manuscript/fixture.md', text: '# Revised', revision: chapter.revision };
  check((await call('PUT', '/admin/books/studio/chapter', save, owner)).response.status === 200, 'chapter edits save as a new revision');
  check((await call('PUT', '/admin/books/studio/chapter', save, owner)).response.status === 409, 'a stale editor cannot overwrite another save');
  const d = db.prepare("SELECT * FROM book_documents WHERE book_key='complete'").get();
  r = await call('POST', `/admin/books/documents/${d.id}/restore`, { revision: 1, expectedRevision: 2 }, owner);
  check(r.response.status === 200 && (await r.data()).revision === 3 && db.prepare('SELECT COUNT(*) n FROM book_revisions WHERE document_id=?').get(d.id).n === 3, 'restoring keeps both old and current revisions');
  check((await call('POST', '/admin/books/studio/build', { book: 'complete' }, owner)).response.status === 409, 'the UI cannot promise a PDF before a renderer is connected');
  env.BOOK_BUILDER_TOKEN = 'fixture-renderer';
  await call('POST', '/admin/books/studio/build', { book: 'complete' }, owner);
  check((await call('POST', '/book-builder/claim', {})).response.status === 401, 'build queue is protected by its separate renderer token');
  const renderer = { Authorization: 'Bearer fixture-renderer' };
  const job = (await (await call('POST', '/book-builder/claim', {}, '', renderer)).data()).job;
  const source = await (await call('GET', `/book-builder/jobs/${job.id}/source`, undefined, '', renderer)).data();
  check(source.documents[0].text.includes('Original'), 'renderer receives an immutable snapshot of the requested revision');
  check((await call('POST', `/book-builder/jobs/${job.id}/result`, { status: 'done' }, '', renderer)).response.status === 409, 'a build cannot complete without its PDF');
  await call('PUT', `/book-builder/jobs/${job.id}/pdf`, new TextEncoder().encode('%PDF-1.7\nnew fixture proof'), '', renderer);
  check((await call('PUT', `/book-builder/jobs/${job.id}/pdf`, new TextEncoder().encode('%PDF-1.7\nreplacement'), '', renderer)).response.status === 409, 'a filed proof cannot be overwritten');
  await call('POST', `/book-builder/jobs/${job.id}/result`, { status: 'done', log: 'Fixture proof' }, '', renderer);
  check((await call('GET', `/admin/books/proofs/${job.id}`)).response.status === 401, 'unpublished book proofs are owner-only');
  check((await call('GET', `/admin/books/proofs/${job.id}`, undefined, owner)).response.status === 200, 'owner can review a completed PDF');
  check((await call('POST', '/admin/books/complete/publish', { buildId: job.id, product: 'the-40-hour-cabin' }, owner)).response.status === 200, 'owner can publish the reviewed proof as a shop edition');
  check(books.values.has('the-40-hour-cabin.pdf') && db.prepare("SELECT file_key FROM products WHERE slug='the-40-hour-cabin'").get().file_key.startsWith('editions/'), 'publishing retains the old PDF under its original key');
  env.BOOK_BUILD_MODE = 'cloud';
  await call('POST','/admin/books/studio/build',{book:'complete'},owner);
  const localClaim = await (await call('POST','/book-builder/claim',{},'',renderer)).data();
  const pendingCloud = await (await call('GET','/book-builder/pending?renderer=cloud',undefined,'',renderer)).data();
  check(localClaim.job === null && pendingCloud.pending, 'local worker cannot consume a cloud-targeted book job');
  const cloudClaim = await (await call('POST','/book-builder/claim',{renderer:'cloud'},'',renderer)).data();
  check(Boolean(cloudClaim.job) && (await (await call('GET','/book-builder/pending?renderer=cloud',undefined,'',renderer)).data()).pending === false, 'cloud queue can wake only when a waiting cloud job exists');
  await (await import('./test_club.mjs')).testClub({ call, check, owner, manager, member });
  await (await import('./test_coaching.mjs')).testCoaching({ call, check, db, env, owner, manager });
  console.log(`RESULT: ${checks} owner-app checks passed`);
} finally { db.close(); await rm(temp, { recursive: true, force: true }); }
