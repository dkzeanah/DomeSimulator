import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import AdminNav from "../components/AdminNav";
import { ErrorLine, Panel } from "../components/ui";
import { api } from "../lib/api";
import { useSession } from "../lib/session";

type Slot = { start: string; status: string | null; ref: string | null; email: string | null };

export default function AdminCoaching() {
  const { me } = useSession();
  const [slots, setSlots] = useState<Slot[]>([]);
  const [local, setLocal] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setError(null);
    try { setSlots((await api<{ slots: Slot[] }>("/admin/coaching")).slots); }
    catch (err) { setError((err as Error).message); }
  }
  useEffect(() => { if (me?.role === "admin") void load(); }, [me?.role]);
  if (me?.role !== "admin") return <Link to="/account">Sign in as the site owner</Link>;

  async function change(start: string, remove = false) {
    setBusy(true);
    try {
      await api("/admin/coaching", { body: { start, remove } });
      if (!remove) setLocal("");
      await load();
    } catch (err) { setError((err as Error).message); }
    finally { setBusy(false); }
  }

  return <div className="mx-auto max-w-4xl px-4 py-8 grid gap-6">
    <AdminNav />
    <h1 className="text-4xl font-semibold">Coaching calendar</h1>
    <Panel title="Publish an hour" kicker={Intl.DateTimeFormat().resolvedOptions().timeZone}>
      <p className="mb-4 text-sm muted">A customer needs two openings. Each hour closes to new bookings one hour before it starts. <Link to="/coaching" className="accent underline">View the booking page</Link></p>
      <form className="grid sm:flex gap-3 items-end" onSubmit={e => {
        e.preventDefault();
        const date = new Date(local);
        if (!Number.isFinite(date.getTime()) || date.getHours() !== Number(local.slice(11, 13))) {
          setError("That local time does not exist. Choose another hour.");
          return;
        }
        void change(date.toISOString());
      }}>
        <label className="grid gap-1">Local start time
          <input className="field" type="datetime-local" required value={local} onChange={e => setLocal(e.target.value)} />
        </label>
        <button className="btn" disabled={busy}>Publish</button>
      </form>
      <ErrorLine error={error} />
    </Panel>
    <div className="flex justify-between">
      <h2 className="text-2xl font-semibold">Upcoming sessions</h2>
      <button className="underline" disabled={busy} onClick={() => void load()}>Refresh</button>
    </div>
    <p className="text-sm muted">A pending checkout holds both hours. Once paid, email the customer with meeting details. The matching order reference pairs the two sessions.</p>
    {slots.length === 0 && <p>No upcoming times.</p>}
    {slots.map(slot => <div key={slot.start} className="panel-2 p-4 flex flex-wrap items-center justify-between gap-3">
      <time dateTime={slot.start}>{new Date(slot.start).toLocaleString(undefined, { dateStyle: "full", timeStyle: "short" })}</time>
      {slot.ref ? <div className="text-sm break-all">
        {slot.status} · {slot.ref}
        {slot.email && <a className="block accent underline" href={`mailto:${encodeURIComponent(slot.email)}?subject=AI%20coaching%20sessions`}>{slot.email}</a>}
      </div> : <button className="btn-ghost" disabled={busy} onClick={() => void change(slot.start, true)}>Remove time</button>}
    </div>)}
  </div>;
}
