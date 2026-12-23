import { requireOwner } from './auth';
import { HttpError, body, json, text } from './http';
import { audit } from './ops';
import api from './routes';
import { marketingReady, postalAddress } from './mail_settings';

api.patch('/admin/campaigns/:id', async ctx => {
  requireOwner(ctx);
  const b = await body(ctx);
  const c = await ctx.env.DB.prepare("SELECT * FROM campaigns WHERE id=? AND status='draft'").bind(ctx.params.id).first<any>();
  if (!c) throw new HttpError(409, 'Only an unsent draft can be edited.');
  let due: string | null = null;
  if (b.sendAt) {
    if (!Number.isFinite(Date.parse(String(b.sendAt)))) throw new HttpError(400, 'Choose a valid sending time.');
    due = new Date(String(b.sendAt)).toISOString();
  }
  await ctx.env.DB.prepare('UPDATE campaigns SET subject=?,body=?,name=?,not_before=? WHERE id=?')
    .bind(text(b, 'subject', { max: 160 }) || c.subject, text(b, 'body', { max: 20000 }) || c.body,
      text(b, 'name', { max: 80 }) || c.name, due, c.id).run();
  return json({ ok: true });
});
api.get('/admin/campaigns/:id/preview', async ctx => {
  requireOwner(ctx);
  const c = await ctx.env.DB.prepare('SELECT * FROM campaigns WHERE id=?').bind(ctx.params.id).first<any>();
  if (!c) throw new HttpError(404, 'No such campaign.');
  const segment = JSON.parse(c.segment || '{}') as { tags?: string[]; source?: string };
  let sql = "SELECT COUNT(*) n FROM subscribers s WHERE status='confirmed' AND marketing_consent=1 AND NOT EXISTS(SELECT 1 FROM suppressions x WHERE x.email=s.email)";
  const args: unknown[] = [];
  if (segment.source) { sql += ' AND first_source=?'; args.push(segment.source); }
  for (const tag of segment.tags || []) { sql += ' AND EXISTS(SELECT 1 FROM subscriber_tags t WHERE t.subscriber_id=s.id AND t.tag=?)'; args.push(tag); }
  const count = await ctx.env.DB.prepare(sql).bind(...args).first<{ n: number }>();
  return json({ subject: c.subject, body: c.body, recipients: count?.n || 0, sendAt: c.not_before,
    ready: Boolean(await marketingReady(ctx) && await postalAddress(ctx)), segment });
});
api.post('/admin/campaigns/:id/cancel', async ctx => {
  requireOwner(ctx);
  const result = await ctx.env.DB.prepare("UPDATE outbox SET status='cancelled' WHERE campaign_id=? AND status='queued'").bind(ctx.params.id).run();
  await ctx.env.DB.prepare("UPDATE campaigns SET status='cancelled' WHERE id=? AND status='queued'").bind(ctx.params.id).run();
  await audit(ctx, 'campaign.cancel', `campaign:${ctx.params.id}`, { cancelled: result.meta.changes });
  return json({ cancelled: result.meta.changes });
});
