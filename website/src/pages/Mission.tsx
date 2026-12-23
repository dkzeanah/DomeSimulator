import { Link } from "react-router-dom";
import { facts } from "../lib/facts";
import { useMeta } from "../lib/meta";

export default function Mission() {
  const picture = "/img/dome-frame-open-triangles.jpg";
  useMeta("Our mission · Donovan Zeanah", "Why a Navy storyteller turned programmer is building a small dome home and sharing the designs, tools and lessons along the way.", "/mission", picture);
  return <article className="mx-auto max-w-6xl px-4 py-10">
    <header className="grid md:grid-cols-[1.1fr_1fr] gap-8 items-center">
      <div>
        <p className="accent text-xs font-semibold tracking-[0.2em] uppercase">Our mission · Donovan Zeanah</p>
        <h1 className="text-4xl sm:text-6xl font-bold leading-[1.05] mt-3">A home of your own, with time left for family.</h1>
        <p className="mt-6 text-lg leading-relaxed">My mom and I shared a dream of owning a home. Growing up in a single-parent household, I saw how many hours it took just to pay the bills. I want more parents to get some of those hours back.</p>
      </div>
      <figure>
        <img className="panel aspect-[4/3] object-cover w-full" src={picture} alt="A model of the open timber frame on its circular deck" />
        <figcaption className="mt-2 text-sm muted">The dome I’m working toward, modeled in the lab.</figcaption>
      </figure>
    </header>
    <div className="mx-auto max-w-2xl mt-12 leading-relaxed text-lg grid gap-5">
      <p className="panel p-5 text-base">At Zeanah Lab, we develop geodesic dome simulation software, AI-powered workflows and intelligent automation. From 3D modeling and computational geometry to AI agents and content creation, we explore what happens when engineering meets AI.</p>
      <h2 className="text-3xl font-semibold">What I’m building</h2>
      <p>I’m Donovan. At Zeanah Lab I build geodesic dome simulators, design tools and automation for the workshop. My first goal is to build my own dome tiny home. Eventually I want a small production line turning out modular homes that single parents, students and people just starting out can afford.</p>
      <p>Buckminster Fuller wanted housing affordable enough that parents could spend their time raising their children instead of working long hours just to make ends meet. I grew up a latchkey kid, left to figure out a lot of growing up on my own. I’m lucky, grateful and thankful for the lessons that taught me, but I’ve seen too many people fall through, my older brother included. I hope I can humbly help with the home ownership crisis in America, for the people and the kids coming up behind us.</p>
      <p>Fuller’s idea is what drew me to domes. What keeps me here is a question I can take to the shop. Can I split a log, shape a wedge and make the same part again tomorrow with less waste and less effort?</p>
      <h2 className="text-3xl font-semibold mt-4">From a camera in Japan to a workbench</h2>
      <p>I served in the U.S. Navy as a Mass Communication Specialist, working in public affairs: digital media production, video broadcasting and spot production. In Japan I filmed the prime minister meeting with military officials, the U.S. ambassador to Japan and presidential visits. I also delivered the news on air and produced full sets of media assets.</p>
      <p>That technical work is where I fell in love with programming, generating video assets and working out the calculations behind them. I taught myself to program two years into the Navy, four years before I got out, so I could pursue a software development career. Getting to the bleeding edge of technology, and understanding it, is why I joined the military. It’s still what I chase in my free time.</p>
      <p>I went through Microsoft’s cloud application development training for veterans and earned a SpaceTEC certification as I turned toward aircraft electronics. I’d like to earn my aircraft mechanic’s A&amp;P license and work in embedded development someday.</p>
      <p>My favorite place to learn is still the workshop I started putting together at 16, almost 16 years ago now. Arduino and ESP32 projects are where I fell for coding and automation, and learning the hardware side to go with my software feels like coming full circle. I’ve taken many of my own devices from a blueprint to a working prototype with the tools in that shop.</p>
      <p>I love to learn, and I’ve picked up a lot of disciplines along the way. I’d rather blend a whole set of skills than do the same thing forever. AI makes software a volatile field, which is part of why I keep both hands in hardware and the workshop.</p>
      <h2 className="text-3xl font-semibold mt-4">Why geodesic domes</h2>
      <p>I’m a geodesic dome fanatic. The geometry is itself a technology, less than a hundred years old. It’s little understood, there’s not much documentation online and there are few professional builders in the US. That made it the ultimate test for AI, and a lane of my own.</p>
      <p>I’ve developed my own build method and techniques, aiming for the most calorically efficient structure you can build from scratch. I believe that with the right guidance and practices, anyone can build their own cabin from scratch in less than 40 hours total. That’s what I did, although it took many iterations to work out the methods and standard procedures.</p>
      <h2 className="text-3xl font-semibold mt-4">Why I share the work</h2>
      <p>Everything I do, I open source. The internet is full of free information, and I learned from people who put their work online for strangers. It honors me to give back in my own small way. I use AI to help write software, turn models into films and make stories for kids. A dome is a good test for all that code. If two pieces don’t meet in the model, I want to know why before I cut the wood.</p>
      <p>You can <a className="accent underline" href={facts.site.links.find(l => l.icon === "github")?.url}>read the source</a>, try the calculators or follow a build. Writing books is something I’ve always wanted to do. Getting one supports the greater cause.</p>
      <h2 className="text-3xl font-semibold mt-4">Off the clock</h2>
      <ul className="list-disc pl-6 grid gap-1">
        <li>Building in the workshop, from blueprints to working prototypes</li>
        <li>Arduino, ESP32 and embedded projects</li>
        <li>Geodesic domes, from the math to the wood</li>
        <li>Writing books and stories for kids</li>
        <li>Lifelong learning, always at the bleeding edge</li>
      </ul>
      <div className="flex gap-3 flex-wrap text-base">
        <Link className="btn" to="/domecabin">Explore the book</Link>
        <Link className="btn-ghost" to="/work">Work with me</Link>
        <Link className="btn-ghost" to="/socials">Follow the lab</Link>
      </div>
    </div>
  </article>;
}
