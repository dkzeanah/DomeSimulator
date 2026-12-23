import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import AdminNav from "../components/AdminNav";
import { api } from "../lib/api";
import { useSession } from "../lib/session";

const blank = {slug:"", title:"", stack:"", summary:"", body:"", image:"", caption:"", promptLabel:"", prompt:"", published:false, youtube:""};
const fields = {slug:"Link ending", title:"Project title", stack:"Tools used", summary:"Public introduction",
  body:"Optional write-up (blank lines between paragraphs; ## for a heading, - for a list)",
  image:"Optional image path under /img/", caption:"Image caption",
  promptLabel:"Optional heading for the prompt (default: The original prompt)", prompt:"Prompt shown after email entry"};
type Entry = typeof blank;

export default function AdminAI() {
  const {me} = useSession();
  const [items, setItems] = useState<Entry[]>([]);
  const [item, setItem] = useState(blank);
  const [selected, setSelected] = useState("");
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (me?.role === "admin") api<Entry[]>("/admin/ai").then(setItems).catch(e => setStatus(e.message));
  }, [me?.role]);
  if (me?.role !== "admin") return <Link to="/account">Sign in as the site owner</Link>;

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setStatus("");
    try {
      const saved = await api<Entry>("/admin/ai", {body:{...item, create:!selected}});
      setItems(old => [saved, ...old.filter(p => p.slug !== saved.slug)]);
      setItem(saved);
      setSelected(saved.slug);
      setStatus(saved.published ? "Published" : "Saved as a private draft");
    } catch (err) { setStatus((err as Error).message); }
    finally { setBusy(false); }
  }

  return <div className="mx-auto max-w-4xl px-4 py-8 grid gap-5">
    <AdminNav />
    <h1 className="text-3xl font-bold">AI series</h1>
    <p className="muted">Add the YouTube link after upload. Save a blank link to remove the video.</p>
    {items.map(p => <form key={p.slug + p.youtube} className="panel-2 p-4 grid gap-2" onSubmit={async e => {
      e.preventDefault();
      const youtube = new FormData(e.currentTarget).get("youtube");
      setBusy(true);
      try {
        const updated = await api<Entry>("/admin/ai", {body:{slug:p.slug, youtube, videoOnly:true}});
        setItems(old => old.map(row => row.slug === updated.slug ? updated : row));
        if (selected === updated.slug) setItem(old => ({...old, youtube:updated.youtube}));
        setStatus(updated.title + (updated.youtube ? " video saved" : " video removed"));
      } catch (err) {setStatus((err as Error).message);}
      finally {setBusy(false);}
    }}>
      <strong>{p.title} · {p.published ? <Link className="accent" to={"/ai/"+p.slug}>View page ↗</Link> : "Draft"}</strong>
      <div className="flex flex-wrap gap-2">
        <input className="field flex-1 min-w-0" type="url" name="youtube" aria-label={p.title + " YouTube URL"} placeholder="Paste YouTube link" defaultValue={p.youtube} />
        <button className="btn-ghost" disabled={busy}>Save video</button>
      </div>
    </form>)}
    <p role="status">{status}</p>
    <h2 className="text-xl font-bold">Project editor</h2>
    <select className="field" aria-label="Choose project" disabled={busy} value={selected} onChange={e => {
      setSelected(e.target.value);
      setItem(items.find(p => p.slug === e.target.value) || blank);
      setStatus("");
    }}>
      <option value="">New project</option>
      {items.map(p => <option key={p.slug} value={p.slug}>{p.title} · {p.published ? "Published" : "Draft"}</option>)}
    </select>
    <form onSubmit={save}>
      <fieldset disabled={busy} className="grid gap-4">
        {(Object.keys(fields) as (keyof typeof fields)[]).map(key =>
          <label key={key} className="grid gap-1">{fields[key]}
            <textarea className="field" rows={key === "prompt" || key === "body" ? 10 : key === "summary" ? 3 : 1}
              required={!["image", "body", "promptLabel"].includes(key) && (key !== "caption" || !!item.image)}
              readOnly={key === "slug" && !!selected} value={item[key]}
              onChange={e => { setItem({...item, [key]: e.target.value}); setStatus(""); }} />
          </label>)}
        <label><input type="checkbox" checked={item.published} onChange={e => {setItem({...item, published:e.target.checked}); setStatus("");}} /> Publish at /ai/{item.slug}</label>
        <button className="btn">{item.published ? "Save and publish" : items.find(p => p.slug === selected)?.published ? "Unpublish and save draft" : "Save draft"}</button>
      </fieldset>
    </form>
    <p>{status}</p>
    {items.some(p => p.slug === selected && p.published) && <Link className="accent" to={"/ai/" + selected}>Open /ai/{selected} →</Link>}
  </div>;
}
