// /community: the people side of the project in one place -- the stem-cell build, the pad network,
// backers and founder plaques, dome classes, recyclers, the kids' book, the press kit and contact.
// Each card's figure is read from facts (npm run facts) or the page's own data, never typed.

import { Link } from "react-router-dom";
import classes from "../generated/dome-classes.json";
import { facts } from "../lib/facts";
import { useMeta } from "../lib/meta";

interface Door { to: string; kicker: string; title: string; blurb: string }

const DOORS: Door[] = [
  { to: "/build", kicker: "The build", title: "The stem-cell dome, inspected",
    blurb: `The ${facts.dome.acrossFt}-foot dome the project is raising: ${facts.dome.members} wedge members, ${facts.dome.bays} panels, and what every dollar of the goal is for.` },
  { to: "/network", kicker: "Pads", title: "The pad network",
    blurb: "Find a serviced pad for a small dome home, or list your land. Every pad shows its nightly rate and what a season costs." },
  { to: "/back", kicker: "Back it", title: "Backers and founder plaques",
    blurb: `Campaign tiers priced by the cost model, and ${facts.plaques.slots} founder plaques, one per panel.` },
  { to: "/domes", kicker: "Dome classes", title: "One strut names your dome",
    blurb: `${classes.classes.length} classes of 2V wedge dome, one per inch of longest strut. Owners of the same class can trade panels and help each other.` },
  { to: "/recyclers", kicker: "Salvage", title: "Recyclers",
    blurb: "Reclaimed timber, sheet goods and fabric for small dome builds, logged with the hours they took and what they would have cost new." },
  { to: "/kids", kicker: "For small builders", title: facts.kidsBook.title,
    blurb: `The wedge-dome build told in ${facts.kidsBook.stanzaCount} rhyming spreads, read aloud as a bedtime story. Free.` },
  { to: "/media", kicker: "Media", title: "The latest shorts",
    blurb: "The newest films and shorts on YouTube and TikTok." },
  { to: "/kit", kicker: "Press and letters", title: "The press kit",
    blurb: "A cheat sheet, the campaign outline, a presentation and letter templates for veterans' groups, landowners, press and recyclers." },
  { to: "/card", kicker: "Contact", title: "Every channel",
    blurb: "Email, YouTube, TikTok, Instagram and Facebook, on one card." },
];

export default function Community() {
  useMeta("Community: pads, backers and builders",
    "The people side of the dome project: the stem-cell build, the pad network, backers and founder plaques, dome classes, recyclers and the press kit.",
    "/community");
  return (
    <div className="mx-auto max-w-6xl px-4 py-10 grid gap-8">
      <div>
        <p className="text-xs uppercase tracking-[0.2em] accent font-semibold">Community</p>
        <h1 className="text-4xl sm:text-5xl font-bold mt-1">Build it with other people</h1>
        <p className="mt-3 muted max-w-3xl">
          A dome is a weekend's work for a crew, and a house is easier to afford with somewhere to put it.
          This is where the builders, the landowners and the backers find each other.
        </p>
      </div>
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {DOORS.map((d) => (
          <Link key={d.to} to={d.to} className="panel p-5 grid content-start gap-2 hover:border-[var(--accent)]">
            <p className="text-xs font-semibold uppercase tracking-[0.18em] accent">{d.kicker}</p>
            <h2 className="text-xl font-semibold leading-snug">{d.title}</h2>
            <p className="text-sm muted">{d.blurb}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}
