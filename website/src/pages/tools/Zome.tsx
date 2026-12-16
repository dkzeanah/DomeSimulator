// /tools/zome-calculator: a polar zome from its number of directions, its pitch and its strut length.
// src/generated/tools/zome.json, written by scripts/tools_export.py from
// two_v_demo.zome_geometry (polar_zonohedron, ZomeBuild) at strut length 1.

import { useState } from "react";
import { Stat } from "../../components/ui";
import data from "../../generated/tools/zome.json";
import {
  area, BookLine, Choice, Computed, deg, Faq, length, NumberField, Table, ToolPage, UnitSwitch, useUnits, type QA,
} from "../../components/toolkit";

const row = (n: number, p: number) => data.rows.find((r) => r.directions === n && r.pitchDeg === p)!;
const classic = row(6, 54);

const FAQ: QA[] = [
  { q: "What is a zome?",
    a: "A zonohedron: a shape built by sweeping along a small set of directions, so every face is a flat rhombus. Make every direction the same length and the whole roof is framed from one strut length. A zome is not a piece of a sphere, which is why it looks pointed and why its rings of hubs sit level." },
  { q: "How many struts does a zome have?",
    a: `A six-direction zome's roof half has ${classic.strutTotal} struts, all ${classic.struts.length === 1 ? "one length" : `${classic.struts.length} lengths`}, and ${classic.panelTotal} rhombus panels. With n directions it has n(n-1)/2 panels in the roof half.` },
  { q: "What does the pitch change?",
    a: "How steeply the directions climb. A steeper pitch makes a taller, narrower zome; a shallower one a lower, wider one. The panels change shape, but the struts stay one length." },
];

export default function ZomeCalculator() {
  const [units, setUnits] = useUnits();
  const [n, setN] = useState(6);
  const [pitch, setPitch] = useState(54);
  const [strutFt, setStrutFt] = useState(4);
  const [strutM, setStrutM] = useState(1.2);
  const r = row(n, pitch);
  const s = units === "metric" ? strutM : strutFt;
  return (
    <ToolPage title="Zome calculator" metaTitle="Zome calculator: struts, panels, height and floor"
      description="Free zome (zonohedron) calculator: pick the number of directions, the pitch and the strut length for every strut, rhombus panel, the height and the floor area."
      path="/tools/zome-calculator"
      intro={<>A zome frames its whole roof from one strut length. Choose how many directions it sweeps, how steeply they
        climb and how long the strut is.</>}>
      <div className="panel p-4 grid gap-4 md:grid-cols-[auto_1fr_1fr] items-end">
        <Choice label="Directions" options={data.directions} value={n} set={setN} />
        <label className="grid gap-1">
          <span className="text-sm font-semibold">Pitch: {pitch}°</span>
          <input type="range" min={data.pitches[0]} max={data.pitches[data.pitches.length - 1]} value={pitch}
            onChange={(e) => setPitch(Number(e.target.value))} aria-label="Pitch in degrees" />
        </label>
        {units === "metric"
          ? <NumberField key="m" label="Strut length, centre to centre" value={strutM} set={setStrutM} min={0.1} max={20} suffix="m" />
          : <NumberField key="ft" label="Strut length, centre to centre" value={strutFt} set={setStrutFt} min={0.5} max={60} suffix="ft" />}
        <div className="md:col-span-3"><UnitSwitch units={units} set={setUnits} /></div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <Stat value={r.strutTotal} label="struts" note={r.struts.length === 1 ? "all one length" : `${r.struts.length} lengths`} />
        <Stat value={r.panelTotal} label="rhombus panels" note={`${r.panels.length} shapes`} />
        <Stat value={length(r.height * s, units)} label="tall" note="the roof half, rim to point" />
        <Stat value={area(r.floorArea * s * s, units)} label="floor" note={`${r.rimCorners} rim corners, ${length(2 * r.floorRadius * s, units)} across`} />
      </div>

      <div className="grid md:grid-cols-2 gap-4">
        <Table caption="Struts" head={["Strut", "How many", "Length"]}
          rows={r.struts.map((x) => [x.label, x.count, length(x.factor * s, units, true)])} />
        <Table caption="Panels" head={["Rhombus", "How many", "Acute corner", "Diagonals", "Area each"]}
          rows={r.panels.map((p) => [p.label, p.count, deg(p.acuteDeg, 1), `${length(p.shortDiag * s, units, true)} and ${length(p.longDiag * s, units, true)}`, area(p.area * s * s, units)])} />
      </div>

      <Computed by="two_v_demo.zome_geometry" file="two_v_demo/zome_geometry.py">
        <p className="muted">{data.basis}. The book's zome is framed from the same split-log wedges as its dome.</p>
      </Computed>
      <Faq items={FAQ} />
      <BookLine>The book frames a zome from the same pile of split logs as the dome:</BookLine>
    </ToolPage>
  );
}
