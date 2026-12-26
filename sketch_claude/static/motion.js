// The process library: things that happen on screen, for every lesson film on the web engine.
//
// The film charter (film_charter.json) asks for a subject in motion in every shot and for the
// picture to perform what the words describe. The cast (cast.js) supplies people doing things;
// this module supplies the world doing things -- a saw running a log, a sprayer wetting cloth,
// rain, a chart building as it is spoken, flow along a path, a strap wrapping, a panel dropping
// into its seat, a load rising, a wedge flipping, a key driven home, parts lighting up -- and the
// camera moves.
//
// Every process is built once and posed as a pure function of (p, t): p is the chapter's progress
// 0..1, t the film time in seconds. Nothing keeps state between frames, so a preview, a still and
// a render of the same instant are the same picture. Add a new process here, with its line in
// PROCESSES (film_charter.py reads that table), rather than inside one film.

import { Character, CAST } from "/static/cast.js";
import { makeShots } from "/static/cine.js";

export const PROCESSES = {
  rip: "a chainsaw runs the length of a log, the kerf opening behind it and chips flowing out",
  spray: "a sprayer's mist wets cloth; the wet patch spreads, the cloth darkens, then cures",
  rain: "rain falls; on treated cloth it beads and runs off, on untreated cloth it soaks in",
  pie: "a pie builds slice by slice; the slice being spoken lifts and brightens on its words",
  flow: "dashes stream along paths: load down members, warm air down seams, smoke up a flue",
  band: "a strap wraps all the way round a member pair and cinches",
  drop_in: "a panel descends into its seat, settles and stops",
  rise: "a body rises on cables, or a layer grows into place, and holds",
  flip: "a wedge turns end for end about its own axis",
  glow: "parts light up one after another as they are named",
  drive: "a wedge, key or shim is driven into a gap blow by blow, sinking until it bites; a wider gap takes it deeper",
  assemble: "a building goes up piece by piece in its own construction order: pad, struts, panels, cladding",
  swing: "a trammel stick pinned at one point swings, its far end scribing an arc; where two arcs cross is a corner",
  tape: "a tape measure runs out from one point to another, its blade lying flat between them",
};

export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const ease = (x) => { x = clamp(x); return x * x * (3 - 2 * x); };
export const span = (p, a, b) => ease((p - a) / (b - a));
export const outBack = (x) => { x = clamp(x); const c = 1.4; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
/** A repeatable random number in [0, 1) for item i of stream s. */
export function rand(s, i) { const x = Math.sin(s * 127.1 + i * 311.7) * 43758.5453; return x - Math.floor(x); }

const MATS = new Map();
export function mat(T, color, opts = {}) {
  const k = `${color}|${JSON.stringify(opts)}`;
  if (!MATS.has(k)) MATS.set(k, new T.MeshStandardMaterial({ color, roughness: 0.7, metalness: 0.05, ...opts }));
  return MATS.get(k);
}
const V3 = (T, a) => (a.isVector3 ? a.clone() : new T.Vector3(...a));

// ------------------------------------------------------------------ the actor

/** A cast member posed as a pure function of time: where, facing where, doing what, since when. */
export class Actor {
  constructor(T, parent, id = "builder", seed = 1) {
    this.T = T;
    this.c = new Character(T, id, CAST[id], parent);
    parent.add(this.c.root);
    this.seed = seed;
  }
  hold(name, obj, hand = 1, offset) { this.c.hold(name, obj, hand, offset); return obj; }
  /** pose({at:[x,y,z], yaw, action, t, walk:{from,to,t0,t1}}) -- yaw in degrees, 0 faces +y. */
  pose({ at, yaw = 0, action = "idle", t = 0, walk = null, look = null }) {
    const T = this.T, c = this.c, DT = 0.25;
    let x = at[0], y = at[1], z = at[2] ?? 0, walking = false, travel = 0;
    if (walk) {
      const k = clamp((t - walk.t0) / Math.max(1e-6, walk.t1 - walk.t0));
      const e = k * k * (3 - 2 * k);
      x = walk.from[0] + (walk.to[0] - walk.from[0]) * e;
      y = walk.from[1] + (walk.to[1] - walk.from[1]) * e;
      z = (walk.from[2] ?? z) + ((walk.to[2] ?? z) - (walk.from[2] ?? z)) * e;
      travel = Math.hypot(walk.to[0] - walk.from[0], walk.to[1] - walk.from[1]) * e;
      walking = k > 0 && k < 1;
      if (walking) yaw = Math.atan2(-(walk.to[0] - walk.from[0]), walk.to[1] - walk.from[1]) * 180 / Math.PI;
    }
    c.root.position.set(x, y, z);
    c.ground = () => z;
    c.yaw = yaw * Math.PI / 180; c.yawTarget = undefined;
    c.action = action; c.actionT0 = 0; c.time = t - DT; c.phase = t + this.seed * 3.1 - DT; c.fallen = 0;
    c.look = look ? V3(T, look) : null;
    c.stride = travel / (0.62 * c.k);
    // the walk cycle runs only while the character believes it is walking: give it a target it never reaches
    c.walk = walking ? { to: new T.Vector3(x + Math.sin(-c.yaw) * 50, y + Math.cos(c.yaw) * 50, 0), speed: 0, onArrive: null } : null;
    c.update(DT, 0);
    c.walk = null;
    c.root.position.set(x, y, z);
    return c.root.position;
  }
}

// ------------------------------------------------------------------ tools for the hands

export function chainsaw(T) {
  const g = new T.Group();
  const body = new T.Mesh(new T.BoxGeometry(0.16, 0.34, 0.2), mat(T, 0xe8742a));
  body.position.set(0, 0.05, 0); g.add(body);
  const bar = new T.Mesh(new T.BoxGeometry(0.035, 0.55, 0.06), mat(T, 0xb9bec4, { metalness: 0.6, roughness: 0.35 }));
  bar.position.set(0, 0.47, -0.02); g.add(bar);
  const handle = new T.Mesh(new T.TorusGeometry(0.08, 0.012, 6, 14, Math.PI), mat(T, 0x222222));
  handle.rotation.y = Math.PI / 2; handle.position.set(0, -0.02, 0.12); g.add(handle);
  return g;
}

export function sprayer(T) {
  const g = new T.Group();
  const wand = new T.Mesh(new T.CylinderGeometry(0.012, 0.012, 0.6, 8), mat(T, 0x30363e));
  wand.rotation.x = Math.PI / 2; wand.position.set(0, 0.3, 0); g.add(wand);
  const tip = new T.Mesh(new T.ConeGeometry(0.025, 0.06, 8), mat(T, 0xd8c15a));
  tip.rotation.x = -Math.PI / 2; tip.position.set(0, 0.62, 0); g.add(tip);
  return g;
}

export function pot(T) {
  const g = new T.Group();
  const p = new T.Mesh(new T.CylinderGeometry(0.14, 0.12, 0.16, 18, 1, true), mat(T, 0x4a4f57, { metalness: 0.5, side: T.DoubleSide }));
  p.rotation.x = Math.PI / 2; g.add(p);
  return g;
}

// ------------------------------------------------------------------ rip: a saw runs a log

export class Rip {
  /** A log, or a piece of one, ripped down its middle: sector 360 is a whole trunk halved into half
   *  slabs, 180 a half slab (flat face down) quartered, 90 a quarter log (bark up) halved into eighths.
   *  opts: a, b -- the ends of the piece's point line (a quarter's bottom edge, a half's flat face, a
   *  trunk's centre line); radius; sector (deg). The saw runs a to b along the top. */
  constructor(T, { a, b, radius = 0.19, sector = 90, color = 0xc79a62, bark = 0x5b4128, chips = 240 }) {
    this.T = T; this.g = new T.Group();
    const A = V3(T, a), B = V3(T, b), axis = B.clone().sub(A);
    this.len = axis.length(); this.r = radius;
    this.g.position.copy(A);
    this.g.rotation.z = Math.atan2(axis.y, axis.x);          // local x along the log, z stays up
    const half = (sector * Math.PI / 180) / 2, basis = new T.Matrix4().makeBasis(
      new T.Vector3(0, 1, 0), new T.Vector3(0, 0, 1), new T.Vector3(1, 0, 0));
    this.halves = [];
    for (const s of [-1, 1]) {                               // -1: the left eighth, +1: the right
      const a0 = Math.PI / 2, a1 = Math.PI / 2 - s * half, sh = new T.Shape();
      sh.moveTo(0, 0);
      for (let i = 0; i <= 14; i++) { const ang = a0 + ((a1 - a0) * i) / 14; sh.lineTo(Math.cos(ang) * radius, Math.sin(ang) * radius); }
      sh.lineTo(0, 0);
      const geo = new T.ExtrudeGeometry(sh, { depth: this.len, bevelEnabled: false });
      geo.applyMatrix4(basis);
      const m = new T.Mesh(geo, mat(T, color));
      m.castShadow = true; this.g.add(m);
      this.halves.push({ m, s });
    }
    this.kerf = new T.Mesh(new T.BoxGeometry(1, 0.012, 0.03), mat(T, 0x3a2414)); this.g.add(this.kerf);
    this.N = chips;
    this.chips = new T.InstancedMesh(new T.BoxGeometry(0.02, 0.014, 0.008), mat(T, 0xe9cb92), chips);
    this.g.add(this.chips);
    this.pile = new T.Mesh(new T.BoxGeometry(1, 0.26, 0.025), mat(T, 0xdcb880)); this.g.add(this.pile);
    this.saw = chainsaw(T); this.g.add(this.saw);
    this.M = new T.Matrix4(); this.E = new T.Euler();
  }
  /** cut: 0..1 how far along; open: 0..1 how far the halves have fallen apart. Returns the saw's world point. */
  pose(cut, open = 0, t = 0) {
    const T = this.T, e = clamp(cut), r = this.r, x = this.len * e;
    this.kerf.scale.set(Math.max(1e-3, x), 1, 1); this.kerf.position.set(x / 2, 0, r + 0.002);
    for (const h of this.halves) { h.m.position.set(0, h.s * 0.05 * ease(open), 0); h.m.rotation.x = -h.s * 0.25 * ease(open); }
    this.saw.visible = e > 0.002 && e < 0.998;
    this.saw.position.set(x, 0, r + 0.06 + 0.004 * Math.sin(t * 90));
    this.saw.rotation.set(0.95, 0, -Math.PI / 2);            // bar forward along the cut, tipped down into the wood
    let n = 0;
    for (let i = 0; i < this.N; i++) {
      const born = rand(3, i);
      if (born > e && e < 0.998) continue;
      const age = ((t * 0.7 + rand(5, i)) % 1) * 0.9;
      if (e >= 0.998) break;
      const sx = this.len * Math.max(0, e - 0.02 * rand(6, i));
      const side = rand(11, i) < 0.5 ? -1 : 1, sp = 1.0 + 1.6 * rand(7, i);
      const px = sx + (rand(9, i) - 0.7) * 0.9 * age, py = side * sp * age, pz = r + 0.03 + 1.5 * age - 4.9 * age * age;
      this.E.set(age * 20 + i, age * 13, i);
      this.M.makeRotationFromEuler(this.E).setPosition(px, py, Math.max(0.006 - this.g.position.z, pz));
      this.chips.setMatrixAt(n++, this.M);
    }
    this.chips.count = n; this.chips.instanceMatrix.needsUpdate = true;
    this.pile.scale.set(Math.max(1e-3, x), 1, 1); this.pile.position.set(x / 2, 0.36, 0.012 - this.g.position.z);
    return this.g.localToWorld(new T.Vector3(x, 0, r));
  }
}

// ------------------------------------------------------------------ spray: cloth wetted, darkened, cured

export class Spray {
  /** opts: corners [p0, p1, p2, p3] of a cloth quad (p0->p1 across, p0->p3 down), colours */
  constructor(T, { corners, dry = "#e6d8b8", wet = "#9c7a4c", cured = "#c9ad7c", soaked = "#8d7457", W = 512, H = 384 }) {
    this.T = T; this.g = new T.Group();
    this.cv = document.createElement("canvas"); this.cv.width = W; this.cv.height = H;
    this.cx = this.cv.getContext("2d");
    this.tex = new T.CanvasTexture(this.cv); this.tex.colorSpace = T.SRGBColorSpace;
    const [p0, p1, p2, p3] = corners.map((c) => V3(T, c));
    const geo = new T.BufferGeometry();
    geo.setAttribute("position", new T.Float32BufferAttribute([...p0.toArray(), ...p1.toArray(), ...p2.toArray(), ...p3.toArray()], 3));
    geo.setAttribute("uv", new T.Float32BufferAttribute([0, 1, 1, 1, 1, 0, 0, 0], 2));
    geo.setIndex([0, 1, 2, 0, 2, 3]); geo.computeVertexNormals();
    this.cloth = new T.Mesh(geo, new T.MeshStandardMaterial({ map: this.tex, side: T.DoubleSide, roughness: 0.95,
      emissive: 0x8a8a8a, emissiveMap: this.tex }));       // self-lit: the colour change must read in any light
    this.cloth.castShadow = true; this.cloth.receiveShadow = true; this.g.add(this.cloth);
    this.p = [p0, p1, p2, p3]; this.colors = { dry, wet, cured, soaked };
    this.mist = new T.InstancedMesh(new T.SphereGeometry(0.012, 6, 4), new T.MeshBasicMaterial({ color: 0xdfe8f0, transparent: true, opacity: 0.55 }), 140);
    this.g.add(this.mist); this.M = new T.Matrix4();
  }
  /** a point on the cloth from (u across, v down) in 0..1 */
  at(u, v) { const [p0, p1, , p3] = this.p; return p0.clone().addScaledVector(p1.clone().sub(p0), u).addScaledVector(p3.clone().sub(p0), v); }
  /** the sprayer's aim at progress k of the sweep: rows down the cloth, back and forth */
  aim(k) { const rows = 5, r = Math.min(rows - 1, Math.floor(k * rows)), f = k * rows - r; return [r % 2 ? 1 - f : f, (r + 0.5) / rows]; }
  /** wet: 0..1 of the sweep done; cure: 0..1 from wet to cured; soak: [[u,v,r],...] rain soaking an untreated part */
  pose(wet, cure = 0, nozzle = null, t = 0, untreatedFrom = 2) {
    const g = this.cx, W = this.cv.width, H = this.cv.height, c = this.colors;
    g.fillStyle = c.dry; g.fillRect(0, 0, W, H);
    // the weave, so the darkening reads as cloth
    g.globalAlpha = 0.08; g.fillStyle = "#000";
    for (let x = 0; x < W; x += 6) g.fillRect(x, 0, 1, H);
    for (let y = 0; y < H; y += 6) g.fillRect(0, y, W, 1);
    g.globalAlpha = 1;
    const done = clamp(wet), steps = 160;
    const tone = cure > 0 ? mix(c.wet, c.cured, ease(cure)) : c.wet;
    g.fillStyle = tone;
    for (let i = 0; i <= steps * done; i++) {
      const [u, v] = this.aim(i / steps);
      if (u >= untreatedFrom) continue;
      g.beginPath(); g.arc(u * W, v * H, H / 7.5, 0, Math.PI * 2); g.fill();
    }
    this.tex.needsUpdate = true;
    // the mist, from the nozzle to the aim point
    let n = 0;
    if (nozzle && done > 0 && done < 1) {
      const [u, v] = this.aim(done), target = this.at(u, v), from = V3(this.T, nozzle);
      for (let i = 0; i < 140; i++) {
        const k = (t * 2.2 + rand(13, i)) % 1, spread = 0.12 * k;
        const pos = from.clone().lerp(target, k).add(new this.T.Vector3((rand(15, i) - 0.5) * spread, (rand(17, i) - 0.5) * spread, (rand(19, i) - 0.5) * spread));
        this.M.makeScale(1 + 2 * k, 1 + 2 * k, 1 + 2 * k).setPosition(pos); this.mist.setMatrixAt(n++, this.M);
      }
      this.mist.count = n; this.mist.instanceMatrix.needsUpdate = true;
      return target;
    }
    this.mist.count = 0;
    return this.at(...this.aim(clamp(done)));
  }
  /** rain soaking the untreated part: darkening blotches grow with time */
  soak(k, uFrom = 0.5) {
    const g = this.cx, W = this.cv.width, H = this.cv.height;
    g.fillStyle = this.colors.soaked; g.globalAlpha = 0.85;
    for (let i = 0; i < 40; i++) {
      const r = (H / 9) * clamp(k * 1.6 - rand(23, i) * 0.6);
      if (r <= 0) continue;
      g.beginPath(); g.arc((uFrom + (1 - uFrom) * rand(21, i)) * W, rand(25, i) * H, r, 0, Math.PI * 2); g.fill();
    }
    g.globalAlpha = 1; this.tex.needsUpdate = true;
  }
}

function mix(a, b, k) {
  const pa = parseInt(a.slice(1), 16), pb = parseInt(b.slice(1), 16);
  const ch = (s) => Math.round(((pa >> s) & 255) + (((pb >> s) & 255) - ((pa >> s) & 255)) * k);
  return `rgb(${ch(16)},${ch(8)},${ch(0)})`;
}

// ------------------------------------------------------------------ rain

export class Rain {
  /** opts: centre, size [x, y], top (height), drops; beads: {origin, across, down, w, h} -- a sloped treated surface */
  constructor(T, { centre, size = [3, 3], top = 4, drops = 420, beads = null }) {
    this.T = T; this.g = new T.Group();
    this.c = V3(T, centre); this.size = size; this.top = top;
    this.drops = new T.InstancedMesh(new T.CylinderGeometry(0.004, 0.004, 0.09, 4), new T.MeshBasicMaterial({ color: 0xbfd8ff, transparent: true, opacity: 0.7 }), drops);
    this.N = drops; this.g.add(this.drops);
    this.beads = beads;
    if (beads) {
      this.b = { o: V3(T, beads.origin), u: V3(T, beads.across), d: V3(T, beads.down).normalize(), w: beads.w, h: beads.h };
      this.beadMesh = new T.InstancedMesh(new T.SphereGeometry(0.014, 8, 6), new T.MeshStandardMaterial({ color: 0xd4ecff, roughness: 0.05, metalness: 0.1, transparent: true, opacity: 0.9 }), 90);
      this.g.add(this.beadMesh);
    }
    this.M = new T.Matrix4(); this.up = new T.Quaternion();
  }
  pose(strength, t) {
    const T = this.T, n = Math.floor(this.N * clamp(strength));
    for (let i = 0; i < n; i++) {
      const k = (t * 1.6 + rand(31, i)) % 1;
      const pos = new T.Vector3(this.c.x + (rand(33, i) - 0.5) * this.size[0], this.c.y + (rand(35, i) - 0.5) * this.size[1], this.c.z + this.top * (1 - k));
      this.M.makeRotationX(Math.PI / 2 * 0).setPosition(pos); this.drops.setMatrixAt(i, this.M);
    }
    this.drops.count = n; this.drops.instanceMatrix.needsUpdate = true;
    if (this.beadMesh) {
      const b = this.b; let m = 0;
      for (let i = 0; i < 90 && strength > 0; i++) {
        const k = (t * (0.35 + 0.35 * rand(41, i)) + rand(43, i)) % 1;          // each bead runs down and off
        const pos = b.o.clone().addScaledVector(b.u, b.w * rand(45, i)).addScaledVector(b.d, b.h * k);
        const s = 0.6 + 0.8 * rand(47, i);
        this.M.makeScale(s, s, s).setPosition(pos); this.beadMesh.setMatrixAt(m++, this.M);
      }
      this.beadMesh.count = m; this.beadMesh.instanceMatrix.needsUpdate = true;
    }
  }
}

// ------------------------------------------------------------------ pie: built as it is spoken

export class Pie {
  /** opts: slices [{key,label,share,color}], radius, depth; the pie lies in its own xz plane, facing -y */
  constructor(T, { slices, radius = 0.9, depth = 0.12, labeler = null }) {
    this.T = T; this.g = new T.Group(); this.s = [];
    let a = Math.PI / 2;
    slices.forEach((sl, i) => {
      const sweep = sl.share * Math.PI * 2, shape = new T.Shape();
      shape.moveTo(0, 0);
      for (let j = 0; j <= 24; j++) { const ang = a - (sweep * j) / 24; shape.lineTo(Math.cos(ang) * radius, Math.sin(ang) * radius); }
      shape.lineTo(0, 0);
      const geo = new T.ExtrudeGeometry(shape, { depth, bevelEnabled: false });
      const m = new T.Mesh(geo, new T.MeshStandardMaterial({ color: sl.color, roughness: 0.6, emissive: 0x000000 }));
      m.castShadow = true;
      const holder = new T.Group(); holder.add(m);
      holder.rotation.x = Math.PI / 2;              // shape's xy -> the pie's xz, extruded toward -y
      const mid = a - sweep / 2;
      this.g.add(holder);
      const lab = labeler ? labeler(sl) : null;
      if (lab) { lab.position.set(Math.cos(mid) * radius * 1.35, -depth - 0.05, Math.sin(mid) * radius * 1.35); lab.visible = false; this.g.add(lab); }
      this.s.push({ ...sl, holder, mesh: m, mid, lab, i });
      a -= sweep;
    });
  }
  /** build: 0..1 how many slices are in; spoken: {key: weight 0..1} -- how strongly each is called out */
  pose(build, spoken = {}) {
    const n = this.s.length;
    for (const sl of this.s) {
      const k = clamp(build * n - sl.i);
      sl.holder.visible = k > 0;
      sl.holder.scale.setScalar(Math.max(1e-3, 0.3 + 0.7 * outBack(k)));
      const w = clamp(spoken[sl.key] || 0);
      const out = 0.22 * w;
      sl.holder.position.set(Math.cos(sl.mid) * out, -0.12 * w, Math.sin(sl.mid) * out);
      sl.mesh.material.emissive.setRGB(0.55 * w, 0.42 * w, 0.18 * w);
      if (sl.lab) sl.lab.visible = w > 0.2;
    }
  }
}

/** How strongly a cue is being spoken: rises at its moment, holds, then eases off. */
export function cueWeight(now, at, hold = 3.2) { return clamp((now - at) / 0.35) * (1 - clamp((now - at - hold) / 0.8)); }

// ------------------------------------------------------------------ flow along paths

export class Flow {
  /** paths: arrays of points; color: hex or (u)=>hex; count dashes per path */
  constructor(T, { paths, color = 0xffd27a, count = 6, size = 0.035, length = 0.16 }) {
    this.T = T; this.g = new T.Group();
    this.paths = paths.map((pts) => {
      const P = pts.map((p) => V3(T, p)), seg = [];
      let L = 0;
      for (let i = 1; i < P.length; i++) { const l = P[i].distanceTo(P[i - 1]); seg.push(l); L += l; }
      return { P, seg, L };
    });
    const total = this.paths.length * count;
    this.count = count; this.color = color;
    this.mesh = new T.InstancedMesh(new T.CapsuleGeometry(size, length, 3, 6), new T.MeshBasicMaterial({ color: 0xffffff }), Math.max(1, total));
    this.g.add(this.mesh); this.M = new T.Matrix4(); this.q = new T.Quaternion(); this.col = new T.Color();
  }
  point(path, s) {
    let d = s * path.L;
    for (let i = 0; i < path.seg.length; i++) {
      if (d <= path.seg[i] || i === path.seg.length - 1) {
        const k = path.seg[i] > 0 ? clamp(d / path.seg[i]) : 0;
        return [path.P[i].clone().lerp(path.P[i + 1], k), path.P[i + 1].clone().sub(path.P[i]).normalize()];
      }
      d -= path.seg[i];
    }
    return [path.P[0].clone(), new this.T.Vector3(0, 0, 1)];
  }
  /** strength: 0..1 of the dashes shown; speed: path lengths a second */
  pose(strength, t, speed = 0.35) {
    let n = 0;
    const show = Math.round(this.count * clamp(strength));
    this.paths.forEach((path, j) => {
      for (let i = 0; i < show; i++) {
        const s = (t * speed * (2.5 / Math.max(0.5, path.L)) + i / this.count + rand(51, j) * 0.3) % 1;
        const [p, dir] = this.point(path, s);
        this.q.setFromUnitVectors(new this.T.Vector3(0, 1, 0), dir);
        this.M.compose(p, this.q, new this.T.Vector3(1, 1, 1));
        this.mesh.setMatrixAt(n, this.M);
        this.mesh.setColorAt(n, this.col.set(typeof this.color === "function" ? this.color(s, j) : this.color));
        n++;
      }
    });
    this.mesh.count = n; this.mesh.instanceMatrix.needsUpdate = true;
    if (this.mesh.instanceColor) this.mesh.instanceColor.needsUpdate = true;
  }
}

// ------------------------------------------------------------------ band: a strap wraps a section

export class Band {
  /** loop: closed list of points (the strap's path round the section), width */
  constructor(T, { loop, color = 0x9aa3ad, radius = 0.006 }) {
    this.T = T; this.g = new T.Group();
    const curve = new T.CatmullRomCurve3(loop.map((p) => V3(T, p)), true, "catmullrom", 0.02);
    this.geo = new T.TubeGeometry(curve, 160, radius, 6, true);
    this.mesh = new T.Mesh(this.geo, mat(T, color, { metalness: 0.6, roughness: 0.35 }));
    this.g.add(this.mesh); this.total = this.geo.index.count;
  }
  pose(k) { this.geo.setDrawRange(0, Math.floor(this.total * clamp(k) / 6) * 6); this.mesh.visible = k > 0.001; }
}

// ------------------------------------------------------------------ drop_in, rise, flip, glow

/** A panel coming down into its seat: from above, an overshoot, a settle. */
export function dropIn(obj, from, to, k) {
  const e = outBack(k);
  obj.position.copy(from).lerp(to, e);
  obj.visible = k > 0.001;
}

/** A body raised on cables, or a layer growing into place. */
export function rise(obj, base, height, k) { obj.position.copy(base); obj.position.z += height * ease(k); }

/** A wedge turned end for end about an axis through a point. */
export function flip(obj, pivot, axis, k, base = 0) {
  obj.position.copy(pivot); obj.quaternion.setFromAxisAngle(axis, base + Math.PI * ease(k));
}

// ------------------------------------------------------------------ drive: a wedge driven home

/** When cast.js's "hammer" lands: its swing is sin(7 t), striking at the bottom (sin = -1). */
export const HAMMER_EVERY = (2 * Math.PI) / 7;
export function nextBlow(t) { const k = Math.ceil((7 * t - 1.5 * Math.PI) / (2 * Math.PI)); return (1.5 * Math.PI + 2 * Math.PI * k) / 7; }

/** A wedge, key or shim driven into a gap blow by blow, sinking until it bites. Each blow jumps it
 *  in, the jumps shrink as it tightens, and it stops at `to`. Blows land at t0, t0 + every, ... --
 *  pass nextBlow(t) as t0 to strike with the builder's hammer. Held at the mouth one swing before.
 *  Returns the strike weight, 1 at a blow and fading, for a jolt, dust or a flash. */
export function drive(obj, from, to, t, t0, { every = HAMMER_EVERY, blows = 5 } = {}) {
  const n = (t - t0) / every;
  obj.visible = n > -1;
  if (n < 0) { obj.position.copy(from); return 0; }
  const share = (j) => (1 - Math.pow(0.55, j)) / (1 - Math.pow(0.55, blows));
  const i = Math.floor(n), f = n - i;
  const s = i >= blows ? 1 : share(i) + (share(i + 1) - share(i)) * ease(clamp(f / 0.15));
  obj.position.copy(from).lerp(to, s);
  return i >= blows ? 0 : clamp(1 - f / 0.3);
}

/** Parts lighting up as they are named: weights from cue times, applied to emissive colours. */
export function glow(meshes, weights, color = [1.0, 0.72, 0.25]) {
  meshes.forEach((m, i) => {
    const w = weights[i] || 0;
    const ms = Array.isArray(m.material) ? m.material : [m.material];
    for (const mt of ms) if (mt && mt.emissive) mt.emissive.setRGB(color[0] * 0.6 * w, color[1] * 0.6 * w, color[2] * 0.6 * w);
  });
}

// ------------------------------------------------------------------ assemble: a building going up

/** A building drawn from its own mesh and construction record, going up piece by piece.
 *  `m` = { pos, nrm, col: flat arrays; opaque, transparent: index lists;
 *          steps: [[opaque count, transparent count, kind, [x, y, z], hours], ...] }.
 *  pose(k) shows it k of the way through its steps (from step `from`) and returns the step under way:
 *  { i, kind, at: Vector3, hours, k } -- where the builder should be, and what they are doing. */
export class Assemble {
  constructor(T, parent, m, { from = 0 } = {}) {
    this.T = T; this.m = m; this.from = from;
    const geo = (idx) => {
      const g = new T.BufferGeometry();
      g.setAttribute("position", new T.Float32BufferAttribute(m.pos, 3));
      g.setAttribute("normal", new T.Float32BufferAttribute(m.nrm, 3));
      g.setAttribute("color", new T.Float32BufferAttribute(m.col, 3));
      g.setIndex(idx); g.computeBoundingSphere(); return g;
    };
    this.solid = new T.Mesh(geo(m.opaque), new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.78, metalness: 0.04, side: T.DoubleSide }));
    this.solid.castShadow = true; this.solid.receiveShadow = true; parent.add(this.solid);
    this.glass = null;
    if (m.transparent && m.transparent.length) {
      this.glass = new T.Mesh(geo(m.transparent), new T.MeshStandardMaterial({ vertexColors: true, transparent: true, opacity: 0.42,
        roughness: 0.1, metalness: 0.1, side: T.DoubleSide, depthWrite: false }));
      parent.add(this.glass);
    }
    this.hours = []; let h = 0; for (const st of m.steps) { h += st[4]; this.hours.push(h); }
    this._at = new T.Vector3();
  }
  pose(k) {
    const st = this.m.steps, n = st.length;
    if (!n) return { i: 0, kind: "", at: this._at, hours: 0, k };
    const i = Math.min(n - 1, this.from + Math.floor(clamp(k) * (n - this.from)));
    // within a step the newest piece slides in: show its triangles as the step's fraction grows
    const prev = i > 0 ? st[i - 1] : [0, 0], f = clamp(k) * (n - this.from) - (i - this.from);
    const o = Math.floor((prev[0] + (st[i][0] - prev[0]) * clamp(f)) / 3) * 3;
    const tr = Math.floor((prev[1] + (st[i][1] - prev[1]) * clamp(f)) / 3) * 3;
    this.solid.geometry.setDrawRange(0, k >= 1 ? this.m.opaque.length : o);
    if (this.glass) this.glass.geometry.setDrawRange(0, k >= 1 ? this.m.transparent.length : tr);
    this._at.set(...st[i][3]);
    return { i, kind: st[i][2], at: this._at, hours: this.hours[i], k };
  }
}

// ------------------------------------------------------------------ swing: a trammel scribes an arc

/** A stick of fixed length pinned at `centre` (a nail), its far end scribing an arc on a flat surface
 *  from angle `from` to angle `to` (radians, in its parent's xy plane, at height z). pose(k) swings it
 *  k of the way and draws the arc that far; returns the tip (in the parent's frame). The arc stays
 *  drawn after the stick has gone: `stick` false hides the stick, leaving the scribed line. */
export class Swing {
  constructor(T, { centre, radius, from, to, z = 0.006, color = 0x2a2218, stickColor = 0xc89a64, width = 0.018, steps = 64 }) {
    this.T = T; this.g = new T.Group();
    this.c = V3(T, centre); this.r = radius; this.a0 = from; this.a1 = to; this.z = z;
    const pts = [];
    for (let i = 0; i <= steps; i++) { const a = from + (to - from) * (i / steps); pts.push(this.c.x + radius * Math.cos(a), this.c.y + radius * Math.sin(a), z); }
    const geo = new T.BufferGeometry(); geo.setAttribute("position", new T.Float32BufferAttribute(pts, 3));
    this.arc = new T.Line(geo, new T.LineBasicMaterial({ color })); this.arc.frustumCulled = false; this.g.add(this.arc);
    this.n = steps + 1;
    this.stick = new T.Mesh(new T.BoxGeometry(1, width, 0.012), mat(T, stickColor)); this.stick.castShadow = true; this.g.add(this.stick);
    this.nail = new T.Mesh(new T.CylinderGeometry(0.008, 0.008, 0.05, 8), mat(T, 0x8e969f, { metalness: 0.6 }));
    this.nail.rotation.x = Math.PI / 2; this.nail.position.copy(this.c).setZ(z + 0.02); this.g.add(this.nail);
    this.pencil = new T.Mesh(new T.ConeGeometry(0.012, 0.05, 8), mat(T, 0xffd27a)); this.pencil.rotation.x = -Math.PI / 2; this.g.add(this.pencil);
  }
  angle(k) { return this.a0 + (this.a1 - this.a0) * clamp(k); }
  tip(k) { const a = this.angle(k); return new this.T.Vector3(this.c.x + this.r * Math.cos(a), this.c.y + this.r * Math.sin(a), this.z); }
  pose(k, stick = true) {
    const e = clamp(k), a = this.angle(e), tip = this.tip(e);
    this.arc.geometry.setDrawRange(0, Math.max(0, Math.round(e * (this.n - 1)) + 1)); this.arc.visible = e > 0.001;
    this.stick.visible = this.nail.visible = this.pencil.visible = stick && e > 0.001;
    this.stick.scale.set(this.r, 1, 1); this.stick.position.copy(this.c).lerp(tip, 0.5).setZ(this.z + 0.012); this.stick.rotation.z = a;
    this.pencil.position.copy(tip).setZ(this.z + 0.03);
    return tip;
  }
}

// ------------------------------------------------------------------ tape: a tape measure run out

/** A tape measure's blade run from `a` toward `b` in its parent's frame (flat, at a's height),
 *  the case riding at the far end. pose(k) runs it k of the way; returns the case's point. */
export class Tape {
  constructor(T, { a, b, width = 0.025, color = 0xffd84a, caseColor = 0x30363e }) {
    this.T = T; this.g = new T.Group(); this.a = V3(T, a); this.b = V3(T, b);
    this.blade = new T.Mesh(new T.BoxGeometry(1, width, 0.003), mat(T, color, { roughness: 0.45 })); this.g.add(this.blade);
    this.box = new T.Mesh(new T.BoxGeometry(0.08, 0.08, 0.05), mat(T, caseColor)); this.box.castShadow = true; this.g.add(this.box);
    this.hook = new T.Mesh(new T.BoxGeometry(0.01, width * 1.4, 0.02), mat(T, 0x8e969f, { metalness: 0.6 })); this.hook.position.copy(this.a); this.g.add(this.hook);
  }
  pose(k) {
    const e = clamp(k), end = this.a.clone().lerp(this.b, e), ang = Math.atan2(this.b.y - this.a.y, this.b.x - this.a.x);
    this.g.visible = e > 0.001;
    this.blade.scale.set(Math.max(1e-3, this.a.distanceTo(end)), 1, 1); this.blade.position.copy(this.a).lerp(end, 0.5).setZ(this.a.z + 0.004);
    this.blade.rotation.z = ang;
    this.box.position.copy(end).setZ(this.a.z + 0.03); this.box.rotation.z = ang;
    this.hook.rotation.z = ang;
    return end;
  }
}

// ------------------------------------------------------------------ the camera's moves

let SHOTS = null;
/** The charter's camera words, mapped onto cine.js's shot library. A pure function of p. */
export function cameraMove(T, kind, { from, subject, p }) {
  SHOTS = SHOTS || makeShots(T);
  const d = from.distanceTo(subject), flat = new T.Vector3(from.x - subject.x, from.y - subject.y, 0);
  const shot = {
    push: () => SHOTS.dollyIn({ from, subject, dist: 0.8 }),
    dolly: () => SHOTS.dollyIn({ from, subject, dist: 0.72 }),
    pull: () => SHOTS.dollyOut({ from, subject, factor: 1.22 }),
    pan: () => SHOTS.pan({ from, subject, sweep: 12 }),
    orbit: () => SHOTS.orbit({ subject, radius: flat.length(), height: from.z - subject.z,
                               from: Math.atan2(flat.y, flat.x) * 180 / Math.PI - 16, sweep: 32 }),
    crane: () => SHOTS.crane({ from, subject, rise: d * 0.18, back: d * 0.08 }),
    track: () => SHOTS.slide({ from, subject, dist: d * 0.32 }),
  }[kind];
  if (!shot) return { pos: from, target: subject };
  const s = shot().at(clamp(p));
  return { pos: s.pos, target: s.target };
}
