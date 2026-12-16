// /tools/dome-vs-box: the same floor as a box house and as a dome -- how much skin each needs.
// src/generated/tools/dome-box.json, written by scripts/tools_export.py from
// domology.science.efficiency (the book's own comparison, checked at its reference floor).

import { useState } from "react";
import { Link } from "react-router-dom";
import { Stat } from "../../components/ui";
import data from "../../generated/tools/dome-box.json";
import { BookLine, Computed, Faq, feetInches, ToolPage, type QA } from "../../components/toolkit";

const ROWS = data.rows;
const ref = ROWS.find((r) => r.floor === data.referenceFloor)!;
const saving = (r: (typeof ROWS)[number]) => 1 - r.panelSkin / r.boxSkin;
const pct = (x: number) => `${Math.round(x * 100)}%`;
const sq = (x: number) => `${Math.round(x).toLocaleString("en-US")} sq ft`;

const FAQ: QA[] = [
  { q: "Does a dome really use less material than a square house?",
    a: `For the same floor, yes. On ${data.referenceFloor} sq ft a box house with ${data.wallFt} ft walls and a flat roof has ${sq(ref.boxSkin)} of walls and roof. A 2V dome on the same floor has ${sq(ref.panelSkin)} of flat panels: ${pct(saving(ref))} less to build, insulate and seal. A real house with a pitched roof has more skin still.` },
  { q: "Why does a sphere have the least surface?",
    a: `Of every shape holding a given volume, the sphere has the least surface. Against a cube of the same volume it needs ${pct(1 - data.sphereToCube)} less skin. A dome is part of a sphere, so it keeps most of that advantage, and every square foot it saves is siding, insulation and heat loss you do not buy.` },
  { q: "Where does the dome lose?",
    a: "Square furniture, cabinets and shelves do not meet a curved wall, the space near the floor at the edge is low, and every seam between panels must be sealed by hand. The skin you save is real, and so is the fitting work. The book counts both." },
];

export default function DomeVsBox() {
  const [i, setI] = useState(ROWS.findIndex((r) => r.floor === 400));
  const r = ROWS[i];
  const s = saving(r);
  const widest = Math.max(r.boxSkin, r.curvedSkin, r.panelSkin);
  const bars: [string, number, string][] = [
    [`Box house, ${feetInches(r.boxWidth)} x ${feetInches(r.boxLength)}, ${data.wallFt} ft walls, flat roof`, r.boxSkin, "var(--muted)"],
    ["Hemisphere, smooth", r.curvedSkin, "var(--line)"],
    ["2V dome, flat panels", r.panelSkin, "var(--accent)"],
  ];
  return (
    <ToolPage title="Dome or box?" metaTitle="Dome vs box house: how much less material a dome uses"
      description="Compare a geodesic dome with a box house on the same floor: walls and roof against dome panels, in square feet, and the percentage of envelope a dome saves."
      path="/tools/dome-vs-box"
      intro={<>Same floor, two shapes. Slide the floor and see how much skin each building needs: the walls and roof you frame,
        sheath, insulate, seal and heat through.</>}>
      <div className="panel p-4 grid gap-2">
        <label className="grid gap-1">
          <span className="text-sm font-semibold">Floor: {r.floor.toLocaleString("en-US")} sq ft</span>
          <input type="range" min={0} max={ROWS.length - 1} value={i} onChange={(e) => setI(Number(e.target.value))} aria-label="Floor area in square feet" />
        </label>
      </div>

      <div className="panel p-6 grid gap-4" style={{ background: "linear-gradient(135deg, var(--panel), var(--panel-2))" }}>
        <p className="text-5xl sm:text-6xl font-bold accent num">{pct(s)} less</p>
        <p className="text-lg">envelope to build, insulate and seal for the dome, on the same {r.floor.toLocaleString("en-US")} sq ft floor.</p>
        <div className="grid gap-3 mt-2">
          {bars.map(([label, v, color]) => (
            <div key={label} className="grid gap-1">
              <div className="flex justify-between text-sm"><span>{label}</span><span className="num font-semibold">{sq(v)}</span></div>
              <div className="h-4 rounded-full" style={{ background: "var(--bg)" }}>
                <div className="h-4 rounded-full transition-all" style={{ width: `${(v / widest) * 100}%`, background: color }} />
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <Stat value={sq(r.boxSkin - r.panelSkin)} label="less skin" note="box minus the 2V panels" />
        <Stat value={feetInches(2 * r.radius)} label="dome across" note={`radius ${feetInches(r.radius)}`} />
        <Stat value={feetInches(r.domeHeight)} label="dome tall at the centre" note="a 2V hemisphere: as tall as its radius" />
        <Stat value={`${Math.round(r.domeVolume).toLocaleString("en-US")} cu ft`} label="inside the dome" note={`the box: ${Math.round(r.boxVolume).toLocaleString("en-US")} cu ft`} />
      </div>

      <p className="text-sm">Size one: the <Link className="underline" to="/tools/geodesic-dome-calculator">geodesic dome calculator</Link> gives every strut for any floor.</p>

      <Computed by="domology.science.efficiency" file="domology/science.py" scaled={false}>
        <p className="muted">The box is the book's comparison house: a {data.planRatio}-to-1 plan, {data.wallFt} ft walls, a flat roof
          (a pitched roof adds more). The dome is a hemisphere on a round floor of the same area; its 2V panels are the flat
          triangles you actually build. At the book's {data.referenceFloor} sq ft the page's figures are checked against
          the book's own every time they are written.</p>
      </Computed>
      <Faq items={FAQ} />
      <BookLine>The book prices both buildings at the same rates, line by line:</BookLine>
    </ToolPage>
  );
}
