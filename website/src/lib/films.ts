// Every finished film on the site, where each one plays from, and which address is each one's own.
//
// The list is src/generated/episodes.json (scripts/export_episodes.py) plus website/youtube.json
// (scripts/youtube_upload.py): a film with a YouTube copy plays it, and a film the site did not
// list yet comes in from youtube.json with its own title, copy and chapters. /episodes is the dome's
// own mini-series (MINI_SERIES); /films is every other film. Either address plays any film, so old
// links keep working, but each film has one canonical address -- the one search engines are given
// and the one the prerender writes (scripts/prerender.mjs; the other address redirects to it).

import data from "../generated/episodes.json";
import youtube from "../../youtube.json";

export interface Part { key: string; bytes?: number }
export interface Chapter { t: number; title: string }
export interface Film {
  slug: string; series: string; title: string; description: string; chapters: Chapter[];
  made: string; duration: number; width: number; height: number; episode: string | null;
  /** files in the site's own media store (R2); null for a film that is only on YouTube */
  video: Part | null; vertical: Part | null; captions: Part | null; thumb: Part | null;
  /** its YouTube video id, when it has a YouTube copy */
  youtube: string | null;
}

/** Whether the site's media store holds the film files. It does not yet (checked 2026-12-19: the
 *  zeanahlab-media bucket has none of episodes.json's keys); set true once
 *  `py -3.12 scripts/export_episodes.py --upload --remote` has run. Until then a film plays only
 *  from YouTube, and one without a YouTube copy says it is coming. */
export const R2_FILMS = false;

interface YouTubeEntry { id: string; title?: string; description?: string; chapters?: Chapter[]; duration?: number; made?: string; series?: string }
const YT = Object.fromEntries(Object.entries(youtube).filter(([k]) => !k.startsWith("_"))) as Record<string, YouTubeEntry>;

const listed = (data as { episodes: Omit<Film, "youtube">[] }).episodes.map((f): Film => ({ ...f, youtube: YT[f.slug]?.id ?? null }));
const known = new Set(listed.map((f) => f.slug));
const added: Film[] = Object.entries(YT)
  .filter(([slug, y]) => !known.has(slug) && y.title)
  .map(([slug, y]) => ({
    slug, series: y.series || "Films", title: y.title!, description: y.description || "", chapters: y.chapters || [],
    made: y.made || "", duration: y.duration || 0, width: 1920, height: 1080, episode: null,
    video: null, vertical: null, captions: null, thumb: null, youtube: y.id,
  }))
  .sort((a, b) => b.made.localeCompare(a.made));

/** A new film goes first in its series (the newest), or at the end if its series is new. */
function merge(list: Film[], extra: Film[]): Film[] {
  const out = [...list];
  for (const f of [...extra].reverse()) {
    const at = out.findIndex((x) => x.series === f.series);
    if (at < 0) out.push(f);
    else out.splice(at, 0, f);
  }
  return out;
}

export const FILMS = merge(listed, added);

/** The dome's own mini-series: the only series /episodes lists. A new series goes here. */
export const MINI_SERIES = new Set(["Level With Me"]);
export const isEpisode = (e: Film) => MINI_SERIES.has(e.series);
/** The list a film belongs to: /episodes or /films. */
export const filmHome = (e: Film) => (isEpisode(e) ? "/episodes" : "/films");
/** A film's own address. */
export const filmPath = (e: Film) => `${filmHome(e)}/${e.slug}`;
/** A stored file of a film (cut, phone cut, captions, thumbnail), served from R2. */
export const mediaSrc = (p: Part) => `/api/media/${p.key}`;
/** Whether the film can be watched on the site now. */
export const playable = (e: Film) => !!e.youtube || (R2_FILMS && !!e.video);
/** Its picture: YouTube's still, or the stored thumbnail; null when it has neither yet. */
export const filmThumb = (e: Film): string | null =>
  e.youtube ? `https://i.ytimg.com/vi/${e.youtube}/hqdefault.jpg` : R2_FILMS && e.thumb ? mediaSrc(e.thumb) : null;
/** Its page on YouTube. */
export const youtubeUrl = (e: Film) => (e.youtube ? `https://www.youtube.com/watch?v=${e.youtube}` : null);
