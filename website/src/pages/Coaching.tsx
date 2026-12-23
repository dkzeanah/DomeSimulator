import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import Buy from "../components/Buy";
import { ErrorLine, Panel } from "../components/ui";
import { api, money } from "../lib/api";
import { useCatalogue, type Product } from "../lib/catalogue";
import { facts } from "../lib/facts";
import { useMeta } from "../lib/meta";

const youtube = facts.site.links.find(link => link.icon === "youtube");
const github = facts.site.links.find(link => link.icon === "github");
const day = (t: string) => new Date(t).toLocaleDateString(undefined, { dateStyle: "full" });
const time = (t: string) => new Date(t).toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit", timeZoneName: "short" });

function Calendar({ product }: { product: Product }) {
  const [slots, setSlots] = useState<string[] | null>(null);
  const [selected, setSelected] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [refresh, setRefresh] = useState(0);
  const [query] = useSearchParams();
  useEffect(() => {
    let live = true;
    setError(null);
    setSlots(null);
    setSelected([]);
    api<{ slots: string[] }>("/coaching")
      .then(r => { if (live) setSlots(r.slots); })
      .catch(err => { if (live) setError(err.message); });
    return () => { live = false; };
  }, [refresh]);

  const days = new Map<string, string[]>();
  for (const t of slots || []) {
    const date = day(t);
    if (!days.has(date)) days.set(date, []);
    days.get(date)!.push(t);
  }
  return <div className="grid gap-4">
    {query.get("cancelled") && <p role="status">Checkout was cancelled. Your previous choices may stay on hold until checkout expires.</p>}
    {slots === null && !error && <p role="status">Loading the calendar…</p>}
    <ErrorLine error={error} />
    {slots && slots.length < 2 && <p>There aren’t enough open hours for a pair right now. <a className="accent underline" href="mailto:owner@zeanahlab.com?subject=AI%20coaching%20availability">Ask Donovan about new dates</a>.</p>}
    {slots && slots.length >= 2 && <>
      <p className="text-sm muted">Choose two start times in {Intl.DateTimeFormat().resolvedOptions().timeZone}. Leave yourself room to try the project between sessions.</p>
      <div className="grid gap-4 max-h-80 overflow-y-auto p-1">
        {[...days].map(([date, times]) => <fieldset key={date}>
          <legend className="text-sm font-semibold mb-2">{date}</legend>
          <div className="flex flex-wrap gap-2">
            {times.map(t => {
              const chosen = selected.includes(t);
              return <button key={t} type="button" aria-pressed={chosen} disabled={!chosen && selected.length === 2}
                className={chosen ? "btn text-sm" : "btn-ghost text-sm disabled:opacity-50"}
                onClick={() => setSelected(chosen ? selected.filter(v => v !== t) : [...selected, t].sort())}>
                {chosen && "✓ "}{time(t)}
              </button>;
            })}
          </div>
        </fieldset>)}
      </div>
      <ol className="text-sm panel-2 p-4 grid gap-2" aria-live="polite">
        {["Planning", "Review"].map((label, i) => <li key={label}><b>{label}</b> · {selected[i] ? <time dateTime={selected[i]}>{day(selected[i])}, {time(selected[i])}</time> : "Choose a time"}</li>)}
      </ol>
      {selected.length === 2 && <>
        <p className="text-sm muted">Payment confirms both hours. I’ll send meeting details to your receipt email.</p>
        <Buy product={product} slots={selected} cta="Book both sessions" />
      </>}
    </>}
    <button type="button" onClick={() => setRefresh(n => n + 1)} className="text-sm underline justify-self-start">Refresh availability</button>
  </div>;
}

export default function Coaching() {
  useMeta("AI coaching with Donovan Zeanah", "Plan a custom tool for your shop or construction project. Build a first version with AI, then review it together.", "/coaching");
  const { products, get } = useCatalogue();
  const product = get("ai-coaching");
  const price = product?.prices.find(p => p.key === "standard");
  return <div className="mx-auto max-w-6xl px-4 py-10 grid lg:grid-cols-2 gap-10 items-start">
    <div className="grid gap-6">
      <div>
        <p className="accent uppercase tracking-[0.18em] text-xs font-semibold mb-3">AI coaching with Donovan Zeanah</p>
        <h1 className="display text-5xl sm:text-6xl font-semibold">Use AI to build your own software.</h1>
      </div>
      <p className="text-lg">Interested in using AI to build custom software? This is my specialty. I focus on fusing AI with construction and the workshop, backed by a background in mass communication, video production and software development.</p>
      <p>Geodesic domes are a little-documented, fairly new geometric technology, which makes them a perfect subject for testing AI on something it doesn’t already know. I used AI to build what may be the largest codebase on GitHub about geodesic dome construction: designers, calculators, rendered explainer videos and this website. I even used it to make a cartoon series, write a book, and create custom kids’ stories and learning material.</p>
      <p>Book a session and I can teach, talk through your vision for a project, and build custom software that gives you a clean, full-featured baseline to keep developing. It’s not just coaching, and it’s not just custom software development. It’s both, with a focus on using AI for rapid results and building a clear data vision for your own projects.</p>
      <p>What do you keep calculating by hand? Bring a cut list, a notebook full of measurements or a repetitive editing task.</p>
      <section className="grid gap-2">
        <h2 className="text-3xl font-semibold">First hour · Plan the build</h2>
        <p>Show me how you work. We’ll pick a small problem, map the inputs and outputs, and write the first prompt together.</p>
      </section>
      <section className="grid gap-2">
        <h2 className="text-3xl font-semibold">Second hour · Test the prototype</h2>
        <p>I’ll bring my version. Bring yours if you tried it, too. We’ll compare results against a real example, fix what we can and walk through the code so you can take it from there.</p>
      </section>
      <p className="muted">I learned production in Navy broadcasting. Now I use AI to write dome calculators, animate building lessons and make stories for kids. <Link className="accent underline" to="/mission">More about me</Link>.</p>
      <div className="flex flex-wrap gap-4 text-sm">
        <Link className="accent underline" to="/ai">Explore my projects and prompts</Link>
        {youtube && <a className="accent underline" href={youtube.url} target="_blank" rel="noopener noreferrer">See how I use AI on YouTube ↗</a>}
        {github && <a className="accent underline" href={github.url} target="_blank" rel="noopener noreferrer">Browse the codebase on GitHub ↗</a>}
      </div>
    </div>
    <Panel title="Book both sessions" kicker={product && price ? `${product.subtitle} · ${money(price.amountCents, price.currency)} total` : "One-on-one coaching"}>
      {!products ? <p role="status">Loading the calendar…</p> : product?.status === "live" && price && price.amountCents > 0
        ? <Calendar product={product} />
        : <p>Online booking is unavailable. <a className="accent underline" href="mailto:owner@zeanahlab.com?subject=AI%20coaching">Contact Donovan</a>.</p>}
    </Panel>
  </div>;
}
