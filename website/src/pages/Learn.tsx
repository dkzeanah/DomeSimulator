// /learn: the free library, by topic. Each topic gathers the films that teach it and the tools that
// compute it. The film lists are slugs of src/generated/episodes.json; a slug that is not on the site
// is simply left out, so a film taken down never leaves a dead card. The explainers and FAQs drawn
// from the book join each topic here as they are written.

import { Link } from "react-router-dom";
import { cabin } from "../lib/facts";
import { FILMS, filmPath, mediaSrc, type Film } from "../lib/films";
import { useMeta } from "../lib/meta";

interface Topic { id: string; title: string; intro: string; films: string[]; links: [to: string, label: string][] }

const TOPICS: Topic[] = [
  {
    id: "geodesic-domes", title: "Geodesic domes",
    intro: "How a sphere is cut into triangles, what frequency buys and costs, why hubs are optional, and how one strut length fixes the whole dome.",
    films: ["the-wedge-dome-explained", "cabin-2v-geodesic-masterclass", "the-panel-method-3v-dome", "hex-dome-masterclass",
      "sketch-claude-level-with-me-s01e03-frequency", "hubless-compound-cut", "every-dome-in-the-world"],
    links: [["/tools/geodesic-dome-calculator", "Geodesic dome calculator"], ["/tools/chord-factors", "Chord factors"], ["/tools/dome-cut-angles", "Cut angles"], ["/tools/dome-vs-box", "Dome or box?"], ["/domes", "Dome classes: enter one strut"], ["/sketch", "Dome Sketch"], ["/portal/wedge-method", "3D Wedge Method"]],
  },
  {
    id: "zomes", title: "Zomes",
    intro: "The zome is not a piece of a sphere: rings of diamonds that climb to a point, built ring by ring.",
    films: ["zome-construction-masterclass"],
    links: [["/tools/zome-calculator", "Zome calculator"], ["/portal/zome", "3D Zome"]],
  },
  {
    id: "tiny-homes", title: "Tiny homes and small houses",
    intro: "A small house that comes apart, moves and grows: the stem-cell dome, its utility core, and what a bare shell really holds.",
    films: ["cabin-stem-cell-hero-cut", "cabin-stem-cell-utility-core-build", "cabin-dome-house-lookbook", "the-staple-house",
      "dome_case_bare_shell", "dome_case_more_room", "dome_case_utility_core"],
    links: [["/tools/dome-cost-calculator", "Dome cost calculator"], ["/build", "The stem-cell dome, inspected"], ["/portal/dome-creator", "Dome Creator"]],
  },
  {
    id: "homesteading", title: "Homesteading and off-grid living",
    intro: "A house from the trees on your own land: what a pine is really worth, how to keep timber sound, and where the energy goes.",
    films: ["the-house-that-was-a-tree", "cabin-two-trees-all-at-once", "the-20-dollar-pine", "linseed-oil-for-a-dome",
      "dome_case_energy", "assembly-line-energy-masterclass", "dome_case_resilience"],
    links: [["/calculator", "Wedge calculator: what a log keeps"], ["/recyclers", "Recyclers"]],
  },
  {
    id: "diy", title: "DIY, tools and the build",
    intro: "The cuts, the jigs and the order of work: from eight cuts to a house, to every piece numbered and the seam that does four jobs.",
    films: ["eight-cuts-to-a-house", "every-piece-numbered", "closing-the-triangle", "concept-wedge-coverage",
      "cabin-the-seam-does-four-jobs", "the-shop-the-campaign-buys", "frankendome-build"],
    links: [["/software", "Wedge Builder and the trial tools"], ["/portal/panel-creator", "Panel Creator"], ["/portal/cell-wall", "Cell Wall and Seams"]],
  },
  {
    id: "housing-market", title: "Housing-market hacking",
    intro: "Where a house's money goes, why a pad beats a plot, and how a network of small homes changes the arithmetic.",
    films: ["dome_housing_case", "dome_case_financing", "dome_case_market_fit", "dome_case_benchmark", "dome_case_manufacturing",
      "cabin-the-vance-network-mini-series"],
    links: [["/network", "The pad network"], ["/portal/foundation", "Foundation and Pads"]],
  },
  {
    id: "ai-design", title: "AI-assisted design",
    intro: "Every figure in the book and on screen is computed by open code, much of it written with AI. How that works, and what it gets wrong when nobody checks.",
    films: ["sketch-claude-level-with-me-s01e05-debugging", "ten-dome-builds-master-20260829-135242-chatgpt", "why-build-this-way"],
    links: [["/portal", "The Portal: every tool as a place"], ["https://github.com/dkzeanah/DomeSimulator", "The code, on GitHub"]],
  },
];

const BY_SLUG = new Map(FILMS.map((f) => [f.slug, f]));

function FilmCard({ f }: { f: Film }) {
  return (
    <Link to={filmPath(f)} className="panel overflow-hidden group block">
      <div className="relative aspect-video bg-black">
        <img src={mediaSrc(f.thumb)} alt="" loading="lazy" className="absolute inset-0 w-full h-full object-cover group-hover:opacity-90" />
      </div>
      <p className="p-3 text-sm font-semibold leading-snug">{f.title}</p>
    </Link>
  );
}

export default function Learn() {
  useMeta("Learn: geodesic domes, zomes, tiny homes and more",
    "Free lessons on geodesic domes, zomes, tiny homes, homesteading, DIY building, housing costs and AI-assisted design: films and tools, every number computed.",
    "/learn");
  return (
    <div className="mx-auto max-w-6xl px-4 py-10 grid gap-12">
      <div>
        <p className="text-xs uppercase tracking-[0.2em] accent font-semibold">Learn</p>
        <h1 className="text-4xl sm:text-5xl font-bold mt-1">The free dome library</h1>
        <p className="mt-3 muted max-w-3xl">
          Pick a topic. Each one gathers the films that teach it and the tools that work it out, and every number in them
          is computed by the project's own open code.
        </p>
        <nav className="flex flex-wrap gap-2 mt-4 text-sm">
          {TOPICS.map((t) => <a key={t.id} href={`#${t.id}`} className="btn-ghost !py-1">{t.title}</a>)}
        </nav>
      </div>
      {TOPICS.map((t) => {
        const films = t.films.map((s) => BY_SLUG.get(s)).filter((f): f is Film => !!f);
        return (
          <section key={t.id} id={t.id} className="grid gap-4 scroll-mt-20">
            <div>
              <h2 className="text-3xl font-semibold">{t.title}</h2>
              <p className="muted mt-1 max-w-3xl">{t.intro}</p>
            </div>
            {films.length > 0 && <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">{films.map((f) => <FilmCard key={f.slug} f={f} />)}</div>}
            <p className="flex flex-wrap gap-x-5 gap-y-1 text-sm">
              {t.links.map(([to, label]) => to.startsWith("http")
                ? <a key={to} className="underline" href={to}>{label} &#8599;</a>
                : <Link key={to} className="underline" to={to}>{label}</Link>)}
            </p>
          </section>
        );
      })}
      <p className="muted text-sm border-t pt-6" style={{ borderColor: "var(--line)" }}>
        The 40 Hour Cabin works these through at full length: {cabin.pages} pages and {cabin.figures} computed figures.{" "}
        <Link className="underline" to="/start">Read the free pages first</Link>.
      </p>
    </div>
  );
}
