import { useState } from "react";
import { Link } from "react-router-dom";
import { cabin, facts } from "../lib/facts";
import { FILMS, playable } from "../lib/films";
import { useMeta } from "../lib/meta";
import { FilmCard } from "./Learn";

const offers = [
  ["/coaching", "AI coaching and custom software", "Bring a real job from the workshop. We’ll map the process, build a prototype and review it together.", "Choose session times"],
  ["/video-production", "Video production", "Show a build in motion with a narrated demonstration, an animated model or a short series.", "Plan a video"],
  ["/domecabin", cabin.title, "Read the opening chapters and see how the wedge dome goes together, from the first cut to the shell.", "Preview the book"],
  ["/software", "Dome design software", "Try the tools, model a frame and choose a build pack for your project.", "Explore software"],
  ["/book", "Dome design session", "Talk through your own site, materials and design with me.", "See design sessions"],
  ["/back", "Support the build", "Help get the first dome built and see where the money goes.", "Become a backer"],
];

export default function Work() {
  useMeta("Work with Donovan Zeanah", "Book AI coaching, commission a video, find my books and software or support the dome build.", "/work");
  return <div className="mx-auto max-w-6xl px-4 py-10 grid gap-7">
    <div>
      <p className="accent uppercase text-xs tracking-[0.2em] font-semibold">Zeanah Lab</p>
      <h1 className="text-5xl font-bold my-3">Work with me</h1>
      <p className="muted max-w-2xl text-lg">I’m Donovan, a Navy veteran, programmer and video producer. I help people build tools for the shop and teach others how to use them. <Link to="/mission" className="accent underline">Meet me</Link></p>
    </div>
    <div className="grid md:grid-cols-2 gap-4">
      {offers.map(([to, title, detail, label]) => <Link key={to} to={to} className="panel p-6 flex flex-col gap-3 hover:border-[var(--accent)]">
        <h2 className="text-3xl font-semibold">{title}</h2>
        <p className="muted grow">{detail}</p>
        <span className="accent font-semibold">{label} →</span>
      </Link>)}
    </div>
  </div>;
}

export function VideoProduction() {
  useMeta("Video production", "Plan a technical explainer, a workshop demonstration or a series with Donovan Zeanah.", "/video-production");
  const [brief, setBrief] = useState("");
  const examples = ["the-wedge-dome-explained", "sketch-claude-level-with-me-s01e01-half-the-fold", "storytime-my-own-home"];
  return <div className="mx-auto max-w-6xl px-4 py-10 grid gap-10">
    <section className="grid md:grid-cols-2 gap-8 items-start">
      <div>
        <p className="accent uppercase text-xs tracking-[0.2em] font-semibold">Video production</p>
        <h1 className="text-5xl font-bold mt-3">Show how it works.</h1>
        <p className="mt-4 text-lg">Some steps are hard to see once the parts fit together. I can slow the action down, take a model apart on screen and show your audience exactly where each piece goes.</p>
        <p className="mt-4 muted">I learned to shoot, edit and tell stories in Navy broadcasting. Today I use those skills to make technical explainers, workshop demonstrations and animated series.</p>
      </div>
      <div className="panel p-6 grid gap-4">
        <h2 className="text-3xl font-semibold">Request a quote</h2>
        <label>Who’s watching, and what should they learn?
          <textarea className="field mt-2" rows={5} maxLength={700} value={brief} onChange={e => setBrief(e.target.value)}
            placeholder="Include your deadline, where it will play and any footage or models you already have." />
        </label>
        <a className="btn text-center" href={"mailto:" + facts.site.email + "?subject=Video%20production%20inquiry&body=" + encodeURIComponent(brief)}>Open email draft ↗</a>
        <p className="text-sm muted">Review and send in your email app, or write to {facts.site.email}.</p>
      </div>
    </section>
    <section>
      <h2 className="text-3xl font-semibold mb-4">Watch my work</h2>
      <div className="grid sm:grid-cols-3 gap-4">{FILMS.filter(f => examples.includes(f.slug) && playable(f)).map(f => <FilmCard f={f} key={f.slug} />)}</div>
      <Link className="accent underline inline-block mt-5" to="/films">See the film library →</Link>
    </section>
  </div>;
}
