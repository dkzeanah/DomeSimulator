import { Link } from "react-router-dom";
import { facts } from "../lib/facts";
import { useMeta } from "../lib/meta";

export default function Socials() {
  useMeta("Donovan Zeanah", "My projects, films, code and social channels.", "/socials");
  const links = [...facts.site.links, {label:"GitHub @dkzeanah · All public projects", url:"https://github.com/dkzeanah"}];
  return <main className="mx-auto max-w-xl px-5 py-10 grid gap-3">
    <img src="/mark.svg" className="w-14 mx-auto" alt="" />
    <h1 className="display text-4xl text-center">Donovan Zeanah</h1>
    <p className="muted text-center mb-4">Code, construction and the stories behind my projects</p>
    <Link to="/club" className="btn text-center">Visit the club · Get a free pick</Link>
    <div className="grid grid-cols-2 gap-3">
      <Link className="btn-ghost text-center" to="/mission">My mission</Link>
      <Link className="btn-ghost text-center" to="/work">Work with me</Link>
    </div>
    <Link to="/ai" className="btn text-center">The AI series · Projects and prompts</Link>
    <div className="grid grid-cols-2 gap-3 mb-4">
      <Link className="btn-ghost text-center" to="/episodes">Level With Me · TV</Link>
      <Link className="btn-ghost text-center" to="/films">Dome films</Link>
    </div>
    {links.map(({url,label}) => <a key={url} className="panel-2 p-4 flex justify-between gap-3" href={url} target="_blank" rel="noopener noreferrer">
      {label}<span className="accent" aria-hidden>↗</span>
    </a>)}
  </main>;
}
