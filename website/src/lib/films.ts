// Every finished film on the site, and which address is each one's own.
//
// The list is src/generated/episodes.json (scripts/export_episodes.py). /episodes is the dome's own
// mini-series (MINI_SERIES); /films is every other film. Either address plays any film, so old
// links keep working, but each film has one canonical address -- the one search engines are given
// and the one the prerender writes (scripts/prerender.mjs; the other address redirects to it).

import data from "../generated/episodes.json";

export interface Part { key: string; bytes?: number }
export interface Film {
  slug: string; series: string; title: string; description: string; chapters: { t: number; title: string }[];
  made: string; duration: number; width: number; height: number; episode: string | null;
  video: Part; vertical: Part | null; captions: Part | null; thumb: Part;
}

export const FILMS = (data as { episodes: Film[] }).episodes;

/** The dome's own mini-series: the only series /episodes lists. A new series goes here. */
export const MINI_SERIES = new Set(["Level With Me"]);
export const isEpisode = (e: Film) => MINI_SERIES.has(e.series);
/** The list a film belongs to: /episodes or /films. */
export const filmHome = (e: Film) => (isEpisode(e) ? "/episodes" : "/films");
/** A film's own address. */
export const filmPath = (e: Film) => `${filmHome(e)}/${e.slug}`;
/** A stored file of a film (cut, phone cut, captions, thumbnail), served from R2. */
export const mediaSrc = (p: Part) => `/api/media/${p.key}`;
