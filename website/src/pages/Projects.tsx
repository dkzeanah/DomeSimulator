import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../lib/api";
import { useMeta } from "../lib/meta";
import { ErrorLine, Honeypot, Panel } from "../components/ui";
import ClubPlaylist from "../components/ClubPlaylist";

type Project = { slug: string; title: string; summary: string; image: string; caption: string; stack: string; youtube: string;
  body?: string; promptLabel?: string };

/** The player's address: a playlist plays whole (videoseries), a video on its own. */
function embedOf(link: string) {
  const u = new URL(link);
  const list = u.pathname === "/playlist" ? u.searchParams.get("list") : null;
  return list ? "https://www.youtube-nocookie.com/embed/videoseries?list=" + list
    : "https://www.youtube-nocookie.com/embed/" + u.searchParams.get("v");
}

/** Plain text with links: every https:// address becomes one. */
function Linked({ text }: { text: string }) {
  return <>{text.split(/(https:\/\/[^\s)]+)/g).map((part, i) =>
    /^https:\/\//.test(part) ? <a key={i} className="accent underline break-all" href={part}>{part.replace(/^https:\/\/(www\.)?/, "")}</a> : part)}</>;
}

/** The write-up: blank lines between paragraphs, "## " a heading, "- " a list item. */
function Body({ text }: { text: string }) {
  return <div className="grid gap-4 leading-relaxed">
    {text.trim().split(/\n\s*\n/).map((block, i) => {
      const lines = block.split("\n");
      if (block.startsWith("## ")) return <h2 key={i} className="text-2xl font-bold mt-2">{block.slice(3)}</h2>;
      if (lines.every(l => l.startsWith("- "))) return <ul key={i} className="list-disc pl-6 grid gap-1">
        {lines.map((l, j) => <li key={j}><Linked text={l.slice(2)} /></li>)}</ul>;
      return <p key={i}><Linked text={block} /></p>;
    })}
  </div>;
}

function Unlock({ slug, label }: { slug: string; label?: string }) {
  const [trap, setTrap] = useState("");
  const [prompt, setPrompt] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState("");
  const area = useRef<HTMLTextAreaElement>(null);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const email = new FormData(event.currentTarget).get("email");
    setBusy(true);
    setError(null);
    try {
      const result = await api<{prompt: string}>("/projects/" + slug + "/unlock", {body: {email, website: trap}});
      setPrompt(result.prompt);
    } catch (e) { setError((e as Error).message); }
    finally { setBusy(false); }
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(prompt);
      setStatus("Copied. Paste it into your AI coding tool.");
    } catch {
      area.current?.select();
      setStatus("Text selected. Use your device’s Copy command.");
    }
  }

  return <Panel title={label || "The original prompt"}>
    {prompt ? <div className="grid gap-3">
      <textarea aria-label="Original prompt" ref={area} readOnly rows={13} className="field font-mono text-sm" value={prompt} />
      <button className="btn" onClick={copy}>Copy prompt</button>
      <p role="status">{status}</p>
    </div> : <form className="relative grid gap-3" onSubmit={submit}>
      <label className="grid gap-2">Email address
        <input required className="field" type="email" name="email" autoComplete="email" placeholder="you@example.com" />
      </label>
      <Honeypot value={trap} onChange={setTrap} />
      <button className="btn" disabled={busy}>{busy ? "Unlocking…" : "Unlock the prompt"}</button>
      <p className="muted text-sm">The prompt opens here. We save your email and which project you unlocked. This won’t subscribe you to marketing.</p>
      <ErrorLine error={error} />
    </form>}
  </Panel>;
}

export default function Projects() {
  const { slug } = useParams();
  const [list, setList] = useState<Project[]>();
  const [error, setError] = useState("");
  useEffect(() => { api<Project[]>("/projects").then(setList).catch(e => setError(e.message)); }, []);
  const p = list?.find(item => item.slug === slug);
  useMeta(p?.title || "AI Projects", p?.summary || "Copy the prompts behind my AI projects.", slug ? "/ai/" + slug : "/ai");
  return <div className="mx-auto max-w-5xl px-4 py-10 grid gap-6">
    {slug && <Link className="accent" to="/ai">← All AI projects</Link>}
    {!slug && <>
      <h1 className="text-4xl font-bold">The AI series</h1>
      <p>Watch the build, try the code and copy the prompt. <Link to="/socials" className="accent">More from Donovan →</Link></p>
      <Link to="/coaching" className="accent underline">Build your own tool with me →</Link>
      <ClubPlaylist topic="ai" />
    </>}
    {!list ? <p role="status">{error || "Loading projects…"}</p> : !slug ? <>
      {list.map(item => <Link key={item.slug} to={"/ai/" + item.slug} className="panel-2 p-5 grid md:grid-cols-2 gap-6 items-center">
        {item.image && <img src={item.image} alt={item.caption} className="rounded-lg" />}
        <div className="grid gap-3"><p className="accent text-sm">{item.stack}</p>
          <h2 className="text-3xl font-bold">{item.title}</h2><p>{item.summary}</p>
          <span className="accent">{item.youtube ? "Watch and get the prompt" : "Get the prompt"} →</span></div>
      </Link>)}
    </> : !p ? <h1>Project not found</h1> : <div className="grid md:grid-cols-[3fr_2fr] gap-8 items-start">
      <div className="grid gap-4">
        <p className="accent text-sm">{p.stack}</p>
        <h1 className="text-4xl font-bold">{p.title}</h1>
        {p.youtube && <>
          <iframe className="aspect-video w-full rounded-lg" title={p.title}
            src={embedOf(p.youtube)}
            allow="encrypted-media; picture-in-picture; fullscreen" allowFullScreen />
          <a href={p.youtube} className="accent">Watch on YouTube ↗</a>
        </>}
        <p className="text-lg">{p.summary}</p>
        {p.body && <Body text={p.body} />}
        {!p.youtube && p.image && <figure><img className="rounded-lg" src={p.image} alt={p.caption} />
          <figcaption className="muted mt-2 text-sm">{p.caption}</figcaption></figure>}
        {slug === "porch" && <p className="muted text-sm">Use the model for planning. Have a qualified local professional review any real build.</p>}
      </div>
      <div className="md:sticky md:top-20"><Unlock key={slug} slug={slug} label={p.promptLabel} /></div>
    </div>}
  </div>;
}
