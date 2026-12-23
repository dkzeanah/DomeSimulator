import PostalMime from 'postal-mime';

export interface MailStoreEnv { DB: D1Database; PRIVATE?: R2Bucket }
export interface StoredMail {
  text: string; html: string; messageId: string; references: string; inReplyTo: string; replyTo?: string;
  attachments: { name: string; type: string; key: string; size: number }[];
}

/** The original MIME and attachments stay in private R2. D1 holds only searchable metadata. */
export async function storeIncoming(env: MailStoreEnv, to: string, from: string, raw: ArrayBuffer) {
  if (!env.PRIVATE) throw new Error('Private mail storage is not configured');
  const digest = await crypto.subtle.digest('SHA-256', raw);
  const hash = [...new Uint8Array(digest)].map(n => n.toString(16).padStart(2, '0')).join('');
  const id = hash + '-' + to.toLowerCase().split('@')[0];
  if (await env.DB.prepare('SELECT 1 FROM mail_messages WHERE id=?').bind(id).first()) return id;
  const parsed = await PostalMime.parse(raw);
  const prefix = `inbox/${id}`;
  const attachments: StoredMail['attachments'] = [];
  for (const [n, a] of (parsed.attachments || []).entries()) {
    const key = `${prefix}/attachments/${n}`;
    const content = a.content as ArrayBuffer;
    await env.PRIVATE.put(key, content, { httpMetadata: { contentType: a.mimeType || 'application/octet-stream' } });
    attachments.push({ name: a.filename || `attachment-${n + 1}`, type: a.mimeType || 'application/octet-stream', key, size: content.byteLength });
  }
  const message: StoredMail = {
    text: parsed.text || '', html: parsed.html || '', messageId: parsed.messageId || '',
    references: parsed.references || '', inReplyTo: parsed.inReplyTo || '', replyTo: parsed.replyTo?.[0]?.address || '', attachments,
  };
  await env.PRIVATE.put(`${prefix}/raw.eml`, raw, { httpMetadata: { contentType: 'message/rfc822' } });
  await env.PRIVATE.put(`${prefix}/message.json`, JSON.stringify(message), { httpMetadata: { contentType: 'application/json' } });
  await env.DB.prepare(`INSERT INTO mail_messages
    (id,mailbox,from_email,from_name,to_email,subject,preview,message_id,received_at,object_key,attachment_count)
    VALUES(?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING`).bind(
    id, to.toLowerCase(), parsed.from?.address || from, parsed.from?.name || '', to,
    parsed.subject || '(no subject)', (parsed.text || '').replace(/\s+/g, ' ').slice(0, 220),
    parsed.messageId || null, new Date().toISOString(), `${prefix}/message.json`, attachments.length,
  ).run();
  return id;
}
