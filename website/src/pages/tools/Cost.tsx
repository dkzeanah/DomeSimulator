// /tools/dome-cost-calculator: what a 2V dome cabin's materials cost, at the cost study's shelf
// prices or the visitor's own. src/generated/tools/cost.json, written by scripts/tools_export.py
// from two_v_demo.dome_costing; each build's total there is checked against dome_costing's own.

import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Stat } from "../../components/ui";
import data from "../../generated/tools/cost.json";
import { BookLine, Choice, Computed, Faq, Table, ToolPage, type QA } from "../../components/toolkit";

const usd = (x: number) => x.toLocaleString("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 });
const cheapest = data.builds[0], dearest = data.builds[data.builds.length - 1];
const priceOf = Object.fromEntries(data.prices.map((p) => [p.key, p]));
const epoxy = (b: (typeof data.builds)[number]) => b.rows.filter((r) => r.price === "epoxy_gallon").reduce((t, r) => t + r.qty * priceOf[r.price].usd, 0);

const FAQ: QA[] = [
  { q: "How much does it cost to build a geodesic dome cabin?",
    a: `For a ${data.diameterFt} ft 2V dome on ${data.floorSqft} sq ft, the materials come to between ${usd(cheapest.total)} (${cheapest.name.toLowerCase()}) and ${usd(dearest.total)} (${dearest.name.toLowerCase()}) at the shelf prices shown, or ${usd(cheapest.perSqft)} to ${usd(dearest.perSqft)} a square foot. That is materials only: no land, foundation, permits, tools or labour.` },
  { q: "What makes the biggest difference to the cost?",
    a: `The resin. Laminating cloth at the rate that actually gets used (several coats, fillets, sealing bare plywood: ${priceOf.resin_oz_full.usd} oz a sq ft) takes ${(priceOf.resin_oz_full.usd / priceOf.resin_oz_wetout.usd).toFixed(1)} times the bare wet-out figure (${priceOf.resin_oz_wetout.usd} oz). Glassing the whole shell instead of only the top half makes epoxy the largest line of all: ${usd(epoxy(dearest))} in the ${dearest.name.toLowerCase()} build.` },
  { q: "Can I use my own prices?",
    a: "Yes. Type your supplier's price into any line of the price table: every build is re-totalled at once. Nothing you type leaves your browser." },
];

export default function DomeCost() {
  const [which, setWhich] = useState(1);
  const [mine, setMine] = useState<Record<string, number>>({});
  const price = (k: string) => mine[k] ?? priceOf[k].usd;
  const totals = useMemo(() => data.builds.map((b) => b.rows.reduce((t, r) => t + r.qty * (mine[r.price] ?? priceOf[r.price].usd), 0)), [mine]);
  const b = data.builds[which];
  const used = [...new Set(data.builds.flatMap((x) => x.rows.map((r) => r.price)))];
  const edited = Object.keys(mine).length > 0;
  return (
    <ToolPage title="Dome cost calculator" metaTitle="Geodesic dome cabin cost calculator: materials, line by line"
      description={`What a 2V geodesic dome cabin's materials cost: four builds from ${usd(cheapest.total)} to ${usd(dearest.total)} on ${data.floorSqft} sq ft, line by line, re-totalled at your own prices.`}
      path="/tools/dome-cost-calculator"
      intro={<>A {data.diameterFt} ft 2V dome cabin on {data.floorSqft} sq ft, built four ways. The quantities are counted from
        the dome; the prices are shelf prices, shown first so you can replace any of them with your own.</>}>
      <div className="panel p-4"><Choice label="Build" options={data.builds.map((_, i) => i)} value={which} set={setWhich} name={(i) => data.builds[i].name} /></div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <Stat value={usd(totals[which])} label="materials" note={edited ? "at your prices" : "at the shelf prices below"} />
        <Stat value={usd(totals[which] / data.floorSqft)} label="a square foot" note={`${data.floorSqft} sq ft floor`} />
        <Stat value={b.insulated ? "yes" : "no"} label="insulated" note="foam behind every sheet" />
        <Stat value={b.pressureTreated ? "treated" : "untreated"} label="lumber" note={b.cowboyHat ? "glass on the top half only" : "glass over the whole shell"} />
      </div>

      <Table caption={`${b.name}: what it buys`} head={["Item", "Quantity", "From", "Cost"]}
        rows={b.rows.map((r) => [r.item, `${Number.isInteger(r.qty) ? r.qty : r.qty.toFixed(1)} ${r.unit}`, <span key="f" className="muted">{r.from}</span>, usd(r.qty * price(r.price))])} />

      <section className="grid gap-3">
        <h2 className="text-2xl font-semibold">Prices</h2>
        <p className="muted text-sm max-w-3xl">Declared, not computed: shelf prices from the cost study, late 2026. Type your own; every build re-totals.
          {edited && <> <button type="button" className="underline" onClick={() => setMine({})}>Put the shelf prices back</button>.</>}</p>
        <Table head={["Item", "Price (USD)", "Per", "Note"]}
          rows={used.map((k) => [k.replace(/_/g, " "),
            <input key="p" className="field num w-28" type="number" min={0} step="any" aria-label={`Price of ${k.replace(/_/g, " ")}`} value={price(k)}
              onChange={(e) => { const v = Number(e.target.value); if (e.target.value !== "" && v >= 0) setMine({ ...mine, [k]: v }); }} />,
            priceOf[k].units.replace(/^USD ?/, "") || "lot", <span key="n" className="muted">{priceOf[k].note}</span>])} />
      </section>

      <Table caption="All four builds" head={["Build", "Materials", "A square foot"]}
        rows={data.builds.map((x, i) => [x.name, usd(totals[i]), usd(totals[i] / data.floorSqft)])} />

      <Computed by="two_v_demo.dome_costing" file="two_v_demo/dome_costing.py" scaled={false}>
        <p className="muted">The strut and sheathing counts come from the 2V dome's own geometry; the prices are the declared table above, or yours. The floor framing is the
          prototype's measured {Math.round(data.floorSqft)} sq ft floor, so this page prices that one size; for a different
          size, the <Link className="underline" to="/tools/geodesic-dome-calculator">geodesic dome calculator</Link> counts the parts.
          Not included: land, foundation, permits, tools, delivery and your time.</p>
      </Computed>
      <Faq items={FAQ} />
      <BookLine>The book's dome is framed from split logs instead of bought lumber, and prices the difference:</BookLine>
    </ToolPage>
  );
}
