// One Roll, One Door, One Ring: the owner's skin and foundation in the Cabin World (web engine).
//
// Every place comes from two_v_demo.cabin_world.landmarks() and every figure from the lesson's own
// table (two_v_demo/lesson_cloth_ground.py: web_stage()), so this file holds pictures, not numbers.
// It extends the Cabin World stage of A Thousand Ways (stage_thousand.js) -- its deck, dome, skin,
// boards, actor and lift rig -- and every chapter has a subject in motion from the cast and the
// process library (motion.js), because the film charter asks for it.
//
// Units: metres, z up.

import { Stage as Thousand, ground } from "/static/stage_thousand.js";
import { Spray, Rain, Flow, dropIn, rise, glow, drive, nextBlow, clamp, ease, span, outBack, mat, sprayer } from "/static/motion.js";

const WOOD = 0xc89a64, WOOD_DARK = 0x9b6f42, DUCK = 0xd8c7a1, DUCK_DARK = 0xb99b6a, PUSH = 0x4f9dff, PULL = 0xffa13d;
const STONE = 0x7d7f83, STEEL = 0x8e969f, BEAD = 0xeef3f6;
const INK = "#fff7e8", GOLD = "#ffd27a", REDT = "#ff8a75", GREENT = "#8ff0b5", BLUET = "#9fd0ff";
const V = (T, a) => new T.Vector3(...a);

export class Stage extends Thousand {
  constructor(T, scene, data) {
    super(T, scene, data);
    this.doorSet = new Set(data.door.faces);
    this.goneSet = new Set(data.door.gone);
  }

  // ---------------------------------------------------------------- helpers
  /** Own material, so a glow on one part does not light every part of the same colour. */
  own(color, opts = {}) { return new this.T.MeshStandardMaterial({ color, roughness: 0.85, metalness: 0.02, side: this.T.DoubleSide, ...opts }); }
  /** One flat triangle mesh. */
  triMesh(a, b, c, material) {
    const T = this.T, geo = new T.BufferGeometry();
    geo.setAttribute("position", new T.Float32BufferAttribute([...a.toArray(), ...b.toArray(), ...c.toArray()], 3));
    geo.computeVertexNormals();
    const m = new T.Mesh(geo, material); m.castShadow = true; m.receiveShadow = true; return m;
  }
  /** A flat polygon (local x, y) lying in its parent's xy plane at height z. */
  poly(pts, material, z = 0) {
    const T = this.T, sh = new T.Shape();
    pts.forEach(([x, y], i) => (i ? sh.lineTo(x, y) : sh.moveTo(x, y)));
    const m = new T.Mesh(new T.ShapeGeometry(sh), material); m.position.z = z; m.receiveShadow = true; return m;
  }
  /** The cloth: one panel per covered face, standing just outside the frame. */
  panels(g, { skipDoor = true, lift = 1.03, color = DUCK } = {}) {
    const C = this.C, out = [];
    this.faces.forEach((f, i) => {
      if (skipDoor && this.doorSet.has(i)) return;
      const p = f.map((k) => this.dv[k].clone().sub(C).multiplyScalar(lift).add(C));
      const m = this.triMesh(p[0], p[1], p[2], this.own(color, { transparent: true, opacity: 0.93 }));
      m.userData.face = i; g.add(m); out.push(m);
    });
    return out;
  }
  /** The door's opening: its rim edges and the direction it faces. */
  doorRim() {
    const count = new Map();
    for (const i of this.doorSet) {
      const f = this.faces[i];
      for (const [a, b] of [[f[0], f[1]], [f[1], f[2]], [f[2], f[0]]]) {
        const k = a < b ? `${a}-${b}` : `${b}-${a}`; count.set(k, (count.get(k) || 0) + 1);
      }
    }
    const rim = [...count].filter(([, n]) => n === 1).map(([k]) => k.split("-").map(Number));
    const mid = new this.T.Vector3();
    for (const i of this.doorSet) for (const k of this.faces[i]) mid.add(this.dv[k]);
    mid.multiplyScalar(1 / (this.doorSet.size * 3));
    const out = mid.clone().sub(this.C).setZ(0).normalize();
    return { rim, mid, out };
  }
  /** A wedge prism lying along local x: point down (or up), the arc the other way, scaled. */
  bar(len, { up = false, scale = 1, color = WOOD, material = null } = {}) {
    const T = this.T, sh = new T.Shape(), o = this.d.wedge;
    o.forEach(([y, z], i) => (i ? sh.lineTo(y * scale, z * scale) : sh.moveTo(y * scale, z * scale)));
    const geo = new T.ExtrudeGeometry(sh, { depth: len, bevelEnabled: false });
    // shape plane (x across, y out) -> world (y across, z out); extrusion -> +x
    geo.applyMatrix4(new T.Matrix4().makeBasis(new T.Vector3(0, 1, 0), new T.Vector3(0, 0, 1), new T.Vector3(1, 0, 0)));
    geo.translate(-len / 2, 0, 0);
    const m = new T.Mesh(geo, material || this.own(color));
    m.castShadow = true; m.receiveShadow = true;
    if (up) { m.rotation.x = Math.PI; m.position.z = 0; }
    const grp = new T.Group(); grp.add(m);
    // point-up bars stand on their arc: lift so the arc's lowest point is at z = 0
    const r = Math.max(...o.map(([y, z]) => Math.hypot(y, z))) * scale;
    m.position.z = up ? r : 0;
    grp.userData.r = r;
    return grp;
  }
  /** A cloth quad standing on a frame, leaning back, as A Thousand Ways' skin look draws it. */
  clothStand(g, at, w = 1.6, h = 1.15, colors = {}) {
    const T = this.T, u = this.across.clone().multiplyScalar(w), lean = new T.Vector3(0, 0, h).addScaledVector(this.facing, -h * 0.45);
    const p0 = at.clone().addScaledVector(u, -0.5).add(lean), p1 = p0.clone().add(u), p3 = at.clone().addScaledVector(u, -0.5), p2 = p3.clone().add(u);
    const sp = new Spray(T, { corners: [p0, p1, p2, p3], ...colors }); g.add(sp.g);
    g.add(this.struts([[p0, p1], [p1, p2], [p2, p3], [p3, p0]].map(([a, b]) => [a, b, WOOD_DARK]), 0.022));
    return { sp, p0, p1, p2, p3, u };
  }
  /** Progress at which each phrase is said, recomputed when the chapter (or teaser beat) changes. */
  cues(spec) {
    let key = null; const val = {};
    return () => {
      const c = this.chapter, k = c ? `${c.start}|${c.duration}|${c.slug}` : "none";
      if (k !== key) { key = k; for (const [n, [ph, fb]] of Object.entries(spec)) val[n] = this.pSaid(ph, fb); }
      return val;
    };
  }
  yawTo(from, to) { return Math.atan2(-(to.x - from.x), to.y - from.y) * 180 / Math.PI; }

  // ---------------------------------------------------------------- framing
  frame(stage) {
    const T = this.T, F = FRAMES[stage] || FRAMES.default;
    const tg = typeof F.target === "function" ? F.target(this) : V(T, F.target);
    const half = this.orient === "phone" ? (F.halfPhone ?? F.half * 0.7) : F.half;
    const dir = typeof F.dir === "function" ? F.dir(this) : V(T, F.dir || [0.35, -0.9, 0.34]);
    return { target: tg, dist: F.dist, half, dir: dir.normalize(), drift: 0 };
  }

  // ================================================================ the looks
  /** The roll unrolls on the ground and the builder pulls it out; then the dome takes its skin, the door left open. */
  build_roll(g) {
    const T = this.T, lab = this.labels.roll, rd = this.d.roll;
    this.deck(g); this.dome(g);
    const skin = this.panels(g);
    const W = rd.w, Lmax = 5.4;
    const start = this.E.clone().addScaledVector(this.across, -3.9).addScaledVector(this.facing, 0.4);
    const dirx = this.across.clone(), diry = this.facing.clone().multiplyScalar(-1);
    // the strip, a grid draped on the hill, revealed as it unrolls
    const nx = 54, geo = new T.PlaneGeometry(1, 1, nx, 2), pos = geo.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      const u = pos.getX(i) + 0.5, v = pos.getY(i) + 0.5;
      const p = start.clone().addScaledVector(dirx, u * Lmax).addScaledVector(diry, v * W);
      pos.setXYZ(i, p.x, p.y, ground(p.x, p.y) + 0.025);
    }
    geo.computeVertexNormals();
    const strip = new T.Mesh(geo, this.own(DUCK)); strip.receiveShadow = true; g.add(strip);
    // its cut lines: straight across at every rectangle, corners to the far middle
    const segs = [];
    let x = 0, r = 0;
    for (const run of rd.rects) for (let k = 0; k < run.n && x < Lmax; k++, r++) {
      const a = x, b = Math.min(Lmax, x + run.h), base = r % 2 ? b : a, tip = r % 2 ? a : b;
      const P = (u, v) => { const q = start.clone().addScaledVector(dirx, u).addScaledVector(diry, v); return q.setZ(ground(q.x, q.y) + 0.035); };
      if (x + run.h <= Lmax) {
        segs.push({ at: b, seg: [P(b, 0), P(b, W), 0x3b2f1e] });
        segs.push({ at: tip, seg: [P(base, 0), P(tip, W / 2), 0x3b2f1e] }, { at: tip, seg: [P(base, W), P(tip, W / 2), 0x3b2f1e] });
      }
      x += run.h;
    }
    const lines = segs.map(({ at, seg }) => { const m = this.struts([seg], 0.008); g.add(m); return { at, m }; });
    const roll = new T.Mesh(new T.CylinderGeometry(0.14, 0.14, W, 20), this.own(DUCK_DARK)); g.add(roll);
    const tags = lab.map((s, i) => this.tag(g, s, this.C.clone().add(new T.Vector3(-1.5 + 1.0 * (i % 2) * 2.0, -2.6, 3.9 - 0.42 * i)), 0.24,
      [INK, INK, REDT, GREENT][i]));
    const rim = this.doorRim();
    const rimStruts = this.struts(rim.rim.map(([a, b]) => [this.dv[a], this.dv[b], 0xffd27a]), 0.06); g.add(rimStruts);
    const a = this.actor(g, 21);
    const Q = this.cues({ short: ["comes up", 0.45], door: ["leave one hexagon", 0.7] });
    return (p, t) => {
      const { short: pShort, door: pDoor } = Q();
      const k = span(p, 0.04, pShort), L = Math.max(0.02, Lmax * k);
      // the strip is drawn out to the length unrolled so far, draped on the hill
      const along = new T.Vector3();
      for (let i = 0; i < pos.count; i++) {
        const u = (i % (nx + 1)) / nx, v = Math.floor(i / (nx + 1)) / 2;
        along.copy(start).addScaledVector(dirx, u * L).addScaledVector(diry, (1 - v) * W);
        pos.setXYZ(i, along.x, along.y, ground(along.x, along.y) + 0.025);
      }
      pos.needsUpdate = true; geo.computeVertexNormals();
      lines.forEach(({ at, m }) => (m.visible = at <= L + 1e-6));
      const end = start.clone().addScaledVector(dirx, L).addScaledVector(diry, W / 2);
      roll.position.copy(end).setZ(ground(end.x, end.y) + 0.14); roll.rotation.z = Math.atan2(diry.y, diry.x) - Math.PI / 2;
      const show = span(p, pShort + 0.05, pDoor - 0.02);
      skin.forEach((m, i) => (m.visible = show * skin.length > i));
      rimStruts.visible = p > pDoor - 0.04;
      glow([rimStruts], [0.6 + 0.4 * Math.sin(t * 4)], [1, 0.8, 0.3]);
      tags[0].visible = p > 0.08; tags[1].visible = p > 0.2; tags[2].visible = p > pShort; tags[3].visible = p > pDoor;
      const at = end.clone().addScaledVector(dirx, 0.5);
      a.pose({ at: [at.x, at.y, ground(at.x, at.y)], yaw: this.yawTo(start, end) , action: k < 1 ? "walk" : "point", t,
               walk: k < 1 ? { from: [at.x - dirx.x * 0.4, at.y - dirx.y * 0.4], to: [at.x, at.y], t0: t - 0.5, t1: t + 0.5 } : null,
               look: k < 1 ? null : [0, 0, 2.2] });
    };
  }

  /** The receipts, a bar each, built as they are read out. */
  build_receipts(g) {
    const T = this.T, cmp = this.d.compare, lab = this.labels.receipts;
    this.deck(g); this.dome(g);
    const b = this.board(g, this.E.clone().setZ(0));
    const top = Math.max(...cmp.values), colors = [0xe8742a, STEEL, DUCK, 0x7fb6d8];
    const cues = ["saw gas", "of hardware", "for the cloth", "for naphtha"];
    const bars = cmp.values.map((v, i) => {
      const x = (i - 1.5) * 0.72, h = 2.2 * v / top;
      const m = new T.Mesh(new T.BoxGeometry(0.5, 0.5, 1), this.own(colors[i])); m.position.set(x, 0, 0.5); b.add(m);
      const tg = this.tag(b, cmp.labels[i], new T.Vector3(x, -0.45, h + 0.28 + 0.2 * (i % 2)), 0.15, GOLD);
      return { m, h, tg, i };
    });
    const total = this.tag(b, lab[0], new T.Vector3(0, -0.4, 2.95), 0.26, GREENT);
    const Q = this.cues(Object.fromEntries([...cues.map((c, i) => [i, [c, 0.15 + 0.15 * i]]), ["total", ["that is", 0.7]]]));
    const a = this.actor(g, 22);
    return (p, t) => {
      const q = Q(), pTotal = q.total;
      bars.forEach((b_) => (b_.at = q[b_.i]));
      bars.forEach((q) => { const k = outBack(span(p, q.at, q.at + 0.08)); q.m.scale.set(1, 1, Math.max(1e-3, q.h * k)); q.m.position.z = q.h * k / 2; q.m.visible = k > 0.001; q.tg.visible = k > 0.9; });
      bars.forEach((q) => glow([q.m], [p > q.at && p < q.at + 0.12 ? 1 : 0]));
      total.visible = p > pTotal;
      a.pose({ at: [this.E.x - 1.9, this.E.y + 0.6, 0], yaw: -110, action: p < pTotal ? "measure" : "point", t, look: [this.E.x, this.E.y, 1.0] });
    };
  }

  /** One rectangle of cloth on the ground: the long strut laid across it, the cuts, the whole face lifted, the halves joined. */
  build_width(g) {
    const T = this.T, lab = this.labels.width, W = this.d.roll.w, h = this.d.roll.rects[0].h, gap = 0.35;
    this.deck(g); this.dome(g, { scale: 1 });
    const at = this.E.clone().addScaledVector(this.across, -0.6);
    const b = new T.Group(); b.position.copy(at).setZ(ground(at.x, at.y) + 0.03); b.rotation.z = Math.atan2(this.across.y, this.across.x); g.add(b);
    const x0 = -(2 * h + gap) / 2, y0 = -W / 2;
    const L = (x, y) => [x0 + x, y0 + y];
    const cloth = this.own(DUCK), half = this.own(0xe6cf9d), dark = this.own(DUCK_DARK);
    const whole = this.poly([L(0, 0), L(0, W), L(h, W / 2)], cloth, 0.004); b.add(whole);
    // each half pivots on its right-angle corner: 180 degrees round, carried to the base's middle
    const halves = [[[0, W], [h, W], [h, W / 2]], [[0, 0], [h, 0], [h, W / 2]]].map((pts) => {
      const r = pts[1], piv = new T.Group(); piv.position.set(...L(...r), 0.004); b.add(piv);
      piv.add(this.poly(pts.map(([x, y]) => [x - r[0], y - r[1]]), half, 0));
      return { piv, from: new T.Vector3(...L(...r), 0.004), to: new T.Vector3(...L(h + gap, W / 2), 0.006) };
    });
    const cuts = this.struts([[V(T, [...L(0, 0), 0.01]), V(T, [...L(h, W / 2), 0.01]), 0x3b2f1e], [V(T, [...L(0, W), 0.01]), V(T, [...L(h, W / 2), 0.01]), 0x3b2f1e],
      [V(T, [...L(h, 0), 0.01]), V(T, [...L(h, W), 0.01]), 0x3b2f1e]], 0.008);
    b.add(cuts);
    // the long strut: a wedge laid along the rectangle's short end, exactly as long as the roll is wide
    const strut = this.bar(W, { color: WOOD }); strut.rotation.z = Math.PI / 2; b.add(strut);
    const sFrom = new T.Vector3(x0 - 0.35, 0, 0.9), sTo = new T.Vector3(x0 - 0.12, 0, 0.0);
    const tags = lab.map((s, i) => this.tag(g, s, at.clone().add(new T.Vector3(0, 0, 1.55 - 0.3 * i)), 0.19, [GOLD, INK, GREENT][i]));
    const a = this.actor(g, 23);
    const Q = this.cues({ cut: ["so cut straight", 0.35], corner: ["in each rectangle", 0.55], lap: ["lap the halves", 0.75] });
    return (p, t) => {
      const { cut: pCut, corner: pCorner, lap: pLap } = Q();
      dropIn(strut, sFrom, sTo, span(p, 0.03, 0.18)); glow(strut.children, [p > 0.12 && p < pCut ? 1 : 0]);
      cuts.visible = p > pCorner;
      const lift = span(p, pCorner + 0.04, pLap - 0.02);
      whole.position.z = 0.004 + 0.35 * Math.sin(Math.PI * lift) * 0.5;
      const j = ease(span(p, pLap, pLap + 0.14));
      halves.forEach(({ piv, from, to }, i) => { piv.position.copy(from).lerp(to, j); piv.position.z = 0.004 + 0.25 * Math.sin(Math.PI * j); piv.rotation.z = Math.PI * j * (i ? -1 : 1); });
      tags[0].visible = p > 0.1; tags[1].visible = p > pCorner + 0.05; tags[2].visible = p > pLap + 0.12;
      const stand = at.clone().addScaledVector(this.facing, -1.6);   // beyond the cloth, facing the camera
      a.pose({ at: [stand.x, stand.y, ground(stand.x, stand.y)], yaw: this.yawTo(stand, at), action: p < pLap ? "measure" : "point", t,
               look: [at.x, at.y, 0.2] });
    };
  }

  /** The skin on the dome with the hexagon left open; the builder walks out through it. */
  build_door(g) {
    const T = this.T, lab = this.labels.door;
    this.deck(g); this.dome(g);
    const skin = this.panels(g);
    const rim = this.doorRim();
    const rimStruts = this.struts(rim.rim.map(([a, b]) => [this.dv[a], this.dv[b], 0xffd27a]), 0.055); g.add(rimStruts);
    const tags = lab.map((s, i) => this.tag(g, s, this.C.clone().add(new T.Vector3(0, -3.2, 4.0 - 0.36 * i)), 0.22, [REDT, GREENT, INK][i]));
    const a = this.actor(g, 24);
    const inside = this.C.clone().addScaledVector(rim.out, 0.6), outside = this.C.clone().addScaledVector(rim.out, 4.4);
    return (p, t) => {
      skin.forEach((m, i) => (m.visible = span(p, 0.02, 0.3) * skin.length > i));
      glow([rimStruts], [0.5 + 0.5 * Math.sin(t * 3.5)], [1, 0.8, 0.3]);
      tags[0].visible = p > 0.18; tags[1].visible = p > 0.36; tags[2].visible = p > 0.62;
      const z0 = this.lm.deck_centre.z;
      a.pose({ at: [inside.x, inside.y, z0], t, action: p > 0.85 ? "wave" : "idle",
               walk: { from: [inside.x, inside.y, z0], to: [outside.x, outside.y, ground(outside.x, outside.y)], t0: this.cueT(0.62), t1: this.cueT(0.85) },
               look: [outside.x, outside.y, 1.5] });
    };
  }

  /** A seam close up: two wedges, the bead, both panels pressed in, the strip, staples driven on each blow. */
  build_seams(g) {
    const T = this.T, lab = this.labels.seams, S = 2.2, len = 1.8;
    this.deck(g); this.dome(g);
    const at = this.E.clone().setZ(0.75);
    const b = new T.Group(); b.position.copy(at); b.rotation.z = Math.atan2(this.across.y, this.across.x); g.add(b);
    const r = Math.max(...this.d.wedge.map(([y, z]) => Math.hypot(y, z))) * S;
    const w1 = this.bar(len, { scale: S }), w2 = this.bar(len, { scale: S });
    const half = r * Math.sin(Math.PI / 8);
    w1.position.set(0, -half - 0.01, -r); w2.position.set(0, half + 0.01, -r); b.add(w1, w2);
    const stand = new T.Mesh(new T.BoxGeometry(len * 0.9, 0.5, 0.06), this.own(0x5a4632)); stand.position.set(0, 0, -r - 0.04); b.add(stand);
    const bead = new T.Mesh(new T.CylinderGeometry(0.016, 0.016, len, 10), this.own(BEAD, { roughness: 0.2 })); bead.rotation.z = Math.PI / 2; bead.position.set(0, 0, 0.012); b.add(bead);
    const pw = 0.7, panelA = this.poly([[-len / 2, 0], [len / 2, 0], [len / 2, pw], [-len / 2, pw]], this.own(DUCK), 0),
          panelB = this.poly([[-len / 2, -pw], [len / 2, -pw], [len / 2, 0], [-len / 2, 0]], this.own(DUCK), 0);
    b.add(panelA, panelB);
    const sw = 0.16;
    const strip = this.poly([[-len / 2, -sw / 2], [len / 2, -sw / 2], [len / 2, sw / 2], [-len / 2, sw / 2]], this.own(DUCK_DARK), 0); b.add(strip);
    const staples = [...Array(6)].map((_, i) => { const s = new T.Mesh(new T.BoxGeometry(0.05, 0.012, 0.012), this.own(STEEL, { metalness: 0.7 })); b.add(s); return { s, x: -len / 2 + 0.15 + i * (len - 0.3) / 5 }; });
    const tags = lab.map((s, i) => this.tag(g, s, at.clone().add(new T.Vector3(0, 0, 1.15 - 0.27 * i)), 0.17, [INK, GOLD, REDT][i]));
    const a = this.actor(g, 25), Q = this.cues({ hammer: ["stapled through", 0.4] });
    const standAt = at.clone().addScaledVector(this.facing, -0.95).addScaledVector(this.across, -0.3);   // behind the seam, facing the camera
    return (p, t) => {
      const hammer = Q().hammer;
      bead.scale.set(1, Math.max(1e-3, span(p, 0.08, 0.24)), 1); bead.position.x = -len / 2 * (1 - span(p, 0.08, 0.24));
      dropIn(panelA, new T.Vector3(0, 0.25, 0.5), new T.Vector3(0, 0, 0.006), span(p, 0.22, 0.32));
      dropIn(panelB, new T.Vector3(0, -0.25, 0.5), new T.Vector3(0, 0, 0.006), span(p, 0.26, 0.36));
      dropIn(strip, new T.Vector3(0, 0, 0.5), new T.Vector3(0, 0, 0.012), span(p, 0.36, hammer));
      const tStart = this.cueT(hammer), t0 = nextBlow(Math.max(tStart, 0));
      staples.forEach(({ s, x }, i) => { const ti = t0 + i * 0.9; drive(s, new T.Vector3(x, 0, 0.12), new T.Vector3(x, 0, 0.018), t, ti, { blows: 2 }); s.visible = t > ti - 0.1; });
      tags[0].visible = p > 0.12; tags[1].visible = p > 0.38; tags[2].visible = p > 0.62;
      a.pose({ at: [standAt.x, standAt.y, ground(standAt.x, standAt.y)], yaw: this.yawTo(standAt, at), action: p > hammer ? "hammer" : "point", t, look: [at.x, at.y, at.z] });
    };
  }

  /** The tape from hub to hub along a long strut, over the frame; a swatch wetted and dried. */
  build_measure(g) {
    const T = this.T, lab = this.labels.measure;
    this.deck(g); this.dome(g); const cap = this.skinCap(g, 0.28);
    // two neighbouring base hubs in front
    const base = this.dv.map((v, i) => i).filter((i) => Math.abs(this.dv[i].z - this.baseZ) < 1e-3)
      .sort((i, j) => this.dv[i].clone().sub(this.C).dot(this.facing) - this.dv[j].clone().sub(this.C).dot(this.facing)).slice(-2);
    const A = this.dv[base[0]].clone().setZ(this.baseZ + 0.2), B = this.dv[base[1]].clone().setZ(this.baseZ + 0.2);
    const tapeMesh = new T.Mesh(new T.BoxGeometry(1, 0.025, 0.004), this.own(0xffd84a)); g.add(tapeMesh);
    const sw = new T.Mesh(new T.PlaneGeometry(0.5, 0.5), this.own(DUCK)); const swAt = this.E.clone().addScaledVector(this.across, 0.6);
    sw.position.copy(swAt).setZ(ground(swAt.x, swAt.y) + 0.6); sw.rotation.x = Math.PI / 2 - 0.3; sw.rotation.z = Math.atan2(this.across.y, this.across.x); g.add(sw);
    const tags = lab.map((s, i) => this.tag(g, s, A.clone().lerp(B, 0.5).add(new T.Vector3(0, 0, 1.0 + 0.3 * i)), 0.18, [GREENT, GOLD, REDT][i]));
    const a = this.actor(g, 26);
    const Q = this.cues({ swatch: ["wet a swatch", 0.8] });
    return (p, t) => {
      const pSwatch = Q().swatch;
      const k = span(p, 0.12, 0.4), end = A.clone().lerp(B, k);
      tapeMesh.scale.set(Math.max(1e-3, A.distanceTo(end)), 1, 1); tapeMesh.position.copy(A).lerp(end, 0.5);
      tapeMesh.rotation.z = Math.atan2(B.y - A.y, B.x - A.x);
      cap.material.opacity = 0.18 + 0.18 * span(p, 0.4, 0.55);
      tags[0].visible = p > 0.4; tags[1].visible = p > 0.5; tags[2].visible = p > 0.3;
      const wet = span(p, pSwatch, pSwatch + 0.08), dry = span(p, pSwatch + 0.1, pSwatch + 0.18);
      sw.material.color.setHex(wet > 0 && dry < 1 ? DUCK_DARK : DUCK); sw.scale.setScalar(1 - 0.04 * dry);
      const stand = end.clone().addScaledVector(this.facing, 0.5);
      a.pose({ at: [stand.x, stand.y, this.lm.deck_centre.z], yaw: this.yawTo(stand, end), action: p < pSwatch ? "measure" : "point", t, look: [end.x, end.y, end.z] });
    };
  }

  /** The coat: A Thousand Ways' sprayed panel and rain, labelled with this film's figures. */
  build_coat(g) { return this.build_skin(g); }

  /** The hazard: naphtha in a motor sprayer (sparks), against the safe ways (no motor; a higher flash point). */
  build_sprayer(g) {
    const T = this.T, lab = this.labels.sprayer;
    this.deck(g); this.dome(g);
    const left = this.E.clone().addScaledVector(this.across, -1.15).setZ(0.25), right = this.E.clone().addScaledVector(this.across, 1.15).setZ(0.25);
    const L = this.clothStand(g, left, 1.4, 1.05), R = this.clothStand(g, right, 1.4, 1.05);
    const spark = new T.PointLight(0xff5a2a, 0, 1.6, 2); g.add(spark);
    const flash = new T.Mesh(new T.SphereGeometry(0.05, 10, 8), new T.MeshBasicMaterial({ color: 0xffb04a, transparent: true, opacity: 0 })); g.add(flash);
    const tags = [this.tag(g, lab[0], left.clone().add(new T.Vector3(0, 0, 1.85)), 0.15, REDT),
                  this.tag(g, lab[1], right.clone().add(new T.Vector3(0, 0, 1.95)), 0.15, GREENT),
                  this.tag(g, lab[2], right.clone().add(new T.Vector3(0, 0, 1.7)), 0.15, GREENT)];
    const a1 = this.actor(g, 27), a2 = this.actor(g, 28), w1 = sprayer(T), w2 = sprayer(T);
    a1.hold("wand", w1, 1, [0, 0.08, 0]); a2.hold("wand", w2, 1, [0, 0.08, 0]);
    const s1 = left.clone().addScaledVector(this.facing, 1.25), s2 = right.clone().addScaledVector(this.facing, 1.25);
    const Q = this.cues({ unsafe: ["is unsafe", 0.35], safe: ["the safe ways", 0.5] });
    return (p, t) => {
      const { unsafe: pUnsafe, safe: pSafe } = Q();
      const n1 = s1.clone().add(new T.Vector3(0, 0, 1.4)).addScaledVector(this.facing, -0.55);
      const n2 = s2.clone().add(new T.Vector3(0, 0, 1.4)).addScaledVector(this.facing, -0.55);
      const k1 = span(p, 0.06, pUnsafe), k2 = span(p, pSafe, 0.92);
      L.sp.pose(k1, 0, k1 > 0 && k1 < 1 ? n1 : null, t, 0.66);
      R.sp.pose(k2, 0, k2 > 0 && k2 < 1 ? n2 : null, t, 0.66);
      // the motor and the switch are inches from the mist: sparks while it runs
      const on = k1 > 0 && k1 < 1, sparkK = on ? (Math.sin(t * 37) > 0.55 ? 1 : 0.15) : 0;
      spark.position.copy(s1).setZ(1.15); spark.intensity = 6 * sparkK; flash.position.copy(spark.position); flash.material.opacity = 0.9 * sparkK;
      tags[0].visible = p > pUnsafe - 0.05; tags[1].visible = p > pSafe; tags[2].visible = p > pSafe + 0.12;
      a1.pose({ at: [s1.x, s1.y, 0], yaw: this.yawTo(s1, left), action: on ? "spray" : "idle", t, look: left.clone().setZ(0.8) });
      a2.pose({ at: [s2.x, s2.y, 0], yaw: this.yawTo(s2, right), action: k2 > 0 && k2 < 1 ? "spray" : "idle", t, look: right.clone().setZ(0.8) });
    };
  }

  /** Coat one, cured; coat two over it; then the hose. */
  build_recoat(g) {
    const T = this.T, lab = this.labels.recoat;
    this.deck(g); this.dome(g); this.skinCap(g, 0.45);
    const at = this.E.clone().setZ(0.25);
    const one = this.clothStand(g, at, 1.9, 1.3), two = this.clothStand(g, at, 1.9, 1.3, { dry: "#c9ad7c", wet: "#8a6a3e", cured: "#b4956a" });
    two.sp.g.visible = false;
    const rain = new Rain(T, { centre: at.clone().add(new T.Vector3(0, 0.2, 0)), size: [2.4, 1.6], top: 2.6,
      beads: { origin: one.p0.clone().addScaledVector(one.u, 0.02), across: one.u.clone().multiplyScalar(0.95), down: one.p3.clone().sub(one.p0), w: 1, h: one.p3.distanceTo(one.p0) } });
    g.add(rain.g);
    const tags = lab.map((s, i) => this.tag(g, s, at.clone().add(new T.Vector3(0, 0, 2.05 + 0.27 * i)), 0.17, [GOLD, INK, BLUET][i]));
    const a = this.actor(g, 29), wand = sprayer(T); a.hold("wand", wand, 1, [0, 0.08, 0]);
    const stand = at.clone().addScaledVector(this.facing, 1.35);
    const Q = this.cues({ wait: ["wait until", 0.2], hose: ["then hose it", 0.65] });
    return (p, t) => {
      const { wait: pWait, hose: pHose } = Q();
      const nozzle = stand.clone().add(new T.Vector3(0, 0, 1.45)).addScaledVector(this.facing, -0.6);
      const w1 = span(p, 0.02, pWait), c1 = span(p, pWait, pWait + 0.1), w2 = span(p, pWait + 0.14, pHose - 0.08), c2 = span(p, pHose - 0.08, pHose);
      const second = p > pWait + 0.13;
      one.sp.g.visible = !second; two.sp.g.visible = second;
      if (!second) one.sp.pose(w1, c1, w1 > 0 && w1 < 1 ? nozzle : null, t, 2);
      else two.sp.pose(w2, c2, w2 > 0 && w2 < 1 ? nozzle : null, t, 2);
      rain.pose(span(p, pHose, pHose + 0.05), t);
      tags[0].visible = p > pWait; tags[1].visible = second; tags[2].visible = p > pHose;
      const spraying = (w1 > 0 && w1 < 1) || (w2 > 0 && w2 < 1);
      wand.visible = p < pHose;
      a.pose({ at: [stand.x, stand.y, 0], yaw: Math.atan2(this.facing.x, -this.facing.y) * 180 / Math.PI, action: spraying ? "spray" : (p > pHose ? "point" : "idle"), t,
               look: at.clone().add(new T.Vector3(0, 0, 0.8)) });
    };
  }

  /** The frame's forces whole, then with the door cut (the ring broken), then on a held ring. */
  build_cut_ring(g) {
    const T = this.T, lab = this.labels.cut_ring, d = this.d;
    this.deck(g);
    const C = this.C;
    const mk = (ax, skip) => {
      const segs = [];
      this.edges.forEach(([a, b], i) => { if (!(skip && this.goneSet.has(i))) segs.push([this.dv[a], this.dv[b], ax[i] > 0 ? PULL : PUSH]); });
      const m = this.struts(segs, 0.05); m.material.roughness = 0.75; g.add(m); return m;
    };
    const whole = mk(d.dome.axial, false), cut = mk(d.door.axial_door, true), held = mk(d.door.axial_held, true);
    const baseRing = (skipGone) => d.dome.base.filter((i) => !(skipGone && this.goneSet.has(i))).map((i) => [this.dv[this.edges[i][0]], this.dv[this.edges[i][1]]]);
    const f1 = new Flow(T, { paths: baseRing(false), color: 0xffe2b0, count: 3, size: 0.06, length: 0.22 });
    const f2 = new Flow(T, { paths: baseRing(true), color: 0xffe2b0, count: 3, size: 0.06, length: 0.22 });
    g.add(f1.g, f2.g);
    // the foundation ring rising under the hubs, carried across the sill
    const hubs = d.ring.hubs.map((h) => V(T, h));
    const ring = new T.Group(); g.add(ring);
    ring.add(this.struts(hubs.map((h, i) => [h, hubs[(i + 1) % hubs.length], 0x8a6a42]), 0.09));
    const tags = lab.map((s, i) => this.tag(g, s, C.clone().add(new T.Vector3(-1.6 + 1.6 * i, -3.4, 3.6)), 0.23, [GREENT, REDT, GREENT][i]));
    const a = this.actor(g, 30);
    const Q = this.cues({ cut: ["cut the hexagon", 0.42], hold: ["hold the ten base hubs", 0.75] });
    return (p, t) => {
      const { cut: pCut, hold: pHold } = Q();
      whole.visible = p < pCut; cut.visible = p >= pCut && p < pHold; held.visible = p >= pHold;
      // with the ring broken the frame sways; held, it stands still
      const sway = p >= pCut && p < pHold ? 0.012 * Math.sin(t * 5) : 0;
      cut.rotation.x = sway; cut.position.set(0, 0, 0);
      f1.pose(p < pCut || p >= pHold ? 1 : 0, t, 0.25); f2.pose(p >= pCut && p < pHold ? 1 : 0, t, 0.25);
      rise(ring, new T.Vector3(0, 0, -0.6), 0.6, span(p, pHold, pHold + 0.1)); ring.visible = p > pHold - 0.01;
      tags[0].visible = p > 0.12; tags[1].visible = p > pCut + 0.06; tags[2].visible = p > pHold + 0.06;
      a.pose({ at: [0.9, -4.4, 0], t, action: p > 0.1 ? "point" : "idle", look: [0, -2.9, 0.7], yaw: 160 });
    };
  }

  /** The owner's wheel on the ground under the hanging dome: ten spokes laid alternately, where they touch, the bands. */
  build_spokes(g) {
    const T = this.T, lab = this.labels.spokes, s = this.d.spokes;
    const rig = this.liftRig(g);
    const C0 = this.C.clone(); const z0 = (x, y) => ground(x, y) + 0.01;
    const round = new T.Mesh(new T.CylinderGeometry(s.hub, s.hub, 0.3, 28), this.own(WOOD_DARK)); round.rotation.x = Math.PI / 2;
    round.position.set(C0.x, C0.y, z0(C0.x, C0.y) + 0.15); g.add(round);
    const spokes = [...Array(s.n)].map((_, k) => {
      const ang = (k + 0.5) / s.n * Math.PI * 2, dir = new T.Vector3(Math.cos(ang), Math.sin(ang), 0);
      const bar = this.bar(s.len, { up: k % 2 === 1 }); bar.rotation.z = ang;
      const mid = C0.clone().addScaledVector(dir, s.hub + s.len / 2); g.add(bar);
      return { bar, to: mid.setZ(z0(mid.x, mid.y)), dir };
    });
    const touch = new T.Mesh(new T.TorusGeometry(this.d.spokes.hub + 0.2, 0.02, 8, 48), new T.MeshBasicMaterial({ color: 0xffd27a }));
    touch.position.set(C0.x, C0.y, z0(C0.x, C0.y) + 0.2); g.add(touch);
    const blocks = [];
    s.bands.forEach((rb) => spokes.forEach((sp, k) => {
      const a0 = (k + 0.5) / s.n * Math.PI * 2, a1 = (k + 1.5) / s.n * Math.PI * 2, am = (a0 + a1) / 2;
      const len = 2 * rb * Math.sin(Math.PI / s.n) - 0.12;
      const blk = this.bar(Math.max(0.1, len), { up: true, scale: 0.8 }); blk.rotation.z = am + Math.PI / 2;
      const at = C0.clone().add(new T.Vector3(Math.cos(am) * rb * Math.cos(Math.PI / s.n), Math.sin(am) * rb * Math.cos(Math.PI / s.n), 0));
      g.add(blk); blocks.push({ blk, to: at.setZ(z0(at.x, at.y)) });
    }));
    const tags = lab.map((t_, i) => this.tag(g, t_, C0.clone().add(new T.Vector3(0, -3.6, 4.2 - 0.36 * i)), 0.22, [GOLD, INK, REDT][i]));
    const a = this.actor(g, 31);
    const Q = this.cues({ touch: ["only touch near the hub", 0.35], bands: ["the bands are what", 0.82] });
    return (p, t) => {
      const { touch: pTouch, bands: pBands } = Q();
      rig.pose(1.8, 0);
      spokes.forEach(({ bar, to }, k) => dropIn(bar, to.clone().setZ(to.z + 1.2), to, span(p, 0.04 + 0.03 * k, 0.1 + 0.03 * k)));
      touch.visible = p > pTouch && p < pTouch + 0.2; glow([touch], [1]);
      blocks.forEach(({ blk, to }, i) => dropIn(blk, to.clone().setZ(to.z + 0.9), to, span(p, pBands + 0.01 * (i % 10), pBands + 0.08 + 0.01 * (i % 10))));
      tags[0].visible = p > pTouch; tags[1].visible = p > pTouch + 0.12; tags[2].visible = p > pBands - 0.12;
      const k = Math.min(s.n - 1, Math.floor(span(p, 0.04, 0.4) * s.n)), dir = spokes[k].dir;
      const where = C0.clone().addScaledVector(dir, s.hub + s.len + 0.4);
      a.pose({ at: [where.x, where.y, ground(where.x, where.y)], yaw: this.yawTo(where, C0), action: p < 0.42 ? "carry" : "point", t, look: [C0.x, C0.y, 0.3] });
    };
  }

  /** End-on: alternating spokes leave a parallelogram (the block slides out); point-up spokes a V (the block keys in). */
  build_bands(g) {
    const T = this.T, lab = this.labels.bands, S = 3, r0 = Math.max(...this.d.wedge.map(([y, z]) => Math.hypot(y, z))), r = r0 * S, a = Math.PI / 8;
    this.deck(g); this.dome(g);
    const b = this.board(g, this.E.clone().setZ(0), [3.6, 2.6, 1.3]);
    const depth = 0.5, sec = (cx, base, up) => {
      const m = this.bar(depth, { up, scale: S }); m.rotation.z = Math.PI / 2; m.position.set(cx, 0, up ? base : base); b.add(m); return m;
    };
    const top = 2.1, low = 0.75, dx = 0.62;
    // row 1: up, down, up -- point-down sector stands with its point at the row's bottom
    sec(-dx, top - r, true); sec(0, top - r, false); sec(dx, top - r, true);
    // row 2: all point up
    sec(-dx, low - r, true); sec(0, low - r, true); sec(dx, low - r, true);
    const prism = (pts, color) => {
      const sh = new T.Shape(); pts.forEach(([x, z], i) => (i ? sh.lineTo(x, z) : sh.moveTo(x, z)));
      const geo = new T.ExtrudeGeometry(sh, { depth: depth * 0.9, bevelEnabled: false });
      geo.applyMatrix4(new T.Matrix4().makeBasis(new T.Vector3(1, 0, 0), new T.Vector3(0, 0, 1), new T.Vector3(0, 1, 0))); geo.translate(0, -depth * 0.45, 0);
      const m = new T.Mesh(geo, this.own(color)); b.add(m); return m;
    };
    const ta = Math.tan(a);
    // parallelogram between the up sector at -dx (apex at top) and the down sector at 0 (apex at top - r)
    const upFace = (z) => -dx + (top - z) * ta, downFace = (z) => -(z - (top - r)) * ta;
    const z1 = top - r * Math.cos(a) + 0.03, z2 = top - r + r * Math.cos(a) - 0.03;
    const para = prism([[upFace(z1), z1], [downFace(z1), z1], [downFace(z2), z2], [upFace(z2), z2]], 0xd9b77a);
    // keystone between the two up sectors at -dx and 0 on the low row
    const kl = (z) => -dx + (low - z) * ta, kr = (z) => -(low - z) * ta;
    const k1 = low - 0.32, k2 = low + 0.02;
    const key = prism([[kl(k1), k1 - 0.0], [kr(k1), k1], [kr(k2) + 0.03, k2], [kl(k2) - 0.03, k2]], 0xd9b77a);
    const tags = [this.tag(b, lab[0], new T.Vector3(0, -0.4, top + 0.35), 0.16, REDT), this.tag(b, lab[1], new T.Vector3(0, -0.4, low + 0.45), 0.16, GREENT)];
    const slideDir = new T.Vector3(Math.sin(a), 0, -Math.cos(a));
    const act = this.actor(g, 32);
    const Q = this.cues({ para: ["slide straight out", 0.3], key: ["a block dropped in", 0.6] });
    return (p, t) => {
      const { para: pPara, key: pKey } = Q();
      const sl = span(p, pPara, pPara + 0.12), fall = span(p, pPara + 0.12, pPara + 0.2);
      para.position.copy(slideDir.clone().multiplyScalar(0.55 * ease(sl))); para.position.z -= 0.9 * fall * fall;
      para.visible = fall < 0.99;
      const t0 = nextBlow(Math.max(this.cueT(pKey), 0));
      drive(key, new T.Vector3(0, 0, 0.35), new T.Vector3(0, 0, 0), t, t0, { blows: 4 });
      tags[0].visible = p > pPara; tags[1].visible = p > pKey + 0.05;
      const stand = this.E.clone().addScaledVector(this.across, -1.9).addScaledVector(this.facing, 0.5);
      act.pose({ at: [stand.x, stand.y, ground(stand.x, stand.y)], yaw: this.yawTo(stand, this.E), action: p > pKey ? "hammer" : "point", t, look: [this.E.x, this.E.y, 1.2] });
    };
  }

  /** Ring first: piers, a decagon of paired wedges, ten spokes, keystone bands, anchors; the dome let down onto it. */
  build_ring(g) {
    const T = this.T, lab = this.labels.ring, s = this.d.spokes, hubs = this.d.ring.hubs.map((h) => V(T, h));
    const rig = this.liftRig(g);
    const ztop = this.baseZ, C0 = this.C.clone();
    const piers = hubs.map((h) => {
      const gz = ground(h.x, h.y), m = new T.Mesh(new T.BoxGeometry(0.28, 0.28, ztop - gz), this.own(STONE));
      g.add(m); return { m, at: new T.Vector3(h.x, h.y, gz + (ztop - gz) / 2 - (ztop - gz)), h: ztop - gz };
    });
    const sides = hubs.map((h, i) => {
      const n = hubs[(i + 1) % hubs.length], mid = h.clone().lerp(n, 0.5), ang = Math.atan2(n.y - h.y, n.x - h.x), len = h.distanceTo(n);
      const pair = new T.Group(), out = mid.clone().sub(C0).setZ(0).normalize();
      const w1 = this.bar(len), w2 = this.bar(len, { up: true });
      const half = this.d.spokes.hub * 0 + 0.06;
      w1.position.set(0, -half, -0.15); w2.position.set(0, half, -0.15); pair.add(w1, w2);
      pair.rotation.z = ang; g.add(pair);
      return { pair, to: mid.clone().setZ(ztop) };
    });
    const round = new T.Mesh(new T.CylinderGeometry(s.hub, s.hub, 0.3, 28), this.own(WOOD_DARK)); round.rotation.x = Math.PI / 2; g.add(round);
    const spokes = hubs.map((h) => {
      const dir = h.clone().sub(C0).setZ(0), L = dir.length() - s.hub; dir.normalize();
      const bar = this.bar(L, { up: true }); bar.rotation.z = Math.atan2(dir.y, dir.x); g.add(bar);
      return { bar, to: C0.clone().addScaledVector(dir, s.hub + L / 2).setZ(ztop - 0.32) };
    });
    const blocks = [];
    s.bands.forEach((rb) => hubs.forEach((h, k) => {
      const n = hubs[(k + 1) % hubs.length], a0 = Math.atan2(h.y - C0.y, h.x - C0.x), a1 = Math.atan2(n.y - C0.y, n.x - C0.x);
      let am = (a0 + a1) / 2; if (Math.abs(a1 - a0) > Math.PI) am += Math.PI;
      const len = 2 * rb * Math.sin(Math.PI / hubs.length) - 0.14;
      const blk = this.bar(Math.max(0.1, len), { up: false, scale: 0.8 }); blk.rotation.z = am + Math.PI / 2; g.add(blk);
      const c = Math.cos(Math.PI / hubs.length);
      blocks.push({ blk, to: C0.clone().add(new T.Vector3(Math.cos(am) * rb * c, Math.sin(am) * rb * c, 0)).setZ(ztop - 0.3) });
    }));
    const anchors = hubs.map((h) => {
      const rod = new T.Mesh(new T.CylinderGeometry(0.02, 0.02, 0.9, 8), this.own(STEEL, { metalness: 0.6 })); rod.rotation.x = Math.PI / 2;
      const out = h.clone().sub(C0).setZ(0).normalize().multiplyScalar(0.3), at = h.clone().add(out);
      g.add(rod); return { rod, at: at.setZ(ground(at.x, at.y) - 0.2), from: at.clone().setZ(ground(at.x, at.y) + 0.6) };
    });
    const tags = lab.map((t_, i) => this.tag(g, t_, C0.clone().add(new T.Vector3(-1.8 + 1.8 * i, -3.6, 3.9)), 0.22, [INK, GOLD, GREENT][i]));
    const a = this.actor(g, 33);
    const Q = this.cues({ spokes: ["then ten spokes", 0.38], bands: ["two rings of keystone", 0.55], anchor: ["an earth anchor", 0.62],
                          off: ["keep it off the soil", 0.82] });
    round.position.copy(C0).setZ(ztop - 0.3);
    return (p, t) => {
      const { spokes: pSpokes, bands: pBands, anchor: pAnchor, off: pOff } = Q();
      const lift = 1.7 * (1 - span(p, pOff, 0.97));
      rig.pose(lift, 0);
      piers.forEach(({ m, at, h }, i) => rise(m, at, h, span(p, 0.02 + 0.01 * i, 0.1 + 0.01 * i)));
      sides.forEach(({ pair, to }, i) => dropIn(pair, to.clone().setZ(to.z + 1.0), to, span(p, 0.12 + 0.02 * i, 0.18 + 0.02 * i)));
      round.visible = p > pSpokes - 0.02;
      spokes.forEach(({ bar, to }, i) => dropIn(bar, to.clone().setZ(to.z + 0.9), to, span(p, pSpokes + 0.012 * i, pSpokes + 0.05 + 0.012 * i)));
      blocks.forEach(({ blk, to }, i) => dropIn(blk, to.clone().setZ(to.z + 0.7), to, span(p, pBands + 0.005 * i, pBands + 0.05 + 0.005 * i)));
      anchors.forEach(({ rod, at, from }, i) => { const k = span(p, pAnchor + 0.01 * i, pAnchor + 0.05 + 0.01 * i); rod.position.copy(from).lerp(at, ease(k)); rod.visible = k > 0; });
      tags[0].visible = p > 0.2; tags[1].visible = p > pAnchor + 0.05; tags[2].visible = p > 0.9;
      const h = hubs[Math.min(hubs.length - 1, Math.floor(span(p, 0.12, 0.34) * hubs.length))];
      const where = h.clone().sub(C0).setZ(0).normalize().multiplyScalar(0.7).add(h);
      a.pose({ at: [where.x, where.y, ground(where.x, where.y)], yaw: this.yawTo(where, h), action: p < pOff ? "strap" : "cheer", t, look: [h.x, h.y, ztop] });
    };
  }

  /** The order of work: the steps light as they are said, the skinned dome behind. */
  build_order(g) {
    const T = this.T, lab = this.labels.order;
    this.deck(g); this.dome(g); this.panels(g);
    const b = this.board(g, this.E.clone().setZ(0), [2.9, 2.7, 1.45]);
    const cues = ["wet a swatch", "cut the rectangles", "roll the first coat", "fasten them", "then the second coat", "the hose test", "the ring and its anchors"];
    const rows = lab.map((s, i) => ({ tg: this.tag(b, s, new T.Vector3(0, -0.2, 2.6 - 0.34 * i), 0.19, INK), i }));
    const Q = this.cues(Object.fromEntries(cues.map((c, i) => [i, [c, 0.1 + 0.12 * i]])));
    const a = this.actor(g, 34);
    return (p, t) => {
      const q = Q(); rows.forEach((r) => (r.at = q[r.i]));
      rows.forEach((r) => { r.tg.visible = p > r.at; const k = p > r.at && p < r.at + 0.1 ? 1.15 : 1; r.tg.scale.set(r.tg.scale.x / (r.k || 1) * k, r.tg.scale.y / (r.k || 1) * k, 1); r.k = k; });
      const from = this.E.clone().addScaledVector(this.across, -1.6).addScaledVector(this.facing, 0.6), to = this.E.clone().addScaledVector(this.across, 1.4).addScaledVector(this.facing, 0.6);
      a.pose({ at: [from.x, from.y, 0], t, action: "point", walk: { from: [from.x, from.y, 0], to: [to.x, to.y, 0], t0: this.cueT(0.05), t1: this.cueT(0.95) },
               look: [this.E.x, this.E.y, 1.4] });
    };
  }
}

// ------------------------------------------------------------------ where each look's camera stands

const DOME = [0, 0, 1.7];
const FRAMES = {
  default: { target: DOME, dist: 10.5, half: 3.6 },
  roll: { target: [0.2, -2.6, 1.3], dist: 12.0, half: 4.6, halfPhone: 2.8, dir: [0.3, -0.92, 0.38] },
  receipts: { target: (s) => s.E.clone().setZ(1.3).lerp(new s.T.Vector3(0, 0, 1.4), 0.3), dist: 8.4, half: 2.9 },
  width: { target: (s) => s.E.clone().addScaledVector(s.across, -0.6).setZ(0.6), dist: 6.2, half: 2.3, halfPhone: 1.5, dir: [0.3, -0.85, 0.62] },
  // looking in through the hexagon, from a little to one side
  door: { target: [0.2, -0.8, 1.6], dist: 11.0, half: 3.9,
          dir: (s) => { const o = s.doorRim().out; return new s.T.Vector3(o.x - 0.35 * o.y, o.y + 0.35 * o.x, 0.32); } },
  seams: { target: (s) => s.E.clone().setZ(0.95), dist: 4.2, half: 1.45, halfPhone: 1.0, dir: [0.25, -0.85, 0.48] },
  measure: { target: [0.6, -2.2, 1.0], dist: 8.6, half: 3.0 },
  coat: { target: (s) => s.E.clone().setZ(1.0).lerp(new s.T.Vector3(0, 0, 1.4), 0.35), dist: 8.0, half: 2.8 },
  sprayer: { target: (s) => s.E.clone().setZ(1.0), dist: 7.6, half: 2.7, halfPhone: 1.6 },
  recoat: { target: (s) => s.E.clone().setZ(1.0).lerp(new s.T.Vector3(0, 0, 1.4), 0.3), dist: 7.6, half: 2.6 },
  cut_ring: { target: [0, -0.4, 1.6], dist: 10.8, half: 3.7 },
  spokes: { target: [0, -0.5, 1.2], dist: 13.5, half: 4.8, halfPhone: 3.2, dir: [0.3, -0.85, 0.55] },
  bands: { target: (s) => s.E.clone().setZ(1.35), dist: 5.6, half: 2.0, halfPhone: 1.3, dir: [0.35, -0.93, 0.1] },
  ring: { target: [0, -0.4, 1.4], dist: 13.0, half: 4.6, halfPhone: 3.0, dir: [0.3, -0.86, 0.5] },
  order: { target: (s) => s.E.clone().setZ(1.4).lerp(new s.T.Vector3(0, 0, 1.6), 0.3), dist: 9.0, half: 3.1 },
  challenge: { target: [0, -0.6, 1.8], dist: 11.5, half: 4.0, dir: [0.2, -0.95, 0.22] },
};
