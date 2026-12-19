// A film's picture on a card: its YouTube still (or stored thumbnail), or, until it has one, a
// plain card that says it is coming. Fills a relatively positioned box.

import { filmThumb, type Film } from "../lib/films";

/** The picture, or a plain "coming to YouTube" card. */
export function FilmStill({ e }: { e: Film }) {
  const pic = filmThumb(e);
  if (pic) return <img src={pic} alt="" loading="lazy" className="absolute inset-0 w-full h-full object-cover group-hover:opacity-90" />;
  return (
    <div className="absolute inset-0 grid place-items-center p-4 text-center" style={{ background: "linear-gradient(135deg, var(--panel-2), var(--bg))" }}>
      <span className="text-xs uppercase tracking-[0.18em] muted">Coming to YouTube</span>
    </div>
  );
}

