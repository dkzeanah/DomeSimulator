import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import ClubPlaylist from "../components/ClubPlaylist";
import { api } from "../lib/api";
import { TOPICS, type Topic } from "../lib/club";
import { cabin, facts } from "../lib/facts";
import { FILMS, playable } from "../lib/films";
import { useMeta } from "../lib/meta";
import { FilmCard, TOPICS as LESSONS } from "./Learn";

type Collection = Exclude<Topic, "ai">;
const shelves: Record<Collection, {
  heading: string; intro: string; image: string; lesson?: string;
  links: [string, string][];
}> = {
  workshop: {
    heading: "From a rough sketch to a working jig",
    intro: "Come into the shop for a closer look at the cuts, fixtures and small pieces of software that make the next build easier.",
    image: "/img/dome-filled-bowtie-pairs-close.jpg", lesson: "diy",
    links: [["/calculator", "Size a log"], ["/ai/porch", "See Porch Builder"], ["/coaching", "Bring me a project"]],
  },
  domology: {
    heading: "How does a triangle become a dome?",
    intro: "Follow a strut from the drawing to the frame. Try a new diameter, compare frequencies and see how the joints change.",
    image: "/img/dome-frame-open-triangles.jpg", lesson: "geodesic-domes",
    links: [["/tools/geodesic-dome-calculator", "Calculate a dome"], ["/sketch", "Try Dome Sketch"], ["/domes", "Find your dome class"]],
  },
  domecabin: {
    heading: cabin.title,
    intro: "Start with a log and follow the whole build, from the first wedge to a cabin with a utility core. Read the opening chapters and explore the design.",
    image: "/img/dome-filled-dialled-pairs.jpg", lesson: "tiny-homes",
    links: [["/book", "Get the book"], ["/book/read", "Preview the chapters"], ["/build", "Explore the cabin"]],
  },
  storybooks: {
    heading: "A bedtime story for small builders",
    intro: "Read along with a girl who wants a home with no corners. Listen to the narrator or turn the voice off and tell the story together.",
    image: "/img/level-with-me-finished-dome.jpg",
    links: [["/kids", "Play " + facts.kidsBook.title], ["/episodes", "Watch Level With Me"]],
  },
};

function StoryShelf() {
  const [stories, setStories] = useState([{ slug: "my-own-home", title: facts.kidsBook.title }]);
  useEffect(() => {
    api<{ stories: typeof stories }>("/stories").then(r => {
      if (r.stories.length) setStories(r.stories);
    }).catch(() => undefined);
  }, []);
  return <section>
    <h2 className="text-3xl font-semibold mb-3">Read aloud</h2>
    {stories.map(s => <Link className="block panel-2 p-4 mb-2" key={s.slug}
      to={s.slug === "my-own-home" ? "/kids" : "/kids/" + s.slug}>{s.title} →</Link>)}
  </section>;
}

export default function Collections({ topic }: { topic: Collection }) {
  const shelf = shelves[topic];
  useMeta(TOPICS[topic], shelf.intro, "/" + topic, shelf.image);
  const slugs = LESSONS.find(t => t.id === shelf.lesson)?.films;
  const films = slugs ? slugs.flatMap(slug => FILMS.filter(f => f.slug === slug && playable(f)))
    : FILMS.filter(f => f.series === "Bedtime Stories" && playable(f));
  return <div className="mx-auto max-w-6xl px-4 py-10 grid gap-10">
    <section className="grid md:grid-cols-2 items-center gap-6 md:gap-10">
      <div>
        <p className="accent text-xs uppercase font-semibold tracking-[0.2em]">{TOPICS[topic]}</p>
        <h1 className="text-4xl sm:text-5xl font-bold mt-2 leading-tight">{shelf.heading}</h1>
        <p className="muted my-5 text-lg">{shelf.intro}</p>
        <div className="flex gap-2 flex-wrap">
          {shelf.links.map(([to, label], i) => <Link key={to} className={i ? "btn-ghost" : "btn"} to={to}>{label}</Link>)}
        </div>
      </div>
      <img className="panel w-full object-cover aspect-[4/3]" alt="" src={shelf.image} />
    </section>
    {topic === "storybooks" && <StoryShelf />}
    <ClubPlaylist topic={topic} />
    {films.length > 0 && <section>
      <h2 className="text-3xl font-semibold mb-3">Watch the {TOPICS[topic]} playlist</h2>
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {films.map(f => <FilmCard key={f.slug} f={f} />)}
      </div>
    </section>}
    <Link to="/club" className="accent underline">Get a free project idea in the club →</Link>
  </div>;
}
