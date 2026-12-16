// /tools/chord-factors: every frequency's strut chord factors on one printable sheet, from
// src/generated/tools/geodesic.json (dome_model.build_geodesic at radius 1).

import { useState } from "react";
import { Link } from "react-router-dom";
import { BookLine, Computed, Faq, length, NumberField, Table, ToolPage, UnitSwitch, useUnits, type QA } from "../../components/toolkit";
import { GEO, geoRow } from "./Geodesic";

const two = geoRow(2);

const FAQ: QA[] = [
  { q: "What is a chord factor?",
    a: `The length of a strut on a sphere of radius 1. Multiply it by your dome's radius and you have that strut's length, centre to centre. The 2V dome's two factors are ${two.struts.map((s) => s.factor.toFixed(5)).join(" and ")}.` },
  { q: "Why do these tables have more lengths for odd frequencies than some others?",
    a: "Odd frequencies have no ring of hubs on the equator. This model cuts at the nearest ring and brings it onto one level plane so the dome stands flat on a floor, which changes the struts that touch that ring. Tables that leave the base ring uneven list fewer lengths and need shims or a stepped floor." },
  { q: "Do I need a different table for feet and metres?",
    a: "No. A chord factor has no unit: it works for any unit you measure the radius in." },
];

export default function ChordFactors() {
  const [units, setUnits] = useUnits();
  const [radiusFt, setRadiusFt] = useState(10);
  const [radiusM, setRadiusM] = useState(3);
  const r = units === "metric" ? radiusM : radiusFt;
  return (
    <ToolPage title="Chord factor tables" metaTitle="Geodesic dome chord factors, 1V to 6V"
      description="Geodesic dome chord factors for 1V to 6V domes: every strut length on a radius-1 sphere and how many of each, with lengths worked out for your radius. Printable."
      path="/tools/chord-factors"
      intro={<>Each strut's length on a sphere of radius 1, and how many of it a dome takes. Type your radius to see the
        lengths, or print the page. For one dome in full, use the <Link className="underline" to="/tools/geodesic-dome-calculator">geodesic dome calculator</Link>.</>}>
      <div className="panel p-4 flex flex-wrap gap-4 items-end print:hidden">
        {units === "metric"
          ? <NumberField key="m" label="Sphere radius" value={radiusM} set={setRadiusM} min={0.1} max={100} suffix="m" />
          : <NumberField key="ft" label="Sphere radius" value={radiusFt} set={setRadiusFt} min={0.5} max={300} suffix="ft" />}
        <UnitSwitch units={units} set={setUnits} />
        <button type="button" className="btn-ghost" onClick={() => window.print()}>Print</button>
      </div>
      <div className="grid md:grid-cols-2 gap-4">
        {GEO.map((g) => (
          <Table key={g.frequency} caption={`${g.frequency}V: ${g.strutTotal} struts, ${g.hubTotal} hubs, ${g.panelTotal} triangles`}
            head={["Strut", "Factor", "How many", `At radius ${length(r, units)}`]}
            rows={g.struts.map((s) => [<b key="l">{s.label}</b>, s.factor.toFixed(7), s.count, length(s.factor * r, units, true)])} />
        ))}
      </div>
      <Computed by="dome_model.build_geodesic" file="dome_model.py" />
      <Faq items={FAQ} />
      <BookLine>Why the book's dome is a 2V, and what each step up in frequency costs, is worked through in</BookLine>
    </ToolPage>
  );
}
