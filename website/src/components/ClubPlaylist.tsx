import { useEffect, useState } from "react";
import { api } from "../lib/api";
import type { ClubPick, Topic } from "../lib/club";

/** Extra episodes published in the club editor. The main collection also works offline. */
export default function ClubPlaylist({ topic }: { topic: Topic }) {
  const [posts, setPosts] = useState<ClubPick[]>([]);
  useEffect(() => {
    let current = true;
    setPosts([]);
    api<ClubPick[]>("/club/playlist/" + topic)
      .then(data => { if (current) setPosts(data); }).catch(() => undefined);
    return () => { current = false; };
  }, [topic]);
  return posts.length ? <section>
    <h2 className="text-3xl font-semibold mb-3">Latest from my channels</h2>
    <ul className="grid gap-2">
      {posts.map(p => <li key={p.id}><a className="panel-2 px-4 py-3 flex flex-wrap justify-between gap-2"
        href={p.url} target="_blank" rel="noopener noreferrer">{p.title}
        <span className="accent">{new URL(p.url).hostname.replace(/^www\./, "")} ↗</span>
      </a></li>)}
    </ul>
  </section> : null;
}
