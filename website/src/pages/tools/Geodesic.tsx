// /tools/geodesic-dome-calculator: frequency and floor diameter in; every strut, hub and panel out.
//
// The table is src/generated/tools/geodesic.json (scripts/tools_export.py), measured off
// dome_model.build_geodesic -- the simulator's own dome -- at radius 1. This page only finds the
// radius from the floor typed and multiplies: lengths by r, areas by r squared, volume by r cubed.

import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Stat } from "../../components/ui";
import data from "../../generated/tools/geodesic.json";
import {
  area, BookLine, Choice, Computed, deg, Faq, length, NumberField, Table, ToolPage, UnitSwitch, useUnits, volume, type QA,
} from "../../components/toolkit";

export type GeoRow = (typeof data.frequencies)[number];
export const GEO = data.frequencies as GeoRow[];
export const FREQS = GEO.map((r) => r.frequency);
export const geoRow = (f: number) => GEO.find((r) => r.frequency === f) ?? GEO[1];

const two = geoRow(2), three = geoRow(3), four = geoRow(4);

export const GEODESIC_FAQ: QA[] = [
  { q: "How many struts does a 2V geodesic dome have?",
    a: `A 2V hemisphere has ${two.strutTotal} struts in ${two.struts.length} lengths (${two.struts.map((s) => `${s.count} of ${s.label}`).join(", ")}), ${two.hubTotal} hubs and ${two.panelTotal} triangles. Strut length is the chord factor times the radius: ${two.struts.map((s) => `${s.label} ${s.factor.toFixed(5)}`).join(", ")}.` },
  { q: "What does the frequency of a geodesic dome mean?",
    a: `How many times each of the icosahedron's twenty faces is divided along an edge. More frequency means smaller, more numerous triangles and a rounder dome: a 4V hemisphere has ${four.strutTotal} struts and ${four.panelTotal} triangles against the 2V's ${two.strutTotal} and ${two.panelTotal}. It buys smoothness and costs part count and more strut lengths to cut.` },
  { q: "Why is a 3V dome not a hemisphere?",
    a: `An odd frequency has no ring of hubs on the equator, so the dome is cut at the nearest ring and that ring is brought onto one level plane so it sits flat. This 3V dome stands ${(three.heightFactor).toFixed(3)} times its sphere's radius tall, more than half a sphere, and the levelling adds strut lengths near the base: ${three.struts.length} lengths here.` },
  { q: "Are the lengths centre to centre or cut lengths?",
    a: "The table gives each strut centre to centre, hub point to hub point. Your hub takes up some of that at each end: enter how much in the hub allowance and the cut length column subtracts it from both ends." },
  { q: "What is the hub bend angle?",
    a: "How far each strut end tips down from the plane square to the dome's radius at its hub. Flat plate hubs are bent to it; a strut flattened at the end is bent to it; a wooden hub's faces are angled to it." },
];

export default function GeodesicCalculator() {
  const [units, setUnits] = useUnits();
  const [freq, setFreq] = useState(3);
  const [floorFt, setFloorFt] = useState(20);
  const [floorM, setFloorM] = useState(6);
  const [allowIn, setAllowIn] = useState(0);
  const [allowMm, setAllowMm] = useState(0);
  const row = geoRow(freq);
  const metric = units === "metric";
  const floor = metric ? floorM : floorFt;                       // floor diameter, in feet or metres
  const r = floor / 2 / row.floorRadiusFactor;                   // the sphere's radius
  const allow = metric ? allowMm / 1000 : allowIn / 12;          // per end, in feet or metres
  const totalStrut = useMemo(() => row.struts.reduce((t, s) => t + s.count * s.factor, 0) * r, [row, r]);

  return (
    <ToolPage title="Geodesic dome calculator" metaTitle="Geodesic dome calculator: strut lengths, hubs and panels"
      description="Free geodesic dome calculator, 1V to 6V: every strut length and count, hubs, panels, height, floor area, skin and volume for your diameter, in feet and inches or metres."
      path="/tools/geodesic-dome-calculator"
      intro={<>Pick a frequency and type the floor across. Every strut, hub and triangle follows, measured off the same dome
        model the films build. Lengths are to the nearest sixteenth of an inch or millimetre.</>}>
      <div className="panel p-4 grid gap-4 md:grid-cols-[auto_1fr_1fr] items-end">
        <Choice label="Frequency" options={FREQS} value={freq} set={setFreq} name={(f) => `${f}V`} />
        {metric
          ? <NumberField key="m" label="Floor diameter" value={floorM} set={setFloorM} min={0.5} max={100} suffix="m" hint="Corner to corner across the base." />
          : <NumberField key="ft" label="Floor diameter" value={floorFt} set={setFloorFt} min={2} max={300} suffix="ft" hint="Corner to corner across the base." />}
        {metric
          ? <NumberField key="mm" label="Hub allowance, each end" value={allowMm} set={setAllowMm} min={0} max={500} suffix="mm" hint="What your hub takes off each end. 0 gives centre to centre." />
          : <NumberField key="in" label="Hub allowance, each end" value={allowIn} set={setAllowIn} min={0} max={24} suffix="in" hint="What your hub takes off each end. 0 gives centre to centre." />}
        <div className="md:col-span-3"><UnitSwitch units={units} set={setUnits} /></div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <Stat value={row.strutTotal} label="struts" note={`${row.struts.length} lengths; ${length(totalStrut, units)} of strut`} />
        <Stat value={row.hubTotal} label="hubs" note={row.hubs.map((h) => `${h.count} of ${h.struts}`).join(", ") + " struts"} />
        <Stat value={row.panelTotal} label="triangles" note={`${row.panels.length} shapes`} />
        <Stat value={length(row.heightFactor * r, units)} label="tall" note={row.hemisphere ? "a hemisphere: as tall as its radius" : "taller than a hemisphere (odd frequency)"} />
        <Stat value={area(row.floorAreaFactor * r * r, units)} label="floor" note={`a ${row.baseRing}-sided base`} />
        <Stat value={area(row.skinFactor * r * r, units)} label="skin" note="the flat triangles' own area" />
        <Stat value={volume(row.volumeFactor * r ** 3, units)} label="inside" note="the volume the panels enclose" />
        <Stat value={length(r, units)} label="sphere radius" note={`floor across ${length(floor, units)}`} />
      </div>

      <Table caption="Struts" head={["Strut", "How many", "Chord factor", "Centre to centre", "Cut length", "Hub bend"]}
        rows={row.struts.map((s) => [
          <b key="l">{s.label}</b>, s.count, s.factor.toFixed(5), length(s.factor * r, units, true),
          allow > 0 ? length(s.factor * r - 2 * allow, units, true) : "--",
          s.bendDeg[0] === s.bendDeg[1] ? deg(s.bendDeg[0]) : `${deg(s.bendDeg[0])} to ${deg(s.bendDeg[1])}`,
        ])} />

      <div className="grid md:grid-cols-2 gap-4">
        <Table caption="Triangles" head={["Sides", "How many", "Area each", "Corners"]}
          rows={row.panels.map((p) => [p.sides.join("-"), p.count, area(p.area * r * r, units), p.cornersDeg.map((c) => deg(c, 1)).join(", ")])} />
        <Table caption="Hubs" head={["Struts meeting", "How many"]} rows={row.hubs.map((h) => [h.struts, h.count])} />
      </div>

      <p className="text-sm">
        Cutting it: <Link className="underline" to="/tools/dome-cut-angles">every angle for a {freq}V dome</Link>, with and without hubs.{" "}
        Every frequency's factors on one sheet: <Link className="underline" to="/tools/chord-factors">chord factor tables</Link>.
      </p>

      <Computed by="dome_model.build_geodesic" file="dome_model.py">
        <p className="muted">{data.basis}. The 2V row is checked against the book's own 2V geometry every time the table is
          written (<span className="font-mono">website/scripts/tools_export.py</span>).</p>
      </Computed>
      <Faq items={GEODESIC_FAQ} />
      <BookLine>The book builds one 2V dome from split logs, start to finish, every cut drawn:</BookLine>
    </ToolPage>
  );
}
