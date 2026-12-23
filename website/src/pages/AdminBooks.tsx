import { useCallback, useEffect, useState } from 'react';
import AdminNav from '../components/AdminNav';
import OwnerOnly from '../components/OwnerOnly';
import { ErrorLine, Panel } from '../components/ui';
import { api } from '../lib/api';
import { useCatalogue } from '../lib/catalogue';
import { useSession } from '../lib/session';
import { PromoPanel } from './AdminStudio';

interface Project { key: string; title: string; kind: string; documents: number; updated_at: string }
interface Build { id: string; book_key: string; status: string; log: string; artifact_key: string | null; created_at: string }
interface Document { id: string; title: string; path: string; revision: number }
interface Data { projects: Project[]; builds: Build[]; rendererConfigured: boolean; storageConfigured: boolean }

export default function AdminBooks() {
  const { me } = useSession(), { products } = useCatalogue();
  const [data, setData] = useState<Data | null>(null), [error, setError] = useState<string | null>(null), [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false), [docs, setDocs] = useState<Document[]>([]), [book, setBook] = useState('');
  const [history, setHistory] = useState<{ document: Document; revisions: { revision: number; saved_at: string }[] } | null>(null);
  const [proofProduct, setProofProduct] = useState('the-40-hour-cabin'), [search, setSearch] = useState('');
  const load = useCallback(() => api<Data>('/admin/books').then(setData), []);
  useEffect(() => { if (me?.role === 'admin') void load().catch(e => setError(e.message)); }, [me, load]);
  useEffect(() => {
    if (!data?.builds.some(b => b.status === 'running' || b.status === 'queued')) return;
    const timer = setInterval(() => { void load().catch(e => setError(e.message)); }, 10000);
    return () => clearInterval(timer);
  }, [data, load]);
  const act = async (action: () => Promise<unknown>, done: string) => {
    setError(null); setBusy(true);
    try { await action(); setNotice(done); await load(); } catch (e) { setError((e as Error).message); } finally { setBusy(false); }
  };
  return <OwnerOnly><div className="mx-auto max-w-6xl px-4 py-10 grid gap-6">
    <div><p className="text-xs uppercase tracking-widest accent">Owner workspace</p><h1 className="text-4xl font-bold mt-1">Books</h1>
      <p className="muted mt-2">Your manuscripts, page designer, edition proofs and gift codes in one place.</p></div>
    <AdminNav /><ErrorLine error={error} />{notice && <p className="accent" role="status">{notice}</p>}
    <div className="grid md:grid-cols-2 gap-6">
      <Panel title="Book Studio"><p className="text-sm muted">Edit chapters and preview their words, or lay out pages with text, pictures and shapes. Saves keep a revision; another browser cannot silently replace your edits.</p>
        <a className="btn mt-4" href="/admin/books/editor/">Open the book designer ↗</a>
      </Panel>
      <Panel title="Bring in your existing books"><p className="text-sm muted">Import a Book Studio source bundle from this project. Books already in your workspace are kept as they are.</p>
        <label className="btn-ghost mt-4 cursor-pointer">{busy ? 'Importing…' : 'Import book sources'}<input className="sr-only" type="file" accept=".json" disabled={busy} onChange={e => {
          const file = e.target.files?.[0]; if (!file) return;
          void act(async () => {
            const bundle = JSON.parse(await file.text());
            for (const project of bundle.books || []) {
              if (project.kind === 'layout') await api('/admin/books/import', { body: { books: [project] } });
              else for (let n = 0; n < project.documents.length; n += 20) await api('/admin/books/import', { body: { books: [{ ...project, documents: project.documents.slice(n, n + 20) }] } });
            }
            if (bundle.tokens) await api('/admin/books/import', { body: { books: bundle.books.slice(0, 1).map((p: { documents?: unknown[] }) => ({ ...p, documents: [] })), tokens: bundle.tokens } });
            for (const a of bundle.assets || []) await api('/admin/books/studio/library/upload', { body: a });
          }, 'Book sources imported. Open Book Studio to edit them.');
          e.target.value = '';
        }} /></label>
      </Panel>
    </div>
    {data && !data.rendererConfigured && <p className="panel-2 p-4 text-sm">The original book renderer is not connected yet. You can edit, save and export sources now. Finished PDF builds become available when the renderer is connected.</p>}
    <Panel title="Your book projects">
      <div className="grid gap-3">{data?.projects.map(p => <div key={p.key} className="panel-2 p-4 flex justify-between items-center gap-3 flex-wrap">
        <div><h2 className="font-semibold">{p.title}</h2><p className="text-xs muted mt-1">{p.kind} · {p.documents} {p.kind === 'layout' ? 'layout document' : 'documents'} · saved {new Date(p.updated_at).toLocaleString()}</p></div>
        <div className="flex gap-2 flex-wrap"><a className="btn" href={`/admin/books/editor/?book=${p.kind === 'layout' ? 'layout' : 'ms'}:${p.key}`}>Edit</a>
          <button className="btn-ghost" onClick={async () => { setBook(p.key); setHistory(null); try { setDocs((await api<{ documents: Document[] }>(`/admin/books/${p.key}/documents`)).documents); } catch (e) { setError((e as Error).message); } }}>Revisions</button>
          <a className="btn-ghost" href={`/api/admin/books/${p.key}/export`}>Export sources ↓</a>
        </div>
      </div>)}{!data?.projects.length && <p className="muted">Import your books, or open the designer and choose “A new layout book”.</p>}</div>
    </Panel>
    {!!docs.length && <Panel title={`Revision history · ${data?.projects.find(p => p.key === book)?.title || book}`}>
      <input className="field mb-3" aria-label="Find a chapter" placeholder="Find a chapter" value={search} onChange={e => setSearch(e.target.value)} />
      <div className="max-h-72 overflow-auto grid gap-2">{docs.filter(d => `${d.title} ${d.path}`.toLowerCase().includes(search.toLowerCase())).map(d =>
        <button className="btn-ghost text-left justify-between" key={d.id} onClick={async () => {
          try { const h = await api<{ revisions: { revision: number; saved_at: string }[] }>(`/admin/books/documents/${d.id}/revisions`); setHistory({ document: d, revisions: h.revisions }); }
          catch (e) { setError((e as Error).message); }
        }}>{d.title} <span className="muted text-xs">revision {d.revision}</span></button>)}</div>
      {history && <div className="panel-2 p-4 mt-4"><h3 className="font-semibold">{history.document.title}</h3><div className="grid gap-2 mt-3">{history.revisions.map(r => <div key={r.revision} className="flex gap-3 items-center flex-wrap text-sm">
        <span>Revision {r.revision} · {new Date(r.saved_at).toLocaleString()}</span>
        <a className="underline" href={`/api/admin/books/documents/${history.document.id}/revisions/${r.revision}`} target="_blank" rel="noreferrer">View</a>
        {r.revision !== history.document.revision && <button className="btn-ghost !py-1" disabled={busy} onClick={() => {
          if (!confirm('Restore this version as a new revision? The current revision will be retained.')) return;
          void act(async () => { await api(`/admin/books/documents/${history.document.id}/restore`, { body: { revision: r.revision, expectedRevision: history.document.revision } });
            setDocs((await api<{ documents: Document[] }>(`/admin/books/${book}/documents`)).documents); setHistory(null); }, 'Version restored as a new revision.');
        }}>Restore as a new revision</button>}
      </div>)}</div></div>}
    </Panel>}
    <Panel title="Proofs and published downloads">
      <p className="text-sm muted mb-4">A build uses the book’s own renderer and files a new proof. Review it before making it the download buyers receive. Previous PDFs are retained.</p>
      <label className="grid gap-1 text-sm mb-4">Publish proofs to this shop book<select className="field" value={proofProduct} onChange={e => setProofProduct(e.target.value)}>{products?.filter(p => p.kind === 'digital' && p.slug !== 'sample').map(p => <option key={p.slug} value={p.slug}>{p.title}</option>)}</select></label>
      <div className="grid gap-3">{data?.builds.map(b => <div className="panel-2 p-4" key={b.id}><div className="flex justify-between items-center gap-3 flex-wrap"><span><b>{data.projects.find(p => p.key === b.book_key)?.title || b.book_key}</b><span className="muted"> · {b.status}</span></span>
        {b.status === 'done' && b.artifact_key && <div className="flex gap-2"><a className="btn-ghost" href={`/api/admin/books/proofs/${b.id}`} target="_blank" rel="noreferrer">Review PDF ↗</a>
          <button className="btn" disabled={busy} onClick={() => { if (confirm(`Make this proof the published download for ${products?.find(p => p.slug === proofProduct)?.title || proofProduct}?`)) void act(() => api(`/admin/books/${b.book_key}/publish`, { body: { buildId: b.id, product: proofProduct } }), 'The new edition is now the shop download. Previous editions were retained.'); }}>Publish edition</button></div>}
      </div>{b.log && <details className="mt-3 text-xs muted"><summary>Build log</summary><pre className="whitespace-pre-wrap mt-2">{b.log}</pre></details>}</div>)}{!data?.builds.length && <p className="muted text-sm">No proofs queued yet. Use PDF or Build in the editor.</p>}</div>
    </Panel>
    <PromoPanel onDone={setNotice} />
  </div></OwnerOnly>;
}
