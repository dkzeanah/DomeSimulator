// The Pumpkin Suit: the owner's cloth jacket for the wedge dome, in the Cabin World (web engine).
//
// Every place comes from two_v_demo.cabin_world.landmarks(), every piece of cloth from
// dome_cover.jacket's stored solution, and every figure from the lesson's own table
// (two_v_demo/lesson_pumpkin_suit.py: web_stage()), so this file holds pictures, not numbers.
// It extends the as-built stage (stage_asbuilt.js), which extends A Thousand Ways' Cabin World.
//
// Units: metres, z up.

import { Stage as AsBuilt } from "/static/stage_asbuilt.js";
import { ground } from "/static/stage_thousand.js";
import { Spray, Rain, dropIn, glow, clamp, ease, span, mat } from "/static/motion.js";

const DUCK = 0xd8c7a1, CAPC = 0xe6b55a, MIDC = 0x9fbf86, BOTC = 0x8fb0cf, RED = 0xd9573f, PUMPKIN = 0xff7a1a;
const INK = "#fff7e8", GOLD = "#ffd27a", REDT = "#ff8a75", GREENT = "#8ff0b5", BLUET = "#9fd0ff";
const LAYERS = [0xe9e1cf, 0x6f7d8c, 0xb4483a, 0x3d5a80, 0xc9b27c, 0x5b7f5a, 0x8a6d9e];
const SEC = { crown: CAPC, middle: MIDC, skirt: BOTC };
const V = (T, a) => new T.Vector3(...a);

export class Stage extends AsBuilt {
  constructor(T, scene, data) {
    super(T, scene, data);
    this.tier = {};
    for (const [k, ids] of Object.entries(data.tiers)) for (const i of ids) this.tier[i] = k;
    this.bottom = new Set(data.bottom);
  }

  // ---------------------------------------------------------------- helpers
  /** Is a face in the jacket (pattern B)? The top twenty always; the bottom only where it is whole. */
  inJacket(i) { return this.tier[i] !== "skirt" || this.bottom.has(i); }
  /** One section's cloth, standing just outside the frame; the cap outermost, so the laps read. */
  section(g, which, { color = null, lift = null, opacity = 0.94 } = {}) {
    const T = this.T, C = this.C, grp = new T.Group(), L = lift ?? { crown: 1.05, middle: 1.04, skirt: 1.03 }[which];
    const out = [];
    this.faces.forEach((f, i) => {
      if (this.tier[i] !== which || !this.inJacket(i)) return;
      const p = f.map((k) => this.dv[k].clone().sub(C).multiplyScalar(L).add(C));
      const m = this.triMesh(p[0], p[1], p[2], this.own(color ?? SEC[which], { transparent: true, opacity }));
      grp.add(m); out.push(m);
    });
    g.add(grp); grp.userData.meshes = out; return grp;
  }
  jacket(g, opts = {}) { return ["skirt", "middle", "crown"].map((k) => this.section(g, k, opts)); }
  /** A flat outline (metres, local x, y) as a cloth piece lying on the ground at `at`, turned along `across`. */
  onGround(g, at, scale = 1) {
    const T = this.T, b = new T.Group();
    b.position.copy(at).setZ(ground(at.x, at.y) + 0.03); b.rotation.z = Math.atan2(this.across.y, this.across.x);
    b.scale.setScalar(scale); g.add(b); return b;
  }
  outline(pts, color, r = 0.012) {
    const T = this.T;
    return this.struts(pts.map((p, i) => [V(T, [...p, 0.004]), V(T, [...pts[(i + 1) % pts.length], 0.004]), color]), r);
  }
  /** A hemisphere shell over the dome at radius factor k: a layer of insulation. */
  shell(g, k, color, opacity = 0.5) {
    const T = this.T, geo = new T.SphereGeometry(this.R * k, 40, 16, 0, Math.PI * 2, 0, Math.PI / 2);
    geo.rotateX(Math.PI / 2);
    const m = new T.Mesh(geo, new T.MeshStandardMaterial({ color, transparent: true, opacity, roughness: 0.95, side: T.DoubleSide, depthWrite: false }));
    m.position.copy(this.C); g.add(m); return m;
  }
  stand(at) { return [at.x, at.y, ground(at.x, at.y)]; }

  frame(stage) {
    const T = this.T, F = FRAMES[stage] || FRAMES.default;
    const tg = typeof F.target === "function" ? F.target(this) : V(T, F.target);
    const half = this.orient === "phone" ? (F.halfPhone ?? F.half * 0.7) : F.half;
    const dir = typeof F.dir === "function" ? F.dir(this) : V(T, F.dir || [0.35, -0.9, 0.34]);
    return { target: tg, dist: F.dist, half, dir: dir.normalize(), drift: 0 };
  }

  // ================================================================ the looks
  /** Lookout: the builder scans the horizon; seven layers of cloth wrap them, then one orange suit over all. */
  build_lookout(g) {
    const T = this.T, lab = this.labels.lookout;
    this.deck(g); this.dome(g);
    const at = this.E.clone().addScaledVector(this.across, -0.4), z0 = ground(at.x, at.y);
    const body = new T.Vector3(at.x, at.y, z0 + 0.95);
    const layers = LAYERS.map((c, i) => {
      const m = new T.Mesh(new T.CapsuleGeometry(0.27 + 0.022 * i, 0.95, 6, 18),
        new T.MeshStandardMaterial({ color: c, transparent: true, opacity: 0.2, roughness: 0.95, depthWrite: false }));
      m.rotation.x = Math.PI / 2; m.position.copy(body); g.add(m); return m;
    });
    const suit = new T.Mesh(new T.CapsuleGeometry(0.46, 1.0, 8, 24),
      new T.MeshStandardMaterial({ color: PUMPKIN, transparent: true, opacity: 0.3, roughness: 0.55, depthWrite: false }));
    suit.rotation.x = Math.PI / 2; g.add(suit);
    const rain = new Rain(T, { centre: at.clone().setZ(z0), size: [3.2, 3.2], top: 3.4, drops: 500 }); g.add(rain.g);
    const tags = lab.map((s, i) => this.tag(g, s, at.clone().add(new T.Vector3(0, 0, 2.55 - 0.3 * i)), 0.2, i ? GOLD : INK));
    const a = this.actor(g, 41);
    const Q = this.cues({ seven: ["Seven layers of cloth", 0.32], suit: ["one big waterproof suit", 0.42], wind: ["Let the wind", 0.7] });
    return (p, t) => {
      const q = Q();
      layers.forEach((m, i) => { const k = span(p, q.seven + 0.012 * i, q.seven + 0.012 * i + 0.03); m.visible = k > 0.01; m.scale.setScalar(0.6 + 0.4 * k); });
      dropIn(suit, body.clone().setZ(body.z + 2.4), body, span(p, q.suit, q.suit + 0.07)); suit.visible = p > q.suit;
      rain.pose(0.25 + 0.75 * span(p, q.wind - 0.05, q.wind + 0.05), t);
      tags[0].visible = p > q.seven + 0.03; tags[1].visible = p > q.suit + 0.06;
      a.pose({ at: this.stand(at), yaw: 200 + 35 * Math.sin(t * 0.35), action: "vision", t, look: [at.x - 6, at.y - 8, 2.2] });
    };
  }

  /** The dome wears the same: layers of insulation rise over the frame, then the jacket drops over all. */
  build_layers(g) {
    const T = this.T, lab = this.labels.layers;
    this.deck(g); this.dome(g);
    const shells = [0xf2c6c2, 0xf3df9b, 0xc9d9ef].map((c, i) => this.shell(g, 1.006 + 0.008 * i, c, 0.42));
    const jacket = this.jacket(g);
    const tags = lab.map((s, i) => this.tag(g, s, this.C.clone().add(new T.Vector3(0, -3.2, 4.1 - 0.34 * i)), 0.22, [INK, GOLD, GREENT][i]));
    const a = this.actor(g, 42), at = this.E.clone().addScaledVector(this.across, -1.2);
    const Q = this.cues({ ship: ["The frame is the ship", 0.12], ins: ["The insulation", 0.25], suit: ["is the pumpkin suit", 0.55] });
    return (p, t) => {
      const q = Q();
      shells.forEach((m, i) => { const k = span(p, q.ins + 0.05 * i, q.ins + 0.05 * i + 0.08); m.visible = k > 0.01; m.scale.setScalar(Math.max(1e-3, k)); });
      jacket.forEach((s, i) => { const k = span(p, q.suit + 0.04 * i, q.suit + 0.04 * i + 0.1); s.visible = k > 0.01; s.position.z = 3.2 * (1 - ease(k)); });
      tags[0].visible = p > q.ship; tags[1].visible = p > q.ins + 0.05; tags[2].visible = p > q.suit + 0.08;
      a.pose({ at: this.stand(at), yaw: this.yawTo(at, this.C), action: "point", t, look: [this.C.x, this.C.y, 2.0] });
    };
  }

  /** What changed: the last film's loose triangles and hexagon door give way to whole sections. */
  build_changed(g) {
    const T = this.T, lab = this.labels.changed, C = this.C;
    this.deck(g); this.dome(g);
    const loose = [], doorRed = [];
    this.faces.forEach((f, i) => {
      const p = f.map((k) => this.dv[k].clone().sub(C).multiplyScalar(1.03).add(C));
      const mid = p[0].clone().add(p[1]).add(p[2]).multiplyScalar(1 / 3);
      const q = p.map((v) => v.clone().lerp(mid, 0.08));                    // a gap round every triangle: a seam on every strut
      const door = this.doorSet.has(i);
      const m = this.triMesh(q[0], q[1], q[2], this.own(door ? RED : DUCK, { transparent: true, opacity: door ? 0.45 : 0.92 }));
      g.add(m); (door ? doorRed : loose).push(m);
    });
    const jacket = this.jacket(g);
    const tags = lab.map((s, i) => this.tag(g, s, C.clone().add(new T.Vector3(0, -3.2, 3.5 - 0.34 * i)), 0.2, i ? GREENT : REDT));
    const a = this.actor(g, 43), at = this.E.clone().addScaledVector(this.across, -1.0);
    const Q = this.cues({ hex: ["that hexagon took", 0.45], now: ["Now the top twenty", 0.62] });
    return (p, t) => {
      const q = Q(), off = span(p, q.now, q.now + 0.1);
      loose.forEach((m, i) => { m.visible = off < 1; m.position.z = 2.5 * ease(clamp(off * 1.4 - (i % 7) * 0.05)); });
      doorRed.forEach((m) => { m.visible = off < 1; m.material.emissive = m.material.emissive || new T.Color();
        m.material.emissive.setRGB(0.5 * span(p, q.hex, q.hex + 0.03) * (0.6 + 0.4 * Math.sin(t * 5)), 0.05, 0.02); });
      jacket.forEach((s, i) => { const k = span(p, q.now + 0.06 + 0.04 * i, q.now + 0.16 + 0.04 * i); s.visible = k > 0.01; s.position.z = 2.5 * (1 - ease(k)); });
      tags[0].visible = p > 0.05; tags[1].visible = p > q.now + 0.1;
      a.pose({ at: this.stand(at), yaw: this.yawTo(at, C), action: p < q.now ? "point" : "hips", t, look: [C.x, C.y, 2.0] });
    };
  }

  /** The roll says no: the cap laid flat over a width of the roll spills off both sides; then three pieces, sewn. */
  build_width(g) {
    const T = this.T, lab = this.labels.width, d = this.d, s = 0.62;
    this.deck(g); this.dome(g); this.section(g, "crown", { opacity: 0.85 });
    const at = this.E.clone().addScaledVector(this.across, -0.9).addScaledVector(this.facing, -0.3);
    const b = this.onGround(g, at, s);
    const W = d.roll.w, Lr = 4.2;
    const strip = this.poly([[-Lr / 2, -W / 2], [Lr / 2, -W / 2], [Lr / 2, W / 2], [-Lr / 2, W / 2]], this.own(DUCK), 0.002); b.add(strip);
    b.add(this.outline([[-Lr / 2, -W / 2], [Lr / 2, -W / 2], [Lr / 2, W / 2], [-Lr / 2, W / 2]], 0x3b2f1e, 0.01));
    // the whole cap, flat, centred on the strip
    const cx = d.cap.reduce((a_, p) => a_ + p[0], 0) / d.cap.length, cy = d.cap.reduce((a_, p) => a_ + p[1], 0) / d.cap.length;
    const capPts = d.cap.map(([x, y]) => [x - cx, y - cy]);
    const cap = this.poly(capPts, this.own(CAPC, { transparent: true, opacity: 0.75 }), 0.01); b.add(cap);
    const spillTop = this.poly([[-1.8, W / 2], [1.8, W / 2], [1.8, 1.9], [-1.8, 1.9]], this.own(RED, { transparent: true, opacity: 0.35 }), 0.012);
    const spillBot = this.poly([[-1.8, -1.9], [1.8, -1.9], [1.8, -W / 2], [-1.8, -W / 2]], this.own(RED, { transparent: true, opacity: 0.35 }), 0.012);
    b.add(spillTop, spillBot);
    // the cap's three pieces, as pattern B lays them on the roll
    const caps = d.laid.filter((q) => q.section === "crown");
    const x0 = Math.min(...caps.flatMap((q) => q.poly.map((p) => p[0])));
    const pieces = caps.map((q) => { const m = this.poly(q.poly.map(([x, y]) => [x - x0 - Lr / 2 + 0.1, y - W / 2]), this.own(CAPC), 0.014); b.add(m); return m; });
    const tags = lab.map((t_, i) => this.tag(g, t_, at.clone().add(new T.Vector3(0, 0, 1.6 - 0.3 * i)), 0.2, [REDT, INK, GREENT][i]));
    const a = this.actor(g, 44), stand = at.clone().addScaledVector(this.facing, -1.7);
    const Q = this.cues({ flat: ["Laid flat", 0.35], one: ["One width holds", 0.55], cut: ["So the cap is cut", 0.68] });
    return (p, t) => {
      const q = Q(), split = span(p, q.cut, q.cut + 0.08);
      cap.visible = split < 0.5; spillTop.visible = spillBot.visible = p > q.flat && split < 0.5;
      glow([spillTop, spillBot], [0.6 + 0.4 * Math.sin(t * 5), 0.6 + 0.4 * Math.sin(t * 5)], [1, 0.3, 0.2]);
      pieces.forEach((m, i) => { const k = span(p, q.cut + 0.03 * i, q.cut + 0.03 * i + 0.08); m.visible = k > 0.01; m.position.z = 0.014 + 0.8 * (1 - ease(k)); });
      tags[0].visible = p > q.flat; tags[1].visible = p > q.flat + 0.05; tags[2].visible = p > q.cut + 0.08;
      a.pose({ at: this.stand(stand), yaw: this.yawTo(stand, at), action: p < q.cut ? "measure" : "point", t, look: [at.x, at.y, 0.1] });
    };
  }

  /** Three sections, apart, then down into place: the cap outermost, every edge downhill. */
  build_sections(g) {
    const T = this.T, lab = this.labels.sections;
    this.deck(g); this.dome(g);
    const secs = this.jacket(g);                                    // skirt, middle, crown
    const tags = lab.map((s, i) => this.tag(g, s, this.C.clone().add(new T.Vector3(0, -3.2, 4.3 - 0.34 * i)), 0.2, [GOLD, GREENT, BLUET, INK][i]));
    const a = this.actor(g, 45), at = this.E.clone().addScaledVector(this.across, -1.3);
    const Q = this.cues({ cap: ["The cap, in", 0.15], mid: ["The middle ring", 0.3], bot: ["And the bottom", 0.45], lap: ["The cap laps", 0.6] });
    return (p, t) => {
      const q = Q();
      const open = [span(p, q.bot, q.bot + 0.05), span(p, q.mid, q.mid + 0.05), span(p, q.cap, q.cap + 0.05)];
      const settle = span(p, q.lap, q.lap + 0.15);
      secs.forEach((s, i) => { s.visible = open[i] > 0.01; s.position.z = (0.5 + 0.55 * i) * (1 - ease(settle)) * open[i]; });
      tags[0].visible = p > q.cap; tags[1].visible = p > q.mid; tags[2].visible = p > q.bot; tags[3].visible = p > q.lap;
      a.pose({ at: this.stand(at), yaw: this.yawTo(at, this.C), action: "point", t, look: [this.C.x, this.C.y, 2.4] });
    };
  }

  /** Pattern B on the roll: thirty yards laid on the hill, every piece dropping into its place. */
  build_patterns(g) {
    const T = this.T, lab = this.labels.patterns, d = this.d, s = 0.24;
    this.deck(g);
    const at = this.E.clone().addScaledVector(this.across, -1.6).addScaledVector(this.facing, 1.6);
    const b = this.onGround(g, at, s);
    const W = d.roll.w, L = d.roll.l;
    b.add(this.poly([[-L / 2, -W / 2], [L / 2, -W / 2], [L / 2, W / 2], [-L / 2, W / 2]], this.own(0xf1e6cc), 0.002));
    const pieces = d.laid.map((q) => {
      const m = this.poly(q.poly.map(([x, y]) => [x - L / 2, y - W / 2]), this.own(SEC[q.section]), 0.01);
      b.add(m); b.add(Object.assign(this.outline(q.poly.map(([x, y]) => [x - L / 2, y - W / 2]), 0x2a2218, 0.012), {}));
      return m;
    });
    const tags = lab.map((t_, i) => this.tag(g, t_, at.clone().add(new T.Vector3(0, 0, 1.3 - 0.28 * i)), 0.2, [GREENT, INK][i]));
    const a = this.actor(g, 46);
    const Q = this.cues({ B: ["B: most of the bottom", 0.4], jacket: ["B is the jacket", 0.75] });
    return (p, t) => {
      const q = Q();
      pieces.forEach((m, i) => { const k = span(p, 0.05 + 0.06 * i, 0.12 + 0.06 * i); m.visible = k > 0.01; m.position.z = 0.01 + 3.0 * (1 - ease(k)); });
      glow(pieces, pieces.map(() => (p > q.jacket ? 0.25 + 0.2 * Math.sin(t * 3) : 0)), [1, 0.85, 0.4]);
      tags[0].visible = p > q.B; tags[1].visible = p > q.jacket;
      // the builder carries each piece along the roll to its place
      const n = Math.min(pieces.length - 1, Math.max(0, Math.floor((p - 0.05) / 0.06)));
      const xq = d.laid[n].poly.reduce((s_, v) => s_ + v[0], 0) / d.laid[n].poly.length - L / 2;
      const spot = at.clone().addScaledVector(this.across, xq * s).addScaledVector(this.facing, 0.55);
      a.pose({ at: this.stand(spot), yaw: this.yawTo(spot, at), action: p < 0.75 ? "carry" : "point", t, look: [spot.x, spot.y, 0] });
    };
  }

  /** The number that does not help: cover and pieces for A, B, C and D, built as they are said. */
  build_cost(g) {
    const T = this.T, d = this.d.compare, names = this.labels.cost;
    this.deck(g); this.dome(g); this.jacket(g, { opacity: 0.6 });
    const at = this.E.clone().addScaledVector(this.across, -0.6), b = this.board(g, at, [3.4, 2.6, 1.3]);
    const maxF = Math.max(...d.ft2), maxP = Math.max(...d.pieces);
    const bars = names.map((n, i) => {
      const x = -1.3 + i * 0.85;
      const f = new T.Mesh(new T.BoxGeometry(0.28, 0.06, 1), this.own(i === 1 ? CAPC : DUCK)); f.position.set(x - 0.16, 0, 0.25); b.add(f);
      const pc = new T.Mesh(new T.BoxGeometry(0.28, 0.06, 1), this.own(i === 2 ? RED : 0x6f7d8c)); pc.position.set(x + 0.16, 0, 0.25); b.add(pc);
      const lab = this.label(`${n}: ${Math.round(d.ft2[i])} SQ FT / ${d.pieces[i]} PC`, 0.15, i === 1 ? GOLD : INK);
      lab.position.set(x, -0.1, i % 2 ? 0.02 : 0.14); b.add(lab);
      return { f, pc, lab, hf: 1.7 * d.ft2[i] / maxF, hp: 1.7 * d.pieces[i] / maxP };
    });
    const a = this.actor(g, 47), stand = at.clone().addScaledVector(this.across, -2.1).addScaledVector(this.facing, 0.4);
    const Q = this.cues({ C: ["Pattern C, separate", 0.12], waste: ["Big connected pieces waste", 0.4], all: ["To cover all forty", 0.7] });
    return (p, t) => {
      const q = Q();
      bars.forEach((r, i) => {
        const k = span(p, 0.04 + 0.04 * i, 0.12 + 0.04 * i);
        r.f.scale.z = Math.max(1e-3, r.hf * k); r.f.position.z = 0.25 + r.hf * k / 2;
        const kp = span(p, q.waste, q.waste + 0.1);
        r.pc.scale.z = Math.max(1e-3, r.hp * kp); r.pc.position.z = 0.25 + r.hp * kp / 2; r.pc.visible = kp > 0.01;
        r.lab.visible = k > 0.5;
      });
      glow([bars[2].f], [p > q.C && p < q.waste ? 0.5 + 0.4 * Math.sin(t * 4) : 0]);
      a.pose({ at: this.stand(stand), yaw: this.yawTo(stand, at), action: p < q.all ? "think" : "point", t, look: [at.x, at.y, 1.2] });
    };
  }

  /** Bottom first, cap last: the sections drop on in order, then the rain runs off them. */
  build_fit(g) {
    const T = this.T, lab = this.labels.fit;
    this.deck(g); this.dome(g);
    const secs = this.jacket(g);
    const rain = new Rain(T, { centre: this.C.clone(), size: [this.R * 2.6, this.R * 2.6], top: this.top + 2.4, drops: 700 }); g.add(rain.g);
    const tags = lab.map((s, i) => this.tag(g, s, this.C.clone().add(new T.Vector3(0, -3.3, 4.3 - 0.34 * i)), 0.22, [BLUET, GREENT, GOLD][i]));
    const a = this.actor(g, 48), at = this.E.clone().addScaledVector(this.across, -1.0);
    const Q = this.cues({ bot: ["Hang the bottom", 0.1], mid: ["Drop the middle ring", 0.3], cap: ["The cap goes on last", 0.42],
                          taut: ["pull each section taut", 0.55], rain: ["Rain landing", 0.75] });
    return (p, t) => {
      const q = Q(), at3 = [q.bot, q.mid, q.cap];
      secs.forEach((s, i) => { const k = span(p, at3[i], at3[i] + 0.08); s.visible = k > 0.01; s.position.z = 3.4 * (1 - ease(k)); });
      tags.forEach((s, i) => (s.visible = p > at3[i] + 0.04));
      rain.pose(span(p, q.rain - 0.02, q.rain + 0.05), t);
      a.pose({ at: this.stand(at), yaw: this.yawTo(at, this.C), action: p < q.taut ? "lift" : (p < q.rain ? "strap" : "point"), t,
               look: [this.C.x, this.C.y, 2.0] });
    };
  }

  /** Rolled on: the builder runs a roller over a taut panel, the cloth darkens and cures; no motor, no mist. */
  build_roll_on(g) {
    const T = this.T, lab = this.labels.roll_on;
    this.deck(g); this.dome(g); this.jacket(g, { opacity: 0.8 });
    const at = this.E.clone().setZ(0.25);
    const { sp, p0, u } = this.clothStand(g, at, 1.9, 1.3);
    const roller = new T.Group();
    const drum = new T.Mesh(new T.CylinderGeometry(0.05, 0.05, 0.3, 14), mat(T, 0xf0e6d2)); drum.rotation.z = Math.PI / 2; roller.add(drum);
    const handle = new T.Mesh(new T.CylinderGeometry(0.012, 0.012, 0.7, 8), mat(T, 0x30363e)); handle.position.set(0, 0.35, 0); handle.rotation.x = Math.PI / 2; roller.add(handle);
    const a = this.actor(g, 49); a.hold("roller", roller, 1, [0, 0.08, 0]);
    const tags = lab.map((s, i) => this.tag(g, s, at.clone().add(new T.Vector3(0, 0, 2.05 + 0.27 * i)), 0.16, [GREENT, INK][i]));
    const stand = at.clone().addScaledVector(this.facing, 1.35);
    const Q = this.cues({ coat: ["One coat takes", 0.45], stack: ["they stack", 0.9] });
    return (p, t) => {
      const q = Q();
      const wet = span(p, 0.06, q.coat), cure = span(p, q.coat + 0.05, q.coat + 0.25);
      sp.pose(wet, cure, null, t, 2);
      tags[0].visible = p > q.coat + 0.1; tags[1].visible = p > 0.15;
      a.pose({ at: [stand.x, stand.y, 0], yaw: Math.atan2(this.facing.x, -this.facing.y) * 180 / Math.PI, action: p < q.coat + 0.05 ? "spray" : "point", t,
               look: at.clone().add(new T.Vector3(0, 0, 0.8)) });
    };
  }

  /** Cut it for the dome it will wear: insulation thickens under the jacket, the jacket grows with it. */
  build_bigger(g) {
    const T = this.T, lab = this.labels.bigger, grow = this.d.grow.t4;
    this.deck(g); this.dome(g);
    const ins = this.shell(g, 1.0, 0xf3df9b, 0.5);
    const jacket = this.jacket(g, { opacity: 0.88 });
    const tags = lab.map((s, i) => this.tag(g, s, this.C.clone().add(new T.Vector3(0, -3.3, 3.5 - 0.32 * i)), 0.2, [INK, GOLD, GREENT][i]));
    const a = this.actor(g, 50), at = this.E.clone().addScaledVector(this.across, -1.1);
    const Q = this.cues({ four: ["Cut for four inches", 0.45], measure: ["So measure", 0.75] });
    return (p, t) => {
      const q = Q(), k = span(p, 0.12, q.four + 0.05);
      ins.scale.setScalar(1 + (grow - 1) * k * 0.95);
      jacket.forEach((s) => { s.scale.setScalar(1 + (grow - 1) * k); s.position.copy(this.C).multiplyScalar(-(grow - 1) * k); });
      tags[0].visible = p > 0.08; tags[1].visible = p > q.four; tags[2].visible = p > q.four + 0.08;
      a.pose({ at: this.stand(at), yaw: this.yawTo(at, this.C), action: p > q.measure ? "measure" : "point", t, look: [this.C.x, this.C.y, 1.6] });
    };
  }

  /** The door moves down: the gutter at the zigzag glows, and the builder walks in under it. */
  build_door(g) {
    const T = this.T, lab = this.labels.door, C = this.C;
    this.deck(g); this.dome(g); this.jacket(g);
    // the gutter: round the zigzag, the hubs between the middle ring and the bottom
    const zz = new Set();
    this.faces.forEach((f, i) => { if (this.tier[i] === "middle") f.forEach((k) => { if (this.dv[k].z < this.top - 0.6 && this.dv[k].z > this.baseZ + 0.3) zz.add(k); }); });
    const ring = [...zz].sort((a, b) => Math.atan2(this.dv[a].y - C.y, this.dv[a].x - C.x) - Math.atan2(this.dv[b].y - C.y, this.dv[b].x - C.x));
    const gutter = this.struts(ring.map((k, i) => [this.dv[k].clone().sub(C).multiplyScalar(1.07).add(C), this.dv[ring[(i + 1) % ring.length]].clone().sub(C).multiplyScalar(1.07).add(C), 0x7a8a99]), 0.04);
    g.add(gutter);
    const tags = lab.map((s, i) => this.tag(g, s, C.clone().add(new T.Vector3(0, -3.3, 3.4 - 0.32 * i)), 0.2, [GOLD, INK][i]));
    const a = this.actor(g, 51);
    const out = new T.Vector3(0.35, -0.9, 0).normalize(), z0 = this.lm.deck_centre.z;
    const outside = C.clone().addScaledVector(out, this.R + 1.8), inside = C.clone().addScaledVector(out, 0.4);
    const Q = this.cues({ head: ["Its head is the zigzag", 0.55] });
    return (p, t) => {
      const q = Q();
      glow([gutter], [0.4 + 0.4 * Math.sin(t * 3)], [0.5, 0.8, 1]);
      tags[0].visible = p > q.head; tags[1].visible = p > 0.2;
      a.pose({ at: [outside.x, outside.y, ground(outside.x, outside.y)], t, action: "idle",
               walk: { from: [outside.x, outside.y, ground(outside.x, outside.y)], to: [inside.x, inside.y, z0], t0: this.cueT(0.3), t1: this.cueT(0.8) },
               look: [inside.x, inside.y, 1.2] });
    };
  }
}

// ------------------------------------------------------------------ where each look's camera stands

const DOME = [0, 0, 1.7];
const FRAMES = {
  default: { target: DOME, dist: 10.5, half: 3.6 },
  lookout: { target: (s) => s.E.clone().addScaledVector(s.across, -0.4).setZ(1.2), dist: 6.0, half: 2.0, halfPhone: 1.4, dir: [0.25, -0.92, 0.22] },
  layers: { target: [0.2, -0.6, 1.8], dist: 11.0, half: 3.9 },
  changed: { target: [0.2, -0.6, 1.8], dist: 11.0, half: 3.9, dir: [0.42, -0.86, 0.3] },
  width: { target: (s) => s.E.clone().addScaledVector(s.across, -0.9).setZ(0.4), dist: 7.4, half: 2.5, halfPhone: 1.7, dir: [0.3, -0.8, 0.75] },
  sections: { target: [0, -0.4, 2.3], dist: 12.0, half: 4.3, dir: [0.35, -0.9, 0.3] },
  patterns: { target: (s) => s.E.clone().addScaledVector(s.across, -1.1).addScaledVector(s.facing, 1.6).setZ(0.6), dist: 9.0, half: 4.0, halfPhone: 2.0, dir: [0.2, -0.75, 0.85] },
  cost: { target: (s) => s.E.clone().addScaledVector(s.across, -0.9).setZ(1.2), dist: 8.8, half: 3.0 },
  fit: { target: [0, -0.4, 2.1], dist: 12.0, half: 4.2, dir: [0.35, -0.9, 0.28] },
  roll_on: { target: (s) => s.E.clone().setZ(1.0), dist: 7.6, half: 2.7, halfPhone: 1.6 },
  bigger: { target: [0.2, -0.6, 1.9], dist: 13.5, half: 4.8 },
  door: { target: [0.2, -0.8, 1.4], dist: 11.0, half: 3.9, dir: [0.42, -0.86, 0.25] },
  challenge: { target: [0, -0.6, 1.8], dist: 11.5, half: 4.0, dir: [0.2, -0.95, 0.22] },
};
