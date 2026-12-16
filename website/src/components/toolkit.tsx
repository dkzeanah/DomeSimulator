// The pieces every free calculator at /tools is built from: the page frame, the unit switch and
// length formats, the "computed by" stamp that names the function behind the numbers (and links
// to it on GitHub), a question-and-answer block that is also FAQ structured data, and the one
// quiet line about the book.

import { useMemo, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { cabin } from "../lib/facts";
import { useJsonLd, useMeta } from "../lib/meta";

export const CODE = "https://github.com/dkzeanah/DomeSimulator/blob/main";

export type Units = "imperial" | "metric";

/** The unit system, remembered for the visit. */
export function useUnits(): [Units, (u: Units) => void] {
  return useState<Units>("imperial");
}

export function UnitSwitch({ units, set }: { units: Units; set: (u: Units) => void }) {
  return (
    <div className="inline-flex rounded-lg border text-sm" style={{ borderColor: "var(--line)" }} role="group" aria-label="Units">
      {(["imperial", "metric"] as const).map((u) => (
        <button key={u} type="button" aria-pressed={units === u} onClick={() => set(u)}
          className="px-3 py-1.5 rounded-lg" style={units === u ? { background: "var(--accent)", color: "var(--accent-ink)" } : undefined}>
          {u === "imperial" ? "Feet and inches" : "Metres"}
        </button>
      ))}
    </div>
  );
}

const SIXTEENTHS = 16;
/** Inches to the nearest sixteenth, as a tape reads: 72 3/16 in. */
export function inches(x: number): string {
  const whole = Math.floor(x + 1e-9);
  let n = Math.round((x - whole) * SIXTEENTHS);
  let w = whole;
  if (n === SIXTEENTHS) { w += 1; n = 0; }
  if (n === 0) return `${w} in`;
  let d = SIXTEENTHS;
  while (n % 2 === 0) { n /= 2; d /= 2; }
  return `${w} ${n}/${d} in`;
}

/** Feet and inches: 14 ft 3 1/2 in. */
export function feetInches(ft: number): string {
  let f = Math.floor(ft + 1e-9);
  let rest = (ft - f) * 12;
  if (rest >= 12 - 1 / 32) { f += 1; rest = 0; }
  const i = inches(rest);
  return rest < 1 / 32 ? `${f} ft` : `${f} ft ${i}`;
}

/** A length given in the page's base unit (feet or metres): long for buildings, short for parts. */
export function length(x: number, units: Units, part = false): string {
  if (units === "metric") return part ? `${Math.round(x * 1000).toLocaleString("en-US")} mm` : `${x.toFixed(2)} m`;
  return part ? inches(x * 12) : feetInches(x);
}
export const area = (x: number, units: Units) => `${x.toLocaleString("en-US", { maximumFractionDigits: x < 100 ? 1 : 0 })} ${units === "metric" ? "m²" : "sq ft"}`;
export const volume = (x: number, units: Units) => `${x.toLocaleString("en-US", { maximumFractionDigits: 0 })} ${units === "metric" ? "m³" : "cu ft"}`;
export const deg = (x: number, places = 2) => `${x.toFixed(places)}°`;
export const SQFT_PER_M2 = 10.763910416709722;

/** The page frame: its own title, description and address, a kicker, a heading and an intro. */
export function ToolPage({ title, metaTitle, description, path, kicker = "Free tool", intro, children }: {
  title: string; metaTitle?: string; description: string; path: string; kicker?: string; intro: ReactNode; children: ReactNode;
}) {
  useMeta(metaTitle ?? title, description, path);
  const ld = useMemo(() => ({
    "@context": "https://schema.org", "@type": "WebApplication", name: metaTitle ?? title, description,
    url: `https://www.zeanahlab.com${path}`, applicationCategory: "DesignApplication", operatingSystem: "Any (runs in the browser)",
    isAccessibleForFree: true, offers: { "@type": "Offer", price: 0, priceCurrency: "USD" },
  }), [metaTitle, title, description, path]);
  useJsonLd("tool", ld);
  return (
    <div className="mx-auto max-w-6xl px-4 py-10 grid gap-8">
      <div>
        <p className="text-sm"><Link className="underline" to="/tools">Tools</Link></p>
        <p className="text-xs uppercase tracking-[0.2em] accent font-semibold mt-3">{kicker}</p>
        <h1 className="text-4xl sm:text-5xl font-bold mt-1">{title}</h1>
        <div className="mt-3 muted max-w-3xl">{intro}</div>
      </div>
      {children}
    </div>
  );
}

/** Which function computed what the page shows, linked to its source. */
export function Computed({ by, file, scaled = true, children }: { by: string; file: string; scaled?: boolean; children?: ReactNode }) {
  return (
    <section className="panel-2 p-4 text-sm grid gap-2">
      <p className="text-xs uppercase tracking-[0.18em] font-semibold accent">How this is computed</p>
      <p>
        Every number here is read from <a className="underline font-mono" href={`${CODE}/${file}`}>{by}</a> in the project's
        open source code; none is typed in by hand.{scaled && " This page only scales it to your size."}
      </p>
      {children}
    </section>
  );
}

export interface QA { q: string; a: string }

/** Questions people ask, answered; also given to search engines as FAQ structured data. */
export function Faq({ items }: { items: QA[] }) {
  const key = JSON.stringify(items);
  const ld = useMemo(() => ({
    "@context": "https://schema.org", "@type": "FAQPage",
    mainEntity: items.map((i) => ({ "@type": "Question", name: i.q, acceptedAnswer: { "@type": "Answer", text: i.a } })),
  }), [key]); // eslint-disable-line react-hooks/exhaustive-deps
  useJsonLd("faq", ld);
  return (
    <section className="grid gap-3">
      <h2 className="text-2xl font-semibold">Questions</h2>
      {items.map((i) => (
        <details key={i.q} className="panel p-4">
          <summary className="font-semibold cursor-pointer">{i.q}</summary>
          <p className="mt-2 muted">{i.a}</p>
        </details>
      ))}
    </section>
  );
}

/** The book, once, in context: what it adds to this tool. */
export function BookLine({ children }: { children: ReactNode }) {
  return (
    <p className="muted text-sm border-t pt-6" style={{ borderColor: "var(--line)" }}>
      {children} <Link className="underline" to="/book">The 40 Hour Cabin</Link> ({cabin.pages} pages, {cabin.figures} computed figures);{" "}
      <Link className="underline" to="/start">the free pages</Link> first.
    </p>
  );
}

/** A labelled number input that keeps what was typed while it is being typed. */
export function NumberField({ label, value, set, min, max, step = "any", hint, suffix }: {
  label: string; value: number; set: (n: number) => void; min?: number; max?: number; step?: number | "any"; hint?: string; suffix?: string;
}) {
  const [text, setText] = useState(String(value));
  return (
    <label className="grid gap-1">
      <span className="text-sm font-semibold">{label}</span>
      <span className="flex items-center gap-2">
        <input className="field num" type="number" inputMode="decimal" aria-label={suffix ? `${label} (${suffix})` : label} min={min} max={max} step={step} value={text}
          onChange={(e) => { setText(e.target.value); const n = Number(e.target.value); if (e.target.value !== "" && Number.isFinite(n) && (min == null || n >= min) && (max == null || n <= max)) set(n); }} />
        {suffix && <span className="text-sm muted whitespace-nowrap">{suffix}</span>}
      </span>
      {hint && <span className="text-xs muted">{hint}</span>}
    </label>
  );
}

/** A row of choice buttons. */
export function Choice<T extends string | number>({ label, options, value, set, name = (v: T) => String(v) }: {
  label: string; options: readonly T[]; value: T; set: (v: T) => void; name?: (v: T) => string;
}) {
  return (
    <div className="grid gap-1">
      <span className="text-sm font-semibold">{label}</span>
      <div className="flex flex-wrap gap-1.5">
        {options.map((o) => (
          <button key={String(o)} type="button" aria-pressed={o === value} onClick={() => set(o)}
            className="px-3 py-1.5 rounded-lg border text-sm num"
            style={o === value ? { background: "var(--accent)", color: "var(--accent-ink)", borderColor: "var(--accent)" } : { borderColor: "var(--line)" }}>
            {name(o)}
          </button>
        ))}
      </div>
    </div>
  );
}

/** A plain data table. */
export function Table({ head, rows, caption }: { head: ReactNode[]; rows: ReactNode[][]; caption?: ReactNode }) {
  return (
    <div className="overflow-x-auto panel">
      <table className="w-full text-sm num">
        {caption && <caption className="text-left p-3 pb-0 font-semibold">{caption}</caption>}
        <thead><tr>{head.map((h, i) => <th key={i} className="text-left font-semibold p-3 border-b" style={{ borderColor: "var(--line)" }}>{h}</th>)}</tr></thead>
        <tbody>{rows.map((r, i) => <tr key={i} className="border-b last:border-0" style={{ borderColor: "var(--line)" }}>{r.map((c, j) => <td key={j} className="p-3 align-top">{c}</td>)}</tr>)}</tbody>
      </table>
    </div>
  );
}
