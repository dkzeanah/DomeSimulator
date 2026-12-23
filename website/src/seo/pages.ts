// Every public address of the site: what the build prerenders to its own HTML file
// (scripts/prerender.mjs) and what the sitemap lists. Pages made from data (films, dome classes,
// Portal spaces) are listed from the same data the pages draw, so a new film or class is
// prerendered and in the sitemap the next build, with nothing to add here.
//
// Not listed, on purpose: accounts, admin, checkout and email-link pages (robots.txt keeps them
// out too), and /mykids and /storytime-render, which are reached by link only.

import classes from "../generated/dome-classes.json";
import { FILMS, filmPath } from "../lib/films";
import { BOOK, readPath } from "../lib/book";
import { SPACES } from "../world/spaces";

export interface PublicPage {
  path: string;
  /** sitemap hints */
  changefreq: "daily" | "weekly" | "monthly" | "yearly";
  priority: number;
  /** the page's own date, where it has one (a film's), for the sitemap's lastmod */
  lastmod?: string;
  /** false: the prerendered drawing is for search engines only and the browser draws the page
   *  fresh (the Portal's 3-D world, which the build cannot draw) */
  hydrate?: false;
}

const page = (path: string, priority: number, changefreq: PublicPage["changefreq"] = "monthly"): PublicPage => ({ path, priority, changefreq });

export const PUBLIC_PAGES: PublicPage[] = [
  page("/", 1.0, "weekly"),
  page("/mission", 0.8),
  page("/socials", 0.6),
  page("/work", 0.8),
  page("/coaching", 0.8, "weekly"),
  page("/video-production", 0.7),
  ...["club", "ai", "workshop", "domology", "domecabin", "storybooks"].map(p => page("/" + p, 0.8, "weekly")),
  // the library: learn, tools, films
  page("/learn", 0.9, "weekly"),
  page("/tools", 0.9, "weekly"),
  ...["geodesic-dome-calculator", "chord-factors", "dome-cut-angles", "dome-vs-box", "dome-cost-calculator", "zome-calculator"]
    .map((t) => page(`/tools/${t}`, 0.9)),
  page("/calculator", 0.8),
  page("/domes", 0.8),
  ...classes.classes.map((c) => page(`/domes/${c.longIn}`, 0.5)),
  page("/sketch", 0.7),
  page("/software", 0.6),
  ...[page("/portal", 0.6), ...SPACES.map((s) => page(`/portal/${s.key}`, 0.4)), page("/portal/island", 0.4)]
    .map((p): PublicPage => ({ ...p, hydrate: false })),
  page("/films", 0.9, "weekly"),
  page("/episodes", 0.7, "weekly"),
  ...FILMS.map((f) => ({ ...page(filmPath(f), 0.7), lastmod: f.made })),
  page("/media", 0.5, "weekly"),
  // the book
  page("/book", 0.9),
  page("/book/read", 0.8),
  ...BOOK.chapters.map((c) => page(readPath(c), c.free ? 0.7 : 0.6)),
  page("/start", 0.8),
  page("/sample", 0.8),
  page("/kids", 0.6),
  // the community
  page("/community", 0.7, "weekly"),
  page("/build", 0.7, "weekly"),
  page("/network", 0.7, "daily"),
  page("/back", 0.7, "weekly"),
  page("/recyclers", 0.5, "weekly"),
  page("/kit", 0.5),
  page("/card", 0.4),
  page("/privacy", 0.2, "yearly"),
  page("/terms", 0.2, "yearly"),
];

/** Addresses that answer with another page's content, sent on with a permanent redirect so each
 *  page has one address (written to dist/_redirects by the prerender). A film is playable from
 *  /films/<slug> and /episodes/<slug>; the one that is not its own goes to the one that is. */
export const REDIRECTS: [from: string, to: string][] = FILMS.map((f): [string, string] => {
  const own = filmPath(f);
  const other = own.startsWith("/films/") ? `/episodes/${f.slug}` : `/films/${f.slug}`;
  return [other, own];
}).concat([
  // the short address for sharing the series
  ["/level-with-me", "/episodes"] as [string, string],
  ["/AI", "/ai"],
  ["/Workshop", "/workshop"],
  ["/Domology", "/domology"],
  ["/DomeCabin", "/domecabin"],
  ["/hire-me", "/work"],
  ["/consulting", "/coaching"],
]);
