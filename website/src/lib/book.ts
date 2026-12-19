// The book on the site: every written chapter of The 40 Hour Cabin as its own page (/book/read/...).
// Written by scripts/book_web_export.py from the manuscript, through the printed edition's own
// token resolver and leak check. The contents list is small and loads with the page; each
// chapter's text is its own file, loaded only by its own page.

import index from "../generated/book/index.json";

export interface ChapterMeta {
  number: number; slug: string; title: string; deck: string; strand: string;
  part: number; partTitle: string; volume: string; free: boolean; words: number; lockedWords: number;
}
export interface ChapterText extends ChapterMeta { lead: string; rest: string; prev: string | null; next: string | null }
export interface BookPart { number: number; title: string; volume: string; promise: string }

export const BOOK = index as unknown as {
  title: string; subtitle: string; author: string; words: number; parts: BookPart[]; chapters: ChapterMeta[];
};
export const readPath = (c: { slug: string }) => `/book/read/${c.slug}`;
export const chapterBySlug = (slug: string) => BOOK.chapters.find((c) => c.slug === slug) ?? null;

const files = import.meta.glob<{ default: ChapterText }>("../generated/book/ch/*.json");
const cache = new Map<string, Promise<ChapterText>>();

/** A chapter's text, one promise per chapter (React's use() waits on it; the prerender with it). */
export function loadChapter(slug: string): Promise<ChapterText> {
  let p = cache.get(slug);
  if (!p) {
    const load = files[`../generated/book/ch/${slug}.json`];
    p = load ? load().then((m) => m.default) : Promise.reject(new Error(`no chapter ${slug}`));
    cache.set(slug, p);
  }
  return p;
}
