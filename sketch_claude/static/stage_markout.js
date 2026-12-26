// Mark It Out: the jacket's pieces laid out on the cloth with lengths, not angles (web engine).
//
// Every place comes from two_v_demo.cabin_world.landmarks(), every piece and every length from
// dome_cover.marking (two_v_demo/lesson_mark_out.py: web_stage()), so this file holds pictures, not
// numbers. Pieces arrive in metres, local to their section of the roll: x along the roll from the
// section's line, y up from the roll's lower edge. It extends the Pumpkin Suit's stage, which
// extends the as-built stage and A Thousand Ways' Cabin World.
//
// Units: metres, z up.

import { Stage as Jacket } from "/static/stage_jacket.js";
import { ground } from "/static/stage_thousand.js";
import { Swing, Tape, Spray, dropIn, rise, glow, drive, nextBlow, clamp, ease, span, mat } from "/static/motion.js";

const DUCK = 0xe8dcbf, CAPC = 0xe6b55a, MIDC = 0x9fbf86, TABC = 0x9cc3e6, INKL = 0x2a2218, FOLDC = 0x7a5a2a, RED = 0xd9573f, GREEN = 0x3fae6a;
const STICK = 0xc89a64;
const INK = "#fff7e8", GOLD = "#ffd27a", REDT = "#ff8a75", GREENT = "#8ff0b5", BLUET = "#9fd0ff";
const V = (T, a) => new T.Vector3(...a);

export class Stage extends Jacket {
  // ---------------------------------------------------------------- helpers
  /** Where a section of cloth lies: on the flat in front of the dome, to its right. */
  sheetAt(shift = 0) { return this.E.clone().addScaledVector(this.across, -0.8 + shift); }

  /** A section of the roll lying on the ground, centred on `at`: its cloth, its two section lines.
   *  Returns {b, P}: the group (local x along the roll, y across it) and P(q) -> a local point for a
   *  piece's (x, y), z just above the cloth. */
  sheet(g, at, len, { scale = 1, color = DUCK, lines = true } = {}) {
    const T = this.T, W = this.d.rollW, b = this.onGround(g, at, scale);
    b.add(this.poly([[-len / 2, -W / 2], [len / 2, -W / 2], [len / 2, W / 2], [-len / 2, W / 2]], this.own(color), 0.0));
    if (lines) b.add(this.struts([[V(T, [-len / 2, -W / 2, 0.004]), V(T, [-len / 2, W / 2, 0.004]), INKL],
                                  [V(T, [len / 2, -W / 2, 0.004]), V(T, [len / 2, W / 2, 0.004]), INKL]], 0.008));
    b.updateMatrixWorld(true);
    const P = (q, z = 0.006) => new T.Vector3(q[0] - len / 2, q[1] - W / 2, z);
    return { b, P, len, W };
  }
  world(b, v) { b.updateMatrixWorld(true); return b.localToWorld(v.clone()); }
  line(b, a, c, color = INKL, r = 0.007) { const m = this.struts([[a, c, color]], r); b.add(m); return m; }
  mark(b, at, color = INKL, r = 0.022) {
    const m = new this.T.Mesh(new this.T.CylinderGeometry(r, r, 0.006, 16), this.own(color));
    m.rotation.x = Math.PI / 2; m.position.copy(at).setZ(0.008); b.add(m); return m;
  }
  stick(len, color = STICK) {
    const T = this.T, grp = new T.Group();
    const bar = new T.Mesh(new T.BoxGeometry(len + 0.08, 0.035, 0.014), mat(T, color)); bar.castShadow = true; grp.add(bar);
    for (const s of [-1, 1]) { const h = new T.Mesh(new T.CylinderGeometry(0.006, 0.006, 0.02, 8), mat(T, 0x2a2218)); h.rotation.x = Math.PI / 2; h.position.set(s * len / 2, 0, 0.004); grp.add(h); }
    return grp;
  }
  handsaw() {
    const T = this.T, g = new T.Group();
    const blade = new T.Mesh(new T.BoxGeometry(0.008, 0.42, 0.09), mat(T, 0xb9bec4, { metalness: 0.6, roughness: 0.35 })); blade.position.set(0, 0.25, -0.02); g.add(blade);
    const handle = new T.Mesh(new T.BoxGeometry(0.03, 0.1, 0.11), mat(T, 0x8a5a2b)); g.add(handle);
    return g;
  }
  hammerTool() {
    const T = this.T, g = new T.Group();
    const h = new T.Mesh(new T.CylinderGeometry(0.012, 0.012, 0.3, 8), mat(T, 0x8a5a2b)); h.position.set(0, 0.15, 0); g.add(h);
    const head = new T.Mesh(new T.BoxGeometry(0.1, 0.035, 0.035), mat(T, 0x30363e, { metalness: 0.5 })); head.position.set(0, 0.3, 0); g.add(head);
    return g;
  }
  /** The builder close by a point on the cloth, on its far side, facing the camera across the work. */
  by(a, w, action, t, { back = -0.55, side = 0 } = {}) {
    const s = w.clone().addScaledVector(this.facing, back).addScaledVector(this.across, side);
    a.pose({ at: [s.x, s.y, ground(s.x, s.y)], yaw: this.yawTo(s, w), action, t, look: [w.x, w.y, w.z] });
  }

  /** One piece marked out the way the film says: the first edge's two points, then every other
   *  corner where two arcs cross, each strut line drawn as its corner is found, the folds dashed.
   *  pose(k) runs the whole marking 0..1; returns the point being worked (local) and the step. */
  marker(b, P, piece, { stickColor = STICK } = {}) {
    const T = this.T, net = piece.net.map((q) => P(q)), n = net.length;
    const marks = net.map((q) => this.mark(b, q));
    const edges = [];
    for (let i = 0; i < n; i++) edges.push({ a: i, c: (i + 1) % n, fold: false });
    for (const [fa, fb] of piece.folds) {
      const ia = piece.net.findIndex((q) => Math.hypot(q[0] - fa[0], q[1] - fa[1]) < 1e-4), ib = piece.net.findIndex((q) => Math.hypot(q[0] - fb[0], q[1] - fb[1]) < 1e-4);
      edges.push({ a: ia, c: ib, fold: true });
    }
    for (const e of edges) e.m = this.line(b, net[e.a], net[e.c], e.fold ? FOLDC : INKL, e.fold ? 0.005 : 0.007);
    const [f0, f1] = piece.first;
    const first = this.stick(net[f0].distanceTo(net[f1]), stickColor); b.add(first);
    first.position.copy(net[f0]).lerp(net[f1], 0.5).setZ(0.02); first.rotation.z = Math.atan2(net[f1].y - net[f0].y, net[f1].x - net[f0].x);
    const swings = piece.then.map(([k, arcs]) => arcs.map(([h, r]) => {
      const ang = Math.atan2(net[k].y - net[h].y, net[k].x - net[h].x);
      const s = new Swing(T, { centre: net[h], radius: r, from: ang - 0.2, to: ang + 0.2, z: 0.007, stickColor });
      b.add(s.g); return s;
    }));
    const S = piece.then.length, A = 0.16;                   // the first edge takes the first A of the run
    const known = (i, k) => (i === f0 || i === f1) ? k >= A * 0.6 : k >= A + (piece.then.findIndex(([kk]) => kk === i) + 0.8) * (1 - A) / S;
    return (k) => {
      marks.forEach((m, i) => (m.visible = known(i, k)));
      first.visible = k > A * 0.6 && k < A + (1 - A) / S * 0.3;
      let at = net[f0], step = -1;
      piece.then.forEach(([kk], j) => {
        const k0 = A + j * (1 - A) / S, k1 = k0 + (1 - A) / S;
        const [s1, s2] = swings[j];
        s1.pose(span(k, k0, k0 + 0.35 * (k1 - k0)), k < k0 + 0.4 * (k1 - k0));
        s2.pose(span(k, k0 + 0.4 * (k1 - k0), k0 + 0.75 * (k1 - k0)), k < k0 + 0.8 * (k1 - k0));
        if (k >= k0 && k < k1) { step = j; at = k < k0 + 0.4 * (k1 - k0) ? s1.tip(span(k, k0, k0 + 0.35 * (k1 - k0))) : s2.tip(span(k, k0 + 0.4 * (k1 - k0), k0 + 0.75 * (k1 - k0))); }
      });
      if (k < A) at = net[f0].clone().lerp(net[f1], span(k, 0, A));
      if (k >= 1) at = net[piece.then[S - 1][0]];
      for (const e of edges) e.m.visible = known(e.a, k) && known(e.c, k);
      return { at, step };
    };
  }

  // ================================================================ the looks
  /** One degree off at the long edge: the true line, the line a degree off, the gap at the end; then two arcs cross. */
  build_degree(g) {
    const T = this.T, d = this.d, lab = this.labels.degree, L = d.long;
    this.deck(g); this.dome(g); this.jacket(g, { opacity: 0.85 });
    const { b, P } = this.sheet(g, this.sheetAt(), 4.0);
    const O = P([0.6, 0.45]), end = O.clone().add(V(T, [L, 0, 0]));
    const off = O.clone().add(V(T, [L * Math.cos(Math.PI / 180), L * Math.sin(Math.PI / 180), 0]));
    const trueLine = this.line(b, O, end, INKL, 0.006);
    const sw = new Swing(T, { centre: O, radius: L, from: 0, to: Math.PI / 180, z: 0.007 }); b.add(sw.g);
    const offLine = this.line(b, O, off, RED, 0.006);
    const gap = this.line(b, end, off, RED, 0.01);
    this.mark(b, O); const endMark = this.mark(b, end, GREEN, 0.016); const offMark = this.mark(b, off, RED, 0.016);
    // the second half: two marks a long edge apart, two arcs, the corner where they cross
    const A1 = P([0.6, 1.35]), A2 = A1.clone().add(V(T, [L, 0, 0]));
    const apex = A1.clone().add(V(T, [L / 2, -L * Math.sqrt(3) / 2, 0]));
    const s1 = new Swing(T, { centre: A1, radius: L, from: -Math.PI / 3 - 0.2, to: -Math.PI / 3 + 0.2, z: 0.007 }); b.add(s1.g);
    const s2 = new Swing(T, { centre: A2, radius: L, from: -2 * Math.PI / 3 + 0.2, to: -2 * Math.PI / 3 - 0.2, z: 0.007 }); b.add(s2.g);
    const m1 = this.mark(b, A1), m2 = this.mark(b, A2), m3 = this.mark(b, apex, GREEN);
    const wEnd = this.world(b, end);
    const tags = lab.map((s, i) => this.tag(g, s, wEnd.clone().add(new T.Vector3(0, 0, 0.5 - 0.12 * i)), 0.13, [REDT, INK, GREENT][i]));
    tags.forEach((x) => x.scale.multiplyScalar(0.6));
    const a = this.actor(g, 61);
    const Q = this.cues({ off: ["off by one degree", 0.12], lengths: ["So these pieces", 0.5], swing: ["Swing two lengths", 0.72] });
    return (p, t) => {
      const q = Q(), k = span(p, 0.03, q.off + 0.04);
      trueLine.visible = p > 0.02;
      const tip = sw.pose(k, k < 1);
      offLine.visible = gap.visible = offMark.visible = k >= 1 && p < q.swing; endMark.visible = p > 0.02 && p < q.swing;
      glow([gap], [0.6 + 0.4 * Math.sin(t * 5)], [1, 0.3, 0.2]);
      trueLine.visible = p < q.swing; sw.g.visible = p < q.swing;
      const kk = span(p, q.swing, q.swing + 0.12), kk2 = span(p, q.swing + 0.12, q.swing + 0.24);
      m1.visible = m2.visible = p > q.swing - 0.02;
      s1.pose(kk, kk < 1); s2.pose(kk2, kk2 < 1); m3.visible = kk2 >= 1;
      tags[0].visible = p > q.off + 0.05 && p < q.swing; tags[1].visible = p > q.off + 0.08 && p < q.swing; tags[2].visible = p > q.lengths;
      const w = p < q.swing ? this.world(b, tip) : this.world(b, kk < 1 ? s1.tip(kk) : s2.tip(kk2));
      this.by(a, w, "measure", t, { back: -0.35, side: 0.75 });
    };
  }

  /** The roll unrolls on the flat, the builder walking it out. */
  build_inputs(g) {
    const T = this.T, d = this.d, W = d.rollW, Lmax = 5.0;
    this.deck(g); this.dome(g); this.jacket(g, { opacity: 0.85 });
    const at = this.sheetAt(-0.6), b = this.onGround(g, at, 1);
    const strip = this.poly([[0, -W / 2], [1, -W / 2], [1, W / 2], [0, W / 2]], this.own(DUCK), 0.0); b.add(strip);
    const roll = new T.Mesh(new T.CylinderGeometry(0.13, 0.13, W, 22), this.own(0xcdb98e)); b.add(roll);
    const tags = this.labels.inputs.map((s, i) => this.tag(g, s, at.clone().add(new T.Vector3(0, 0, 0.9)), 0.16, GOLD));
    const a = this.actor(g, 62);
    const start = this.world(b, V(T, [-Lmax / 2, -W / 2 - 0.3, 0])), end = this.world(b, V(T, [Lmax / 2, -W / 2 - 0.3, 0]));
    return (p, t) => {
      const t0 = this.cueT(0.04), t1 = this.cueT(0.7), k = clamp((t - t0) / Math.max(0.1, t1 - t0)), L = Lmax * k - Lmax / 2;
      strip.scale.x = Math.max(0.004, Lmax * k); strip.position.x = -Lmax / 2;
      roll.position.set(L, 0, 0.13);
      tags[0].visible = p > 0.3;
      a.pose({ at: [start.x, start.y, ground(start.x, start.y)], yaw: this.yawTo(start, end), action: k < 1 ? "walk" : "point", t,
               walk: { from: [start.x, start.y, ground(start.x, start.y)], to: [end.x, end.y, ground(end.x, end.y)], t0, t1 },
               look: k < 1 ? null : [at.x, at.y, 0.2] });
    };
  }

  /** Wet cloth dries to its own colour; the builder pins the edges round, a light even pull, blow by blow. */
  build_dry(g) {
    const T = this.T, d = this.d, W = d.rollW, len = 4.0;
    this.deck(g); this.dome(g); this.jacket(g, { opacity: 0.85 });
    const at = this.sheetAt(), b = this.onGround(g, at, 1);
    const corner = (x, y) => this.world(b, V(T, [x, y, 0.004]));
    const sp = new Spray(T, { corners: [corner(-len / 2, W / 2), corner(len / 2, W / 2), corner(len / 2, -W / 2), corner(-len / 2, -W / 2)],
                              dry: "#e8dcbf", wet: "#9c7a4c", cured: "#e8dcbf" });
    g.add(sp.g);
    const spots = [];
    for (let i = 0; i <= 4; i++) spots.push([-len / 2 + (len * i) / 4, -W / 2 - 0.03]);
    for (let i = 4; i >= 0; i--) spots.push([-len / 2 + (len * i) / 4, W / 2 + 0.03]);
    const pins = spots.map(([x, y]) => {
      const m = new T.Mesh(new T.CylinderGeometry(0.012, 0.004, 0.16, 8), mat(T, 0x8e969f, { metalness: 0.6 }));
      m.rotation.x = Math.PI / 2; b.add(m); return { m, x, y };
    });
    const tags = this.labels.dry.map((s, i) => this.tag(g, s, at.clone().add(new T.Vector3(0, 0, 1.0 - 0.22 * i)), 0.15, [BLUET, GREENT, REDT][i]));
    const a = this.actor(g, 63); a.hold("hammer", this.hammerTool(), 1, [0, 0.02, -0.04]);
    const Q = this.cues({ dry: ["let the cloth dry", 0.25], pin: ["Pin the edges", 0.5], tight: ["never drum-tight", 0.62] });
    return (p, t) => {
      const q = Q();
      sp.pose(1, span(p, 0.08, q.dry + 0.12), null, t, 2);
      const t0 = this.cueT(clamp(q.pin - 0.04)), per = Math.max(0.6, (this.cueT(0.95) - t0) / pins.length);
      let at_ = pins[0];
      pins.forEach((pn, i) => {
        const ti = nextBlow(t0 + per * i);
        drive(pn.m, V(T, [pn.x, pn.y, 0.16]), V(T, [pn.x, pn.y, 0.04]), t, ti, { blows: 3 });
        if (t >= ti - 0.5) at_ = pn;
      });
      tags[0].visible = p > q.dry; tags[1].visible = p > q.pin; tags[2].visible = p > q.tight;
      const w = this.world(b, V(T, [at_.x, at_.y, 0]));
      this.by(a, w, p > q.pin - 0.05 ? "hammer" : "point", t, { back: at_.y < 0 ? 0.42 : -0.42 });
    };
  }

  /** The two sticks: the builder saws one to its mark; the tape runs out beside it to check it once. */
  build_sticks(g) {
    const T = this.T, d = this.d, lab = this.labels.sticks;
    this.deck(g); this.dome(g); this.jacket(g, { opacity: 0.85 });
    const at = this.sheetAt(0.2), b = this.onGround(g, at, 1);
    const long = this.stick(d.long), short = this.stick(d.short, 0xd9b27e);
    long.position.set(0, 0.15, 0.03); short.position.set(-(d.long - d.short) / 2, -0.25, 0.03); b.add(long, short);
    const offcut = new T.Mesh(new T.BoxGeometry(0.06, 0.035, 0.014), mat(T, STICK)); b.add(offcut);
    const tape = new Tape(T, { a: V(T, [-d.long / 2, 0.21, 0.04]), b: V(T, [d.long / 2, 0.21, 0.04]) }); b.add(tape.g);
    const tape2 = new Tape(T, { a: V(T, [-d.long / 2, -0.19, 0.04]), b: V(T, [-d.long / 2 + d.short, -0.19, 0.04]) }); b.add(tape2.g);
    const wl = this.world(b, V(T, [0, 0.15, 0])), ws = this.world(b, V(T, [-(d.long - d.short) / 2, -0.25, 0]));
    const tags = [this.tag(g, lab[0], wl.clone().add(new T.Vector3(0, 0, 0.42)), 0.13, GOLD), this.tag(g, lab[1], ws.clone().add(new T.Vector3(0, 0, 0.25)), 0.13, GREENT),
                  this.tag(g, lab[2], at.clone().add(new T.Vector3(0, 0, 0.85)), 0.13, BLUET)];
    const a = this.actor(g, 64); a.hold("saw", this.handsaw(), 1, [0, 0.04, -0.04]);
    const Q = this.cues({ check: ["Check each against", 0.38], ten: ["read it from the ten-inch", 0.7] });
    return (p, t) => {
      const q = Q(), cut = span(p, 0.06, q.check - 0.04);
      offcut.position.set(d.long / 2 + 0.07, 0.15 - 0.25 * ease(cut), 0.03 + 0.08 * Math.sin(Math.PI * cut)); offcut.visible = cut > 0.02;
      tape.pose(span(p, q.check, q.check + 0.1)); tape2.pose(span(p, q.check + 0.12, q.check + 0.2));
      tags[0].visible = p > q.check + 0.08; tags[1].visible = p > q.check + 0.18; tags[2].visible = p > q.ten;
      const w = this.world(b, V(T, [cut < 1 ? d.long / 2 : 0, 0.15, 0]));
      this.by(a, w, cut > 0 && cut < 1 ? "saw" : "measure", t, { back: -0.3, side: 0.5 });
    };
  }

  /** The whole roll, small: each section line measured from the roll's start, each piece dropping into its section. */
  build_sections(g) {
    const T = this.T, d = this.d, s = 0.19, W = d.rollW, L = d.rollL, lab = this.labels.sections;
    this.deck(g);
    const at = this.E.clone().addScaledVector(this.across, -1.2).addScaledVector(this.facing, 0.9), b = this.onGround(g, at, s);
    b.add(this.poly([[-L / 2, -W / 2], [L / 2, -W / 2], [L / 2, W / 2], [-L / 2, W / 2]], this.own(DUCK), 0));
    const lines = d.sections.map((sec) => { const x = sec.x0 + sec.len - L / 2; return this.line(b, V(T, [x, -W / 2, 0.01]), V(T, [x, W / 2, 0.01]), INKL, 0.03); });
    const pieces = d.roll.map((q) => {
      const grp = new T.Group();
      grp.add(this.poly(q.cut.map(([x, y]) => [x - L / 2, y - W / 2]), this.own(q.section === "crown" ? CAPC : MIDC), 0));
      b.add(grp); return grp;
    });
    const tape = new Tape(T, { a: V(T, [-L / 2, -W / 2 - 0.25, 0.02]), b: V(T, [L / 2, -W / 2 - 0.25, 0.02]), width: 0.12 }); b.add(tape.g);
    tape.box.scale.setScalar(4);
    const tags = lab.map((x, i) => this.tag(g, x, at.clone().add(new T.Vector3(0, 0, 1.25 - 0.24 * i)), 0.17, [GOLD, GREENT, BLUET][i]));
    const a = this.actor(g, 65);
    const n = d.sections.length;
    return (p, t) => {
      const k = span(p, 0.08, 0.85), j = Math.min(n - 1, Math.floor(k * n)), f = k * n - j;
      const xEnd = d.sections[j].x0 + d.sections[j].len;
      tape.pose(clamp((xEnd * Math.min(1, f * 2.2)) / L));
      lines.forEach((m, i) => (m.visible = i < j || (i === j && f > 0.45)));
      pieces.forEach((m, i) => { const kk = i < j ? 1 : i === j ? span(f, 0.5, 0.95) : 0; dropIn(m, V(T, [0, 0, 1.6]), V(T, [0, 0, 0.005]), kk); });
      tags[0].visible = p > 0.15; tags[1].visible = p > 0.4; tags[2].visible = p > 0.6;
      const w = this.world(b, V(T, [xEnd * Math.min(1, f * 2.2) - L / 2, -W / 2 - 0.6, 0]));
      a.pose({ at: [w.x, w.y, ground(w.x, w.y)], yaw: this.yawTo(w, at), action: "measure", t, look: [w.x, w.y, 0] });
    };
  }

  /** Two points from the sheet: along the section, up from the edge, marked; the long stick laid across both. */
  build_first_edge(g) {
    const T = this.T, d = this.d, pc = d.mid, lab = this.labels.first_edge;
    this.deck(g); this.dome(g); this.jacket(g, { opacity: 0.85 });
    const { b, P, len } = this.sheet(g, this.sheetAt(), pc.secLen);
    const [f0, f1] = pc.first, A = pc.net[f0], B = pc.net[f1];
    const run = (q) => [new Tape(T, { a: P([0, 0], 0.01), b: P([q[0], 0], 0.01) }), new Tape(T, { a: P([q[0], 0], 0.012), b: P([q[0], q[1]], 0.012) })];
    const tapes = [run(A), run(B)]; tapes.flat().forEach((tp) => b.add(tp.g));
    const mA = this.mark(b, P(A)), mB = this.mark(b, P(B));
    const st = this.stick(P(A).distanceTo(P(B))); b.add(st);
    st.rotation.z = Math.atan2(B[1] - A[1], B[0] - A[0]);
    const mid = P(A).lerp(P(B), 0.5);
    const tags = lab.map((s, i) => this.tag(g, s, this.world(b, mid).add(new T.Vector3(0, 0, 0.75 - 0.2 * i)), 0.14, [GOLD, GREENT][i]));
    const a = this.actor(g, 66);
    const Q = this.cues({ lay: ["lay the long stick", 0.55] });
    return (p, t) => {
      const q = Q(), ks = [span(p, 0.08, 0.2), span(p, 0.2, 0.3), span(p, 0.32, 0.44), span(p, 0.44, 0.54)];
      tapes[0][0].pose(ks[0]); tapes[0][1].pose(ks[1]); tapes[1][0].pose(ks[2]); tapes[1][1].pose(ks[3]);
      tapes[0].forEach((tp) => (tp.g.visible = p > 0.08 && p < 0.33)); tapes[1].forEach((tp) => (tp.g.visible = p > 0.32 && p < q.lay));
      mA.visible = ks[1] >= 1; mB.visible = ks[3] >= 1;
      dropIn(st, mid.clone().setZ(0.5), mid.clone().setZ(0.02), span(p, q.lay, q.lay + 0.08));
      tags[0].visible = p > 0.3; tags[1].visible = p > q.lay + 0.05;
      const pt = p < 0.32 ? (ks[1] > 0 ? P([A[0], A[1] * ks[1]]) : P([A[0] * ks[0], 0])) : p < q.lay ? (ks[3] > 0 ? P([B[0], B[1] * ks[3]]) : P([B[0] * ks[2], 0])) : mid;
      this.by(a, this.world(b, pt), "measure", t);
    };
  }

  /** Centre first: the long arcs give the middle triangle's bottom, the short arcs the two corners; the wrong crossing shown and refused. */
  build_swing(g) {
    const T = this.T, d = this.d, pc = d.mid, lab = this.labels.swing;
    this.deck(g); this.dome(g); this.jacket(g, { opacity: 0.85 });
    const { b, P } = this.sheet(g, this.sheetAt(), pc.secLen);
    const run = this.marker(b, P, pc);
    // the other crossing of the first corner a check runs to
    const k = pc.wrong[0] ? (pc.wrong[0][0] === pc.wrong[0][1] ? pc.wrong[0][0] : (pc.then.find(([kk]) => kk === pc.wrong[0][0] || kk === pc.wrong[0][1]) || pc.then[1])[0]) : pc.then[1][0];
    const arcs = pc.then.find(([kk]) => kk === k)[1];
    const W = P(pc.wrongAt), wrongMark = this.mark(b, W, RED, 0.026);
    const wrongLines = arcs.map(([h]) => this.line(b, P(pc.net[h]), W, RED, 0.006));
    const tags = lab.map((s, i) => this.tag(g, s, this.world(b, P([pc.secLen / 2, d.rollW])).add(new T.Vector3(0, 0, 0.7 - 0.2 * i)), 0.14, [GOLD, GREENT, REDT][i]));
    const a = this.actor(g, 67);
    const Q = this.cues({ short: ["Now the short stick", 0.4], twice: ["Two arcs always cross twice", 0.78] });
    return (p, t) => {
      const q = Q(), r = run(span(p, 0.02, q.twice - 0.02));
      const wr = p > q.twice && p < q.twice + 0.16, blink = 0.5 + 0.5 * Math.sin(t * 6);
      wrongMark.visible = wr; wrongLines.forEach((m) => (m.visible = wr));
      glow([wrongMark, ...wrongLines], [blink, blink, blink], [1, 0.25, 0.2]);
      tags[0].visible = p > 0.18; tags[1].visible = p > q.short; tags[2].visible = wr;
      this.by(a, this.world(b, wr ? W : r.at), "measure", t);
    };
  }

  /** The bottom: a tape corner to corner, straight; the middle corner standing off it. */
  build_bottom(g) {
    const T = this.T, d = this.d, pc = d.mid, lab = this.labels.bottom;
    this.deck(g); this.dome(g); this.jacket(g, { opacity: 0.85 });
    const { b, P } = this.sheet(g, this.sheetAt(), pc.secLen);
    this.marker(b, P, pc)(1);
    const span_ = pc.checks.reduce((m, c) => (c[2] > m[2] ? c : m)), [i, j] = span_;
    const bend = pc.bends.find((x) => x[0] === i && x[1] === j) || pc.bends[0];
    const A = P(pc.net[i], 0.012), B = P(pc.net[j], 0.012), K = P(pc.net[bend[2]], 0.012);
    const u = B.clone().sub(A).normalize(), foot = A.clone().addScaledVector(u, K.clone().sub(A).dot(u));
    const tape = new Tape(T, { a: A, b: B }); b.add(tape.g);
    const off = this.line(b, K, foot, RED, 0.012);
    const hub = this.mark(b, K, RED, 0.03);
    const tags = lab.map((s, n) => this.tag(g, s, this.world(b, foot).add(new T.Vector3(0, 0, 0.75 - 0.2 * n)), 0.14, [GOLD, REDT, GREENT][n]));
    const a = this.actor(g, 68);
    const Q = this.cues({ run: ["Run a tape", 0.3], stands: ["stands", 0.55], closes: ["nothing closes", 0.75] });
    return (p, t) => {
      const q = Q(); tape.pose(span(p, q.run, q.run + 0.12));
      off.visible = hub.visible = p > q.stands;
      glow([off, hub], [0.5 + 0.5 * Math.sin(t * 5), 0.5 + 0.5 * Math.sin(t * 5)], [1, 0.3, 0.2]);
      tags[0].visible = p > q.run + 0.1; tags[1].visible = p > q.run + 0.14; tags[2].visible = p > q.stands;
      this.by(a, this.world(b, p < q.stands ? A.clone().lerp(B, span(p, q.run, q.run + 0.12)) : K), p < q.stands ? "measure" : "point", t);
    };
  }

  /** Cap piece A: the same rule, the hub where two short arcs cross. */
  build_cap(g) {
    const T = this.T, d = this.d, pc = d.capA, lab = this.labels.cap;
    this.deck(g); this.dome(g); this.jacket(g, { opacity: 0.85 });
    const { b, P } = this.sheet(g, this.sheetAt(), pc.secLen);
    const run = this.marker(b, P, pc);
    const tags = lab.map((s, i) => this.tag(g, s, this.world(b, P([pc.secLen / 2, d.rollW])).add(new T.Vector3(0, 0, 0.7 - 0.2 * i)), 0.14, [GOLD, GREENT][i]));
    const a = this.actor(g, 69);
    const Q = this.cues({ hub: ["The hub where", 0.4], rim: ["Then each rim point", 0.6] });
    return (p, t) => {
      const q = Q(), r = run(span(p, 0.12, 0.92));
      tags[0].visible = p > 0.15; tags[1].visible = p > q.rim;
      this.by(a, this.world(b, r.at), "measure", t);
    };
  }

  /** Cap A's cut line: the tabs, the downhill ones short; beside it what the others carry. */
  build_short_lap(g) {
    const T = this.T, d = this.d, pc = d.capA, lab = this.labels.short_lap;
    this.deck(g); this.dome(g); this.jacket(g, { opacity: 0.85 });
    const { b, P } = this.sheet(g, this.sheetAt(), pc.secLen);
    const tab = this.poly(pc.cut.map(([x, y]) => [x - pc.secLen / 2, y - d.rollW / 2]), this.own(TABC), 0.003); b.add(tab);
    const net = this.poly(pc.net.map(([x, y]) => [x - pc.secLen / 2, y - d.rollW / 2]), this.own(CAPC), 0.005); b.add(net);
    this.marker(b, P, pc)(1);
    const cut = pc.cut.map((q) => P(q, 0.01)), outline = cut.map((q, i) => this.line(b, q, cut[(i + 1) % cut.length], RED, 0.008));
    const low = [];
    pc.net.forEach((q, i) => { if (pc.tab[i] > 1.01) low.push(this.line(b, P(q, 0.012), P(pc.net[(i + 1) % pc.net.length], 0.012), RED, 0.016)); });
    const tags = lab.map((s, i) => this.tag(g, s, this.world(b, P([pc.secLen / 2, d.rollW])).add(new T.Vector3(0, 0, 0.7 - 0.2 * i)), 0.15, [REDT, INK][i]));
    const a = this.actor(g, 70);
    const Q = this.cues({ tab: ["Its downhill tab", 0.3], short: ["laps the middle ring short", 0.55] });
    return (p, t) => {
      const q = Q(), w = 0.5 + 0.5 * Math.sin(t * 4);
      outline.forEach((m) => (m.visible = p > 0.06));
      glow([tab], [p > q.tab ? 0.3 + 0.3 * w : 0], [0.4, 0.7, 1]);
      low.forEach((m) => (m.visible = p > q.short)); glow(low, low.map(() => w), [1, 0.3, 0.2]);
      tags[0].visible = p > q.tab; tags[1].visible = p > q.tab + 0.08;
      this.by(a, this.world(b, P(pc.net[0])), "point", t, { back: -0.7 });
    };
  }

  /** The checks: a tape across each diagonal, its reading up; then a corner from the wrong crossing, and the check that catches it. */
  build_check(g) {
    const T = this.T, d = this.d, pc = d.mid, lab = this.labels.check;
    this.deck(g); this.dome(g); this.jacket(g, { opacity: 0.85 });
    const { b, P } = this.sheet(g, this.sheetAt(), pc.secLen);
    this.marker(b, P, pc)(1);
    const tapes = pc.checks.map(([i, j, L, s]) => {
      const tp = new Tape(T, { a: P(pc.net[i], 0.014), b: P(pc.net[j], 0.014) }); b.add(tp.g);
      const tag = this.tag(g, `${s} IN`, this.world(b, P(pc.net[j])).add(new T.Vector3(0, 0, 0.35)), 0.13, GREENT);
      const ok = this.mark(b, P(pc.net[j], 0.02), GREEN, 0.03);
      return { tp, tag, ok, i, j };
    });
    // the wrong crossing: the corner a check runs to, taken from the other crossing of its arcs
    const [wi, wj, , , ws] = pc.wrong.reduce((m, w) => (Math.abs(w[3] - w[2]) > Math.abs(m[3] - m[2]) ? w : m));
    const moved = pc.then.some(([kk]) => kk === wi) ? wi : wj, other = moved === wi ? wj : wi;
    const Wm = this.mark(b, P(pc.wrongAt, 0.02), RED, 0.03);
    const wt = new Tape(T, { a: P(pc.net[other], 0.016), b: P(pc.wrongAt, 0.016), color: 0xff8a75 }); b.add(wt.g);
    const wtag = this.tag(g, `${ws} IN`, this.world(b, P(pc.wrongAt)).add(new T.Vector3(0, 0, 0.35)), 0.13, REDT);
    const tags = lab.map((s, i) => this.tag(g, s, this.world(b, P([pc.secLen / 2, d.rollW])).add(new T.Vector3(0, 0, 0.75 - 0.2 * i)), 0.14, [GREENT, GOLD, REDT][i]));
    const a = this.actor(g, 71);
    const Q = this.cues({ diag: ["Then the check diagonals", 0.22], good: ["Within", 0.5], wrong: ["Take a corner from the wrong", 0.6], little: ["A check off by a little", 0.78] });
    return (p, t) => {
      const q = Q(), n = tapes.length;
      let at = P(pc.net[0]);
      tapes.forEach((x, k) => {
        const k0 = q.diag + (k * (q.wrong - q.diag - 0.04)) / n, kk = span(p, k0, k0 + (q.wrong - q.diag - 0.04) / n * 0.7);
        const e = x.tp.pose(kk); x.tp.g.visible = kk > 0 && p < q.wrong;
        x.tag.visible = x.ok.visible = kk >= 1 && p < q.wrong;
        if (kk > 0 && kk < 1) at = e;
      });
      const wr = p > q.wrong && p < q.little, kw = span(p, q.wrong + 0.02, q.wrong + 0.08);
      Wm.visible = wr; wt.pose(kw); wt.g.visible = wr; wtag.visible = wr && kw >= 1;
      glow([Wm], [wr ? 0.5 + 0.5 * Math.sin(t * 6) : 0], [1, 0.25, 0.2]);
      tags[0].visible = p > q.good; tags[1].visible = p > q.good + 0.03; tags[2].visible = wr;
      if (wr) at = P(pc.wrongAt);
      this.by(a, this.world(b, at), "measure", t);
    };
  }

  /** The frame on the hill: the tape hub to hub on a long strut and a short one. */
  build_frame(g) {
    const T = this.T, lab = this.labels.frame;
    this.deck(g); this.dome(g);
    const near = this.edges.map(([i, j], n) => ({ i, j, n, L: this.dv[i].distanceTo(this.dv[j]),
      z: Math.max(this.dv[i].z, this.dv[j].z), f: this.dv[i].clone().add(this.dv[j]).multiplyScalar(0.5).sub(this.C).dot(this.facing) }))
      .filter((e) => e.z < this.baseZ + 1.4).sort((x, y) => y.f - x.f);
    const Lmax = Math.max(...near.map((e) => e.L));
    const longE = near.find((e) => e.L > Lmax - 0.02), shortE = near.find((e) => e.L < Lmax - 0.05);
    const X = new T.Vector3(1, 0, 0);
    const tapes = [longE, shortE].map((e) => { const tp = new Tape(T, { a: this.dv[e.i], b: this.dv[e.j] }); g.add(tp.g); return tp; });
    const run3 = (tp, k) => {                         // the tape along a strut in 3-D, hub to hub
      const end = tp.pose(k), a = tp.a, dir = end.clone().sub(a);
      tp.blade.position.copy(a).lerp(end, 0.5); tp.blade.scale.x = Math.max(1e-3, dir.length());
      if (dir.length() > 1e-4) { tp.blade.quaternion.setFromUnitVectors(X, dir.clone().normalize()); tp.box.quaternion.copy(tp.blade.quaternion); tp.hook.quaternion.copy(tp.blade.quaternion); }
      tp.box.position.copy(end); return end;
    };
    const tags = lab.map((s, i) => this.tag(g, s, this.C.clone().addScaledVector(this.facing, this.R + 0.6).add(new T.Vector3(0, 0, 2.6 - 0.24 * i)), 0.17, [GOLD, GREENT][i]));
    const a = this.actor(g, 72);
    const Q = this.cues({ run: ["Run the tape", 0.35], make: ["make the sticks", 0.75] });
    return (p, t) => {
      const q = Q(), k1 = span(p, q.run, q.run + 0.12), k2 = span(p, q.run + 0.16, q.run + 0.28);
      const e1 = run3(tapes[0], k1), e2 = run3(tapes[1], k2);
      tags[0].visible = p > 0.1; tags[1].visible = p > q.run;
      const w = k2 > 0 ? e2 : e1, s = w.clone().addScaledVector(this.facing, 0.55);
      a.pose({ at: [s.x, s.y, ground(s.x, s.y)], yaw: this.yawTo(s, w), action: "measure", t, look: [w.x, w.y, w.z] });
    };
  }

  /** The cut line drawn round the tabs; the piece lifted and carried onto the next section, traced there. */
  build_cut(g) {
    const T = this.T, d = this.d, pc = d.mid, lab = this.labels.cut, s = 0.62;
    this.deck(g);
    const at0 = this.sheetAt(-0.4).addScaledVector(this.across, -pc.secLen * s / 2), at1 = at0.clone().addScaledVector(this.across, pc.secLen * s);
    const A = this.sheet(g, at0, pc.secLen, { scale: s }), B = this.sheet(g, at1, pc.secLen, { scale: s });
    this.marker(A.b, A.P, pc)(1);
    const cut = pc.cut.map((q) => A.P(q, 0.012)), per = [];
    let tot = 0; cut.forEach((q, i) => { const l = q.distanceTo(cut[(i + 1) % cut.length]); per.push(l); tot += l; });
    const cutLines = cut.map((q, i) => this.line(A.b, q, cut[(i + 1) % cut.length], RED, 0.012));
    const piece = new T.Group();
    piece.add(this.poly(pc.cut.map(([x, y]) => [x - pc.secLen / 2, y - d.rollW / 2]), this.own(MIDC), 0.0));
    piece.add(...pc.net.map((q, i) => this.struts([[A.P(q, 0.004), A.P(pc.net[(i + 1) % pc.net.length], 0.004), INKL]], 0.007)));
    A.b.add(piece);
    const shift = new T.Vector3(pc.secLen, 0, 0);
    const traced = cut.map((q, i) => this.line(A.b, q.clone().add(shift), cut[(i + 1) % cut.length].clone().add(shift), INKL, 0.01));
    const tags = lab.map((x, i) => this.tag(g, x, at0.clone().lerp(at1, 0.5).add(new T.Vector3(0, 0, 1.0 - 0.22 * i)), 0.15, [BLUET, GOLD, GREENT][i]));
    const a = this.actor(g, 73);
    const Q = this.cues({ cut: ["Cut on the outer line", 0.42], pat: ["is the pattern", 0.6], trace: ["trace round it", 0.8] });
    return (p, t) => {
      const q = Q(), k = span(p, 0.08, q.cut);
      let acc = 0; cutLines.forEach((m, i) => { m.visible = k * tot > acc; acc += per[i]; });
      piece.visible = p > q.cut;
      const lift = span(p, q.pat, q.pat + 0.06), carry = span(p, q.pat + 0.06, q.trace - 0.04), down = span(p, q.trace - 0.04, q.trace);
      piece.position.copy(shift.clone().multiplyScalar(ease(carry))); piece.position.z = 0.6 * lift * (1 - down);
      traced.forEach((m, i) => (m.visible = p > q.trace && (p - q.trace) / 0.15 * traced.length > i));
      tags[0].visible = p > 0.1; tags[1].visible = p > 0.2; tags[2].visible = p > q.pat;
      const c = this.world(A.b, V(T, [pc.secLen * (ease(carry) - 0.05), -d.rollW / 2 - 0.4, 0]));
      const w = this.world(A.b, p < q.cut ? cut[Math.min(cut.length - 1, Math.floor(k * cut.length))] : V(T, [pc.secLen * ease(carry), 0, 0]));
      a.pose({ at: [c.x, c.y, ground(c.x, c.y)], yaw: this.yawTo(c, w), action: p > q.pat && p < q.trace ? "lift" : "measure", t, look: [w.x, w.y, 0] });
    };
  }

  /** The challenge: the dome in its jacket, the whole roll at its feet, every piece lit in turn. */
  build_challenge(g) {
    const T = this.T, d = this.d, s = 0.19, W = d.rollW, L = d.rollL, lab = this.labels.challenge;
    this.deck(g); this.dome(g); const secs = this.jacket(g);
    const at = this.E.clone().addScaledVector(this.across, -1.2).addScaledVector(this.facing, 0.9), b = this.onGround(g, at, s);
    b.add(this.poly([[-L / 2, -W / 2], [L / 2, -W / 2], [L / 2, W / 2], [-L / 2, W / 2]], this.own(DUCK), 0));
    const pieces = d.roll.map((q) => { const m = this.poly(q.cut.map(([x, y]) => [x - L / 2, y - W / 2]), this.own(q.section === "crown" ? CAPC : MIDC), 0.002); b.add(m); return m; });
    const tags = lab.map((x, i) => this.tag(g, x, this.C.clone().add(new T.Vector3(-1.4 + 1.4 * i, -3.4, 3.4)), 0.24, i === 2 ? GOLD : INK));
    const a = this.actor(g, 74);
    return (p, t) => {
      glow(pieces, pieces.map((_, i) => Math.max(0, Math.sin((t * 1.6 - i * 0.5)) * 0.8)), [1, 0.85, 0.4]);
      secs.forEach((sg, i) => glow(sg.userData.meshes, sg.userData.meshes.map(() => 0.15 + 0.1 * Math.sin(t * 2 + i)), [1, 0.8, 0.4]));
      tags.forEach((x, i) => (x.visible = p > 0.55 + 0.1 * i));
      a.pose({ at: [0.6, -4.3, 0], yaw: 200, action: p > 0.6 ? "cheer" : "point", t, look: [0, 0, 2] });
    };
  }

  frame(stage) {
    const T = this.T, F = FRAMES[stage] || FRAMES.default;
    const tg = typeof F.target === "function" ? F.target(this) : V(T, F.target);
    const half = this.orient === "phone" ? (F.halfPhone ?? F.half * 0.7) : F.half;
    const dir = typeof F.dir === "function" ? F.dir(this) : V(T, F.dir || [0.35, -0.9, 0.34]);
    return { target: tg, dist: F.dist, half, dir: dir.normalize(), drift: 0 };
  }
}

// ------------------------------------------------------------------ where each look's camera stands

const SHEET = (s) => s.sheetAt().setZ(0.25);
const DOWN = [0.3, -0.72, 0.95];
const FRAMES = {
  default: { target: [0, 0, 1.7], dist: 10.5, half: 3.6 },
  degree: { target: (s) => s.sheetAt().addScaledVector(s.across, -2.0 + 0.6 + s.d.long).addScaledVector(s.facing, 0.92 - 0.45).setZ(0.1),
            dist: 3.6, half: 1.0, halfPhone: 0.7, dir: [0.22, -0.6, 1.0] },
  inputs: { target: (s) => s.sheetAt(-0.6).setZ(0.5), dist: 8.0, half: 3.2, halfPhone: 2.0, dir: [0.3, -0.85, 0.5] },
  dry: { target: SHEET, dist: 6.5, half: 2.4, halfPhone: 1.6, dir: DOWN },
  sticks: { target: (s) => s.sheetAt(0.2).setZ(0.3), dist: 4.5, half: 1.3, halfPhone: 1.0, dir: [0.3, -0.75, 0.75] },
  sections: { target: (s) => s.E.clone().addScaledVector(s.across, -1.2).addScaledVector(s.facing, 0.9).setZ(0.4), dist: 8.5, half: 3.0, halfPhone: 1.8, dir: [0.25, -0.7, 0.9] },
  first_edge: { target: SHEET, dist: 6.5, half: 2.3, halfPhone: 1.5, dir: DOWN },
  swing: { target: SHEET, dist: 6.5, half: 2.3, halfPhone: 1.5, dir: DOWN },
  bottom: { target: SHEET, dist: 6.5, half: 2.3, halfPhone: 1.5, dir: DOWN },
  cap: { target: SHEET, dist: 6.5, half: 2.3, halfPhone: 1.5, dir: DOWN },
  short_lap: { target: SHEET, dist: 6.5, half: 2.3, halfPhone: 1.5, dir: DOWN },
  check: { target: SHEET, dist: 6.5, half: 2.3, halfPhone: 1.5, dir: DOWN },
  frame: { target: (s) => s.C.clone().addScaledVector(s.facing, s.R * 0.8).setZ(1.3), dist: 8.0, half: 2.8, dir: [0.35, -0.9, 0.3] },
  cut: { target: (s) => s.sheetAt(-0.4).setZ(0.3), dist: 8.0, half: 3.0, halfPhone: 1.8, dir: DOWN },
  challenge: { target: [0.6, -1.6, 1.6], dist: 13.0, half: 4.6, dir: [0.2, -0.95, 0.3] },
};
