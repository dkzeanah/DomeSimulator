// A moderngl lesson's Creator scenes, replayed on the web engine with motion (two_v_demo/web_port.py).
//
// The data holds, for every look, the painter's own draws and labels sampled through the chapter,
// and every building's mesh and construction record once. Between two samples a building that moves
// slides, one whose draw limits grow goes up, one that is about to appear is assembled (or dropped
// in, or raised) in the time before it is drawn, and the labels come up as the words reach them.
// The builder walks to the subject and does the chapter's action (Chapter.motion.does); the camera
// makes the chapter's own move (lesson.js). Nothing here invents a picture.
//
// Units: metres, z up, the field flat at z = 0.

import { Stage as Base } from "/static/lessonstage.js";
import { Actor, Assemble, Rain, Rip, clamp, span, ease, outBack, rand, mat } from "/static/motion.js";

/** The field: flat graded ground under the Cabin World's sunset, pines well back. */
export function ground() { return 0; }

export function buildWorld(T, scene, d) {
  const sky = document.createElement("canvas"); sky.width = 2; sky.height = 512;
  const g = sky.getContext("2d"), gr = g.createLinearGradient(0, 0, 0, 512);
  gr.addColorStop(0, "#1a2340"); gr.addColorStop(0.42, "#5a4470"); gr.addColorStop(0.70, "#d9825c"); gr.addColorStop(0.86, "#f6c48a"); gr.addColorStop(1, "#f9dcae");
  g.fillStyle = gr; g.fillRect(0, 0, 2, 512);
  scene.background = new T.CanvasTexture(sky); scene.background.colorSpace = T.SRGBColorSpace;
  scene.fog = new T.Fog(0x8a6a6a, 70, 230);
  scene.add(new T.HemisphereLight(0xffe2c0, 0x34303a, 1.1));
  const sun = new T.DirectionalLight(0xffc68e, 2.5);
  sun.position.set(-40, -30, 26); sun.castShadow = true; sun.shadow.mapSize.set(4096, 4096);
  sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.03;
  Object.assign(sun.shadow.camera, { left: -55, right: 55, top: 55, bottom: -55, near: 1, far: 160 });
  const rim = new T.DirectionalLight(0x9fc4ff, 0.65); rim.position.set(30, 34, 16);
  scene.add(sun, rim);
  const geo = new T.CircleGeometry(220, 160), pos = geo.attributes.position, col = [];
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), n = rand(61, i) * 0.1, r = Math.hypot(x, y);
    const base = r < 52 ? [0.36, 0.40, 0.24] : [0.25, 0.34, 0.17];
    col.push(base[0] + n, base[1] + n, base[2] + n * 0.5);
  }
  geo.setAttribute("color", new T.Float32BufferAttribute(col, 3));
  const field = new T.Mesh(geo, new T.MeshLambertMaterial({ vertexColors: true }));
  field.receiveShadow = true; scene.add(field);
  const trunk = mat(T, 0x4a3324), needles = mat(T, 0x2c4a2e, { roughness: 0.9 });
  for (let i = 0; i < 120; i++) {
    const a = rand(7, i) * Math.PI * 2, r = 68 + rand(9, i) * 70, h = 7 + rand(11, i) * 9;
    const x = Math.cos(a) * r, y = Math.sin(a) * r;
    const t = new T.Mesh(new T.CylinderGeometry(0.25, 0.4, h * 0.35, 6), trunk);
    t.rotation.x = Math.PI / 2; t.position.set(x, y, h * 0.17); scene.add(t);
    const c = new T.Mesh(new T.ConeGeometry(h * 0.24, h * 0.8, 7), needles);
    c.rotation.x = Math.PI / 2; c.position.set(x, y, h * 0.35 + h * 0.4); c.castShadow = true; scene.add(c);
  }
}

const V = (T, a) => new T.Vector3(...a);

/** two_v_demo/web_port.pack, undone: base64 int16 positions, int8 normals, uint8 colours. */
function b64(s, Kind) {
  const bin = atob(s), u = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
  return new Kind(u.buffer);
}
export function unpack(m) {
  if (!m || m.q !== 1 || m._done) return m;
  const P = b64(m.pos, Int16Array), N = b64(m.nrm, Int8Array), C = b64(m.col, Uint8Array);
  m.pos = Float32Array.from(P, (x) => x / m.ps);
  m.nrm = Float32Array.from(N, (x) => x / 127);
  m.col = Float32Array.from(C, (x) => x / 255);
  if (typeof m.opaque === "string") m.opaque = Array.from(b64(m.opaque, Uint32Array));
  if (typeof m.transparent === "string") m.transparent = Array.from(b64(m.transparent, Uint32Array));
  m._done = true;
  return m;
}

export class Stage extends Base {
  constructor(T, scene, data) {
    super(T, scene, data);
    this.builds = data.builds; this.lookData = data.looks;
    for (const k in this.builds) unpack(this.builds[k]);
  }

  /** A painter's own triangle batch as a mesh: RGBA per vertex, solid or see-through. */
  triMesh(g, glass) {
    const T = this.T, geo = new T.BufferGeometry();
    const mesh = new T.Mesh(geo, glass
      ? new T.MeshStandardMaterial({ vertexColors: true, transparent: true, roughness: 0.2, metalness: 0.05, side: T.DoubleSide, depthWrite: false })
      : new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.75, metalness: 0.04, side: T.DoubleSide }));
    mesh.castShadow = !glass; mesh.receiveShadow = true; mesh.frustumCulled = false;
    g.add(mesh);
    mesh.userData.key = null;
    return mesh;
  }

  /** Show sample a's batch, sliding toward sample b's when the two have the same triangles. */
  setTris(mesh, ka, kb, k) {
    const T = this.T;
    if (!ka) { mesh.visible = false; return; }
    const A = this.builds[ka], B = kb ? this.builds[kb] : null;
    mesh.visible = true;
    const geo = mesh.geometry;
    if (mesh.userData.key !== ka) {
      mesh.userData.key = ka;
      mesh.userData.work = new Float32Array(A.pos.length);
      geo.setAttribute("position", new T.BufferAttribute(mesh.userData.work, 3));
      geo.setAttribute("normal", new T.Float32BufferAttribute(A.nrm, 3));
      geo.setAttribute("color", new T.Float32BufferAttribute(A.col, A.nc));
    }
    const w = mesh.userData.work, lerp = B && B !== A && B.n === A.n;
    if (lerp) { const e = ease(k); for (let i = 0; i < w.length; i++) w[i] = A.pos[i] + (B.pos[i] - A.pos[i]) * e; }
    else w.set(A.pos);
    geo.attributes.position.needsUpdate = true;
    geo.computeBoundingSphere();
  }

  frame(stage) {
    const T = this.T, f = (this.lookData[stage] || {}).frame || { target: [0, 0, 1.5], half: 6, halfH: 3 };
    const out = { target: V(T, f.target), dist: f.half * 1.7, half: f.half, halfPhone: f.half * 0.62, halfH: f.halfH };
    // the moderngl chapters that give their camera as (yaw, pitch, distance) in degrees and metres
    const c = this.chapter && this.chapter.camera;
    if (this.d.cameraForm === "yaw_pitch_dist" && c && c.length === 3) {
      const y = c[0] * Math.PI / 180, pt = c[1] * Math.PI / 180;
      out.dir = new T.Vector3(Math.cos(pt) * Math.cos(y), Math.cos(pt) * Math.sin(y), Math.sin(pt)).normalize();
      out.dist = c[2] * 1.3;          // the web lens is narrower than the moderngl one
      out.drift = 0;
    }
    // a phone frame is narrow: fit the middle of a wide shot, not all of it (as the other stages do),
    // and keep the fog behind the subject, since a tall frame still stands the camera well back
    if (this.orient === "phone") {
      out.half = out.halfPhone;
      const sc = this.root && this.root.parent;
      if (sc && sc.fog) {
        const reach = Math.max(out.dist, out.half * 3.4);
        sc.fog.near = Math.max(70, reach * 2.5); sc.fog.far = Math.max(230, reach * 6);
      }
    }
    return out;
  }

  look(name) {
    if (!this.looks[name] && this.lookData[name]) {
      const g = new this.T.Group(); g.visible = false; this.root.add(g);
      this.looks[name] = { g, pose: this.build_port(g, name) };
    }
    return super.look(name);
  }

  build_port(g, name) {
    const T = this.T, L = this.lookData[name], S = L.samples, f = L.frame;
    const objs = new Map();                      // `${slot}:${key}` -> { house, holder }
    const get = (j, k) => {
      const id = `${j}:${k}`;
      if (!objs.has(id)) {
        const holder = new T.Group(); g.add(holder);
        const house = new Assemble(T, holder, this.builds[k]);
        objs.set(id, { house, holder, m: this.builds[k] });
      }
      return objs.get(id);
    };
    S.forEach((s) => s.draws.forEach((d, j) => get(j, d.k)));
    // labels: one sprite per distinct text, shown when its sample is current
    const sprites = new Map(), size = clamp(f.half * 0.062, 0.34, 1.9);
    const spriteFor = (l) => {
      const id = `${l.text}|${l.at.join(",")}`;
      if (!sprites.has(id)) { const sp = this.label(l.text, size, l.color); sp.position.set(...l.at); g.add(sp); sprites.set(id, sp); }
      return sprites.get(id);
    };
    S.forEach((s) => s.labels.forEach(spriteFor));
    // the painter's own triangles: the static layers once, and the per-sample batches
    for (const k of L.statics || []) {
      const m = this.triMesh(g, false); this.setTris(m, k, null, 0);
    }
    const triO = this.triMesh(g, false), triT = this.triMesh(g, true);
    const builder = new Actor(T, g, "builder", name.length);
    const tgt = V(T, f.target);
    const ctx = () => (this.chapter && this.chapter.motion) || {};
    let rain = null, rip = null;
    const place = (o, d, k = 1) => {
      o.holder.position.set(...d.at); o.holder.rotation.z = (d.yaw || 0) * Math.PI / 180; o.holder.scale.setScalar(d.s || 1);
      o.holder.visible = true;
    };
    return (p, t) => {
      const mo = ctx(), also = new Set(mo.also || []);
      let i = 0; while (i + 1 < S.length && S[i + 1].p <= p) i++;
      const a = S[i], b = S[Math.min(i + 1, S.length - 1)];
      const k = b === a ? 1 : clamp((p - a.p) / (b.p - a.p));
      for (const o of objs.values()) o.holder.visible = false;
      const ta = a.tris || [null, null], tb = b.tris || [null, null];
      this.setTris(triO, ta[0], tb[0], k); this.setTris(triT, ta[1], tb[1], k);
      // what is drawn now, sliding toward where it is drawn next
      a.draws.forEach((d, j) => {
        const o = get(j, d.k), nx = b.draws[j];
        const same = nx && nx.k === d.k;
        const at = same ? d.at.map((v, c) => v + (nx.at[c] - v) * ease(k)) : d.at;
        const yaw = same ? d.yaw + (nx.yaw - d.yaw) * ease(k) : d.yaw;
        place(o, { ...d, at, yaw });
        const total = o.m.opaque.length;
        if (d.lim) {
          const to = same && nx.lim ? nx.lim[0] : d.lim[0];
          o.house.solid.geometry.setDrawRange(0, Math.floor((d.lim[0] + (to - d.lim[0]) * k) / 3) * 3);
          if (o.house.glass) o.house.glass.geometry.setDrawRange(0, d.lim[1]);
        } else {
          o.house.pose(1);
        }
        void total;
      });
      // what is about to be drawn: it arrives in the time before its sample
      b.draws.forEach((d, j) => {
        const was = a.draws[j];
        if (b === a || (was && was.k === d.k)) return;
        const o = get(j, d.k);
        place(o, d);
        const big = o.m.steps.length > 4;
        if (also.has("drop_in") && !(/pad/i.test(o.m.name))) {
          o.house.pose(1);
          const e = outBack(k); o.holder.position.z = d.at[2] + (1 - e) * (o.m.apex + 4);
          o.holder.visible = k > 0.02;
        } else if (also.has("rise")) {
          o.house.pose(1); o.holder.scale.set(d.s || 1, d.s || 1, Math.max(1e-3, (d.s || 1) * ease(k)));
        } else if (big) {
          o.house.pose(k);
        } else {
          o.holder.scale.setScalar(Math.max(1e-3, (d.s || 1) * ease(k)));
        }
      });
      // labels: the current sample's, each new one fading up; glow pulses the newest
      // a label reads at the same size on screen whatever the shot: its height is a share of the camera distance
      const cam = this.chapter && this.chapter.camera, dist = (this.d.cameraForm === "yaw_pitch_dist" && cam) ? cam[2] * 1.3 : f.half * 1.7;
      const h = dist * 0.026;
      for (const sp of sprites.values()) sp.visible = false;
      a.labels.forEach((l) => {
        const sp = spriteFor(l), fresh = i > 0 && !S[i - 1].labels.some((x) => x.text === l.text);
        const aspect = sp.userData.aspect || (sp.userData.aspect = sp.scale.x / sp.scale.y);
        const w = also.has("glow") && fresh ? 1 + 0.12 * Math.sin(t * 6) * (1 - k) : 1;
        sp.scale.set(h * aspect * w, h * w, 1);
        sp.visible = true;
        sp.material.opacity = fresh ? clamp(k * 4 + 0.15) : 1;
      });
      // rain over the subject when the chapter's words have it
      if (also.has("rain")) {
        // the rain process is drawn for a 3 m scene: build it that size and scale the whole group to the subject
        if (!rain) {
          const sc = Math.max(1, f.half / 3);
          rain = new Rain(T, { centre: [0, 0, 0], size: [5.2, 4.2], top: (f.halfH * 2 + 3) / sc, drops: 900 });
          rain.g.position.set(tgt.x, tgt.y, 0); rain.g.scale.setScalar(sc); g.add(rain.g);
        }
        rain.pose(0.4 + 0.6 * span(p, 0.1, 0.4), t);
      }
      // the builder: walks in to the front of the subject, then does the chapter's action
      // on the camera's side of the subject, a little off its axis, so he is never hidden behind it
      const c = this.chapter && this.chapter.camera, yw = (this.d.cameraForm === "yaw_pitch_dist" && c) ? c[0] * Math.PI / 180 : -Math.PI / 2;
      const ax = Math.cos(yw), ay = Math.sin(yw), px = -ay, py = ax;
      // a wide shot (the whole park) brings him into the foreground, where a person reads as a person
      const camDist = (this.d.cameraForm === "yaw_pitch_dist" && c) ? c[2] * 1.3 : f.half * 1.7;
      const front = camDist > 45 ? camDist * 0.55 : Math.max(2.4, Math.min(f.half * 0.75, 12));
      const to = [tgt.x + ax * front + px * front * 0.45, tgt.y + ay * front + py * front * 0.45, 0];
      const from = [to[0] + px * 5, to[1] + py * 5, 0];
      const walking = p < 0.22;
      if (also.has("rip")) {
        // a log in front of the subject, ripped along its length while the words run: the builder walks the saw
        const L = Math.min(5, Math.max(2.6, front * 0.6)), a0 = [to[0] - px * L / 2, to[1] - py * L / 2, 0.2], b0 = [to[0] + px * L / 2, to[1] + py * L / 2, 0.2];
        if (!rip) { rip = new Rip(T, { a: a0, b: b0, radius: 0.2, sector: 360 }); g.add(rip.g); }
        const cut = span(p, 0.15, 0.85), saw = rip.pose(cut, span(p, 0.85, 1), t);
        const at = [a0[0] + (b0[0] - a0[0]) * cut - ax * 0.55, a0[1] + (b0[1] - a0[1]) * cut - ay * 0.55, 0];
        builder.pose({ at, yaw: Math.atan2(-(ax), ay) * 180 / Math.PI + 180, t, action: cut > 0 && cut < 1 ? "saw" : "point",
                       look: saw ? [saw.x, saw.y, saw.z] : [tgt.x, tgt.y, 1] });
        return;
      }
      builder.pose({ at: to, yaw: 0, t, action: walking ? "idle" : (mo.does || "point"),
                     walk: walking ? { from, to, t0: (this.chapter ? this.chapter.start : 0), t1: (this.chapter ? this.chapter.start + this.chapter.duration * 0.22 : 1) } : null,
                     look: [tgt.x, tgt.y, Math.max(1, tgt.z)] });
    };
  }
}
