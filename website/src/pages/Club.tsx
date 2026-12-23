import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ErrorLine } from "../components/ui";
import { api } from "../lib/api";
import { BONUSES, TOPICS, type ClubPick, type ClubReward } from "../lib/club";
import { useMeta } from "../lib/meta";

interface Draw { pick: ClubPick | null; more: boolean }

function Pick({ pick, more, next }: { pick: ClubPick; more: boolean; next: () => void }) {
  const [visited, setVisited] = useState(false);
  const [bonus, setBonus] = useState<ClubReward>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const url = new URL(pick.url);
  const video = url.hostname === "www.youtube.com" && url.searchParams.get("v");
  const host = url.hostname.replace(/^(www|m)\./, "");
  async function unlock() {
    setBusy(true);
    setError(null);
    try {
      setBonus(await api<ClubReward>("/club/unlock", { body: { id: pick.id, visited } }));
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  }
  return <div className="panel overflow-hidden grid md:grid-cols-2 items-stretch">
    <div className="relative min-h-52 md:min-h-80 bg-black">
      <img className="absolute inset-0 h-full w-full object-cover" alt=""
        src={video ? "https://i.ytimg.com/vi/" + video + "/hqdefault.jpg" : "/img/dome-filled-louvers.jpg"} />
      <div className="absolute inset-0 bg-gradient-to-t from-black via-black/45 to-transparent" />
      <div className="relative flex flex-col justify-end h-full gap-3 p-6 text-white">
        <span className="font-semibold text-sm">{TOPICS[pick.topic]} · {host}</span>
        <h2 className="text-3xl font-bold leading-tight">{pick.title}</h2>
        <a className="btn self-start" href={pick.url} target="_blank" rel="noopener noreferrer"
          onClick={() => setVisited(true)}>Open the post ↗</a>
      </div>
    </div>
    <div className="p-6 sm:p-8 grid content-center gap-4">
      <p className="accent text-xs uppercase tracking-widest font-semibold">{bonus ? "Unlocked" : "Your bonus"}</p>
      <h2 className="text-3xl font-bold">{BONUSES[pick.bonus]}</h2>
      {bonus ? <div role="status" className="grid gap-4">
        <p className="leading-relaxed whitespace-pre-wrap break-words">{bonus.note}</p>
        <Link className="btn justify-self-start" to={bonus.to}>{bonus.label} →</Link>
      </div> : <>
        <p>Open the post in a new tab. If it helps, give it a like or share it with someone who’s building something.</p>
        <p className="text-sm muted">Come back here to open the bonus. Likes and shares are optional. We don’t check your social account.</p>
        <button className="btn justify-self-start" disabled={!visited || busy} onClick={unlock}>
          {busy ? "Opening…" : "I visited · Unlock my bonus"}
        </button>
      </>}
      <ErrorLine error={error} />
      {more && <button className="accent underline underline-offset-4 justify-self-start" disabled={busy} onClick={next}>Show another pick</button>}
    </div>
  </div>;
}

export default function Club() {
  useMeta("Zeanah Lab Club", "Discover a film or workshop post and unlock a free project prompt, book preview, lesson or dome exercise.", "/club");
  const [previous, setPrevious] = useState("");
  const [retry, setRetry] = useState(0);
  const [draw, setDraw] = useState<Draw>();
  const [error, setError] = useState("");
  useEffect(() => {
    let current = true;
    setDraw(undefined);
    setError("");
    api<Draw>("/club?previous=" + encodeURIComponent(previous))
      .then(data => { if (current) setDraw(data); })
      .catch(e => { if (current) setError(e.message); });
    return () => { current = false; };
  }, [previous, retry]);
  return <div className="mx-auto max-w-5xl px-4 py-10 grid gap-7">
    <header>
      <p className="accent text-xs font-semibold uppercase tracking-[0.2em]">Zeanah Lab Club</p>
      <h1 className="text-4xl sm:text-5xl font-bold mt-2">What will you build next?</h1>
      <p className="mt-3 muted">Each visit pairs a random post from the lab with a free project idea or resource.</p>
    </header>
    {error ? <div role="alert">{error} <button className="underline" onClick={() => setRetry(n => n + 1)}>Try again</button></div>
      : !draw ? <p role="status">Picking a post…</p>
      : draw.pick ? <Pick key={draw.pick.id} pick={draw.pick} more={draw.more} next={() => setPrevious(draw.pick!.id)} />
      : <p>No posts are in rotation yet. The collections below are open.</p>}
    <section>
      <h2 className="text-3xl font-semibold">Explore the lab</h2>
      <div className="flex flex-wrap gap-2 mt-3">
        {Object.entries(TOPICS).map(([slug, name]) => <Link className="btn-ghost" key={slug} to={"/" + slug}>{name}</Link>)}
      </div>
      <p className="mt-5 muted"><Link className="accent underline" to="/socials">Follow Donovan</Link> or <Link className="accent underline" to="/mission">read why I build domes</Link>.</p>
    </section>
  </div>;
}
