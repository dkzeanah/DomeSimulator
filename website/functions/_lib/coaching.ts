import { requireOwner } from "./auth";
import { body, Ctx, HttpError, json, nowIso, Router } from "./http";
import { audit } from "./ops";

export const COACHING = "ai-coaching";
const HOUR = 60 * 60 * 1000;
// Give Checkout time to open before Stripe's 30-minute minimum. A real Stripe
// hold ends on a signed expiry event, never by guessing from our own clock.
export const HOLD_MS = 35 * 60 * 1000;
const firstStart = () => nowIso(HOUR);

function validTime(value: unknown): value is string {
  return typeof value === "string" && Number.isFinite(Date.parse(value))
    && new Date(value).toISOString() === value && value.endsWith(":00.000Z");
}

// Test orders and interrupted checkouts that never opened a Stripe session
// have no expiry webhook. Leave normal calendar visits read-only.
async function clearAbandoned(ctx: Ctx) {
  const db = ctx.env.DB;
  const stale = `ref IN (SELECT order_ref FROM coaching_slots WHERE order_ref IS NOT NULL)
    AND status='pending' AND provider_session IS NULL AND created_at < ?`;
  const cutoff = nowIso(-HOLD_MS);
  if (!await db.prepare(`SELECT 1 FROM orders WHERE ${stale} LIMIT 1`).bind(cutoff).first()) return;
  await db.batch([
    db.prepare(`UPDATE orders SET status='expired' WHERE ${stale}`).bind(cutoff),
    db.prepare(`UPDATE coaching_slots SET order_ref=NULL WHERE order_ref IN
      (SELECT ref FROM orders WHERE book_slug=? AND status='expired')`).bind(COACHING),
  ]);
}

export function registerCoaching(api: Router) {
  api.get("/coaching", async ctx => {
    await clearAbandoned(ctx);
    const rows = await ctx.env.DB.prepare("SELECT starts_at FROM coaching_slots WHERE order_ref IS NULL AND starts_at >= ? ORDER BY starts_at")
      .bind(firstStart()).all<{ starts_at: string }>();
    return json({ slots: rows.results.map(r => r.starts_at) });
  });

  api.get("/admin/coaching", async ctx => {
    requireOwner(ctx);
    await clearAbandoned(ctx);
    const rows = await ctx.env.DB.prepare(`SELECT s.starts_at AS start, o.ref, o.status,
      CASE WHEN o.status='paid' THEN o.email END AS email
      FROM coaching_slots s LEFT JOIN orders o ON o.ref=s.order_ref WHERE s.starts_at >= ? ORDER BY s.starts_at`)
      .bind(nowIso(-HOUR)).all();
    return json({ slots: rows.results });
  });

  api.post("/admin/coaching", async ctx => {
    requireOwner(ctx);
    const { start, remove } = await body(ctx);
    if (!validTime(start)) throw new HttpError(400, "Choose a date and start time.");
    const db = ctx.env.DB;
    if (remove === true) {
      const r = await db.prepare("DELETE FROM coaching_slots WHERE starts_at=? AND order_ref IS NULL").bind(start).run();
      if (!r.meta.changes) throw new HttpError(409, "That time is held, booked or already removed.");
    } else {
      if (start < firstStart()) throw new HttpError(400, "Allow at least an hour before the session starts.");
      const t = Date.parse(start);
      const r = await db.prepare(`INSERT INTO coaching_slots(starts_at) SELECT ? WHERE NOT EXISTS
        (SELECT 1 FROM coaching_slots WHERE starts_at > ? AND starts_at < ?)`)
        .bind(start, new Date(t - HOUR).toISOString(), new Date(t + HOUR).toISOString()).run();
      if (!r.meta.changes) throw new HttpError(409, "That hour overlaps another session.");
    }
    await audit(ctx, remove === true ? "coaching.remove" : "coaching.publish", start);
    return json({ ok: true });
  });
}

/** In one D1 transaction, create the shop order only if BOTH hours are
 *  available and claim both with its unique reference. A losing request
 *  holds neither hour and cannot start a payment. */
export async function reserveCoaching(ctx: Ctx, slots: unknown, ref: string, insert: string, args: unknown[]) {
  if (!Array.isArray(slots) || slots.length !== 2 || !slots.every(validTime) || slots[0] >= slots[1]) {
    throw new HttpError(400, "Choose both sessions in chronological order.");
  }
  const db = ctx.env.DB;
  const [order] = await db.batch([
    db.prepare(insert + `SELECT ${args.map(() => "?").join(",")} WHERE 2=(
      SELECT count(*) FROM coaching_slots WHERE starts_at IN (?,?) AND starts_at>=? AND order_ref IS NULL)`)
      .bind(...args, ...slots, firstStart()),
    db.prepare(`UPDATE coaching_slots SET order_ref=? WHERE starts_at IN (?,?)
      AND order_ref IS NULL AND EXISTS(SELECT 1 FROM orders WHERE ref=?)`).bind(ref, ...slots, ref),
  ]);
  if (!order.meta.changes) throw new HttpError(409, "One of those times is no longer available. Refresh the calendar and try again.");
  return { id: order.meta.last_row_id };
}

export async function releaseCoaching(ctx: Ctx, ref: string, sessionId: string | null) {
  const db = ctx.env.DB;
  await db.batch([
    db.prepare(`UPDATE orders SET status='expired' WHERE book_slug=? AND ref=?
      AND provider='stripe' AND provider_session IS ? AND status='pending'`).bind(COACHING, ref, sessionId),
    db.prepare(`UPDATE coaching_slots SET order_ref=NULL WHERE order_ref=?
      AND EXISTS(SELECT 1 FROM orders WHERE ref=? AND status='expired')`).bind(ref, ref),
  ]);
}

export async function coachingTimes(ctx: Ctx, ref: string) {
  const rows = await ctx.env.DB.prepare("SELECT starts_at FROM coaching_slots WHERE order_ref=? ORDER BY starts_at")
    .bind(ref).all<{ starts_at: string }>();
  return rows.results.map(r => r.starts_at);
}
