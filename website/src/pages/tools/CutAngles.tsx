// /tools/dome-cut-angles: the angles a builder sets for each frequency -- hub bend, panel corners,
// the fold between panels, and a hubless dome's compound saw setups. From
// src/generated/tools/geodesic.json, measured off dome_model.build_geodesic; the hubless mitre and
// bevel use two_v_demo.hubless_geometry's own rules (HublessStrut.mitre_deg / bevel_deg).

import { useState } from "react";
import { Link } from "react-router-dom";
import { BookLine, Choice, Computed, deg, Faq, Table, ToolPage, type QA } from "../../components/toolkit";
import { FREQS, geoRow } from "./Geodesic";

const two = geoRow(2);
const pastSaw = (f: number) => { const g = geoRow(f); return g.hubless.filter((s) => s.mitreDeg > g.sawMaxDeg).length; };

const FAQ: QA[] = [
  { q: "What angles do I cut for a 2V geodesic dome?",
    a: `With hubs, each strut end bends ${two.struts.map((s) => `${deg(s.bendDeg[0])} (${s.label})`).join(" or ")} below square to the radius. Without hubs, every triangle is its own frame and each end is a compound cut: ${two.hubless.length} distinct mitre-and-bevel setups for the whole dome.` },
  { q: "What is the difference between the mitre and the bevel?",
    a: "The mitre is the saw's swing away from square across the board: half the triangle's corner, taken from 90. The bevel is the blade's tilt: half the fold between this triangle and its neighbour. A rim strut has no neighbour and is cut with no bevel." },
  { q: "What if the mitre is past my saw's stop?",
    a: `A common mitre saw swings about ${two.sawMaxDeg} degrees from square. Past that, swing it to the complement (90 minus the mitre) and turn the workpiece a quarter turn in a sled: the cut is the same, only the face you reference changes.` },
  { q: "What is the fold between panels?",
    a: "The angle inside the dome between two neighbouring triangles. A panel dome's seams, a hubless dome's bevels and any trim along an edge are all cut from it." },
];

export default function CutAngles() {
  const [freq, setFreq] = useState(2);
  const g = geoRow(freq);
  const past = pastSaw(freq);
  return (
    <ToolPage title="Geodesic dome cut angles" metaTitle="Geodesic dome angles: hub bend, panel corners and hubless compound cuts"
      description="Every angle for building a 1V to 6V geodesic dome: strut hub bend, triangle corner angles, the fold between panels, and each compound mitre and bevel for a hubless dome."
      path="/tools/dome-cut-angles"
      intro={<>The angles do not change with size: a {freq}V dome takes the same cuts at ten feet as at forty. Lengths are in
        the <Link className="underline" to="/tools/geodesic-dome-calculator">geodesic dome calculator</Link>.</>}>
      <div className="panel p-4"><Choice label="Frequency" options={FREQS} value={freq} set={setFreq} name={(f) => `${f}V`} /></div>

      <Table caption="With hubs: each strut" head={["Strut", "How many", "Hub bend at each end", "Fold to the next panel", "On the rim"]}
        rows={g.struts.map((s) => [
          <b key="l">{s.label}</b>, s.count,
          s.bendDeg[0] === s.bendDeg[1] ? deg(s.bendDeg[0]) : `${deg(s.bendDeg[0])} to ${deg(s.bendDeg[1])}`,
          s.foldDeg ? (s.foldDeg[0] === s.foldDeg[1] ? deg(s.foldDeg[0]) : `${deg(s.foldDeg[0])} to ${deg(s.foldDeg[1])}`) : "--",
          s.rim || "--",
        ])} />

      <Table caption="Each triangle's corners" head={["Sides", "How many", "Corner angles"]}
        rows={g.panels.map((p) => [p.sides.join("-"), p.count, p.cornersDeg.map((c) => deg(c)).join(", ")])} />

      <section className="grid gap-3">
        <h2 className="text-2xl font-semibold">Without hubs: compound cuts</h2>
        <p className="muted max-w-3xl">
          Every triangle is its own closed frame, so the dome takes {g.panelTotal * 3} struts instead of {g.strutTotal}, and
          every end is a mitre and a bevel at once. This {freq}V dome needs <b>{g.hubless.length}</b> saw setups;{" "}
          {past ? <><b>{past}</b> of them swing past a common saw's {g.sawMaxDeg}° stop and are cut at their complement in a sled.</> : <>all within a common saw's {g.sawMaxDeg}° swing.</>}
        </p>
        <Table head={["Mitre (swing from square)", "Bevel (blade tilt)", "Strut ends", "On a common saw"]}
          rows={g.hubless.map((s) => [deg(s.mitreDeg), deg(s.bevelDeg), s.ends,
            s.mitreDeg <= g.sawMaxDeg ? "yes" : `no: swing to ${deg(90 - s.mitreDeg)} and turn the piece`])} />
      </section>

      <Computed by="dome_model.build_geodesic" file="dome_model.py">
        <p className="muted">The hubless mitre and bevel are worked out by <a className="underline font-mono" href="https://github.com/dkzeanah/DomeSimulator/blob/main/two_v_demo/hubless_geometry.py">two_v_demo.hubless_geometry</a>'s
          own rules, applied to every triangle of this dome.</p>
      </Computed>
      <Faq items={FAQ} />
      <BookLine>The book cuts its 2V dome with no hubs and no compound angles at all, from split logs:</BookLine>
    </ToolPage>
  );
}
