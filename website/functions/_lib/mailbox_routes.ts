import { requireOwner } from './auth';
import { type Ctx, HttpError, body, email, json, nowIso, text } from './http';
import { enqueue } from './mail';
import { audit } from './ops';
import api from './routes';
import type { StoredMail } from './mail_store';
import { getMailSettings, saveMailSettings, marketingReady, postalAddress } from './mail_settings';

api.get('/admin/mail/settings', async ctx => json(await getMailSettings(ctx)));
api.patch('/admin/mail/settings', async ctx => json(await saveMailSettings(ctx, await body(ctx))));

async function incoming(ctx: Ctx) {
  requireOwner(ctx);
  const row = await ctx.env.DB.prepare('SELECT * FROM mail_messages WHERE id=?').bind(ctx.params.id).first<Record<string, any>>();
  if (!row) throw new HttpError(404, 'No such message.');
  const object = await ctx.env.PRIVATE?.get(row.object_key);
  if (!object) throw new HttpError(503, 'This message is temporarily unavailable.');
  return { row, content: await object.json<StoredMail>() };
}

api.get('/admin/mail/status', async ctx => {
  requireOwner(ctx);
  const unread = await ctx.env.DB.prepare('SELECT COUNT(*) n FROM mail_messages WHERE unread=1 AND archived=0').first<{ n: number }>();
  return json({ storageConfigured: Boolean(ctx.env.PRIVATE), marketingConfigured: await marketingReady(ctx),
    postalAddressSet: Boolean(await postalAddress(ctx)), unread: unread?.n || 0 });
});

api.get('/admin/mail/messages', async ctx => {
  requireOwner(ctx);
  const folder = ctx.url.searchParams.get('folder') || 'inbox', q = (ctx.url.searchParams.get('q') || '').slice(0, 200);
  const before = ctx.url.searchParams.get('before') || '9999';
  if (folder === 'sent' || folder === 'queued') {
    const rows = (await ctx.env.DB.prepare(`SELECT id,to_email,subject,kind,status,error,created_at,sent_at,not_before,
      SUBSTR(text,1,180) preview FROM outbox WHERE ${folder === 'sent' ? "status IN ('sent','bounced','failed','cancelled')" : "status IN ('queued','sending')"}
      AND id < ? AND (subject LIKE ? OR to_email LIKE ?) ORDER BY id DESC LIMIT 50`)
      .bind(before === '9999' ? Number.MAX_SAFE_INTEGER : Number(before), `%${q}%`, `%${q}%`).all()).results;
    return json({ messages: rows, next: rows.length === 50 ? String(rows.at(-1)!.id) : null });
  }
  const condition = folder === 'archive' ? 'archived=1' : folder === 'starred' ? 'starred=1' : 'archived=0';
  const [beforeTime, beforeId] = before.split('|');
  const rows = (await ctx.env.DB.prepare(`SELECT * FROM mail_messages WHERE ${condition} AND (received_at < ? OR (received_at = ? AND id < ?))
    AND (subject LIKE ? OR from_email LIKE ? OR preview LIKE ?) ORDER BY received_at DESC,id DESC LIMIT 50`)
    .bind(beforeTime, beforeTime, beforeId || '', `%${q}%`, `%${q}%`, `%${q}%`).all()).results;
  return json({ messages: rows, next: rows.length === 50 ? `${rows.at(-1)!.received_at}|${rows.at(-1)!.id}` : null });
});

api.get('/admin/mail/messages/:id', async ctx => {
  const { row, content } = await incoming(ctx);
  return json({ ...row, reply_to: content.replyTo || row.from_email, text: content.text, hasHtml: Boolean(content.html), attachments: content.attachments.map((a, i) =>
    ({ name: a.name, size: a.size, url: `/api/admin/mail/messages/${row.id}/attachments/${i}` })) });
});
api.patch('/admin/mail/messages/:id', async ctx => {
  requireOwner(ctx);
  const b = await body(ctx);
  for (const key of ['unread', 'starred', 'archived'] as const) if (typeof b[key] === 'boolean') {
    await ctx.env.DB.prepare(`UPDATE mail_messages SET ${key}=? WHERE id=?`).bind(b[key] ? 1 : 0, ctx.params.id).run();
  }
  return json({ ok: true });
});
api.get('/admin/mail/messages/:id/html', async ctx => {
  const { content } = await incoming(ctx);
  // HTTP CSP cannot be removed by email markup. No scripts, tracking pixels or forms.
  return new Response(content.html || content.text.replace(/&/g, '&amp;').replace(/</g, '&lt;'), { headers: {
    'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store',
    'Content-Security-Policy': "default-src 'none'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'; sandbox",
    'Referrer-Policy': 'no-referrer', 'X-Content-Type-Options': 'nosniff',
  } });
});
api.get('/admin/mail/messages/:id/attachments/:index', async ctx => {
  const { content } = await incoming(ctx), a = content.attachments[Number(ctx.params.index)];
  if (!a) throw new HttpError(404, 'No such attachment.');
  const object = await ctx.env.PRIVATE?.get(a.key);
  if (!object) throw new HttpError(404, 'No such attachment.');
  return new Response(object.body, { headers: { 'Content-Type': 'application/octet-stream', 'Cache-Control': 'no-store',
    'Content-Disposition': `attachment; filename*=UTF-8''${encodeURIComponent(a.name)}`, 'X-Content-Type-Options': 'nosniff' } });
});
api.get('/admin/mail/outbox/:id', async ctx => {
  requireOwner(ctx);
  const row = await ctx.env.DB.prepare('SELECT o.*,i.from_email FROM outbox o JOIN identities i ON i.key=o.identity WHERE o.id=?').bind(ctx.params.id).first();
  if (!row) throw new HttpError(404, 'No such message.');
  return json(row);
});
api.post('/admin/mail/send', async ctx => {
  requireOwner(ctx);
  const b = await body(ctx), to = email(b, 'to'), identity = text(b, 'identity', { max: 40 }) || 'donovan';
  if (!await ctx.env.DB.prepare('SELECT 1 FROM identities WHERE key=?').bind(identity).first()) throw new HttpError(400, 'Choose a sending address.');
  const subject = text(b, 'subject', { max: 300, required: true })!, message = text(b, 'message', { max: 100000, required: true })!;
  const headers: Record<string, string> = {};
  if (b.replyToId) {
    ctx.params.id = String(b.replyToId);
    const { content } = await incoming(ctx);
    if (content.messageId) {
      headers['In-Reply-To'] = content.messageId.replace(/[\r\n]/g, '').slice(0, 500);
      headers.References = `${content.references} ${content.messageId}`.replace(/[\r\n]/g, '').trim().slice(-1800);
    }
  }
  let due: string | null = null;
  if (b.sendAt) {
    if (!Number.isFinite(Date.parse(String(b.sendAt)))) throw new HttpError(400, 'Choose a valid sending time.');
    due = new Date(String(b.sendAt)).toISOString();
  }
  const sub = await ctx.env.DB.prepare(`INSERT INTO subscribers(email,name,marketing_consent,source,created_at)
    VALUES(?,NULL,0,'owner-mail',?) ON CONFLICT(email) DO UPDATE SET email=excluded.email RETURNING id,email,name,marketing_consent,status`)
    .bind(to, nowIso()).first<any>();
  const queued = await enqueue(ctx, { sub, identity, kind: 'transactional', subject, body: message, headers, origin: 'owner', notBefore: due });
  if (!queued.id) throw new HttpError(409, `This address cannot be mailed: ${queued.why}.`);
  await audit(ctx, 'mail.compose', `outbox:${queued.id}`, { scheduled: due });
  return json({ id: queued.id, status: 'queued' }, 201);
});
api.post('/admin/mail/outbox/:id/cancel', async ctx => {
  requireOwner(ctx);
  const r = await ctx.env.DB.prepare("UPDATE outbox SET status='cancelled' WHERE id=? AND status='queued'").bind(ctx.params.id).run();
  if (!r.meta.changes) throw new HttpError(409, 'Only a waiting message can be cancelled.');
  await audit(ctx, 'mail.cancel', `outbox:${ctx.params.id}`);
  return json({ ok: true });
});
