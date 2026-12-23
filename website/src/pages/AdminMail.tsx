import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import AdminNav from '../components/AdminNav';
import OwnerOnly from '../components/OwnerOnly';
import { ErrorLine, Panel } from '../components/ui';
import { api } from '../lib/api';
import { useSession } from '../lib/session';

type Message = { id: string | number; subject: string; from_email?: string; from_name?: string; reply_to?: string; to_email: string; preview: string;
  received_at?: string; created_at?: string; unread?: number; starred?: number; archived?: number; text?: string; status?: string;
  error?: string; hasHtml?: boolean; attachments?: { name: string; size: number; url: string }[] };
type Status = { storageConfigured: boolean; marketingConfigured: boolean; unread: number };
const empty = { to: '', identity: 'donovan', subject: '', message: '', sendAt: '', replyToId: '' };

function MailSettings({ onSaved }: { onSaved: () => void }) {
  const [settings, setSettings] = useState({ postalAddress: '', connected: false, webhookConnected: false });
  const [apiKey, setApiKey] = useState(''), [webhookSecret, setWebhookSecret] = useState(''), [error, setError] = useState<string | null>(null), [busy, setBusy] = useState(false);
  useEffect(() => { void api<typeof settings>('/admin/mail/settings').then(setSettings).catch(e => setError(e.message)); }, []);
  return <Panel title="Mail settings"><form className="grid gap-3 text-sm" onSubmit={async e => {
    e.preventDefault(); setBusy(true); setError(null);
    try { await api('/admin/mail/settings', { method: 'PATCH', body: { postalAddress: settings.postalAddress, apiKey, webhookSecret } }); setApiKey(''); setWebhookSecret(''); onSaved(); }
    catch (e) { setError((e as Error).message); } finally { setBusy(false); }
  }}>
    <p className="muted">Promotions use Resend. Verify your zeanahlab.com sending domain in Resend, then connect a sending API key here. Account mail and receipts stay on Cloudflare.</p>
    <p className="accent">Resend {settings.connected ? 'connected' : 'not connected'} · bounce reporting {settings.webhookConnected ? 'connected' : 'not connected'}</p>
    <label className="grid gap-1">Resend API key<input className="field" type="password" autoComplete="new-password" placeholder={settings.connected ? 'Leave blank to keep the current key' : 're_…'} value={apiKey} onChange={e => setApiKey(e.target.value)} /></label>
    <label className="grid gap-1">Postal address shown in promotions<textarea className="field" rows={3} value={settings.postalAddress} onChange={e => setSettings({ ...settings, postalAddress: e.target.value })} placeholder="Your business mailing address or P.O. box" /></label>
    <details><summary className="cursor-pointer">Connect bounce and complaint reporting</summary>
      <p className="muted my-3">In Resend, add a webhook for email.bounced, email.complained and email.delivered at <span className="font-mono break-all">{location.origin}/api/mail/resend-webhook</span>. Paste its signing secret below.</p>
      <input aria-label="Resend webhook signing secret" className="field" type="password" autoComplete="new-password" placeholder="whsec_…" value={webhookSecret} onChange={e => setWebhookSecret(e.target.value)} />
    </details>
    <p className="text-xs muted">Connection secrets are encrypted and are never returned to the browser after saving.</p>
    <ErrorLine error={error} /><button className="btn justify-self-start" disabled={busy}>{busy ? 'Saving…' : 'Save mail settings'}</button>
  </form></Panel>;
}

function MailWorkspace() {
  const [folder, setFolder] = useState('inbox'), [query, setQuery] = useState('');
  const [messages, setMessages] = useState<Message[]>([]), [selected, setSelected] = useState<Message | null>(null);
  const [status, setStatus] = useState<Status | null>(null), [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState(''), [html, setHtml] = useState(false), [busy, setBusy] = useState(false);
  const [compose, setCompose] = useState(false), [draft, setDraft] = useState(empty);
  const [next, setNext] = useState<string | null>(null), [before, setBefore] = useState('');
  const [settingsOpen, setSettingsOpen] = useState(false);
  const outgoing = folder === 'sent' || folder === 'queued';
  const load = useCallback(async () => {
    const r = await api<{ messages: Message[]; next: string | null }>(`/admin/mail/messages?folder=${folder}&q=${encodeURIComponent(query)}${before ? `&before=${encodeURIComponent(before)}` : ''}`);
    setMessages(r.messages); setNext(r.next);
    setStatus(await api<Status>('/admin/mail/status'));
  }, [folder, query, before]);
  useEffect(() => { const timer = setTimeout(() => { void load().catch(e => setError(e.message)); }, 250); return () => clearTimeout(timer); }, [load]);
  async function open(m: Message) {
    setError(null); setHtml(false); setCompose(false);
    try {
      setSelected(await api<Message>(`/admin/mail/${outgoing ? 'outbox' : 'messages'}/${m.id}`));
      if (!outgoing && m.unread) { await api(`/admin/mail/messages/${m.id}`, { method: 'PATCH', body: { unread: false } }); setSelected(current => current?.id === m.id ? { ...current, unread: 0 } : current); await load(); }
    } catch (e) { setError((e as Error).message); }
  }
  async function flag(key: 'starred' | 'archived' | 'unread') {
    if (!selected) return;
    try { await api(`/admin/mail/messages/${selected.id}`, { method: 'PATCH', body: { [key]: !selected[key] } }); setSelected({ ...selected, [key]: selected[key] ? 0 : 1 }); await load(); }
    catch (e) { setError((e as Error).message); }
  }
  const newMessage = () => { setDraft(empty); setCompose(true); setSelected(null); setNotice(''); };
  return <div className="mx-auto max-w-7xl px-4 py-10 grid gap-5">
    <div className="flex items-start justify-between gap-4"><div><p className="text-xs uppercase tracking-widest accent">Your mail</p><h1 className="text-4xl font-bold mt-1">Inbox</h1>
      <p className="muted text-sm mt-2">admin@ · owner@ · donovan@zeanahlab.com. Gmail keeps a copy.</p></div><div className="flex gap-2"><button className="btn-ghost" onClick={() => setSettingsOpen(!settingsOpen)}>Mail settings</button><button className="btn" onClick={newMessage}>Compose</button></div></div>
    <AdminNav /><ErrorLine error={error} />{notice && <p role="status" className="accent">{notice}</p>}
    {settingsOpen && <MailSettings onSaved={() => { setSettingsOpen(false); setNotice('Mail settings saved.'); void load().catch(e => setError(e.message)); }} />}
    {status && !status.storageConfigured && <p className="panel-2 p-4 text-sm">Private inbox storage is not connected yet. Existing Gmail forwarding continues.</p>}
    <div className="flex flex-wrap gap-2 items-center">{[['inbox',`Inbox${status?.unread ? ` (${status.unread})` : ''}`],['starred','Starred'],['archive','Archive'],['sent','Sent and history'],['queued','Waiting']].map(([key,label]) =>
      <button key={key} className={folder === key ? 'btn !py-1.5' : 'btn-ghost !py-1.5'} onClick={() => { setFolder(key); setBefore(''); setSelected(null); setCompose(false); }}>{label}</button>)}
      <Link className="btn-ghost !py-1.5" to="/admin/list">Subscribers and campaigns ↗</Link>
    </div>
    <div className="grid gap-5 lg:grid-cols-[340px_1fr]">
      <section className="panel overflow-hidden"><div className="p-3 flex gap-2"><input aria-label="Search mail" className="field" placeholder="Search mail" value={query} onChange={e => { setQuery(e.target.value); setBefore(''); }} />
        <button className="btn-ghost !px-3" title="Refresh" onClick={() => void load().catch(e => setError(e.message))}>↻</button></div>
        <div className="max-h-[70vh] overflow-y-auto">{messages.map(m => <button key={m.id} onClick={() => void open(m)} className={`block text-left w-full p-4 border-t ${selected?.id === m.id ? 'panel-2' : ''}`} style={{ borderColor: 'var(--line)' }}>
          <span className={`block text-sm ${m.unread ? 'font-bold' : ''}`}>{m.starred ? '★ ' : ''}{m.from_name || m.from_email || m.to_email}</span>
          <span className={`block mt-1 ${m.unread ? 'font-semibold' : ''}`}>{m.subject}</span><span className="block text-xs muted mt-1 line-clamp-2">{m.preview}</span>
          <span className="block text-xs muted mt-2">{new Date(m.received_at || m.created_at || '').toLocaleString()}{m.status ? ` · ${m.status}` : ''}</span>
        </button>)}{!messages.length && <p className="p-5 muted text-sm">No messages here yet.</p>}</div>
        <div className="p-3 flex gap-2">{before && <button className="btn-ghost" onClick={() => setBefore('')}>Newest</button>}{next && <button className="btn-ghost" onClick={() => setBefore(next)}>Older messages</button>}</div>
      </section>
      {compose ? <Panel title={draft.replyToId ? 'Reply' : 'New message'}>
        <form className="grid gap-3" onSubmit={async e => {
          e.preventDefault(); setBusy(true); setError(null);
          try { await api('/admin/mail/send', { body: { ...draft, sendAt: draft.sendAt ? new Date(draft.sendAt).toISOString() : undefined } }); setCompose(false); setDraft(empty); setNotice('Message queued. It will appear in Waiting until the mailer collects it.'); await load(); }
          catch (err) { setError((err as Error).message); } finally { setBusy(false); }
        }}>
          <label className="grid gap-1 text-sm">From<select className="field" value={draft.identity} onChange={e => setDraft({ ...draft, identity: e.target.value })}><option value="donovan">Donovan · donovan@zeanahlab.com</option><option value="owner">Zeanah Lab · owner@zeanahlab.com</option></select></label>
          <label className="grid gap-1 text-sm">To<input className="field" required type="email" value={draft.to} onChange={e => setDraft({ ...draft, to: e.target.value })} /></label>
          <label className="grid gap-1 text-sm">Subject<input className="field" required maxLength={300} value={draft.subject} onChange={e => setDraft({ ...draft, subject: e.target.value })} /></label>
          <textarea className="field min-h-64" aria-label="Message" required value={draft.message} onChange={e => setDraft({ ...draft, message: e.target.value })} placeholder="Write your message…" />
          <label className="grid gap-1 text-sm">Send later (optional, your local time)<input className="field" type="datetime-local" value={draft.sendAt} onChange={e => setDraft({ ...draft, sendAt: e.target.value })} /></label>
          <p className="text-xs muted">For promotional batches, use Subscribers and campaigns so consent and unsubscribe are handled.</p>
          <div className="flex gap-2"><button className="btn" disabled={busy}>{busy ? 'Queuing…' : draft.sendAt ? 'Schedule message' : 'Queue message'}</button><button type="button" className="btn-ghost" onClick={() => { if (!draft.message || confirm('Discard this unsent draft?')) setCompose(false); }}>Discard</button></div>
        </form>
      </Panel> : selected ? <Panel title={selected.subject}>
        <p className="text-sm muted">{selected.from_name || selected.from_email} → {selected.to_email}</p>
        {!outgoing && <div className="flex flex-wrap gap-2 mt-4">
          <button className="btn" onClick={() => { setDraft({ ...empty, to: selected.reply_to || selected.from_email || '', subject: /^re:/i.test(selected.subject) ? selected.subject : `Re: ${selected.subject}`, replyToId: String(selected.id) }); setCompose(true); }}>Reply</button>
          <button className="btn-ghost" onClick={() => void flag('starred')}>{selected.starred ? 'Unstar' : 'Star'}</button>
          <button className="btn-ghost" onClick={() => void flag('archived')}>{selected.archived ? 'Move to inbox' : 'Archive'}</button>
          <button className="btn-ghost" onClick={() => void flag('unread')}>Mark {selected.unread ? 'read' : 'unread'}</button>
          {selected.hasHtml && <button className="btn-ghost" onClick={() => setHtml(!html)}>{html ? 'Plain text' : 'Formatted view'}</button>}
        </div>}
        {outgoing && <p className="mt-3 text-sm muted">{selected.status}{selected.error ? ` · ${selected.error}` : ''}</p>}
        {outgoing && selected.status === 'queued' && <button className="btn-ghost mt-3" onClick={async () => {
          try { await api(`/admin/mail/outbox/${selected.id}/cancel`, { body: {} }); setSelected({ ...selected, status: 'cancelled' }); await load(); } catch (e) { setError((e as Error).message); }
        }}>Cancel queued message</button>}
        {html ? <iframe className="w-full min-h-[55vh] mt-5 bg-white rounded" title="Formatted email" sandbox="" referrerPolicy="no-referrer" src={`/api/admin/mail/messages/${selected.id}/html`} />
          : <pre className="whitespace-pre-wrap break-words font-sans text-sm leading-relaxed mt-6">{selected.text || '(No plain-text body. Use Formatted view if available.)'}</pre>}
        {!!selected.attachments?.length && <div className="mt-6 border-t pt-4" style={{ borderColor: 'var(--line)' }}><h3 className="font-semibold">Attachments</h3><div className="flex gap-2 flex-wrap mt-3">{selected.attachments.map(a => <a className="btn-ghost" key={a.url} href={a.url}>{a.name} · {Math.ceil(a.size / 1024)} KB ↓</a>)}</div></div>}
      </Panel> : <Panel title="Your website mailbox"><p className="muted">Choose a message to read it, or compose a new one. Mail received after the inbox Worker is connected will appear here.</p></Panel>}
    </div>
  </div>;
}
export default function AdminMail() { const { me } = useSession(); return <OwnerOnly>{me?.role === 'admin' && <MailWorkspace />}</OwnerOnly>; }
