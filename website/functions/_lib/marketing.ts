import { type Ctx, HttpError, body, json, nowIso } from './http';
import { mayMail, subscriberToken, suppress } from './mail';
import { sameString } from './crypto';
import api from './routes';
import { mailSecret } from './mail_settings';

api.post('/mailer/marketing', async ctx => {
  const token = ctx.request.headers.get('Authorization')?.replace(/^Bearer /, '') || '';
  if (!ctx.env.MAILER_TOKEN || !sameString(token, ctx.env.MAILER_TOKEN)) throw new HttpError(401, 'Not the mail program.');
  const apiKey = await mailSecret(ctx, 'RESEND_API_KEY');
  if (!apiKey) return json({ status: 'retry', error: 'Resend is not connected.' });
  const b = await body(ctx);
  const row = await ctx.env.DB.prepare(`SELECT o.*,s.email,s.name,s.marketing_consent,s.status subscriber_status,
    i.from_email,i.from_name,i.reply_to,i.archive_bcc FROM outbox o JOIN subscribers s ON s.id=o.subscriber_id
    JOIN identities i ON i.key=o.identity WHERE o.id=? AND o.status='sending' AND o.kind IN ('campaign','sequence')`)
    .bind(b.id).first<any>();
  if (!row) throw new HttpError(409, 'This promotional message is not leased for delivery.');
  const why = await mayMail(ctx, { ...row, status: row.subscriber_status }, row.kind);
  if (why) return json({ status: 'cancelled', error: why });
  const base = (ctx.env.PUBLIC_URL || ctx.url.origin).replace(/\/$/, '');
  const unsub = `${base}/api/u/${await subscriberToken(ctx.env, 'unsub', row.subscriber_id)}`;
  const r = await fetch('https://api.resend.com/emails', { method: 'POST', headers: {
    Authorization: `Bearer ${apiKey}`, 'Content-Type': 'application/json', 'Idempotency-Key': `zl-outbox-${row.id}`,
  }, body: JSON.stringify({ from: `${row.from_name} <${row.from_email}>`, to: [row.to_email], subject: row.subject,
    html: row.html, text: row.text, ...(row.reply_to ? { reply_to: row.reply_to } : {}), ...(row.archive_bcc ? { bcc: [row.archive_bcc] } : {}),
    headers: { 'List-Unsubscribe': `<${unsub}>`, 'List-Unsubscribe-Post': 'List-Unsubscribe=One-Click' },
  }) });
  const result = await r.json() as { id?: string; message?: string };
  if (r.ok) return json({ status: 'sent', messageId: result.id });
  return json({ status: r.status === 422 ? 'failed' : 'retry', error: `Resend ${r.status}: ${String(result.message || 'Delivery failed').slice(0, 200)}` });
});

async function verifyWebhook(ctx: Ctx, raw: string) {
  const secret = await mailSecret(ctx, 'RESEND_WEBHOOK_SECRET');
  if (!secret) throw new HttpError(503, 'Webhook verification is not configured.');
  const id = ctx.request.headers.get('svix-id') || '', timestamp = ctx.request.headers.get('svix-timestamp') || '';
  if (!id || !/^\d+$/.test(timestamp) || Math.abs(Date.now() / 1000 - Number(timestamp)) > 300) throw new HttpError(400, 'Invalid webhook.');
  let key: CryptoKey;
  try { key = await crypto.subtle.importKey('raw', Uint8Array.from(atob(secret.replace(/^whsec_/, '')), c => c.charCodeAt(0)), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']); }
  catch { throw new HttpError(400, 'Invalid webhook.'); }
  const signed = await crypto.subtle.sign('HMAC', key, new TextEncoder().encode(`${id}.${timestamp}.${raw}`));
  const expected = btoa(String.fromCharCode(...new Uint8Array(signed)));
  if (!(ctx.request.headers.get('svix-signature') || '').split(' ').some(s => s.startsWith('v1,') && sameString(s.slice(3), expected))) throw new HttpError(400, 'Invalid webhook.');
  return id;
}
api.post('/mail/resend-webhook', async ctx => {
  const raw = await ctx.request.text(), id = await verifyWebhook(ctx, raw);
  let event: any;
  try { event = JSON.parse(raw); } catch { throw new HttpError(400, 'Invalid webhook.'); }
  if (await ctx.env.DB.prepare('SELECT 1 FROM mail_webhook_receipts WHERE id=?').bind(id).first()) return json({ ok: true });
  const row = await ctx.env.DB.prepare('SELECT id,to_email FROM outbox WHERE message_id=?').bind(event.data?.email_id || '').first<{ id: number; to_email: string }>();
  if (row) {
    if (event.type === 'email.bounced' || event.type === 'email.complained') {
      const reason = event.type === 'email.bounced' ? 'bounced' : 'complained';
      await suppress(ctx, row.to_email, reason);
      await ctx.env.DB.prepare('UPDATE outbox SET status=?,error=? WHERE id=?').bind(reason === 'bounced' ? 'bounced' : 'failed', reason, row.id).run();
    }
    await ctx.env.DB.prepare('INSERT INTO email_events(outbox_id,kind,detail,created_at) VALUES(?,?,?,?)').bind(row.id, String(event.type || '').replace('email.', ''), id, nowIso()).run();
  }
  await ctx.env.DB.prepare('INSERT INTO mail_webhook_receipts(id,received_at) VALUES(?,?) ON CONFLICT DO NOTHING').bind(id, nowIso()).run();
  return json({ ok: true });
});
