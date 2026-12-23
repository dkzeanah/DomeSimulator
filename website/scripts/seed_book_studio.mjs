// Copy an exported shelf into explicitly named private Cloudflare resources.
// Existing online documents are retained; this is import/bootstrap, never a reset.
import { readFile, writeFile, mkdtemp, rm } from 'node:fs/promises';
import { resolve, join } from 'node:path';
import { spawn } from 'node:child_process';
import { randomUUID } from 'node:crypto';
const [database, bucket, filename] = process.argv.slice(2);
if (!database || !bucket || !filename) throw new Error('Usage: node seed_book_studio.mjs <database-id> <private-bucket> <source-bundle.json>');
const site = resolve(import.meta.dirname, '..'), cli = join(process.env.APPDATA, 'npm/node_modules/cf/bin/cf');
const source = JSON.parse(await readFile(resolve(filename), 'utf8'));
const temp = await mkdtemp(join(site, 'private/book-import-'));
const account = 'ab55aac2f343a6342657aac1b34713f8';
async function cf(args) {
  return new Promise((done, fail) => {
    const p = spawn(process.execPath, [cli, ...args], { env: { ...process.env, CLOUDFLARE_ACCOUNT_ID: account }, windowsHide: true });
    let output = '', errors = '';
    p.stdout.on('data', b => output += b); p.stderr.on('data', b => errors += b);
    p.on('error', fail); p.on('exit', code => code === 0 ? done(output) : fail(new Error(`Cloudflare ${args.slice(0, 3).join(' ')} failed (${code}). ${errors.slice(-500)}`)));
  });
}
async function query(sql) { return JSON.parse(await cf(['d1','query',database,'--sql',sql])); }
const literal = value => value == null ? 'NULL' : "'" + String(value).replaceAll("'", "''") + "'";
const sqlInsert = (table, row) => `INSERT INTO ${table}(${Object.keys(row).join(',')}) VALUES(${Object.values(row).map(literal).join(',')}) ON CONFLICT DO NOTHING;`;
async function upload(key, content, type = 'text/plain') {
  const file = join(temp, randomUUID()); await writeFile(file, content);
  await cf(['r2','objects','put',key,'--bucket-name',bucket,'--file',file,'--content-type',type]);
}
async function parallel(items, action, limit = 4) {
  let n = 0;
  await Promise.all(Array.from({ length: limit }, async () => { while (n < items.length) await action(items[n++]); }));
}
try {
  const existing = (await query('SELECT book_key,path FROM book_documents;'))[0].results;
  const known = new Set(existing.map(d => d.book_key + ':' + d.path));
  let sql = '', count = 0;
  const staged = [];
  for (const book of source.books) {
    const stamp = new Date().toISOString();
    sql += sqlInsert('book_projects', { key: book.key, title: book.title, kind: book.kind, source_key: book.source_key || book.key, created_at: stamp, updated_at: stamp });
    const docs = book.kind === 'layout' ? [{ path: 'layout.json', title: book.title, text: JSON.stringify(book.layout) }] : book.documents;
    for (const doc of docs) {
      if (known.has(book.key + ':' + doc.path)) continue;
      const id = randomUUID(), key = `books/revisions/${id}/1-import.txt`;
      staged.push({ key, text: doc.text });
      sql += sqlInsert('book_documents', { id, book_key: book.key, path: doc.path, title: doc.title, revision: 1, object_key: key, words: doc.text.trim().split(/\s+/).length, updated_at: stamp });
      sql += sqlInsert('book_revisions', { document_id: id, revision: 1, object_key: key, saved_at: stamp, saved_by: null });
      count++;
    }
  }
  await parallel(staged, item => upload(item.key, item.text));
  // Keep command arguments below Windows' native length limit.
  const statements = sql.match(/INSERT INTO[\s\S]*?ON CONFLICT DO NOTHING;/g) || [];
  for (let n = 0; n < statements.length; n += 20) await query(statements.slice(n, n + 20).join('\n'));
  const assets = (await query('SELECT source_path FROM book_assets;'))[0].results;
  const haveAssets = new Set(assets.map(a => a.source_path));
  const types = { png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg', svg: 'image/svg+xml', webp: 'image/webp' };
  for (const asset of source.assets || []) {
    if (haveAssets.has(asset.sourcePath)) continue;
    const id = randomUUID(), key = `books/assets/${id}.${asset.ext}`;
    await upload(key, Buffer.from(asset.data, 'base64'), types[asset.ext]);
    await query(sqlInsert('book_assets', { id, name: asset.name, source_path: asset.sourcePath, object_key: key, mime_type: types[asset.ext], created_at: new Date().toISOString() }));
  }
  const hasTokens = (await query("SELECT key FROM settings WHERE key IN ('books.tokens','books.tokens_object');"))[0].results.length;
  if (source.tokens && !hasTokens) {
    const key = `books/tokens/${randomUUID()}.json`;
    await upload(key, JSON.stringify(source.tokens), 'application/json');
    await query(`INSERT INTO settings(key,value,updated_at) VALUES('books.tokens_object',${literal(key)},${literal(new Date().toISOString())}) ON CONFLICT(key) DO NOTHING;`);
  }
  console.log(`Imported ${count} new documents into ${database}; existing online revisions were retained.`);
} finally { await rm(temp, { recursive: true, force: true }); }
