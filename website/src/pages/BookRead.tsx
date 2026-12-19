// The book, read on the site: a contents page (/book/read) and one page per chapter.
//
// Every chapter page carries the chapter's whole text, so search engines read the whole book. A
// visitor reads each chapter's opening, and the four sample chapters whole; the rest of a chapter
// is hidden until the reader is signed in to an account that bought the book. The hidden part is
// marked as paywalled content (isAccessibleForFree false, cssSelector ".book-locked"): Google's own
// way of telling a paywall from cloaking.

import { use, useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { BOOK, chapterBySlug, loadChapter, readPath, type ChapterMeta } from "../lib/book";
import { api } from "../lib/api";
import { ORIGIN, useJsonLd, useMeta } from "../lib/meta";
import { useSession } from "../lib/session";
import NotFound from "./NotFound";

const COVER = "/img/the-40-hour-cabin-cover.jpg";
const bookLd = { "@type": "Book", name: `${BOOK.title}: ${BOOK.subtitle}`, url: `${ORIGIN}/book`, author: { "@type": "Person", name: BOOK.author } };
const minutes = (w: number) => Math.max(1, Math.round(w / 230));
const mins = (w: number) => `${minutes(w)} minute${minutes(w) === 1 ? "" : "s"}`;

/** Whether this reader may read whole chapters: an account that bought the book, or the owner.
 *  Starts false on the server and in the browser's first draw, so both draw the same page. */
function useOwnsBook(): boolean {
  const { me } = useSession();
  const [owns, setOwns] = useState(false);
  useEffect(() => {
    if (!me) { setOwns(false); return; }
    if (me.role === "admin") { setOwns(true); return; }
    let live = true;
    api<{ checks: Record<string, boolean> }>("/me/standing")
      .then((r) => live && setOwns(Boolean(r.checks.ownsTheBook)))
      .catch(() => live && setOwns(false));
    return () => { live = false; };
  }, [me]);
  return owns;
}

function Badge({ c }: { c: ChapterMeta }) {
  return c.free
    ? <span className="text-[0.65rem] uppercase tracking-[0.14em] font-semibold px-1.5 py-0.5 rounded" style={{ background: "var(--accent)", color: "var(--accent-ink)" }}>Free</span>
    : null;
}

export function BookContents() {
  useMeta(`Read ${BOOK.title} online`,
    `${BOOK.title}, ${BOOK.chapters.length} chapters on building a geodesic dome cabin from split logs. Read the opening of every chapter free, and ${BOOK.chapters.filter((c) => c.free).length} chapters whole.`,
    "/book/read", COVER);
  useJsonLd("book", { "@context": "https://schema.org", ...bookLd, inLanguage: "en",
    hasPart: BOOK.chapters.map((c) => ({ "@type": "Chapter", name: c.title, position: c.number, url: ORIGIN + readPath(c) })) });
  let volume = "";
  return (
    <div className="mx-auto max-w-4xl px-4 py-10">
      <p className="text-xs uppercase tracking-[0.2em] accent font-semibold">Read online</p>
      <h1 className="text-4xl font-bold mt-1">{BOOK.title}</h1>
      <p className="muted mt-3 max-w-2xl">
        {BOOK.chapters.length} chapters, {BOOK.words.toLocaleString()} words. Every chapter opens free here. The ones marked
        free are free whole; the rest of each chapter is in the book, and opens on this page once you{" "}
        <Link className="underline" to="/book">buy it</Link> and sign in.
      </p>
      <div className="mt-8 grid gap-8">
        {BOOK.parts.map((p) => {
          const head = p.volume && p.volume !== volume ? (volume = p.volume) : null;
          return (
            <section key={p.number}>
              {head && <h2 className="font-display text-3xl mb-4 mt-4">{head}</h2>}
              <h3 className="text-lg font-semibold">Part {p.number}: {p.title}</h3>
              {p.promise && <p className="muted text-sm mt-1">{p.promise}</p>}
              <ol className="mt-3 grid gap-1.5">
                {BOOK.chapters.filter((c) => c.part === p.number).map((c) => (
                  <li key={c.slug}>
                    <Link to={readPath(c)} className="panel-2 p-3 flex items-baseline gap-3 hover:opacity-90">
                      <span className="muted num w-8 shrink-0 text-right">{c.number}</span>
                      <span className="flex-1">
                        <span className="font-semibold">{c.title}</span> <Badge c={c} />
                        <span className="block text-sm muted mt-0.5">{c.deck}</span>
                      </span>
                      <span className="text-xs muted shrink-0">{minutes(c.words)} min</span>
                    </Link>
                  </li>
                ))}
              </ol>
            </section>
          );
        })}
      </div>
    </div>
  );
}

export function BookChapter() {
  const { slug = "" } = useParams();
  const meta = chapterBySlug(slug);
  if (!meta) return <NotFound />;
  return <Chapter slug={slug} />;
}

function Chapter({ slug }: { slug: string }) {
  const c = use(loadChapter(slug));
  const owns = useOwnsBook();
  const locked = !c.free && !owns;
  const path = readPath(c);
  useMeta(`${c.title} (Chapter ${c.number})`, c.deck || `Chapter ${c.number} of ${BOOK.title}.`, path, COVER);
  const ld = useMemo(() => ({
    "@context": "https://schema.org", "@type": "Article", headline: c.title, description: c.deck,
    url: ORIGIN + path, image: [ORIGIN + COVER], inLanguage: "en", wordCount: c.words,
    author: { "@type": "Person", name: BOOK.author }, isPartOf: bookLd,
    isAccessibleForFree: c.free,
    ...(c.free ? {} : { hasPart: { "@type": "WebPageElement", isAccessibleForFree: false, cssSelector: ".book-locked" } }),
  }), [c, path]);
  useJsonLd("chapter", ld);
  const prev = c.prev ? chapterBySlug(c.prev) : null;
  const next = c.next ? chapterBySlug(c.next) : null;
  return (
    <div className="mx-auto max-w-3xl px-4 py-10">
      <nav className="text-sm muted">
        <Link className="underline" to="/book">The book</Link> / <Link className="underline" to="/book/read">Contents</Link> / Part {c.part}: {c.partTitle}
      </nav>
      <p className="mt-6 text-xs uppercase tracking-[0.2em] accent font-semibold">Chapter {c.number} <Badge c={c} /></p>
      <h1 className="font-display text-4xl md:text-5xl font-semibold mt-1 leading-tight">{c.title}</h1>
      {c.deck && <p className="mt-3 text-lg muted italic">{c.deck}</p>}
      <p className="mt-2 text-xs muted">{minutes(c.words)} minute read</p>

      <article className="book-prose mt-8" data-locked={locked ? "" : undefined}>
        <div dangerouslySetInnerHTML={{ __html: c.lead }} />
        {c.rest && <div className="book-locked" dangerouslySetInnerHTML={{ __html: c.rest }} />}
      </article>

      {locked && c.rest && (
        <aside className="book-gate panel p-6 mt-2">
          <p className="text-xs uppercase tracking-[0.18em] accent font-semibold">The rest of this chapter is in the book</p>
          <p className="mt-2">
            {c.lockedWords.toLocaleString()} more words, about {mins(c.lockedWords)}. Buy {BOOK.title} once and every
            chapter opens here, signed in, as well as in the PDF.
          </p>
          <div className="mt-4 flex flex-wrap gap-3">
            <Link className="btn" to="/book">Get the book</Link>
            <Link className="btn-ghost" to="/account">I bought it: sign in</Link>
            <Link className="btn-ghost" to="/sample">Free sample PDF</Link>
          </div>
        </aside>
      )}

      <nav className="mt-10 grid gap-3 sm:grid-cols-2">
        {prev ? (
          <Link to={readPath(prev)} className="panel-2 p-4 hover:opacity-90">
            <span className="text-xs muted">Previous: chapter {prev.number}</span>
            <span className="block font-semibold">{prev.title}</span>
          </Link>
        ) : <span />}
        {next && (
          <Link to={readPath(next)} className="panel-2 p-4 hover:opacity-90 sm:text-right">
            <span className="text-xs muted">Next: chapter {next.number}</span>
            <span className="block font-semibold">{next.title}</span>
          </Link>
        )}
      </nav>
    </div>
  );
}
