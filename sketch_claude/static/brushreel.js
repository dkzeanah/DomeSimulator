// The brush reel, web half: every web-engine element (character, action, process, camera move,
// stage look) drawn for ten frames, swept from start to finish so its motion reads at a glance,
// each frame labelled with what it is and where its code lives. Driven headless by brushreel.py:
//   /static/brushreel.html?autorun=1        frames -> /api/brushreel-frame, then "[brushreel-done] {...}"
// or opened by hand to scrub through: /static/brushreel.html

import * as THREE from "three";
import { Stage as BaseStage } from "/static/lessonstage.js";
import { Stage as Thousand, buildWorld, ground } from "/static/stage_thousand.js";
import { Actor, Rip, Spray, Rain, Pie, Flow, Band, dropIn, rise, flip, glow, drive, cameraMove, clamp, ease, mat } from "/static/motion.js";
import { makeShots } from "/static/cine.js";

const qs = new URLSearchParams(location.search);
const W = +(qs.get("w") || 1280), H = +(qs.get("h") || 720), FR = 10;
const log = (s) => { console.log(s); const el = document.getElementById("status"); if (el) el.textContent = s; };
const R = {};

async function boot() {
  const items = await (await fetch("/api/brushset?engine=web")).json();
  const ttd = await (await fetch("/api/lesson/cabin_ten_thousand_days?quick=1")).json();
  const two = await (await fetch("/api/lesson/2v?quick=1")).json();
  R.renderer = new THREE.WebGLRenderer({ canvas: document.getElementById("gl"), antialias: true, preserveDrawingBuffer: true });
  R.renderer.setPixelRatio(1); R.renderer.setSize(W, H, false); R.renderer.shadowMap.enabled = true;
  R.renderer.outputColorSpace = THREE.SRGBColorSpace;
  R.cam = new THREE.PerspectiveCamera(36, W / H, 0.05, 400); R.cam.up.set(0, 0, 1);
  // the Cabin World and the film's stage
  R.world = new THREE.Scene(); buildWorld(THREE, R.world, ttd.stage);
  R.stage = new Thousand(THREE, R.world, ttd.stage);
  R.stage.chapter = { start: 0, duration: 10, speechStart: 0.5, speech: 9, promise: "", narration: [""] };
  R.demo = new THREE.Group(); R.world.add(R.demo);
  // the exhibit plinth world, for the 2V masterclass looks
  R.plinth = new THREE.Scene(); R.plinth.background = new THREE.Color(0x1d2233);
  R.plinth.add(new THREE.HemisphereLight(0xffe6c8, 0x2a2430, 1.3));
  const sun = new THREE.DirectionalLight(0xffc48a, 2.2); sun.position.set(-14, -18, 9); R.plinth.add(sun);
  R.base = new BaseStage(THREE, R.plinth, two.stage);
  R.pg = document.getElementById("program").getContext("2d");
  R.shots = makeShots(THREE);
  const auto = qs.get("autorun");
  const index = [];
  let n = 0;
  for (const it of items) {
    const draw = painter(it);
    if (!draw) { index.push({ id: it.id, skipped: true }); continue; }
    index.push({ id: it.id, start: n, frames: FR });
    for (let f = 0; f < FR; f++) {
      draw(f / (FR - 1));
      label(it, f);
      if (auto) await post(n);
      n++;
    }
    clearDemo();
    if (auto && index.length % 10 === 0) log(`[brushreel] ${index.length} of ${items.length}`);
  }
  log(`[brushreel-done] ${JSON.stringify({ frames: n, index })}`);
}

function clearDemo() { for (const c of [...R.demo.children]) R.demo.remove(c); }
function look(scene, target, dir, dist) { R.cam.position.copy(target).addScaledVector(dir.clone().normalize(), dist); R.cam.lookAt(target); }
function shot(scene) { R.renderer.render(scene, R.cam); R.pg.drawImage(R.renderer.domElement, 0, 0, W, H); }
const V = (x, y, z) => new THREE.Vector3(x, y, z);

/** For one element, a function of k (0..1 across its ten frames) that draws it. */
function painter(it) {
  const S = R.stage, C = S.C.clone();
  const hideLooks = () => { for (const l of Object.values(S.looks)) l.g.visible = false; };
  if (it.kind === "look" && it.family === "thousand") {
    return (k) => {
      S.set(it.name, 0.04 + 0.92 * k, 1 + 9 * k);
      const f = S.frame(it.name);
      look(R.world, f.target, f.dir, Math.max(f.dist, f.half / Math.tan((Math.PI / 180) * 36 * 0.5 * W / H) * 1.15));
      shot(R.world);
    };
  }
  if (it.kind === "look" && it.family === "lessonstage") {
    return (k) => {
      R.base.set(it.name, 0.04 + 0.92 * k, 1 + 9 * k);
      const f = R.base.frame(it.name);
      look(R.plinth, f.target, f.dir || V(0.35, -0.9, 0.32), f.dist);
      R.renderer.render(R.plinth, R.cam); R.pg.drawImage(R.renderer.domElement, 0, 0, W, H);
    };
  }
  if (it.kind === "character" || it.kind === "action") {
    hideLooks();
    const id = it.kind === "character" ? it.name : "builder";
    const a = new Actor(THREE, R.demo, id, 3);
    const action = it.kind === "character" ? "talk" : it.name;
    const at = V(1.8, -5.2, 0);
    return (k) => {
      const t = 0.15 + 1.8 * k;
      if (action === "walk") a.pose({ at: [at.x, at.y, 0], t, walk: { from: [at.x - 0.9, at.y], to: [at.x + 0.9, at.y], t0: 0.15, t1: 1.95 } });
      else { a.c.speaking = action === "talk"; a.pose({ at: [at.x, at.y, 0], yaw: 200, action, t }); }
      look(R.world, V(at.x, at.y, 1.0), V(0.15, -1, 0.18), 4.6);
      shot(R.world);
    };
  }
  if (it.kind === "camera") {
    hideLooks();
    S.set("challenge", 0.7, 2);
    const subject = V(0, 0, 1.6), from = V(3.6, -9.6, 3.4);
    return (k) => {
      S.set("challenge", 0.7, 2 + k);
      let s;
      if (it.family === "charter") s = cameraMove(THREE, it.name, { from, subject, p: k });
      else {
        const make = R.shots[it.name];
        if (!make || it.name === "keys") s = { pos: from, target: subject };
        else s = make({ from, subject, radius: 10, height: 2.5 }).at(k);
      }
      R.cam.position.copy(s.pos); R.cam.lookAt(s.target);
      shot(R.world);
    };
  }
  if (it.kind === "process") return process(it.name);
  return null;
}

function process(name) {
  const S = R.stage, T = THREE;
  for (const l of Object.values(S.looks)) l.g.visible = false;
  const lm = S.lm, deckAndDome = () => { S.deck(R.demo); return S.dome(R.demo); };
  const at = S.E.clone();
  if (name === "rip") {
    const ax = lm.log_axis.clone().setZ(0).normalize(), A = lm.log_end.clone().addScaledVector(ax, -0.2).setZ(0.16), B = A.clone().addScaledVector(ax, -2.6);
    const rip = new Rip(T, { a: A, b: B, radius: lm.trunk_r * 1.1 }); R.demo.add(rip.g);
    return (k) => { rip.pose(clamp(k * 1.15), clamp((k - 0.85) * 6), 3 + k * 2); look(R.world, A.clone().lerp(B, 0.5).setZ(0.4), V(0.7, -0.55, 0.5), 4.2); shot(R.world); };
  }
  if (name === "spray" || name === "rain") {
    const u = S.across.clone().multiplyScalar(1.9), lean = V(0, 0, 1.3).addScaledVector(S.facing, -0.55);
    const base = at.clone().setZ(0.25), p0 = base.clone().addScaledVector(u, -0.5).add(lean), p1 = p0.clone().add(u), p3 = base.clone().addScaledVector(u, -0.5), p2 = p3.clone().add(u);
    const sp = new Spray(T, { corners: [p0, p1, p2, p3] }); R.demo.add(sp.g);
    const rain = name === "rain" ? new Rain(T, { centre: base.clone(), size: [2.4, 1.6], top: 2.6, beads: { origin: p0, across: u.clone().multiplyScalar(0.62), down: p3.clone().sub(p0), w: 1, h: p3.distanceTo(p0) } }) : null;
    if (rain) R.demo.add(rain.g);
    const nozzle = base.clone().addScaledVector(S.facing, 0.8).setZ(1.4);
    return (k) => {
      if (rain) { sp.pose(1, 1, null, 0, 0.66); sp.soak(k, 0.68); rain.pose(1, 2 + k * 1.5); }
      else sp.pose(clamp(k * 1.2), clamp((k - 0.85) * 6), nozzle, 2 + k);
      look(R.world, base.clone().setZ(0.9), S.facing.clone().setZ(0.25), 4.0); shot(R.world);
    };
  }
  if (name === "pie") {
    const d = S.d.pie, b = S.board(R.demo, at.clone().setZ(1.3));
    const tones = [0xd9a86c, 0xb98a55, 0xe0b47a, 0xa97c4b];
    const pie = new Pie(T, { slices: d.slices.map((s, i) => ({ ...s, color: s.build ? tones[i % 4] : 0xc0503f + i * 0x0a0a00 })), radius: 0.9 });
    b.add(pie.g);
    return (k) => { pie.pose(clamp(k * 1.8), { lot: clamp((k - 0.55) * 4), framing: clamp((k - 0.75) * 4) }); look(R.world, at.clone().setZ(1.3), S.facing.clone().setZ(0.15), 3.6); shot(R.world); };
  }
  if (name === "flow" || name === "glow" || name === "rise") {
    deckAndDome();
    const dome = R.demo.children[R.demo.children.length - 1];
    const flow = name === "flow" ? new Flow(T, { paths: S.ring.map((i) => S.pathDown(i)), color: 0xffb04a, count: 8, size: 0.06, length: 0.26 }) : null;
    if (flow) R.demo.add(flow.g);
    return (k) => {
      if (flow) flow.pose(1, 2 + k * 2.5, 0.35);
      if (name === "glow") glow([dome.userData.struts], [Math.sin(Math.PI * k)]);
      if (name === "rise") rise(dome, S.C, 1.4, k);
      look(R.world, V(0, 0, 1.8 + (name === "rise" ? 0.6 * k : 0)), V(0.35, -0.9, 0.34), 10.5); shot(R.world);
    };
  }
  if (name === "band" || name === "flip" || name === "drop_in" || name === "drive") {
    const b = S.board(R.demo, at.clone().setZ(1.4), [2.4, 1.8, -0.2]);
    let pose;
    if (name === "band") {
      const sp = S.seamPiece(45, S.d.seam.gap8, { scale: 4.4 }); b.add(sp);
      const d = sp.userData.d, h = sp.userData.h, open = 2 * d * Math.sin(h);
      const pts = [];
      for (let i = 0; i <= 24; i++) { const a = Math.PI * (0.15 + 0.7 * i / 24); pts.push([Math.cos(a) * d * 1.05, 0, Math.sin(a) * d * 0.6 - d * 0.35]); }
      pts.push([-open, 0, -d * 1.02], [open, 0, -d * 1.02]);
      const band = new Band(T, { loop: pts, radius: 0.012 }); b.add(band.g);
      pose = (k) => band.pose(k);
    } else if (name === "drive") {
      // a seam's V with its key driven home: the key matches the V, so it stops where it bites
      const sp = S.seamPiece(45, S.d.seam.gap8, { scale: 4.4 }); b.add(sp);
      const d = sp.userData.d, h = sp.userData.h, len = d * Math.cos(h) * 1.3, w = len * Math.tan(h);
      const key = S.wedge([[0, 0], [w, -len], [-w, -len]], { depth: 0.95, color: 0xe2bd85 }); b.add(key);
      pose = (k) => drive(key, V(0, 0, -0.55), V(0, 0, 0), k * 2.6, 0, { every: 0.45, blows: 5 });
    } else if (name === "flip") {
      const w = S.wedge(S.d.wedges["16"], { scale: 4.4, color: 0xe0b27c }); b.add(w);
      pose = (k) => flip(w, V(0, 0, 0.67 * ease(k)), V(0, 1, 0), k);
    } else {
      const panel = new T.Mesh(new T.BoxGeometry(1.0, 0.3, 0.1), mat(T, 0xe9a7bd)); b.add(panel);
      const seat = [-1, 1].map((s) => { const w = S.wedge(S.d.wedges["16"], { scale: 4.4 }); w.rotation.y = Math.PI; w.position.set(s * 0.72, 0, 0.67); b.add(w); return w; });
      pose = (k) => dropIn(panel, V(0, 0, 1.6), V(0, 0, 0.36), k);
    }
    return (k) => { pose(k); look(R.world, at.clone().setZ(1.3), S.facing.clone().setZ(0.2), 3.6); shot(R.world); };
  }
  return null;
}

function label(it, f) {
  const g = R.pg;
  g.save();
  g.fillStyle = "rgba(8,10,16,0.78)"; g.fillRect(0, H - 74, W, 74);
  g.fillStyle = "#ffd27a"; g.font = "700 22px Inter, Segoe UI, sans-serif";
  g.fillText(`${it.kind.toUpperCase()}  ·  ${it.name}`, 24, H - 44);
  g.fillStyle = "#c9c1b2"; g.font = "500 16px Consolas, monospace";
  g.fillText(`${it.id}   ${it.file}:${it.line}`, 24, H - 18);
  g.fillStyle = "rgba(255,255,255,0.5)"; g.fillRect(W - 24 - 10 * 14, H - 54, 10 * 14, 4);
  g.fillStyle = "#ffd27a"; g.fillRect(W - 24 - 10 * 14, H - 54, (f + 1) * 14, 4);
  g.restore();
}

async function post(n) {
  const blob = await new Promise((r) => document.getElementById("program").toBlob(r, "image/jpeg", 0.88));
  for (let k = 0; k < 5; k++) {
    try { const r = await fetch(`/api/brushreel-frame?n=${n}`, { method: "POST", body: blob }); if (r.ok) return; } catch (e) {}
    await new Promise((res) => setTimeout(res, 300 * (k + 1)));
  }
  throw new Error(`frame ${n} not saved`);
}

boot().catch((e) => log(`[brushreel-failed] ${e.message}`));
