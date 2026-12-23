import { type Ctx, HttpError, text } from './http';
import { requireOwner } from './auth';
import { fromB64url, b64url } from './crypto';
import { audit, getSetting, setSetting } from './ops';

async function encryptionKey(ctx: Ctx) {
  if (!ctx.env.SESSION_SECRET) throw new HttpError(503, 'Secret storage is not configured.');
  const material = await crypto.subtle.digest('SHA-256', new TextEncoder().encode('mail-connections:v1:' + ctx.env.SESSION_SECRET));
  return crypto.subtle.importKey('raw', material, 'AES-GCM', false, ['encrypt', 'decrypt']);
}
export async function mailSecret(ctx: Ctx, name: 'RESEND_API_KEY' | 'RESEND_WEBHOOK_SECRET') {
  if (ctx.env[name]) return ctx.env[name]!;
  const stored = await getSetting(ctx, `mail.secret.${name}`);
  if (!stored) return '';
  try {
    const [iv, content] = stored.split('.');
    const value = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: fromB64url(iv) }, await encryptionKey(ctx), fromB64url(content));
    return new TextDecoder().decode(value);
  } catch { throw new HttpError(503, 'Reconnect Resend: the saved connection could not be opened.'); }
}
export async function marketingReady(ctx: Ctx) {
  return Boolean(ctx.env.RESEND_API_KEY || await getSetting(ctx, 'mail.secret.RESEND_API_KEY'));
}
export async function postalAddress(ctx: Ctx) { return await getSetting(ctx, 'mail.postal_address') || ctx.env.MAIL_POSTAL_ADDRESS || ''; }

export async function getMailSettings(ctx: Ctx) {
  requireOwner(ctx);
  return { postalAddress: await postalAddress(ctx), connected: await marketingReady(ctx),
    webhookConnected: Boolean(ctx.env.RESEND_WEBHOOK_SECRET || await getSetting(ctx, 'mail.secret.RESEND_WEBHOOK_SECRET')) };
}
export async function saveMailSettings(ctx: Ctx, b: Record<string, unknown>) {
  requireOwner(ctx);
  const address = 'postalAddress' in b ? text(b, 'postalAddress', { max: 600 }) || '' : undefined;
  const secrets: [string, string][] = [];
  for (const [field, name] of [['apiKey','RESEND_API_KEY'],['webhookSecret','RESEND_WEBHOOK_SECRET']] as const) {
    const value = text(b, field, { max: 500 });
    if (!value) continue;
    if ((name === 'RESEND_API_KEY' && !value.startsWith('re_')) || (name === 'RESEND_WEBHOOK_SECRET' && !value.startsWith('whsec_'))) throw new HttpError(400, `Check the ${field === 'apiKey' ? 'Resend API key' : 'webhook signing secret'}.`);
    secrets.push([name, value]);
  }
  // Validate every field before persisting any part of the connection.
  const key = secrets.length ? await encryptionKey(ctx) : null;
  if (address !== undefined) await setSetting(ctx, 'mail.postal_address', address);
  for (const [name, value] of secrets) {
    const iv = crypto.getRandomValues(new Uint8Array(12));
    const ciphertext = await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key!, new TextEncoder().encode(value));
    await setSetting(ctx, `mail.secret.${name}`, `${b64url(iv)}.${b64url(ciphertext)}`);
  }
  await audit(ctx, 'mail.settings', 'mail', { connectionUpdated: Boolean(b.apiKey), webhookUpdated: Boolean(b.webhookSecret) });
  return { ok: true };
}
