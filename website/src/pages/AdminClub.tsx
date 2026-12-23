import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import AdminNav from "../components/AdminNav";
import { ErrorLine } from "../components/ui";
import { api } from "../lib/api";
import { BONUSES, TOPICS, type ClubPost } from "../lib/club";
import { useSession } from "../lib/session";

const blank: ClubPost = { id: "", title: "", topic: "workshop", url: "", bonus: "prompt", note: "", published: false };

export default function AdminClub() {
  const { me } = useSession();
  const owner = me?.role === "admin";
  const [posts, setPosts] = useState<ClubPost[]>();
  const [editing, setEditing] = useState(false);
  const [post, setPost] = useState(blank);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState("");
  useEffect(() => {
    if (owner) api<ClubPost[]>("/admin/club").then(setPosts).catch(e => setError(e.message));
  }, [owner]);
  if (!owner) return <p className="mx-auto max-w-xl py-10">Owners only.</p>;

  function choose(item?: ClubPost) {
    setPost(item ?? blank);
    setEditing(!!item);
    setError(null);
    setStatus("");
  }
  async function save(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setStatus("");
    try {
      const saved = await api<ClubPost>("/admin/club", { body: { ...post, create: !editing } });
      setPosts([saved, ...(posts ?? []).filter(p => p.id !== saved.id)]);
      choose(saved);
      setStatus(saved.published ? "Published to the club and playlist." : "Draft saved. This entry is hidden.");
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  }
  return <div className="mx-auto max-w-6xl px-4 py-10 grid gap-5">
    <h1 className="text-4xl font-bold">Club posts</h1>
    <AdminNav />
    <p className="max-w-3xl">Published YouTube films, cached uploads and videos from public AI projects already appear in the <Link to="/club" className="accent underline">club</Link>. Add a post from another channel or customize a film’s bonus here.</p>
    <div className="grid md:grid-cols-[1fr_2fr] gap-5 items-start">
      <div className="grid gap-2">
        <button className="btn" disabled={busy} onClick={() => choose()}>New post</button>
        {posts?.map(p => <button className="panel text-left p-3" disabled={busy} key={p.id} onClick={() => choose(p)}>
          <span className="accent block text-xs">{p.published ? "Live" : "Draft"} · {TOPICS[p.topic]}</span>{p.title}
        </button>)}
      </div>
      <form onSubmit={save} className="panel p-5">
        <fieldset disabled={busy || !posts} className="grid gap-4">
          <label>Post ID<input required disabled={editing} pattern="[a-z0-9]+(-[a-z0-9]+)*" maxLength={64} className="field" placeholder="first-jig"
            value={post.id} onChange={e => setPost({ ...post, id: e.target.value })} /></label>
          <label>Title<input required maxLength={160} className="field" value={post.title} onChange={e => setPost({ ...post, title: e.target.value })} /></label>
          <label>Public post URL<input required type="url" className="field" maxLength={1000} placeholder="https://…"
            value={post.url} onChange={e => setPost({ ...post, url: e.target.value })} />
            <span className="muted text-sm">YouTube, Instagram, Facebook, TikTok or GitHub. Use a direct link.</span></label>
          <label>Playlist<select className="field" value={post.topic} onChange={e => setPost({ ...post, topic: e.target.value as ClubPost["topic"] })}>
            {Object.entries(TOPICS).map(([id, title]) => <option key={id} value={id}>{title}</option>)}
          </select></label>
          <label>Bonus<select className="field" value={post.bonus} onChange={e => setPost({ ...post, bonus: e.target.value as ClubPost["bonus"] })}>
            {Object.entries(BONUSES).map(([id, title]) => <option key={id} value={id}>{title}</option>)}
          </select></label>
          <label>Custom exercise or prompt<textarea className="field" maxLength={4000} rows={5} placeholder="Leave empty to use the standard bonus text."
            value={post.note} onChange={e => setPost({ ...post, note: e.target.value })} /></label>
          <label><input type="checkbox" checked={post.published} onChange={e => setPost({ ...post, published: e.target.checked })} /> Publish in the rotation and playlist</label>
          <button className="btn">{busy ? "Saving…" : post.published ? "Save and publish" : "Save draft"}</button>
        </fieldset>
        <p role="status" className="mt-3">{status}</p>
        <ErrorLine error={error} />
      </form>
    </div>
  </div>;
}
