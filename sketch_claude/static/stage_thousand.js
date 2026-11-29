// A Thousand Ways, Ten Thousand Days: the Cabin World on the web engine, one look per chapter.
//
// Every place comes from two_v_demo.cabin_world.landmarks() and every figure from the lesson's own
// table (two_v_demo/lesson_ten_thousand_days.py: web_stage()), so this file holds pictures, not
// numbers. Each look is built once and posed as a pure function of (p, t). Each one has a subject in
// motion -- the builder doing the step, and the process the words describe (motion.js) -- because
// the film charter asks for it; the camera's move is the chapter's own (motion.camera, lesson.js).
//
// Units: metres, z up, the deck's top at the landmarks' deck height.

import { Stage as Base } from "/static/lessonstage.js";
import { Actor, Rip, Spray, Rain, Pie, Flow, Band, dropIn, flip, glow, cueWeight, clamp, ease, span, outBack, mat, rand,
         sprayer, pot, drive, nextBlow, HAMMER_EVERY } from "/static/motion.js";

const WOOD = 0xc89a64, WOOD_DARK = 0x9b6f42, CHAR = 0x3b2a20, STEEL = 0xa9b2bc, PUSH = 0x4f9dff, PULL = 0xffa13d;
const KEYWOOD = 0xe2bd85;
const FOAM = 0xe9a7bd, DUCK = 0xd8c7a1, RED = 0xff6a4d, GREEN = 0x6fe39b, WARM = 0xffb04a, SMOKE = 0x8d8d94, WATER = 0x5ab4ff;
const INK = "#fff7e8", GOLD = "#ffd27a", REDT = "#ff8a75", GREENT = "#8ff0b5", BLUET = "#9fd0ff";

/** The hilltop: flat round the pad, falling away beyond it. */
export function ground(x, y) {
  const r = Math.hypot(x, y), k = Math.min(r, 40);
  return r < 7.5 ? 0 : -0.022 * (k - 7.5) * (k - 7.5) - 1.4 * Math.max(0, r - 40);
}

// ------------------------------------------------------------------ the world: the hilltop at sunset

export function buildWorld(T, scene, d) {
  const sky = document.createElement("canvas"); sky.width = 2; sky.height = 512;
  const g = sky.getContext("2d"), gr = g.createLinearGradient(0, 0, 0, 512);
  gr.addColorStop(0, "#1a2340"); gr.addColorStop(0.42, "#5a4470"); gr.addColorStop(0.70, "#d9825c"); gr.addColorStop(0.86, "#f6c48a"); gr.addColorStop(1, "#f9dcae");
  g.fillStyle = gr; g.fillRect(0, 0, 2, 512);
  scene.background = new T.CanvasTexture(sky); scene.background.colorSpace = T.SRGBColorSpace;
  scene.fog = new T.Fog(0x8a6a6a, 32, 120);
  scene.add(new T.HemisphereLight(0xffe2c0, 0x34303a, 1.05));
  const sun = new T.DirectionalLight(0xffc68e, 2.6);
  sun.position.set(-16, -12, 9); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.02;
  Object.assign(sun.shadow.camera, { left: -11, right: 11, top: 11, bottom: -11, near: 1, far: 70 });
  const rim = new T.DirectionalLight(0x9fc4ff, 0.7); rim.position.set(12, 14, 7);
  scene.add(sun, rim);
  // the hill: a disc displaced by ground(), grass with a little colour noise
  const geo = new T.RingGeometry(0.01, 150, 120, 90);     // rings, so the hill can curve (a circle is one fan)
  const pos = geo.attributes.position, col = [];
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i);
    pos.setZ(i, ground(x, y));
    const n = rand(61, i) * 0.12, r = Math.hypot(x, y);
    const base = r < 8.5 ? [0.36, 0.40, 0.22] : [0.27, 0.33, 0.18];
    col.push(base[0] + n, base[1] + n, base[2] + n * 0.5);
  }
  geo.setAttribute("color", new T.Float32BufferAttribute(col, 3));
  geo.computeVertexNormals();
  const hill = new T.Mesh(geo, new T.MeshLambertMaterial({ vertexColors: true }));
  hill.receiveShadow = true; scene.add(hill);
  // the pines
  const trunk = mat(T, 0x4a3324), needles = mat(T, 0x2c4a2e, { roughness: 0.9 });
  for (const [x, y, h] of d.pines) {
    const ang = Math.atan2(y, x) * 180 / Math.PI, r = Math.hypot(x, y);
    if (ang > -125 && ang < -15 && r < 24) continue;      // the clearing the cameras look through
    const z = ground(x, y), tree = new T.Group();
    const tr = new T.Mesh(new T.CylinderGeometry(0.12, 0.2, h * 0.35, 7), trunk);
    tr.rotation.x = Math.PI / 2; tr.position.z = h * 0.175; tree.add(tr);
    for (let k = 0; k < 4; k++) {
      const c = new T.Mesh(new T.ConeGeometry(h * (0.22 - 0.04 * k), h * 0.34, 9), needles);
      c.rotation.x = Math.PI / 2; c.position.z = h * (0.3 + 0.17 * k); c.castShadow = true; tree.add(c);
    }
    tree.position.set(x, y, z); scene.add(tree);
  }
  // the stump, the member stack and the chips: the world the frame came from
  const lm = d.lm;
  const stump = new T.Mesh(new T.CylinderGeometry(0.24, 0.27, lm.stump_top[2], 16), mat(T, 0x8a6440));
  stump.rotation.x = Math.PI / 2; stump.position.set(lm.stump_top[0], lm.stump_top[1], lm.stump_top[2] / 2); stump.castShadow = true;
  scene.add(stump);
  for (let k = 0; k < 9; k++) {
    const m = new T.Mesh(new T.BoxGeometry(1.78, 0.11, 0.09), mat(T, k % 2 ? WOOD : WOOD_DARK));
    m.position.set(lm.stack[0] + 0.89, lm.stack[1] + (k % 3) * 0.13, 0.05 + Math.floor(k / 3) * 0.095); m.castShadow = true; scene.add(m);
  }
}

// ------------------------------------------------------------------ the stage

const V = (T, a) => new T.Vector3(...a);

export class Stage extends Base {
  constructor(T, scene, data) {
    super(T, scene, data);
    this.lm = Object.fromEntries(Object.entries(data.lm).map(([k, v]) => [k, Array.isArray(v) ? V(T, v) : v]));
    this.dv = data.dome.verts.map((v) => V(T, v));
    this.edges = data.dome.edges; this.faces = data.dome.faces; this.R = data.dome.radius;
    this.C = this.lm.dome_centre.clone();
    this.top = Math.max(...this.dv.map((v) => v.z));
    const levels = [...new Set(this.dv.map((v) => +v.z.toFixed(3)))].sort((a, b) => b - a);
    this.ring = this.dv.map((v, i) => i).filter((i) => Math.abs(this.dv[i].z - levels[1]) < 1e-3);   // the five below the apex
    this.apexI = this.dv.findIndex((v) => Math.abs(v.z - this.top) < 1e-6);
    this.baseZ = levels[levels.length - 1];
    // where diagrams stand: in front of the dome and to its right, facing the camera
    this.facing = new T.Vector3(0.35, -0.9, 0).normalize();
    this.across = new T.Vector3(0.9, 0.35, 0).normalize();
    this.E = new T.Vector3(2.9, -4.7, 0);
    this.P = new T.Vector3(-3.3, -4.0, 0);
    this.labels = data.labels || {};
  }

  // ---------------------------------------------------------------- helpers
  cueT(frac) { const c = this.chapter; return c ? c.speechStart + c.speech * frac : 0; }
  fracOf(phrase) {
    const c = this.chapter; if (!c) return 0.5;
    const s = `${c.promise}\n\n${c.narration.join(" ")}`.toLowerCase(), i = s.indexOf(phrase.toLowerCase());
    return i < 0 ? 0.5 : i / s.length;
  }
  /** How strongly a phrase is being said at film time t. */
  said(phrase, t, hold = 3.2) { return cueWeight(t, this.cueT(this.fracOf(phrase)), hold); }
  /** The chapter progress p at which a phrase is said: on the chapter's own words when it says it,
   *  else (a teaser beat, under other words) the fallback fraction, taken as p. */
  pSaid(phrase, fallback) {
    const c = this.chapter; if (!c || !c.duration || !c.narration) return fallback;
    const s = `${c.promise}

${c.narration.join(" ")}`.toLowerCase(), i = s.indexOf(phrase.toLowerCase());
    if (i < 0) return fallback;
    return clamp((c.speechStart + c.speech * (i / s.length) - c.start) / c.duration);
  }
  /** True once a phrase has been said. */
  after(phrase, t, lead = 0) { return t >= this.cueT(this.fracOf(phrase)) - lead; }

  tag(g, text, pos, size = 0.2, color = INK) { const s = this.label(text, size, color); s.position.copy(pos); g.add(s); return s; }
  deck(g) {
    const T = this.T, lm = this.lm, grp = new T.Group();
    const top = new T.Mesh(new T.CylinderGeometry(lm.deck_r, lm.deck_r, 0.1, 10), mat(T, 0x9a7650));
    top.rotation.x = Math.PI / 2; top.position.set(0, 0, lm.deck_centre.z - 0.05); top.receiveShadow = true; top.castShadow = true; grp.add(top);
    for (let k = 0; k < 10; k++) {
      const a = (k / 10) * Math.PI * 2, pier = new T.Mesh(new T.BoxGeometry(0.22, 0.22, lm.deck_centre.z - 0.1), mat(T, 0x777a7e));
      pier.position.set(Math.cos(a) * lm.deck_r * 0.82, Math.sin(a) * lm.deck_r * 0.82, (lm.deck_centre.z - 0.1) / 2); grp.add(pier);
    }
    g.add(grp); return grp;
  }
  /** The solver's dome: struts and hubs. centre/scale move or shrink it; color(edge index) picks a strut's colour. */
  dome(g, { r = 0.045, color = WOOD, colorOf = null, scale = 1, hubs = true } = {}) {
    const T = this.T, grp = new T.Group(), C = this.C;
    const P = (i) => this.dv[i].clone().sub(C).multiplyScalar(scale);
    const segs = this.edges.map(([a, b], i) => [P(a), P(b), colorOf ? colorOf(i) : color]);
    const m = this.struts(segs, r); m.material.roughness = 0.75; grp.add(m);
    if (hubs) grp.add(this.nodes(this.dv.map((v, i) => P(i)), r * 1.25, 0x2c2c30));
    grp.position.copy(C); g.add(grp);
    grp.userData.struts = m;
    return grp;
  }
  /** The skin: a cap of duck cloth over the dome. */
  skinCap(g, opacity = 0.55) {
    const T = this.T, geo = new T.SphereGeometry(this.R * 1.035, 48, 20, 0, Math.PI * 2, 0, Math.PI / 2);
    geo.rotateX(Math.PI / 2);
    const m = new T.Mesh(geo, new T.MeshStandardMaterial({ color: DUCK, transparent: true, opacity, roughness: 0.95, side: T.DoubleSide, depthWrite: false }));
    m.position.copy(this.C); g.add(m); return m;
  }
  actor(g, seed = 1) { return new Actor(this.T, g, "builder", seed); }
  /** A board for a diagram: local x across the frame, local z up, local -y toward the camera. */
  board(g, at, back = null) {
    const T = this.T, b = new T.Group();
    b.position.copy(at); b.rotation.z = Math.atan2(this.across.y, this.across.x); g.add(b);
    if (back) {
      // back: [width, height, centre z]: a dark panel just behind the diagram
      const pl = new T.Mesh(new T.PlaneGeometry(back[0], back[1]),
        new T.MeshBasicMaterial({ color: 0x0b0f18, transparent: true, opacity: 0.72, side: T.DoubleSide, depthWrite: false }));
      pl.rotation.x = Math.PI / 2; pl.position.set(0, 0.75, back[2]); b.add(pl);
    }
    return b;
  }
  /** A wedge's cross-section (outline in metres, y across, z out) extruded into a short prism along local y. */
  wedge(outline, { scale = 1, depth = 0.25, color = WOOD } = {}) {
    const T = this.T, sh = new T.Shape();
    outline.forEach(([y, z], i) => (i ? sh.lineTo(y * scale, z * scale) : sh.moveTo(y * scale, z * scale)));
    const geo = new T.ExtrudeGeometry(sh, { depth, bevelEnabled: false });
    geo.applyMatrix4(new T.Matrix4().makeBasis(new T.Vector3(1, 0, 0), new T.Vector3(0, 0, 1), new T.Vector3(0, 1, 0)));
    geo.translate(0, -depth / 2, 0);
    const m = new T.Mesh(geo, mat(T, color)); m.castShadow = true; return m;
  }
  lines(g, color = 0xe8e2d6) {
    const T = this.T, geo = new T.BufferGeometry();
    geo.setAttribute("position", new T.Float32BufferAttribute(new Array(6 * 16).fill(0), 3));
    const l = new T.LineSegments(geo, new T.LineBasicMaterial({ color })); g.add(l);
    return (pairs) => {
      const a = geo.attributes.position;
      pairs.forEach(([p, q], i) => { a.setXYZ(2 * i, p.x, p.y, p.z); a.setXYZ(2 * i + 1, q.x, q.y, q.z); });
      geo.setDrawRange(0, pairs.length * 2); a.needsUpdate = true; geo.computeBoundingSphere();
    };
  }
  /** Three pines round the dome to tie the hook's lines to. */
  anchors() {
    if (this._anchors) return this._anchors;
    const near = this.d.pines.filter(([x, y]) => Math.hypot(x, y) < 16);
    const pick = [90, 210, 330].map((deg) => near.reduce((best, t) => {
      const da = Math.abs(((Math.atan2(t[1], t[0]) * 180 / Math.PI - deg) + 540) % 360 - 180);
      return !best || da < best.da ? { t, da } : best;
    }, null).t);
    return (this._anchors = pick.map(([x, y, h]) => new this.T.Vector3(x, y, ground(x, y) + h * 0.55)));
  }
  /** Where the winch stands: on the ground under the right-hand anchor's line, in front of the dome. */
  winchAt() {
    const an = this.anchors().reduce((b, a) => (a.x - a.y > b.x - b.y ? a : b));
    const w = an.clone().setZ(0).normalize().multiplyScalar(this.lm.deck_r + 1.3);
    return w.setZ(ground(w.x, w.y) + 0.45);
  }
  pathDown(i) {
    // from the apex down through ring hub i to the base, always to the lowest neighbour
    const nb = (k) => this.edges.filter((e) => e.includes(k)).map((e) => (e[0] === k ? e[1] : e[0]));
    const path = [this.apexI, i];
    let cur = i;
    while (this.dv[cur].z > this.baseZ + 1e-3) {
      const next = nb(cur).filter((k) => !path.includes(k)).sort((a, b) => this.dv[a].z - this.dv[b].z)[0];
      if (next === undefined) break;
      path.push(next); cur = next;
    }
    return path.map((k) => this.dv[k].clone());
  }

  // ---------------------------------------------------------------- framing
  frame(stage) {
    const T = this.T, F = FRAMES[stage] || FRAMES.default;
    const tg = typeof F.target === "function" ? F.target(this) : V(T, F.target);
    // a phone frame is narrow: fitting the whole width would stand the camera in the forest, so it
    // frames the middle of the subject instead (halfPhone, or seven tenths of the width)
    const half = this.orient === "phone" ? (F.halfPhone ?? F.half * 0.7) : F.half;
    return { target: tg, dist: F.dist, half, dir: V(T, F.dir || [0.35, -0.9, 0.34]).normalize(), drift: 0 };
  }

  // ================================================================ the looks
  build_slices(g) {
    const T = this.T, d = this.d.pie, lab = this.labels.slices;
    this.deck(g); this.dome(g);
    const b = this.board(g, this.P.clone().setZ(1.45));
    const palette = { lot: 0xc0503f, financing: 0x7d7f88, overhead: 0x6a87b8, marketing: 0x8e6aa0, commission: 0xd7b85a, profit: 0xe27a3a };
    const tones = [0xd9a86c, 0xb98a55, 0xe0b47a, 0xa97c4b, 0xcf9c62, 0xb58650, 0xd8ab72, 0xa4774a];
    let k = 0;
    const slices = d.slices.map((s) => ({ ...s, color: s.build ? tones[k++ % tones.length] : (palette[s.key] || 0x999999) }));
    const pie = new Pie(T, { slices, radius: 0.95, depth: 0.14,
      labeler: (s) => this.label(`${s.label.split(":")[0].toUpperCase()} ${Math.round(s.share * 100)}%`, 0.15, GOLD) });
    b.add(pie.g);
    const total = this.tag(b, lab[0], new T.Vector3(0, -0.2, 1.3), 0.24);
    const pay = this.tag(b, lab[1], new T.Vector3(-0.55, -0.2, -1.25), 0.2, BLUET);
    const days = this.tag(b, lab[2], new T.Vector3(0.6, -0.2, -1.25), 0.2, BLUET);
    const a = this.actor(g, 1);
    return (p, t) => {
      const c = this.chapter, first = c ? this.cueT(d.cues[0].at) : 0;
      pie.pose(clamp((t - (c ? c.start : 0)) / Math.max(1, first - (c ? c.start : 0) - 0.4)),
        Object.fromEntries(d.cues.map((q) => [q.key, cueWeight(t, this.cueT(q.at))])));
      const fight = c ? clamp((t - this.cueT(d.fight_at)) / 1.6) : 0;
      pie.g.scale.setScalar(1 - 0.35 * ease(fight)); pie.g.position.z = -0.25 * ease(fight);
      total.visible = t > (c ? c.start + 1.0 : 0);
      pay.visible = days.visible = c ? t > this.cueT(d.payments_at) : false;
      a.pose({ at: [-1.6, -5.5, 0], t, walk: c ? { from: [-2.4, -5.7], to: [0.9, -4.1], t0: c.start + 0.5, t1: c.start + c.duration * 0.8 } : null,
               action: "idle", look: [0, 0, 1.6] });
    };
  }

  build_inputs(g) {
    const T = this.T;
    this.deck(g); this.dome(g);
    const a = this.actor(g, 2), lm = this.lm;
    return (p, t) => a.pose({ at: [1.5, -3.75, 0], yaw: 200, action: "measure", t, look: [0.9, -2.6, 0.7] });
  }

  /** The frame raised on its hook from three trees, the deck built under it, the frame let down onto it. */
  liftRig(g, { deckLast = false, hung = "bridle" } = {}) {
    const T = this.T, rig = new T.Group(); g.add(rig);
    const dome = this.dome(rig), deck = this.deck(rig);
    const hook = new T.Mesh(new T.TorusGeometry(0.08, 0.02, 8, 16), mat(T, 0x333333, { metalness: 0.7 }));
    rig.add(hook);
    const draw = this.lines(rig, 0xeae4d6);
    const anchors = this.anchors();
    return {
      dome, deck, hook,
      pose: (lift, deckGrow = 1) => {
        const dz = lift;
        dome.position.set(this.C.x, this.C.y, this.C.z + dz);
        deck.scale.set(1, 1, Math.max(1e-3, deckGrow)); deck.visible = deckGrow > 0.01;
        const top = this.dv[this.apexI].clone().setZ(this.top + dz + 1.6);
        hook.position.copy(top);
        const pairs = anchors.map((an) => [top, an]);
        const legs = hung === "apex" ? [this.apexI] : this.ring;
        for (const i of legs) pairs.push([top, this.dv[i].clone().setZ(this.dv[i].z + dz)]);
        draw(pairs);
      },
    };
  }

  build_order(g) {
    const T = this.T, lab = this.labels.order;
    const rig = this.liftRig(g, { deckLast: true });
    const a = this.actor(g, 3), wp = this.winchAt();
    const winch = new T.Mesh(new T.CylinderGeometry(0.12, 0.12, 0.3, 14), mat(T, 0x30343a, { metalness: 0.5 }));
    winch.position.copy(wp); g.add(winch);
    const before = this.tag(g, lab[0], new T.Vector3(0, -1.2, 5.2), 0.36, REDT);
    const last = this.tag(g, lab[1], new T.Vector3(0, -4.2, 1.2), 0.36, GREENT);
    return (p, t) => {
      // framed on the ground (no deck yet), hoisted, the deck built beneath, set down on it
      const z0 = -this.lm.deck_centre.z + 0.02, up = 1.0;
      rig.pose(z0 + (up - z0) * span(p, 0.2, 0.45) - up * span(p, 0.8, 0.95), span(p, 0.52, 0.78));
      before.visible = p < 0.55; last.visible = p > 0.55;
      a.pose({ at: [wp.x + 0.15, wp.y - 0.55, ground(wp.x, wp.y)], t, action: p > 0.18 && p < 0.97 ? "crank" : "idle",
               look: [wp.x, wp.y, wp.z], yaw: Math.atan2(0.15, 0.55) * 180 / Math.PI });
      winch.rotation.y = t * (p > 0.18 && p < 0.97 ? 4 : 0);
    };
  }

  build_harvest(g) {
    // One trunk's three passes side by side -- the whole trunk halved, a half slab quartered, a quarter
    // log halved (the pass the owner timed) -- each sawn as it is spoken, and a bar for every pass that
    // builds on its words: the owner's minutes, with cut area's smaller figure as a ghost beside them.
    const T = this.T, lm = this.lm, hv = this.d.harvest, lab = this.labels.harvest;
    this.deck(g); this.dome(g);
    const ax = lm.log_axis.clone().setZ(0).normalize(), side = new T.Vector3(ax.y, -ax.x, 0);
    const cam = new T.Vector3(0.7, -0.55, 0).normalize(), near = Math.sign(side.dot(cam)) || 1;
    const right = new T.Vector3(0.55, 0.7, 0).normalize();               // across the harvest camera's frame
    const r = lm.trunk_r * 1.1, L = 3.0, cradle = 0.16, gap = 1.35;
    const A0 = lm.log_end.clone().addScaledVector(ax, -0.2).setZ(0);
    const rows = [
      { key: "eighth", sector: 90, off: gap * near, z: cradle, dir: 1 },        // the timed pass, nearest
      { key: "halve", sector: 360, off: 0, z: cradle + r, dir: -1 },           // the whole trunk
      { key: "quarter", sector: 180, off: -gap * near, z: cradle, dir: 1 },    // a half slab, flat face down
    ].map((row) => {
      const A = A0.clone().addScaledVector(side, row.off), B = A.clone().addScaledVector(ax, -L);
      const [a, b] = row.dir > 0 ? [A, B] : [B, A];
      const rip = new Rip(T, { a: a.clone().setZ(row.z), b: b.clone().setZ(row.z), radius: r, sector: row.sector });
      g.add(rip.g);
      for (const k of [0.15, 0.85]) {
        const cr = new T.Mesh(new T.BoxGeometry(0.5, 0.16, 0.16), mat(T, 0x6e5238));
        cr.position.copy(A.clone().lerp(B, k)).setZ(0.08); cr.rotation.z = Math.atan2(ax.y, ax.x) + Math.PI / 2; g.add(cr);
      }
      const [c0, c1] = hv.rips[row.key];
      return { ...row, a, b, rip, cue: [c0, c1] };
    });
    // the builder stands on the far side of each piece, facing it and the camera
    const stand = side.clone().multiplyScalar(-near * 0.62), face = stand.clone().negate();
    const yaw = Math.atan2(-face.x, face.y) * 180 / Math.PI;
    // the bars, beyond the pieces
    const mid = A0.clone().addScaledVector(ax, -L / 2).addScaledVector(side, -near * (gap + 2.1));
    const top = Math.max(...hv.bars.map((b) => b.min)), H = 1.45 / top;
    const ghostMat = new T.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.16, depthWrite: false });
    const bars = hv.bars.map((b, i) => {
      const at = mid.clone().addScaledVector(right, (i - 1) * 1.0);
      at.z = ground(at.x, at.y);
      const m = new T.Mesh(new T.BoxGeometry(0.4, 0.4, 1), mat(T, b.timed ? 0x5fbf7f : WOOD_DARK, { roughness: 0.6 }));
      m.material = m.material.clone();                                  // its own, so only it glows
      m.position.copy(at); g.add(m);
      let ghost = null;
      if (b.area_min < b.min - 1e-6) {
        ghost = new T.Mesh(new T.BoxGeometry(0.46, 0.46, b.area_min * H), ghostMat);
        ghost.position.copy(at).setZ(at.z + b.area_min * H / 2);
        ghost.add(new T.LineSegments(new T.EdgesGeometry(ghost.geometry), new T.LineBasicMaterial({ color: 0xffffff })));
        g.add(ghost);
      }
      const tg = this.tag(g, b.label, at.clone().setZ(at.z + b.min * H + 0.28), 0.17, b.timed ? GREENT : INK);
      return { m, ghost, tg, h: b.min * H, at, cue: b.cue };
    });
    const areaTag = this.tag(g, hv.area_label, mid.clone().addScaledVector(right, -1.0).addScaledVector(side, near * 0.9).setZ(0.08), 0.13, BLUET);
    const totals = lab.map((txt, i) => this.tag(g, txt, mid.clone(), 0.17, i === 0 ? GOLD : INK));
    // beside the bars on a wide frame, above them on a phone
    // a phone frame is narrow: the bars move round behind the logs, the totals above them
    const midPhone = mid.clone().addScaledVector(right, 1.7);
    const placeBars = (phone) => {
      const base = phone ? midPhone : mid;
      bars.forEach((q, i) => {
        const at = base.clone().addScaledVector(right, (i - 1) * (phone ? 0.95 : 1.0));
        at.z = ground(at.x, at.y);
        q.at.copy(at); q.m.position.x = at.x; q.m.position.y = at.y;
        if (q.ghost) { q.ghost.position.x = at.x; q.ghost.position.y = at.y; q.ghost.position.z = at.z + q.ghost.geometry.parameters.depth / 2; }
        q.tg.position.copy(at).setZ(at.z + q.h + 0.28);
      });
      areaTag.position.copy(base).addScaledVector(right, -1.0).addScaledVector(side, near * 0.9).setZ(0.08);
      totals.forEach((tg, i) => tg.position.copy(phone ? midPhone.clone().setZ(2.95 - 0.28 * i)
        : mid.clone().addScaledVector(right, 2.35).setZ(1.75 - 0.3 * i)));
    };
    const a = this.actor(g, 4);
    return (p, t) => {
      const c = this.chapter, D = c && c.duration ? c.duration : 20;
      const tOf = (pp) => t + (pp - p) * D;
      const P = (cue) => this.pSaid(cue[0], cue[1]);
      // the three rips in the order the words take them; between them the builder steps to the next piece
      const spans = rows.map((row, i) => {
        const p0 = P(row.cue[0]) + (i ? 0.035 : 0.005), p1 = Math.max(p0 + 0.04, P(row.cue[1]) - 0.01);
        return { row, p0, p1 };
      });
      let pose = null;
      spans.forEach(({ row, p0, p1 }, i) => {
        const cut = span(p, p0, p1);
        const at = row.rip.pose(cut, span(p, p1, p1 + 0.05), t);
        if (p >= p0 && p < p1) {
          const from = row.a.clone().add(stand), to = row.b.clone().add(stand);
          pose = { at: [at.x + stand.x, at.y + stand.y, 0], action: "saw", walk: { from: [from.x, from.y], to: [to.x, to.y], t0: tOf(p0), t1: tOf(p1) } };
        } else if (p >= p1 && i + 1 < spans.length && p < spans[i + 1].p0) {
          const from = row.b.clone().add(stand), to = spans[i + 1].row.a.clone().add(stand);
          const k = span(p, p1, spans[i + 1].p0);
          pose = { at: [from.x + (to.x - from.x) * k, from.y + (to.y - from.y) * k, 0], action: "idle",
                   walk: { from: [from.x, from.y], to: [to.x, to.y], t0: tOf(p1), t1: tOf(spans[i + 1].p0) } };
        }
      });
      if (!pose) {
        const first = spans[0], last = spans[spans.length - 1];
        const where = p < first.p0 ? first.row.a : last.row.b;
        pose = { at: [where.x + stand.x, where.y + stand.y, 0], action: p < first.p0 ? "idle" : "think", walk: null };
      }
      a.pose({ ...pose, yaw, t });
      placeBars(this.orient === "phone");
      // the bars build on their words; the one being said lifts its colour
      bars.forEach((q) => {
        const k = outBack(span(p, P(q.cue) - 0.01, P(q.cue) + 0.05));
        q.m.scale.set(1, 1, Math.max(1e-3, q.h * k)); q.m.position.z = q.at.z + q.h * k / 2; q.m.visible = k > 0.001;
        q.tg.visible = k > 0.85;
        const w = this.said(q.cue[0], t, 3.4);
        q.m.material.emissive.setRGB(0.5 * w, 0.36 * w, 0.12 * w);
      });
      const ghostOn = p > P(hv.area);
      bars.forEach((q) => q.ghost && (q.ghost.visible = ghostOn));
      areaTag.visible = ghostOn;
      totals.forEach((tg, i) => (tg.visible = p > P(hv.totals[i])));
    };
  }

  build_forces(g) {
    const T = this.T, ax = this.d.dome.axial, lab = this.labels.forces;
    this.deck(g);
    const dome = this.dome(g, { colorOf: (i) => (ax[i] > 0 ? PULL : PUSH), r: 0.05 });
    const C = this.C;
    // load running down every pushed member, pull circulating round the base ring
    const down = [], ring = [];
    this.edges.forEach(([a, b], i) => {
      const [hi, lo] = this.dv[a].z >= this.dv[b].z ? [a, b] : [b, a];
      if (ax[i] <= 0) down.push([this.dv[hi], this.dv[lo]]);
    });
    for (const i of this.d.dome.base) { const [a, b] = this.edges[i]; ring.push([this.dv[a], this.dv[b]]); }
    const fd = new Flow(T, { paths: down, color: 0xd8ecff, count: 3, size: 0.05, length: 0.2 });
    const fr = new Flow(T, { paths: ring, color: 0xffe2b0, count: 3, size: 0.055, length: 0.22 });
    g.add(fd.g, fr.g);
    const t1 = this.tag(g, lab[0], C.clone().add(new T.Vector3(-1.2, -2.2, 2.4)), 0.2, BLUET);
    const t2 = this.tag(g, lab[1], C.clone().add(new T.Vector3(1.4, -2.6, 0.9)), 0.2, GOLD);
    const t3 = this.tag(g, lab[2], C.clone().add(new T.Vector3(0, -3.6, -0.15)), 0.2, GOLD);
    const a = this.actor(g, 5);
    return (p, t) => {
      fd.pose(span(p, 0.25, 0.45), t, 0.5); fr.pose(span(p, 0.5, 0.65), t, 0.25);
      t1.visible = p > 0.35; t2.visible = p > 0.5; t3.visible = p > 0.62;
      a.pose({ at: [0.8, -4.3, 0], t, action: p > 0.45 ? "point" : "idle", look: [0, -2.9, 0.7], yaw: 160 });
    };
  }

  build_sixteenth(g) {
    const T = this.T, W = this.d.wedges, lab = this.labels.sixteenth, lm = this.lm;
    this.deck(g); this.dome(g, { r: 0.032 });
    const b = this.board(g, this.E.clone().setZ(0.95), [2.2, 1.1, 0.25]);
    const s16 = this.wedge(W["16"], { scale: 3 }), s8 = this.wedge(W["8"], { scale: 3, color: WOOD_DARK });
    s16.position.set(-0.55, 0, 0); s8.position.set(0.55, 0, 0); b.add(s16, s8);
    this.tag(b, lab[0], new T.Vector3(-0.55, -0.2, -0.22), 0.16); this.tag(b, lab[1], new T.Vector3(0.55, -0.2, -0.22), 0.16);
    const tri = new T.Group(), L = lm.long_member;
    for (let k = 0; k < 3; k++) {
      const a0 = (k / 3) * Math.PI * 2 + Math.PI / 2, a1 = ((k + 1) / 3) * Math.PI * 2 + Math.PI / 2, rr = L / Math.sqrt(3);
      const p0 = new T.Vector3(Math.cos(a0) * rr, 0, Math.sin(a0) * rr), p1 = new T.Vector3(Math.cos(a1) * rr, 0, Math.sin(a1) * rr);
      const m = new T.Mesh(new T.BoxGeometry(p0.distanceTo(p1), 0.06, 0.05), mat(T, WOOD));
      m.position.copy(p0.clone().add(p1).multiplyScalar(0.5)); m.rotation.y = -Math.atan2(p1.z - p0.z, p1.x - p0.x); tri.add(m);
    }
    const a = this.actor(g, 6);
    a.hold("tri", tri, 1, [0.25, 0.05, 0.25]);
    const tag = this.tag(g, lab[2], new T.Vector3(0, -3.5, 2.6), 0.18, GOLD);
    return (p, t) => {
      const c = this.chapter;
      a.pose({ at: [lm.stack.x, lm.stack.y + 1, 0], t, action: "carry",
               walk: c ? { from: [lm.stack.x + 0.4, lm.stack.y + 1.2], to: [0.7, -3.75], t0: c.start + 0.8, t1: c.start + c.duration * 0.85 } : null });
      tag.visible = p > 0.3;
      b.rotation.z = Math.atan2(this.across.y, this.across.x) + 0.12 * Math.sin(t * 0.6);
    };
  }

  build_demand(g) {
    const T = this.T, ax = this.d.dome.axial;
    this.deck(g);
    let worst = 0; ax.forEach((v, i) => { if (v < ax[worst]) worst = i; });
    const dome = this.dome(g, { r: 0.032, colorOf: (i) => (i === worst ? 0xff7a5c : WOOD) });
    const a = this.actor(g, 7);
    const base = this.d.dome.base.map((i) => this.edges[i][0]).map((k) => this.dv[k]).sort((u, v) => u.y - v.y)[0];
    return (p, t) => {
      dome.userData.struts.material.emissive.setRGB(0.12 + 0.1 * Math.sin(t * 4), 0.04, 0.02);
      a.pose({ at: [base.x + 0.15, base.y - 0.55, base.z - 0.02], yaw: 0, action: "hammer", t, look: [base.x, base.y, base.z + 0.1] });
    };
  }

  /** The cross-section of one triangle's edge: the first ring and the inner ring, both sides, and a panel. */
  build_flip(g) {
    const T = this.T, W = this.d.wedges["16"], lab = this.labels.flip, S = 4.4;
    this.deck(g); this.dome(g);
    const b = this.board(g, this.E.clone().setZ(0.7), [3.6, 2.5, 0.75]);
    const r = 0.1524 * S, al = Math.PI / 16;
    const half = 1.35;                                   // half the board's width, to the first ring's points
    const mk = (color) => this.wedge(W, { scale: S, color, depth: 0.32 });
    const OL = mk(WOOD), OR = mk(WOOD), IL = mk(0xe0b27c), IR = mk(0xe0b27c);
    // the first ring: points in (down), faces leaning into the opening as they go out
    OL.position.set(-half, 0, 0); OR.position.set(half, 0, 0); b.add(OL, OR, IL, IR);
    // the inner ring, both in: touching the first ring's bark corner; flipped: point up, flush
    const inX = 2 * r * Math.sin(al), flipX = r * Math.tan(al);
    const gapL = new T.Mesh(new T.ShapeGeometry(tri(T, [0, 0], [r * Math.sin(al), r * Math.cos(al)], [inX, 0])),
      new T.MeshBasicMaterial({ color: RED, transparent: true, opacity: 0.55, side: T.DoubleSide }));
    gapL.rotation.x = Math.PI / 2; gapL.position.set(-half, -0.17, 0); b.add(gapL);
    const panel = new T.Mesh(new T.BoxGeometry(2 * (half - flipX - r * Math.sin(al)) + 0.04, 0.3, 0.1), mat(T, FOAM));
    b.add(panel);
    const t1 = this.tag(b, lab[0], new T.Vector3(-half + 0.2, -0.35, r + 0.45), 0.2, REDT);
    const t2 = this.tag(b, lab[1], new T.Vector3(-half + 0.2, -0.35, r + 0.45), 0.2, GREENT);
    const t3 = this.tag(b, lab[2], new T.Vector3(0, -0.35, r + 0.95), 0.22, GOLD);
    const a = this.actor(g, 8), foam = new T.Mesh(new T.BoxGeometry(0.9, 0.05, 0.6), mat(T, FOAM));
    a.hold("foam", foam, 1, [0.25, 0.2, 0.3]);
    return (p, t) => {
      const k = span(p, 0.42, 0.62);                    // the flip
      for (const [m, s] of [[IL, -1], [IR, 1]]) {
        const x0 = s * (half - inX), x1 = s * (half - flipX), lift = 0.35 * Math.sin(Math.PI * k);
        m.position.set(x0 + (x1 - x0) * k, 0, (r) * ease(k) + lift);
        m.rotation.set(0, Math.PI * ease(k) * s, 0);
      }
      gapL.visible = p < 0.46; gapL.material.opacity = 0.35 + 0.25 * Math.sin(t * 5);
      t1.visible = p > 0.12 && p < 0.46; t2.visible = p > 0.62; t3.visible = p > 0.72;
      const kd = span(p, 0.76, 0.92);
      dropIn(panel, new T.Vector3(0, 0, r + 1.3), new T.Vector3(0, 0, r * 0.55), kd); panel.visible = p > 0.74;
      a.pose({ at: [1.2, -2.85, 0.62], yaw: 200, action: p > 0.7 ? "lift" : "idle", t, look: [0.6, -1.9, 2.2] });
      foam.visible = p > 0.68;
    };
  }

  build_seat(g) {
    const T = this.T, lab = this.labels.seat, rows = this.d.rows;
    this.deck(g); const dome = this.dome(g);
    const C = this.C, panels = [], inner = [];
    for (const f of this.faces) {
      const [A, B, Cc] = f.map((i) => this.dv[i]);
      const mid = A.clone().add(B).add(Cc).multiplyScalar(1 / 3);
      const n = new T.Vector3().crossVectors(B.clone().sub(A), Cc.clone().sub(A)).normalize();
      if (n.dot(mid.clone().sub(C)) < 0) n.negate();
      const ins = (P, k) => P.clone().lerp(mid, k);
      inner.push([ins(A, 0.16), ins(B, 0.16)], [ins(B, 0.16), ins(Cc, 0.16)], [ins(Cc, 0.16), ins(A, 0.16)]);
      const geo = new T.BufferGeometry().setFromPoints([ins(A, 0.24), ins(B, 0.24), ins(Cc, 0.24)].map((P) => P.clone().sub(mid)));
      geo.setIndex([0, 1, 2]); geo.computeVertexNormals();
      const m = new T.Mesh(geo, new T.MeshStandardMaterial({ color: FOAM, side: T.DoubleSide, roughness: 0.8 }));
      g.add(m);
      const rowIdx = rows.reduce((bi, r, i) => (Math.abs(r.z - (mid.z - C.z)) < Math.abs(rows[bi].z - (mid.z - C.z)) ? i : bi), 0);
      panels.push({ m, mid, n, row: rowIdx });
    }
    g.add(this.struts(inner.map(([p, q]) => [p, q, 0xe0b27c]), 0.028));
    const wind = new Flow(T, { paths: [0, 1, 2, 3, 4, 5].map((k) => { const a = k * Math.PI / 3; return [C.clone().add(new T.Vector3(Math.cos(a) * 0.9, Math.sin(a) * 0.9, this.R * 0.95)), C.clone().add(new T.Vector3(Math.cos(a) * 1.4, Math.sin(a) * 1.4, this.R * 1.9))]; }),
                              color: 0xcfe7ff, count: 4 });
    g.add(wind.g);
    const cap = this.skinCap(g, 0.0);
    const t1 = this.tag(g, lab[0], C.clone().add(new T.Vector3(0, -2.4, 2.75)), 0.18, GREENT);
    const t2 = this.tag(g, lab[1], C.clone().add(new T.Vector3(0, -3.3, 0.15)), 0.18, INK);
    const t3 = this.tag(g, lab[2], C.clone().add(new T.Vector3(0, -1.2, this.R + 1.3)), 0.2, REDT);
    const a = this.actor(g, 9), foam = new T.Mesh(new T.BoxGeometry(0.7, 0.04, 0.5), mat(T, FOAM));
    a.hold("foam", foam, 1, [0.25, 0.2, 0.3]);
    return (p, t) => {
      panels.forEach((q) => {
        const k = clamp((p - 0.08 - q.row * 0.07) / 0.12);
        dropIn(q.m, q.mid.clone().addScaledVector(q.n, 0.8).add(new T.Vector3(0, 0, 0.4)), q.mid.clone().addScaledVector(q.n, -0.02), k);
        const w = rows[q.row].into;
        q.m.material.emissive.setRGB(0.25 * w * span(p, 0.45, 0.55), 0.18 * w * span(p, 0.45, 0.55), 0.05);
      });
      wind.pose(span(p, 0.7, 0.8), t, 0.6);
      cap.material.opacity = 0.5 * span(p, 0.84, 0.95);
      t1.visible = p > 0.3; t2.visible = p > 0.48; t3.visible = p > 0.7;
      a.pose({ at: [-1.1, -3.55, 0.62], yaw: 160, action: "lift", t, look: [-0.6, -2.2, 1.6] });
    };
  }

  /** A short length of seam in section: two panels' wedges meeting at their bark, the V between. */
  seamPiece(sector, gapDeg, { scale = 3.2, depth = 0.9, color = WOOD } = {}) {
    const T = this.T, grp = new T.Group(), d = 0.1524 * scale, h = (gapDeg * Math.PI / 180) / 2, s = sector * Math.PI / 180;
    for (const side of [-1, 1]) {
      const point = [side * d * Math.sin(h), -d * Math.cos(h)], u = [-side * Math.sin(h), Math.cos(h)];
      const pts = [point];
      for (let i = 0; i <= 16; i++) {
        const a = side * s * (i / 16), c = Math.cos(a), sn = Math.sin(a);
        pts.push([point[0] + d * (c * u[0] - sn * u[1]), point[1] + d * (sn * u[0] + c * u[1])]);
      }
      const m = this.wedge(pts.map(([y, z]) => [y / scale, z / scale]), { scale, depth, color });
      grp.add(m);
    }
    grp.userData = { d, h };
    return grp;
  }

  build_room(g) {
    const T = this.T, sd = this.d.seam, lab = this.labels.room;
    this.deck(g); this.dome(g);
    const b = this.board(g, this.E.clone().setZ(1.7), [3.4, 2.2, -0.35]);
    const s8 = this.seamPiece(45, sd.gap8, { scale: 4.2 }), s16 = this.seamPiece(22.5, sd.gap16, { scale: 4.2 });
    s8.position.set(-0.9, 0, 0); s16.position.set(0.9, 0, 0); b.add(s8, s16);
    const d = s8.userData.d, h = s8.userData.h;
    const air = new Flow(T, { paths: [[new T.Vector3(-0.9, -0.6, -d * 0.62), new T.Vector3(-0.9, 0.6, -d * 0.62)]], color: 0xffc56b, count: 5, size: 0.035 });
    b.add(air.g);
    const t1 = this.tag(b, lab[0], new T.Vector3(-0.9, -0.5, -d - 0.22), 0.19, GREENT);
    const t2 = this.tag(b, lab[1], new T.Vector3(0.9, -0.5, -d - 0.22), 0.19, INK);
    const a = this.actor(g, 10);
    return (p, t) => {
      air.pose(span(p, 0.3, 0.4), t, 0.4);
      t1.visible = p > 0.3; t2.visible = p > 0.5;
      a.pose({ at: [1.1, -2.9, 0.62], yaw: 200, action: "measure", t, look: [0.7, -2.0, 1.0] });
    };
  }

  build_steel(g) {
    const T = this.T, sd = this.d.seam, lab = this.labels.steel;
    this.deck(g);
    const dome = this.dome(g);
    const steel = this.dome(g, { r: 0.018, color: STEEL, hubs: false, scale: 0.985 });
    const b = this.board(g, this.E.clone().setZ(1.75), [3.4, 2.4, -0.3]);
    const sp = this.seamPiece(45, sd.gap8, { scale: 5.0, depth: 1.0 }); b.add(sp);
    const d = sp.userData.d, h = sp.userData.h, open = 2 * d * Math.sin(h), tab = (sd.tab_in * 0.0254) * 5.0, bar = 0.025;
    // the liner: a flat bar under the V, its edges folded up round both wedges' points
    const liner = new T.Group();
    const flat = new T.Mesh(new T.BoxGeometry(open + 2 * tab, 1.0, bar), mat(T, STEEL, { metalness: 0.6, roughness: 0.4 }));
    flat.position.set(0, 0, -d * Math.cos(h) - bar / 2); liner.add(flat);
    b.add(liner);
    const outline = [];
    for (const side of [-1, 1]) {
      const pt = [side * d * Math.sin(h), -d * Math.cos(h)], u = [-side * Math.sin(h), Math.cos(h)], sec = Math.PI / 4;
      outline.push(pt);
      for (let i = 0; i <= 16; i++) { const a = side * sec * (i / 16), c = Math.cos(a), sn = Math.sin(a); outline.push([pt[0] + d * (c * u[0] - sn * u[1]), pt[1] + d * (sn * u[0] + c * u[1])]); }
    }
    const zb = -d * Math.cos(h) - bar, xw = open / 2 + tab;
    outline.push([-xw, zb], [xw, zb]);
    const loop = hull(outline).map(([x, z]) => { const m = Math.hypot(x, z + d * 0.4) || 1; return [x + 0.008 * x / m, 0, z + 0.008 * (z + d * 0.4) / m]; });
    const bands = [-0.35, 0, 0.35].map((y) => { const bd = new Band(T, { loop: loop.map(([x, , z]) => [x, y, z]), radius: 0.009 }); b.add(bd.g); return bd; });
    // the capped V is a duct: air running the length of the seam
    const air = new Flow(T, { paths: [[new T.Vector3(0, -0.5, -d * 0.66), new T.Vector3(0, 0.5, -d * 0.66)]], color: 0xffc56b, count: 5, size: 0.03 });
    b.add(air.g);
    const tags = lab.map((s, i) => this.tag(b, s, new T.Vector3(-1.25, -0.5, 0.25 - 0.3 * i), 0.19, i === 1 ? GREENT : INK));
    const a = this.actor(g, 11);
    return (p, t) => {
      liner.scale.set(1, Math.max(1e-3, span(p, 0.08, 0.26)), 1);
      air.pose(span(p, 0.2, 0.3), t, 0.4);
      bands.forEach((bd, i) => bd.pose(span(p, 0.3 + 0.08 * i, 0.42 + 0.08 * i)));
      steel.visible = p > 0.55; steel.userData.struts.material.emissive.setRGB(0.3 * span(p, 0.55, 0.7), 0.32 * span(p, 0.55, 0.7), 0.35 * span(p, 0.55, 0.7));
      tags.forEach((s, i) => (s.visible = p > 0.4 + 0.15 * i));
      a.pose({ at: [this.E.x + 1.05, this.E.y + 0.55, 0], yaw: 120, action: "strap", t, look: [this.E.x, this.E.y, 1.4] });
    };
  }

  /** The stove, its chimney up through the apex, and what flows: smoke, then warm air. */
  build_heat(g) {
    const T = this.T, lab = this.labels.heat, C = this.C;
    this.deck(g); const dome = this.dome(g);
    const stoveAt = new T.Vector3(0.55, 0.35, this.lm.deck_centre.z);
    const stove = new T.Mesh(new T.BoxGeometry(0.5, 0.45, 0.6), mat(T, 0x2b2d31, { metalness: 0.4 }));
    stove.position.copy(stoveAt).setZ(stoveAt.z + 0.3); g.add(stove);
    const fire = new T.Mesh(new T.PlaneGeometry(0.3, 0.22), new T.MeshBasicMaterial({ color: 0xff7a2a }));
    fire.position.copy(stoveAt).add(new T.Vector3(0, -0.226, 0.28)); fire.rotation.x = Math.PI / 2; g.add(fire);
    const apex = this.dv[this.apexI];
    const flueTop = apex.clone().setZ(apex.z + 1.0);
    const pipePts = [stoveAt.clone().setZ(stoveAt.z + 0.6), stoveAt.clone().setZ(stoveAt.z + 1.4), apex.clone().setZ(apex.z - 0.3), flueTop];
    const pipeCurve = new T.CatmullRomCurve3(pipePts);
    g.add(new T.Mesh(new T.TubeGeometry(pipeCurve, 40, 0.075, 12), mat(T, 0x5d6168, { metalness: 0.6 })));
    const jacket = new T.Mesh(new T.CylinderGeometry(0.16, 0.16, 0.9, 16, 1, true), new T.MeshStandardMaterial({ color: STEEL, transparent: true, opacity: 0.55, side: T.DoubleSide, metalness: 0.5 }));
    jacket.rotation.x = Math.PI / 2; jacket.position.copy(apex.clone().setZ(apex.z - 0.75)).lerp(stoveAt.clone().setZ(apex.z - 0.75), 0.15); g.add(jacket);
    const paths = this.ring.map((i) => this.pathDown(i));
    const smoke = new Flow(T, { paths, color: 0xb9b9c2, count: 8, size: 0.065, length: 0.28 });
    const warm = new Flow(T, { paths, color: (s) => (s < 0.5 ? 0xff8a2a : 0xffd27a), count: 8, size: 0.065, length: 0.28 });
    const up = new Flow(T, { paths: [pipePts], color: 0xb9b9c2, count: 12, size: 0.07, length: 0.3 });
    g.add(smoke.g, warm.g, up.g);
    const potM = pot(T); potM.position.copy(stoveAt).setZ(stoveAt.z + 0.68); g.add(potM);
    const tags = lab.map((s, i) => this.tag(g, s, C.clone().add(new T.Vector3(-0.2, -3.1, 3.1 - 0.34 * i)), 0.17, i < 2 ? REDT : GREENT));
    const a = this.actor(g, 12);
    return (p, t) => {
      const before = p < 0.5;
      smoke.pose(before ? span(p, 0.1, 0.2) : 0, t, 0.25);
      warm.pose(before ? 0 : span(p, 0.62, 0.72), t, 0.25);
      up.pose(before ? 0 : span(p, 0.52, 0.6), t, 0.5);
      dome.userData.struts.material.emissive.setRGB(before ? 0.35 * span(p, 0.15, 0.3) * (0.8 + 0.2 * Math.sin(t * 3)) : 0, before ? 0.06 * span(p, 0.15, 0.3) : 0, 0);
      jacket.visible = !before;
      fire.material.color.setHSL(0.06 + 0.02 * Math.sin(t * 13), 1, 0.5 + 0.08 * Math.sin(t * 17));
      tags.forEach((s, i) => (s.visible = i < 2 ? (before && p > 0.15 + 0.12 * i) : (!before && p > 0.6 + 0.12 * (i - 2))));
      a.pose({ at: [stoveAt.x - 0.05, stoveAt.y - 0.62, stoveAt.z], yaw: 0, action: "stir", t, look: [stoveAt.x, stoveAt.y, stoveAt.z + 0.7] });
    };
  }

  /** The wooden key: one seam three times -- as drawn, and a quarter and a half inch wide -- each
   *  with its key driven home blow by blow; the wider the seam, the deeper it goes. Then the bands. */
  build_key(g) {
    const T = this.T, k = this.d.key, lab = this.labels.key;
    this.deck(g); this.dome(g);
    const sc = 3.4, IN = 0.0254 * sc, h = (k.v_deg * Math.PI / 180) / 2, d = k.depth_in * IN;
    const keyLen = d * Math.cos(h) + k.extra_in * IN, w = keyLen * Math.tan(h);
    const b = this.board(g, this.E.clone().setZ(1.6), [3.9, 2.4, -0.25]);
    const pieces = k.slack_in.map((s, i) => {
      const grp = new T.Group(); grp.position.set((i - 1) * 1.22, 0, 0); b.add(grp);
      const pair = this.seamPiece(45, k.v_deg, { scale: sc, depth: 0.62 });
      pair.children.forEach((m, j) => (m.position.x = (j === 0 ? -1 : 1) * s * IN / 2));
      grp.add(pair);
      const key = this.wedge([[0, 0], [w, -keyLen], [-w, -keyLen]], { depth: 0.66, color: KEYWOOD });
      key.material = key.material.clone(); grp.add(key);
      const seat = new T.Vector3(0, 0, s * IN * k.sink_per_in), from = seat.clone().setZ(seat.z - 0.5);
      // the band's path: round both wedges' bark and the key's back
      const pts = [];
      for (const sd of [-1, 1]) {
        const pt = [sd * (d * Math.sin(h) + s * IN / 2), -d * Math.cos(h)], u = [-sd * Math.sin(h), Math.cos(h)];
        for (let n = 0; n <= 16; n++) {
          const a = sd * (Math.PI / 4) * (n / 16), c = Math.cos(a), sn = Math.sin(a);
          pts.push([pt[0] + d * (c * u[0] - sn * u[1]), pt[1] + d * (sn * u[0] + c * u[1])]);
        }
        pts.push(pt);
      }
      pts.push([w, seat.z - keyLen], [-w, seat.z - keyLen]);
      const loop = hull(pts).map(([x, z]) => { const m = Math.hypot(x, z + d * 0.4) || 1; return [x + 0.01 * x / m, 0, z + 0.01 * (z + d * 0.4) / m]; });
      const bands = [-0.2, 0.2].map((y) => { const bd = new Band(T, { loop: loop.map(([x, , z]) => [x, y, z]), radius: 0.008 }); grp.add(bd.g); return bd; });
      const tg = this.tag(grp, k.labels[i], new T.Vector3(0, -0.4, 0.42), 0.105, i ? GOLD : INK);
      return { grp, key, seat, from, bands, tg, cue: k.drive[i] };
    });
    const tags = lab.map((txt, i) => this.tag(b, txt, new T.Vector3(i ? 0.95 : -0.95, -0.45, -1.12), 0.16, i ? GREENT : GOLD));
    const panel = b.children[0];
    // a phone stacks the three seams, smaller, above the sheet; its sheet carries the two summary tags
    const layout = (phone) => {
      pieces.forEach((q, i) => { q.grp.position.set(phone ? 0 : (i - 1) * 1.22, 0, phone ? 0.62 - 0.78 * i : 0); q.grp.scale.setScalar(phone ? 0.68 : 1); });
      panel.scale.set(phone ? 1.45 / 3.9 : 1, phone ? 2.75 / 2.4 : 1, 1);
      panel.position.z = phone ? -0.16 : -0.25;
      tags.forEach((tg) => (tg.userData.phoneHide = phone));
    };
    const a = this.actor(g, 13);
    const standWide = this.E.clone().addScaledVector(this.across, 2.25).addScaledVector(this.facing, -0.25);
    const standPhone = this.E.clone().addScaledVector(this.across, 1.15).addScaledVector(this.facing, -0.2);
    const face = this.across.clone().negate();
    const yaw = Math.atan2(-face.x, face.y) * 180 / Math.PI;
    return (p, t) => {
      const c = this.chapter, D = c && c.duration ? c.duration : 20;
      const P = (cue) => this.pSaid(cue[0], cue[1]);
      const phone = this.orient === "phone";
      layout(phone);
      const standAt = phone ? standPhone : standWide;
      const lock = this.said(k.lock[0], t, 4);
      pieces.forEach((q) => {
        const t0 = nextBlow(t + (P(q.cue) - p) * D);
        const hit = drive(q.key, q.from, q.seat, t, t0);
        q.tg.visible = t > t0 + 5 * HAMMER_EVERY;
        q.bands.forEach((bd, j) => bd.pose(span(p, P(k.bands) - 0.02 + 0.03 * j, P(k.bands) + 0.06 + 0.03 * j)));
        q.key.material.emissive.setRGB(0.55 * hit + 0.4 * lock, 0.38 * hit + 0.26 * lock, 0.1 * hit);
      });
      tags[0].visible = !phone && p > P(k.lock); tags[1].visible = !phone && p > P(k.cash);
      a.pose({ at: [standAt.x, standAt.y, 0], yaw, action: "hammer", t, look: [this.E.x, this.E.y, 1.3] });
    };
  }

  build_layers(g) {
    const T = this.T, lab = this.labels.layers, k = (this.R - this.d.layer.depth_m) / this.R;
    this.deck(g); this.dome(g);
    const inner = this.dome(g, { scale: k, color: 0xe0b27c, r: 0.032 });
    const ties = this.struts(this.dv.map((v) => [v, this.C.clone().add(v.clone().sub(this.C).multiplyScalar(k)), STEEL]), 0.015);
    g.add(ties);
    const tags = lab.map((s, i) => this.tag(g, s, this.C.clone().add(new T.Vector3(0, -3.0, 2.8 - 0.3 * i)), 0.18, i ? GREENT : INK));
    const a = this.actor(g, 13);
    return (p, t) => {
      const e = span(p, 0.12, 0.45);
      inner.scale.setScalar(Math.max(1e-3, 0.6 + 0.4 * e)); inner.visible = e > 0.01;
      ties.visible = p > 0.5; tags[0].visible = p > 0.3; tags[1].visible = p > 0.55;
      const c = this.chapter, ang = c ? -1.9 + 1.6 * clamp((t - c.start) / c.duration) : -1.9;
      a.pose({ at: [Math.cos(ang) * 2.4, Math.sin(ang) * 2.4, 0.62], t, action: "idle",
               walk: c ? { from: [Math.cos(-2.2) * 2.6, Math.sin(-2.2) * 2.6, 0.62], to: [Math.cos(-0.6) * 2.6, Math.sin(-0.6) * 2.6, 0.62], t0: c.start + 0.5, t1: c.start + c.duration * 0.9 } : null,
               look: [0, 0, 1.6] });
    };
  }

  build_lift(g) {
    const T = this.T, lab = this.labels.lift;
    const rig = this.liftRig(g, { hung: "bridle" });
    const wp = this.winchAt();
    const winch = new T.Mesh(new T.CylinderGeometry(0.12, 0.12, 0.3, 14), mat(T, 0x30343a, { metalness: 0.5 }));
    winch.position.copy(wp); g.add(winch);
    const tags = lab.map((s, i) => this.tag(g, s, this.C.clone().add(new T.Vector3(-3.0, -2.4, 4.6 - 0.62 * i)), 0.48, [INK, REDT, GREENT][i]));
    const a = this.actor(g, 14);
    return (p, t) => {
      rig.pose(1.3 * span(p, 0.15, 0.7));
      winch.rotation.y = t * (p > 0.15 && p < 0.7 ? 4 : 0);
      tags.forEach((s, i) => (s.visible = p > 0.2 + 0.18 * i));
      a.pose({ at: [wp.x + 0.15, wp.y - 0.55, ground(wp.x, wp.y)], yaw: Math.atan2(0.15, 0.55) * 180 / Math.PI, t,
               action: p > 0.12 && p < 0.72 ? "crank" : "idle", look: [wp.x, wp.y, wp.z] });
    };
  }

  build_skin(g) {
    const T = this.T, lab = this.labels.skin;
    this.deck(g); this.dome(g); this.skinCap(g, 0.5);
    // a cloth panel on a frame in front of the dome, leaning back
    const at = this.E.clone().setZ(0.25), w = 1.9, h = 1.3;
    const u = this.across.clone().multiplyScalar(w), lean = new T.Vector3(0, 0, h).addScaledVector(this.facing, -h * 0.45);
    const p0 = at.clone().addScaledVector(u, -0.5).add(lean), p1 = p0.clone().add(u), p3 = at.clone().addScaledVector(u, -0.5), p2 = p3.clone().add(u);
    const sp = new Spray(T, { corners: [p0, p1, p2, p3] }); g.add(sp.g);
    const fr = this.struts([[p0, p1], [p1, p2], [p2, p3], [p3, p0]].map(([a, b]) => [a, b, WOOD_DARK]), 0.025); g.add(fr);
    const rain = new Rain(T, { centre: at.clone().add(new T.Vector3(0, 0.2, 0)), size: [2.4, 1.6], top: 2.6,
      beads: { origin: p0.clone().addScaledVector(u, 0.02), across: u.clone().multiplyScalar(0.62), down: p3.clone().sub(p0), w: 1, h: p3.distanceTo(p0) } });
    g.add(rain.g);
    const tags = lab.map((s, i) => this.tag(g, s, at.clone().add(new T.Vector3(0, 0, 2.05 + 0.27 * i)), 0.16, [INK, REDT, BLUET][i]));
    const a = this.actor(g, 15), wand = sprayer(T); a.hold("wand", wand, 1, [0, 0.08, 0]);
    const stand = at.clone().addScaledVector(this.facing, 1.35);
    return (p, t) => {
      const wet = span(p, 0.06, 0.42), cure = span(p, 0.44, 0.56);
      const nozzle = stand.clone().add(new T.Vector3(0, 0, 1.45)).addScaledVector(this.facing, -0.6);
      sp.pose(wet, cure, wet > 0 && wet < 1 ? nozzle : null, t, 0.66);
      if (p > 0.58) sp.soak(span(p, 0.6, 0.95), 0.68);
      rain.pose(span(p, 0.58, 0.64), t);
      wand.visible = p < 0.5;
      tags[0].visible = p > 0.2; tags[1].visible = p > 0.3; tags[2].visible = p > 0.7;
      a.pose({ at: [stand.x, stand.y, 0], yaw: Math.atan2(this.facing.x, -this.facing.y) * 180 / Math.PI, action: p < 0.45 ? "spray" : (p < 0.6 ? "idle" : "point"), t,
               look: at.clone().add(new T.Vector3(0, 0, 0.8)) });
    };
  }

  /** The wet-room tetrahedron round a utility column, with its modules, water and drains. */
  core(g, { modules = true } = {}) {
    const T = this.T, C = this.C, R = this.R, levels = [...new Set(this.dv.map((v) => +v.z.toFixed(3)))].sort((a, b) => b - a);
    const cut = levels[1] - C.z, rb = 0.88 * R, z0 = this.lm.deck_centre.z;
    const base = [0, 1, 2].map((k) => { const a = (90 + 120 * k) * Math.PI / 180; return new T.Vector3(rb * Math.cos(a), rb * Math.sin(a), z0); });
    const top = base.map((b) => new T.Vector3(b.x * (1 - cut / R), b.y * (1 - cut / R), z0 + cut));
    const segs = [];
    for (let k = 0; k < 3; k++) segs.push([base[k], base[(k + 1) % 3], CHAR], [top[k], top[(k + 1) % 3], CHAR], [base[k], top[k], CHAR]);
    const grp = new T.Group(); grp.add(this.struts(segs, 0.05));
    const col = new T.Mesh(new T.BoxGeometry(0.3, 0.3, cut), mat(T, 0x6c737c, { metalness: 0.3 }));
    col.position.set(0, 0, z0 + cut / 2); grp.add(col);
    const mods = [];
    if (modules) {
      [[0.32, 0, 0.9, 0x7fb3d9], [-0.32, 0, 1.2, 0xd9d2c3], [0, 0.32, 0.7, 0xc0c6cc], [0, -0.32, 0.25, 0x6a8a5a]].forEach(([x, y, z, c]) => {
        const m = new T.Mesh(new T.BoxGeometry(0.34, 0.3, 0.4), mat(T, c)); m.position.set(x, y, z0 + z); grp.add(m); mods.push(m);
      });
    }
    g.add(grp);
    return { grp, mods, z0, cut };
  }

  build_core(g) {
    const T = this.T, lab = this.labels.core;
    this.deck(g); this.dome(g, { r: 0.035 });
    const core = this.core(g);
    const z0 = core.z0, water = new Flow(T, { paths: [[new T.Vector3(0.12, 0.12, z0), new T.Vector3(0.12, 0.12, z0 + core.cut)]], color: WATER, count: 6 });
    const drain = new Flow(T, { paths: [[new T.Vector3(-0.12, -0.12, z0 + 1.2), new T.Vector3(-0.12, -0.12, z0 - 0.4), new T.Vector3(-1.2, -0.6, z0 - 0.5)]], color: 0x8a8f96, count: 6 });
    const apex = this.dv[this.apexI];
    const smoke = new Flow(T, { paths: [[new T.Vector3(0, 0, z0 + core.cut), apex.clone().setZ(apex.z + 1.0)]], color: SMOKE, count: 6 });
    g.add(water.g, drain.g, smoke.g);
    const tags = lab.map((s, i) => this.tag(g, s, this.C.clone().add(new T.Vector3(1.2, -2.6, 2.7 - 0.3 * i)), 0.18, [GOLD, INK, GREENT][i]));
    const a = this.actor(g, 16), box = new T.Mesh(new T.BoxGeometry(0.34, 0.3, 0.4), mat(T, 0x7fb3d9));
    a.hold("module", box, 1, [0.2, 0.25, 0.2]);
    return (p, t) => {
      water.pose(span(p, 0.15, 0.25), t, 0.6); drain.pose(span(p, 0.3, 0.4), t, 0.4); smoke.pose(span(p, 0.78, 0.86), t, 0.5);
      core.mods.forEach((m, i) => { m.visible = p > 0.12 + 0.1 * i; m.scale.setScalar(Math.max(1e-3, outBack(clamp((p - 0.12 - 0.1 * i) / 0.08)))); });
      box.visible = p < 0.5;
      tags.forEach((s, i) => (s.visible = p > 0.35 + 0.16 * i));
      a.pose({ at: [0.2, -1.35, 0.62], yaw: 180, action: p < 0.5 ? "lift" : "point", t, look: [0, 0, 1.6] });
    };
  }

  build_parts(g) {
    const T = this.T, lab = this.labels.parts, C = this.C;
    this.deck(g);
    const dome = this.dome(g), steel = this.dome(g, { r: 0.018, color: STEEL, hubs: false, scale: 0.985 });
    const cap = this.skinCap(g, 0.35), core = this.core(g, { modules: true });
    const stove = new T.Mesh(new T.BoxGeometry(0.5, 0.45, 0.6), mat(T, 0x2b2d31, { metalness: 0.4 }));
    stove.position.set(0.55, 0.35, this.lm.deck_centre.z + 0.3); g.add(stove);
    const warm = new Flow(T, { paths: this.ring.map((i) => this.pathDown(i)), color: 0xffb04a, count: 5, size: 0.055, length: 0.24 });
    g.add(warm.g);
    const cues = ["the wedge", "the steel seam", "the stove", "the skin", "the core"];
    const parts = [dome.userData.struts, steel.userData.struts, stove, cap, core.grp.children[0]];
    const tags = lab.map((s, i) => this.tag(g, s, C.clone().add(new T.Vector3(-0.3, -3.1, 3.3 - 0.3 * i)), 0.16, GOLD));
    const a = this.actor(g, 17);
    return (p, t) => {
      const w = cues.map((q) => this.said(q, t, 3.6));
      glow(parts, w);
      cap.material.opacity = 0.2 + 0.35 * w[3];
      warm.pose(0.5 + 0.5 * w[2], t, 0.25);
      tags.forEach((s, i) => (s.visible = this.after(cues[i], t)));
      const c = this.chapter;
      a.pose({ at: [0, -3.6, 0], t, action: "idle",
               walk: c ? { from: [-2.2, -4.2], to: [2.2, -4.0], t0: c.start + 0.5, t1: c.start + c.duration * 0.9 } : null, look: [0, 0, 1.6] });
    };
  }

  build_ledger(g) {
    const T = this.T;
    this.deck(g); this.dome(g); this.skinCap(g, 0.3);
    const a = this.actor(g, 18), lm = this.lm;
    return (p, t) => a.pose({ at: [lm.stack.x + 0.9, lm.stack.y + 0.8, 0], yaw: 190, action: p < 0.5 ? "measure" : "think", t });
  }

  build_compare(g) {
    const T = this.T;
    this.deck(g); this.dome(g); this.skinCap(g, 0.3);
    const b = this.board(g, this.E.clone().setZ(0));
    const cmp = this.d.compare, top = Math.max(...cmp.values), colors = [WOOD, STEEL, 0xb55b48];
    const bars = cmp.values.map((v, i) => {
      const x = (i - 1) * 0.85, h = 2.6 * v / top;
      const m = new T.Mesh(new T.BoxGeometry(0.55, 0.55, 1), mat(T, colors[i])); m.position.set(x, 0, 0.5); b.add(m);
      const tg = this.tag(b, cmp.labels[i], new T.Vector3(x, -0.4, h + 0.3), 0.2, i === 2 ? REDT : GREENT);
      return { m, h, x, tg };
    });
    const a = this.actor(g, 19);
    return (p, t) => {
      bars.forEach((q, i) => { const k = outBack(span(p, 0.12 + 0.18 * i, 0.3 + 0.18 * i)); q.m.scale.set(1, 1, Math.max(1e-3, q.h * k)); q.m.position.z = q.h * k / 2; q.m.visible = k > 0.001; q.tg.visible = k > 0.9; });
      a.pose({ at: [this.E.x - 1.9, this.E.y + 0.7, 0], yaw: -110, action: "think", t, look: [this.E.x, this.E.y, 1.0] });
    };
  }

  build_challenge(g) {
    const T = this.T, lab = this.labels.challenge;
    this.deck(g); const dome = this.dome(g); const cap = this.skinCap(g, 0.62);
    const lamp = new T.PointLight(0xffb36a, 3.5, 8, 1.6); lamp.position.copy(this.C).setZ(1.4); g.add(lamp);
    // "two trees and a chainsaw": a saw runs a log in the foreground while it is said
    const ax = this.lm.log_axis.clone().setZ(0).normalize();
    const A = this.lm.log_end.clone().addScaledVector(ax, -0.2).setZ(0.16), B = A.clone().addScaledVector(ax, -2.4);
    const rip = new Rip(T, { a: A, b: B, radius: this.lm.trunk_r * 1.1 }); g.add(rip.g);
    const tags = lab.map((s, i) => this.tag(g, s, this.C.clone().add(new T.Vector3(-1.4 + 1.4 * i, -3.4, 3.4)), 0.24, i === 2 ? GOLD : INK));
    const a = this.actor(g, 20);
    return (p, t) => {
      lamp.intensity = 3 + 0.6 * Math.sin(t * 2.2);
      rip.pose(span(p, 0.02, 0.4), span(p, 0.42, 0.5), t);
      cap.material.emissive = cap.material.emissive || new T.Color(); cap.material.emissive.setRGB(0.12 + 0.06 * Math.sin(t * 2), 0.07, 0.02);
      tags.forEach((s, i) => (s.visible = p > 0.55 + 0.1 * i));
      a.pose({ at: [0.5, -4.2, 0], yaw: 200, action: p > 0.6 ? "cheer" : "vision", t, look: [0, 0, 2] });
    };
  }
}

/** Convex hull of 2-D points, counter-clockwise (monotone chain). */
function hull(pts) {
  const P = [...pts].sort((a, b) => a[0] - b[0] || a[1] - b[1]), cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lo = [], up = [];
  for (const p of P) { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], p) <= 0) lo.pop(); lo.push(p); }
  for (const p of P.reverse()) { while (up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], p) <= 0) up.pop(); up.push(p); }
  return lo.slice(0, -1).concat(up.slice(0, -1));
}

function tri(T, a, b, c) { const s = new T.Shape(); s.moveTo(...a); s.lineTo(...b); s.lineTo(...c); s.lineTo(...a); return s; }

// ------------------------------------------------------------------ where each look's camera stands

const DOME = [0, 0, 1.7];
const FRAMES = {
  default: { target: DOME, dist: 10.5, half: 3.6 },
  slices: { target: [-1.7, -2.6, 1.35], dist: 10.5, half: 3.9, dir: [0.25, -0.92, 0.3] },
  inputs: { target: [0.3, -2.0, 1.4], dist: 10.5, half: 3.6 },
  order: { target: [0, 0, 2.2], dist: 15.5, half: 6.2, halfPhone: 3.4, dir: [0.3, -0.92, 0.26] },
  harvest: { target: (s) => { const ax = s.lm.log_axis.clone().setZ(0).normalize(), sd = new s.T.Vector3(ax.y, -ax.x, 0), nr = Math.sign(sd.dot(new s.T.Vector3(0.7, -0.55, 0))) || 1;
                                 const tg = s.lm.log_end.clone().addScaledVector(ax, -1.5).addScaledVector(sd, -nr * 1.3).setZ(0.8);
                                 return s.orient === "phone" ? tg.addScaledVector(new s.T.Vector3(0.55, 0.7, 0).normalize(), 0.35).setZ(1.2) : tg; },
             dist: 7.8, half: 3.5, halfPhone: 2.2, dir: [0.7, -0.55, 0.45] },
  forces: { target: DOME, dist: 10.5, half: 3.6 },
  sixteenth: { target: [1.4, -3.4, 1.1], dist: 9.2, half: 3.2 },
  demand: { target: [0, -0.6, 1.4], dist: 9.6, half: 3.3 },
  flip: { target: (s) => s.E.clone().setZ(1.35), dist: 5.2, half: 2.1, halfPhone: 1.45 },
  seat: { target: [0, 0, 1.9], dist: 10.2, half: 3.6, dir: [0.3, -0.9, 0.42] },
  room: { target: (s) => s.E.clone().setZ(1.35), dist: 5.0, half: 1.9 },
  steel: { target: (s) => s.E.clone().setZ(1.45), dist: 5.4, half: 1.9 },
  heat: { target: [0.2, 0, 2.1], dist: 9.8, half: 3.4, dir: [0.4, -0.88, 0.3] },
  key: { target: (s) => (s.orient === "phone" ? s.E.clone().addScaledVector(s.across, 0.4).setZ(1.1) : s.E.clone().setZ(1.3)),
         dist: 5.8, half: 2.25, halfPhone: 1.25, dir: [0.37, -0.92, 0.1] },
  layers: { target: DOME, dist: 10.0, half: 3.5 },
  lift: { target: [0, 0, 2.6], dist: 15.0, half: 6.0, halfPhone: 3.4, dir: [0.3, -0.92, 0.26] },
  skin: { target: (s) => s.E.clone().setZ(1.0).lerp(new s.T.Vector3(0, 0, 1.4), 0.35), dist: 8.0, half: 2.8 },
  core: { target: [0, 0, 1.6], dist: 8.2, half: 2.9, dir: [0.36, -0.88, 0.34] },
  parts: { target: [0, -0.5, 1.7], dist: 10.8, half: 3.7 },
  ledger: { target: [0.6, -2.6, 1.3], dist: 9.6, half: 3.4 },
  compare: { target: (s) => s.E.clone().setZ(1.3), dist: 6.4, half: 2.2 },
  challenge: { target: [0, -0.6, 1.8], dist: 11.5, half: 4.0, dir: [0.2, -0.95, 0.22] },
};
