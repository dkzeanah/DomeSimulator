// Episodes and Films: every finished film, grouped by series, each played from its YouTube copy
// (website/youtube.json) or, once the media store holds them, from this site (R2).
//
// The list is src/generated/episodes.json (scripts/export_episodes.py), written from the
// project's own library: each film's newest finished cut, with the title, description and
// chapters of its own release copy. /episodes is the dome's own mini-series (MINI_SERIES:
// Level With Me, the Hardwicks and Hank's dome); /films is every other film (the method, the
// cabin films, the masterclasses). /episodes/:slug and /films/:slug play one, with captions,
// chapter links and the phone cut where there is one; either address finds any film, so old
// links keep working.

import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  FILMS as EPISODES, filmHome as home, filmPath, filmThumb, isEpisode, mediaSrc as src, playable, R2_FILMS, youtubeUrl,
  type Film as Episode,
} from "../lib/films";
import { ORIGIN, useJsonLd, useMeta } from "../lib/meta";
import { FilmStill as Still } from "../components/FilmStill";
import playlists from "../../playlists.json";

const clock = (s: number) => {
  const m = Math.floor(s / 60), r = Math.floor(s % 60);
  return m >= 60 ? `${Math.floor(m / 60)}:${String(m % 60).padStart(2, "0")}:${String(r).padStart(2, "0")}` : `${m}:${String(r).padStart(2, "0")}`;
};
const iso = (s: number) => `PT${Math.floor(s / 60)}M${Math.round(s % 60)}S`;

const ABOUT: Record<string, string> = {
  "Cabin World": "The films remade in one place: a hilltop at sunset, the solver's dome on its pad.",
  "Films": "The method, one idea at a time. Every number on screen is computed by the model that drew it.",
  // the series' own logline (sketch_claude/episodes/series.json)
  "Level With Me": "The Hardwicks are cursed with chaos: storms find them, fires find them, and the six of them have never once agreed on anything. In the backyard, Hank is building a dome, and every time the family breaks, the dome becomes something new.",
  "Masterclasses": "Long-form walk-throughs of a whole build.",
  "Bedtime Stories": "Read aloud, for small builders.",
  "The Dome Case": "The argument for the dome as housing, in short chapters.",
  "Early films": "Where it started. Kept up because the corrections are on camera, not hidden.",
};

function Card({ e }: { e: Episode }) {
  return (
    <Link to={`${home(e)}/${e.slug}`} className="panel overflow-hidden group block">
      <div className="relative aspect-video bg-black">
        <Still e={e} />
        <span className="absolute bottom-2 right-2 text-xs font-semibold px-1.5 py-0.5 rounded" style={{ background: "rgba(0,0,0,.75)", color: "#fff" }}>
          {clock(e.duration)}
        </span>
      </div>
      <div className="p-3">
        {e.episode && <p className="text-xs accent font-semibold">{e.episode}</p>}
        <p className="font-semibold leading-snug">{e.episode ? e.title.replace(/^.*?:\s*/, "") : e.title}</p>
      </div>
    </Link>
  );
}

function bySeries(list: Episode[]) {
  const out: [string, Episode[]][] = [];
  for (const e of list) {
    const last = out[out.length - 1];
    if (last && last[0] === e.series) last[1].push(e);
    else out.push([e.series, [e]]);
  }
  return out;
}

const anchor = (name: string) => name.toLowerCase().replace(/\W+/g, "-");
/** How many play now; the rest are being re-rendered for YouTube. */
const nowPlaying = (list: Episode[]) => {
  const n = list.filter(playable).length;
  return n === list.length ? "" : `${n || "None"} of them ${n === 1 ? "plays" : "play"} here now; the rest are being re-rendered for YouTube and appear as they are posted.`;
};
const hoursOf = (list: Episode[]) => list.reduce((t, e) => t + e.duration, 0) / 3600;

function SeriesNav({ series }: { series: [string, Episode[]][] }) {
  return (
    <nav className="flex flex-wrap gap-2 mt-4 text-sm">
      {series.map(([name, l]) => <a key={name} href={`#${anchor(name)}`} className="btn-ghost !py-1">{name} ({l.length})</a>)}
    </nav>
  );
}

function SeriesSections({ series, lead = false }: { series: [string, Episode[]][]; lead?: boolean }) {
  return (
    <>
      {series.map(([name, list]) => (
        <section key={name} id={anchor(name)} className="grid gap-4 scroll-mt-20">
          {!lead && (
            <div>
              <h2 className="text-3xl font-semibold">{name}</h2>
              {ABOUT[name] && <p className="muted text-sm mt-1 max-w-3xl">{ABOUT[name]}</p>}
            </div>
          )}
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">{list.map((e) => <Card key={e.slug} e={e} />)}</div>
        </section>
      ))}
    </>
  );
}

interface Playlist { series: string; id: string; title: string; url?: string }
/** A series' YouTube playlist (website/playlists.json, made by `social_upload.py playlist`). */
const playlistOf = (series: string) =>
  (Object.values(playlists) as Playlist[]).find((p) => p.series === series && p.id) ?? null;
/** The series' short address, the one to share. */
const SHARE_URL = `${ORIGIN}/level-with-me`;

/** The whole season in one player: a still until it is clicked, then YouTube's playlist player
 *  (youtube-nocookie), which runs the episodes in order. Beside it, the ways to pass it on. */
function PlayAll({ list, pl }: { list: Episode[]; pl: Playlist }) {
  const [on, setOn] = useState(false);
  const [copied, setCopied] = useState(false);
  const first = list.find(playable) ?? list[0];
  const pic = first ? filmThumb(first) : null;
  const yt = pl.url || `https://www.youtube.com/playlist?list=${pl.id}`;
  const share = async () => {
    const data = { title: "Level With Me", text: "A short animated series about a family that never agrees and the geodesic dome Hank builds in the backyard.", url: SHARE_URL };
    try {
      if (navigator.share) { await navigator.share(data); return; }
      await navigator.clipboard.writeText(SHARE_URL);
      setCopied(true); setTimeout(() => setCopied(false), 2500);
    } catch { /* the reader closed the share sheet */ }
  };
  return (
    <section className="panel p-3 sm:p-4 grid lg:grid-cols-[2fr_1fr] gap-5 items-center" aria-label="Watch the whole season">
      <div className="relative aspect-video bg-black rounded-lg overflow-hidden">
        {on ? (
          <iframe className="absolute inset-0 w-full h-full" title={pl.title}
            src={`https://www.youtube-nocookie.com/embed/videoseries?list=${pl.id}&autoplay=1&rel=0`}
            allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowFullScreen />
        ) : (
          <button className="absolute inset-0 w-full h-full group" onClick={() => setOn(true)} aria-label={`Play all: ${pl.title}`}>
            {pic && <img src={pic} alt="" className="w-full h-full object-cover" />}
            <span className="absolute inset-0 grid place-items-center">
              <span className="rounded-full px-6 h-16 flex items-center gap-3 font-semibold text-white group-hover:scale-105 transition" style={{ background: "rgba(0,0,0,0.7)" }}>
                <svg viewBox="0 0 24 24" className="w-7 h-7" fill="#fff" aria-hidden><path d="M8 5v14l11-7z" /></svg>
                Play all {list.length}
              </span>
            </span>
          </button>
        )}
      </div>
      <div className="grid gap-3 content-center">
        <p className="text-xs uppercase tracking-[0.2em] accent font-semibold">{pl.title}</p>
        <p className="text-lg font-semibold leading-snug">
          {list.length} episodes, about {Math.round(hoursOf(list) * 60)} minutes in all. One family, one backyard, one dome.
        </p>
        <p className="muted text-sm">Every dome on screen is solved by the same program that draws it. Free to watch, start to finish.</p>
        <div className="flex flex-wrap gap-2">
          <a className="btn" href={yt} target="_blank" rel="noopener">Watch on YouTube</a>
          <button className="btn-ghost" onClick={share}>{copied ? "Link copied" : "Share the series"}</button>
        </div>
        <p className="muted text-xs break-all">Share link: <a className="underline" href={SHARE_URL}>{SHARE_URL.replace(/^https?:\/\//, "")}</a></p>
      </div>
    </section>
  );
}

/** /episodes: the dome's own mini-series, and nothing else. */
export function EpisodeList() {
  useMeta("Episodes", "Level With Me: the Hardwicks, a family that never agrees, and the dome Hank is building in the backyard. Free to watch.", "/episodes");
  const list = useMemo(() => EPISODES.filter(isEpisode), []);
  const series = useMemo(() => bySeries(list), [list]);
  const one = series.length === 1 ? series[0][0] : null;
  const films = EPISODES.length - list.length;
  return (
    <div className="mx-auto max-w-6xl px-4 py-10 grid gap-10">
      <div>
        <p className="text-xs uppercase tracking-[0.2em] accent font-semibold">Episodes</p>
        <h1 className="text-4xl sm:text-5xl font-bold mt-1">{one ?? "The dome's own series"}</h1>
        {one && ABOUT[one] && <p className="mt-3 max-w-3xl">{ABOUT[one]}</p>}
        <p className="mt-2 muted max-w-2xl">{list.length} episodes, {hoursOf(list).toFixed(1)} hours, free to watch. {nowPlaying(list)}</p>
        {!one && <SeriesNav series={series} />}
      </div>
      {one && playlistOf(one) && <PlayAll list={list} pl={playlistOf(one)!} />}
      {one && playlistOf(one) && <h2 className="text-2xl font-semibold -mb-4">Every episode</h2>}
      <SeriesSections series={series} lead={!!one} />
      {films > 0 && (
        <p className="muted text-sm">
          The method films, the cabin films and the masterclasses are on <Link className="underline" to="/films">Films</Link> ({films} more).
        </p>
      )}
    </div>
  );
}

/** /films: every finished film that is not an episode of the mini-series. */
export function FilmList() {
  useMeta("Films", "Every film from the dome project, free to watch: the wedge method, the cabin films and the masterclasses.", "/films");
  const list = useMemo(() => EPISODES.filter((e) => !isEpisode(e)), []);
  const series = useMemo(() => bySeries(list), [list]);
  return (
    <div className="mx-auto max-w-6xl px-4 py-10 grid gap-10">
      <div>
        <p className="text-xs uppercase tracking-[0.2em] accent font-semibold">Films</p>
        <h1 className="text-4xl sm:text-5xl font-bold mt-1">Every film, free to watch</h1>
        <p className="mt-2 muted max-w-2xl">
          {list.length} films, {hoursOf(list).toFixed(1)} hours: how to build a dome from split logs, and the numbers behind every step.
          {" "}{nowPlaying(list)}
          The dome's own series, Level With Me, is on <Link className="underline" to="/episodes">Episodes</Link>.
        </p>
        <SeriesNav series={series} />
      </div>
      <SeriesSections series={series} />
    </div>
  );
}

/** A still until it is clicked, then YouTube's player (youtube-nocookie: no YouTube cookies until
 *  someone chooses to watch). A chapter link starts it at that chapter. */
function YouTubePlayer({ e, start, on, play }: { e: Episode; start: number; on: boolean; play: () => void }) {
  return (
    <div className="relative aspect-video bg-black rounded-lg overflow-hidden">
      {on ? (
        <iframe key={start} className="absolute inset-0 w-full h-full" title={e.title}
          src={`https://www.youtube-nocookie.com/embed/${e.youtube}?autoplay=1&rel=0&start=${start}`}
          allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowFullScreen />
      ) : (
        <button className="absolute inset-0 w-full h-full group" onClick={play} aria-label={`Play: ${e.title}`}>
          <img src={filmThumb(e)!} alt="" className="w-full h-full object-cover" />
          <span className="absolute inset-0 grid place-items-center">
            <span className="rounded-full w-16 h-16 grid place-items-center group-hover:scale-110 transition" style={{ background: "rgba(0,0,0,0.65)" }}>
              <svg viewBox="0 0 24 24" className="w-8 h-8 ml-1" fill="#fff" aria-hidden><path d="M8 5v14l11-7z" /></svg>
            </span>
          </span>
        </button>
      )}
    </div>
  );
}

/** VideoObject for search: the film, its YouTube copy and its chapters as key moments. */
function videoLd(e: Episode) {
  if (!playable(e)) return null;
  const page = ORIGIN + filmPath(e);
  const pic = filmThumb(e)!;
  const ends = e.chapters.map((c, i) => e.chapters[i + 1]?.t ?? Math.floor(e.duration));
  return {
    "@context": "https://schema.org", "@type": "VideoObject", name: e.title,
    description: e.description.split("\n")[0] || e.title,
    thumbnailUrl: [pic.startsWith("http") ? pic : ORIGIN + pic],
    ...(e.made ? { uploadDate: e.made } : {}),
    ...(e.duration ? { duration: iso(e.duration) } : {}),
    url: page, inLanguage: "en",
    ...(e.youtube ? { embedUrl: `https://www.youtube.com/embed/${e.youtube}`, sameAs: youtubeUrl(e) } : { contentUrl: ORIGIN + src(e.video!) }),
    publisher: { "@type": "Organization", name: "Zeanah Lab", url: ORIGIN },
    ...(e.chapters.length > 1 ? {
      hasPart: e.chapters.map((c, i) => ({ "@type": "Clip", name: c.title, startOffset: c.t, endOffset: ends[i], url: `${page}?t=${c.t}` })),
    } : {}),
  };
}

export function EpisodePage() {
  const { slug } = useParams();
  const e = EPISODES.find((x) => x.slug === slug);
  const video = useRef<HTMLVideoElement>(null);
  const [phone, setPhone] = useState(false);
  const [start, setStart] = useState(0);
  const [on, setOn] = useState(false);
  useMeta(e?.title || "Episode not found", e?.description.split("\n")[0] || "A film from the dome project.", e ? filmPath(e) : `/films/${slug}`, (e && filmThumb(e)) || undefined);
  const ld = useMemo(() => (e ? videoLd(e) : null), [e]);
  useJsonLd("video", ld);
  // a chapter's address (?t=seconds, as search results link a key moment) starts the film there;
  // read after the page is drawn, so the prerendered page and the browser's first draw agree
  useEffect(() => {
    const t = Number(new URLSearchParams(window.location.search).get("t"));
    if (e?.youtube && Number.isFinite(t) && t > 0) { setStart(Math.floor(t)); setOn(true); }
  }, [e]);
  if (!e) {
    return (
      <div className="mx-auto max-w-xl px-4 py-10">
        <p>There is no film at this address. <Link className="underline" to="/episodes">Episodes</Link> or <Link className="underline" to="/films">every film</Link>.</p>
      </div>
    );
  }
  const same = EPISODES.filter((x) => x.series === e.series);
  const at = same.findIndex((x) => x.slug === e.slug);
  const prev = same[at - 1], next = same[at + 1];
  const part = phone && e.vertical ? e.vertical : e.video;
  const seek = (t: number) => {
    if (e.youtube) {
      setStart(t); setOn(true);
      document.querySelector("main")?.scrollIntoView({ behavior: "smooth", block: "start" });
      return;
    }
    if (!video.current) return;
    video.current.currentTime = t;
    void video.current.play();
    video.current.scrollIntoView({ behavior: "smooth", block: "center" });
  };
  return (
    <div className="mx-auto max-w-5xl px-4 py-8 grid gap-6">
      <p className="text-sm"><Link className="underline" to={home(e)}>{isEpisode(e) ? "Episodes" : "Films"}</Link> / {e.series}{e.episode ? ` / ${e.episode}` : ""}</p>
      {e.youtube ? (
        <YouTubePlayer e={e} start={start} on={on} play={() => setOn(true)} />
      ) : R2_FILMS && part ? (
        <div className={phone ? "mx-auto w-full max-w-sm" : ""}>
          <video key={part.key} ref={video} controls preload="metadata" playsInline poster={e.thumb ? src(e.thumb) : undefined}
            className={`w-full bg-black rounded-lg ${phone ? "aspect-[9/16]" : "aspect-video"}`}>
            <source src={src(part)} type="video/mp4" />
            {e.captions && <track kind="captions" src={src(e.captions)} srcLang="en" label="English" />}
            Your browser cannot play this video.
          </video>
        </div>
      ) : (
        <div className="rounded-lg grid place-items-center px-6 py-14 text-center" style={{ background: "linear-gradient(135deg, var(--panel-2), var(--bg))", border: "1px solid var(--line)" }}>
          <div className="max-w-md">
            <p className="text-xs uppercase tracking-[0.18em] accent font-semibold">Coming to YouTube</p>
            <p className="mt-2">This film is being re-rendered for YouTube. Its summary and chapters are below, and the {e.series === "Level With Me" ? "other episodes" : "other films"} are a click away.</p>
          </div>
        </div>
      )}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="max-w-3xl">
          <h1 className="text-3xl sm:text-4xl font-bold">{e.title}</h1>
          <p className="muted text-sm mt-1">{e.duration ? `${clock(e.duration)} -- ` : ""}{new Date(e.made).toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric", timeZone: "UTC" })}</p>
        </div>
        {R2_FILMS && !e.youtube && e.vertical && (
          <button className="btn-ghost" onClick={() => setPhone(!phone)}>{phone ? "Watch the wide cut" : "Watch the phone cut"}</button>
        )}
        {e.youtube && <a className="btn-ghost" href={youtubeUrl(e)!} target="_blank" rel="noopener">Watch on YouTube</a>}
      </div>
      <Link to="/club" className="panel-2 p-4 flex flex-wrap gap-2 justify-between">
        <span>Take a workshop idea from the film into your own project.</span>
        <span className="accent font-semibold">Get a free club pick →</span>
      </Link>
      {e.description && <div className="max-w-3xl whitespace-pre-line">{e.description}</div>}
      {e.chapters.length > 0 && !phone && (
        <section className="panel p-4 max-w-3xl">
          <h2 className="font-semibold mb-2">Chapters</h2>
          <ol className="grid sm:grid-cols-2 gap-x-6 gap-y-1 text-sm">
            {e.chapters.map((c) => (
              <li key={c.t}>
                {playable(e) ? (
                  <a href={`?t=${c.t}`} className="underline-offset-2 hover:underline" onClick={(ev) => { ev.preventDefault(); seek(c.t); }}>
                    <span className="accent font-mono mr-2">{clock(c.t)}</span>{c.title}
                  </a>
                ) : (
                  <span><span className="accent font-mono mr-2">{clock(c.t)}</span>{c.title}</span>
                )}
              </li>
            ))}
          </ol>
        </section>
      )}
      <nav className="flex flex-wrap justify-between gap-3 text-sm">
        {prev ? <Link className="btn-ghost" to={`${home(prev)}/${prev.slug}`}>Previous: {prev.title}</Link> : <span />}
        {next && <Link className="btn" to={`${home(next)}/${next.slug}`}>Next: {next.title}</Link>}
      </nav>
    </div>
  );
}
