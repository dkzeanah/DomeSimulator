// The 40 Hour Cabin, Styled Twelve Ways: the Dome Creator's cabins going up in the Cabin World (web engine).
//
// Every cabin is the Creator's own mesh and construction record, and every figure comes from the
// lesson's table (two_v_demo/lesson_cabin_styles.py: web_stage()), so this file holds pictures, not
// numbers. The bare cabin goes up from its pad; each style starts from the standing frame and puts
// its own panels, cladding and foundation on (motion.js Assemble). The builder works at the step under
// way: hammering struts, lifting panels, stamping the pad. The camera's move is the chapter's own.
//
// Units: metres, z up, the pad's centre at the origin (the Cabin World's deck spot).

import { Stage as Base } from "/static/lessonstage.js";
import { ground } from "/static/stage_thousand.js";
import { Actor, Assemble, clamp, span, ease } from "/static/motion.js";

export { buildWorld } from "/static/stage_thousand.js";

const INK = "#fff7e8", GOLD = "#ffd27a", GREENT = "#8ff0b5";
const ACTION = { pad: "stomp", strut: "hammer", panel: "lift" };

export class Stage extends Base {
  constructor(T, scene, data) {
    super(T, scene, data);
    this.cabins = data.cabins;
    this.labels = data.labels || {};
  }

  tag(g, text, pos, size = 0.2, color = INK) { const s = this.label(text, size, color); s.position.copy(pos); g.add(s); return s; }

  frame(stage) {
    const T = this.T, m = this.cabins[stage] || { apex: 3, radius: 3 };
    const tall = Math.max(m.apex, 2 * m.radius * 0.9);
    // a tall cabin (the treehouse) frames its name tags too: they hang about 2.3 m over the apex
    const top = m.apex + 2.3, isTall = m.apex > 2 * m.radius;
    const target = new T.Vector3(0, 0, isTall ? top / 2 - 0.6 : Math.max(m.radius * 0.45, m.apex * 0.42));
    const half = Math.max(m.radius * 1.25, tall * 0.62) + 0.6;
    return { target, dist: 9.5 + Math.max(0, m.apex - 2 * m.radius) * (isTall ? 1.6 : 1), half,
             halfPhone: Math.max(m.radius * 1.05, 2.6), halfH: isTall ? top / 2 + 0.6 : tall * 0.62 + 0.4,
             dir: new T.Vector3(0.35, -0.9, 0.3).normalize(), drift: 0 };
  }

  /** Every chapter is one cabin going up: the stage key is the chapter's slug. */
  look(name) {
    if (!this.looks[name] && this.cabins[name]) {
      const g = new this.T.Group(); g.visible = false; this.root.add(g);
      this.looks[name] = { g, pose: this.build_cabin(g, name) };
    }
    return super.look(name);
  }

  build_cabin(g, slug) {
    const T = this.T, m = this.cabins[slug], bare = slug === "bare";
    // the bare cabin from its pad; a style from its standing frame (the same frame, dressed)
    const from = bare ? 0 : Math.min(m.frameDone + 1, m.steps.length - 1);
    const house = new Assemble(T, g, m, { from });
    const lab = this.labels[slug] || [];
    const top = m.apex + 0.6;
    const tags = lab.map((s, i) => this.tag(g, s, new T.Vector3(0, 0, top + 1.35 - 0.46 * i), i ? 0.36 : 0.46, i ? (i === 1 ? GOLD : INK) : GOLD));
    const builder = new Actor(T, g, "builder", 7 + slug.length);
    const out = new T.Vector3(), centre = new T.Vector3(0, 0, 0);
    const reach = m.radius + 0.55;
    // the building goes up through most of the chapter and stands finished for the last of it
    const UP = [0.05, bare ? 0.82 : 0.74];
    return (p, t) => {
      const k = span(p, UP[0], UP[1]);
      const st = house.pose(k);
      // the builder stands just outside the step under way, facing in; done, they step back and look
      const ang = Math.atan2(st.at.y || -1, st.at.x || 0.35);
      const done = k >= 1;
      const r = done ? reach + 1.4 : reach;
      const a = done ? -1.2 : ang;
      out.set(Math.cos(a) * r, Math.sin(a) * r, 0);
      out.z = ground(out.x, out.y);
      const yaw = Math.atan2(-(centre.x - out.x), centre.y - out.y) * 180 / Math.PI;
      builder.pose({ at: [out.x, out.y, out.z], yaw, t, action: done ? "point" : (ACTION[st.kind] || "lift"),
                     look: [0, 0, done ? m.apex * 0.6 : Math.max(0.4, st.at.z)] });
      // the name first, then the figures as they are said; the price once the cabin stands
      tags.forEach((s, i) => { s.visible = i === 0 ? p > 0.02 : p > UP[0] + (UP[1] - UP[0]) * (0.35 + 0.2 * i) || done; });
      if (tags[1]) {
        const b = tags[1].userData.base || (tags[1].userData.base = tags[1].scale.clone());
        const pulse = done ? 1 + 0.06 * Math.sin(t * 3) * clamp((p - UP[1]) * 8) : 1;
        tags[1].scale.set(b.x * pulse, b.y * pulse, 1);
      }
    };
  }
}

void ease;
