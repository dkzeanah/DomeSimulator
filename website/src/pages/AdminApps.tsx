import { Link } from 'react-router-dom';
import AdminNav from '../components/AdminNav';
import OwnerOnly from '../components/OwnerOnly';

export default function AdminApps() {
  return <OwnerOnly><div className="mx-auto max-w-6xl px-4 py-10 grid gap-6">
    <div><p className="text-xs uppercase tracking-widest accent">Zeanah Lab · owner workspace</p><h1 className="text-4xl font-bold mt-2">Your apps</h1>
      <p className="muted mt-2">Your work stays behind your website login. Open an app here or bookmark its address.</p></div>
    <AdminNav />
    <div className="grid md:grid-cols-3 gap-5">{[
      ['/admin/inbox','Inbox','Read incoming mail, download attachments, reply and compose.'],
      ['/admin/list','Subscribers and campaigns','Your list, tags, promotional drafts, scheduled batches and follow-up sequences.'],
      ['/admin/books','Books','Edit chapters and page layouts, keep revisions, build proofs and manage free owner codes.'],
      ['/admin/tools','Production studio','Local tools and prepared website editions: Episode Director, Season room, full Modeller and Lesson Studio.'],
    ].map(([to,title,description]) => <Link className="panel p-6 block hover:ring-1 ring-[var(--accent)]" key={to} to={to}>
      <h2 className="text-2xl font-semibold">{title} <span className="accent">↗</span></h2><p className="muted mt-3 text-sm">{description}</p><p className="mt-5 text-xs font-mono muted">{to}</p>
    </Link>)}</div>
  </div></OwnerOnly>;
}
