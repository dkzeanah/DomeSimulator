// The Programmable Dome. Reuse Cabin World's stage, solver panels, cast and motion.
// The floor is a sensor overlay on the existing deck. Flow illustrates messages or
// a closed test loop, not the routing of physical cables or pipework.
import { Stage as Cabin } from "/static/stage_asbuilt.js";
import { chainsaw, Flow, glow, span } from "/static/motion.js";
export { buildWorld } from "/static/stage_thousand.js";

const BLUE = [0.10, 0.65, 1.0], GOLD = "#ffd27a", TEAL = "#94e6e7";
const HOT = [1.0, 0.28, 0.05], WATER = [0.15, 0.55, 1.0], AMBER = [1.0, 0.62, 0.15], CYAN = [0.35, 0.95, 0.95];
const RED = [1.0, 0.12, 0.10], WHITE = [0.85, 0.88, 0.92];
const GOLD_RGB = [1.0, 0.82, 0.48];
const mix = (a, b, k) => a.map((v, i) => v * (1 - k) + b[i] * k);
const pulse = (t) => 0.68 + 0.32 * Math.cos(3 * t);

export class Stage extends Cabin {
  // A teaser replays a window under a much shorter line. Matching that line's
  // words against the full shot would reverse the floor sweep on an early "damp patch".
  pSaid(phrase, fallback) {
    return this.chapter?.motion?.window ? fallback : super.pSaid(phrase, fallback);
  }

  frame(stage) {
    const T = this.T, up = new T.Vector3(0, 0, 1);
    const shot = (target, half, dir, dist) => ({ target, half, dist, dir: dir.normalize(), drift: 0 });
    const front = this.facing.clone().addScaledVector(up, 0.42);
    if (stage === "floor") return shot(this.lm.deck_centre.clone(), this.lm.deck_r, up.addScaledVector(this.facing, 0.24), 13);
    if (stage === "vision") return shot(this.lm.stump_top.clone().addScaledVector(up, 0.48)
      .addScaledVector(this.across, -0.38), 1.36, front, 4.7);
    if (stage === "comfort") return shot(this.E.clone().setZ(1.25), 2.20, this.facing.clone().addScaledVector(up, 0.10), 6.6);
    if (stage === "air") return shot(this.C.clone().addScaledVector(up, this.R * 0.75), this.lm.deck_r * 1.05,
      front, 12);
    if (stage === "alarms") return shot(this.C.clone().addScaledVector(this.doorRim().out, 2.8).setZ(1.35),
      3.15, this.doorRim().out.addScaledVector(this.across, 0.25).setZ(0.29), 10);
    return shot(this.C.clone().addScaledVector(up, this.R * 0.48), this.lm.deck_r, front, 11.6);
  }

  // Each panel's own colour and strength, in one pass (glow() sets a single colour for a set).
  tint(panels, colorOf) {
    panels.forEach((m, i) => {
      const c = colorOf(i), mt = m.material;
      if (mt && mt.emissive) mt.emissive.setRGB(c[0] * 0.6, c[1] * 0.6, c[2] * 0.6);
    });
  }

  // The dome's crown, and the panels sorted into top, middle and lower thirds by height.
  heights(points) {
    const zs = points.map((v) => v.z), lo = Math.min(...zs), hi = Math.max(...zs);
    return points.map((v) => Math.min(2, Math.floor(3 * (hi - v.z) / (hi - lo + 1e-6))));  // 0 top .. 2 lower
  }

  // Find a panel facing the lens in the solver's own ordering.
  sensorMap(g) {
    this.deck(g); this.dome(g);
    const panels = this.panels(g, { skipDoor: false, lift: 0.996, color: 0x143044 });
    const centres = this.faces.map((f) => f.reduce((v, k) => v.add(this.dv[k]), new this.T.Vector3())
      .multiplyScalar(1 / f.length));
    const nearest = this.C.clone().addScaledVector(this.facing, this.R).setZ(this.C.z + this.R * 0.54);
    const selected = centres.reduce((best, v, i) => v.distanceTo(nearest) < centres[best].distanceTo(nearest) ? i : best, 0);
    const points = centres.map((v) => v.clone().lerp(this.C, -0.045));
    const lights = this.nodes(points, 0.07, 0xb0faff); g.add(lights);
    return { panels, points, selected };
  }

  build_panels(g) {
    const { panels, points, selected } = this.sensorMap(g);
    const tag = this.tag(g, "NO REPORT", points[selected], 0.27, GOLD);
    const cues = this.cues({ quiet: ["goes dark", 0.45] });
    return (p, t) => {
      const { quiet } = cues();
      tag.visible = p >= quiet;
      glow(panels, panels.map((_, i) => i === selected && tag.visible ? 0 :
        span(p, i * quiet * 0.70 / panels.length, i * quiet * 0.70 / panels.length + 0.08) * pulse(t + i)), BLUE);
    };
  }

  build_bus(g) {
    const { panels, points, selected } = this.sensorMap(g);
    // Show the logical broadcast rather than imply a mesh of physical CAN cables.
    const paths = points.filter((_, i) => i !== selected).map((v) =>
      [points[selected], points[selected].clone().lerp(v, 0.5).lerp(this.C, -0.4), v]);
    const messages = new Flow(this.T, { paths, count: 2, length: 0.10, size: 0.035, color: 0xb7faff });
    g.add(messages.g);
    const report = this.tag(g, "TEMPERATURE", points[selected], 0.25, TEAL);
    const lost = this.tag(g, "STALE", points[selected], 0.25, GOLD);
    const cues = this.cues({ stale: ["stops arriving", 0.73] });
    return (p, t) => {
      lost.visible = p >= cues().stale;
      report.visible = !lost.visible;
      messages.pose(report.visible ? 1 : 0, t);
      glow(panels, panels.map((_, i) => i === selected ? 0 : pulse(t + i) * (lost.visible ? 0.12 : 0.65)), BLUE);
      glow([panels[selected]], [lost.visible ? 0 : pulse(t)]);
    };
  }

  build_floor(g) {
    this.deck(g);
    const T = this.T, { sectors, bands } = this.d, step = 2 * Math.PI / sectors;
    const door = this.doorRim().out, start = Math.atan2(door.y, door.x) - step / 2;
    const zones = [], width = this.R / bands.length;
    for (let sector = 0; sector < sectors; sector++) {
      bands.forEach((_, band) => {
        const geo = new T.RingGeometry(width * band + 0.025, width * (band + 1) - 0.025,
          12, 1, start + sector * step + 0.012, step - 0.024);
        const tile = new T.Mesh(geo, this.own([0x164569, 0x16686c, 0x365372][band]));
        tile.position.copy(this.lm.deck_centre); tile.position.z += 0.02;
        g.add(tile); zones.push(tile);
      });
    }
    const tags = bands.map((name, i) => this.tag(g, name.toUpperCase(), this.C.clone()
      .addScaledVector(door, width * (i + 0.5)), 0.20));
    const damp = this.tag(g, "CHECK HERE", tags.at(-1).position, 0.26, GOLD);
    const cues = this.cues({ core: ["the core", 0.26], middle: ["the middle", 0.32], outer: ["outer edge", 0.38],
      repeat: ["repeat that", 0.43], damp: ["damp patch", 0.67] });
    return (p, t) => {
      const cue = cues(), sweep = span(p, cue.repeat, cue.damp) * sectors;
      zones.forEach((tile, i) => {
        const band = i % bands.length, sector = Math.floor(i / bands.length);
        tile.visible = sector === 0 ? band === 0 || p >= cue[bands[band]] - 0.12 : sweep >= sector;
      });
      tags.forEach((m, i) => m.visible = p >= cue[bands[i]] && p < cue.damp);
      damp.visible = p >= cue.damp;
      glow(zones, zones.map((_, i) => i < bands.length ? pulse(t + i) :
        Math.max(0, 1 - Math.abs(sweep - Math.floor(i / bands.length)))), BLUE);
      if (damp.visible) glow(zones, zones.map((_, i) => i === bands.length - 1 ? pulse(t) : 0));
    };
  }

  // Getting hot: one triangle glows hot, then its own loop floods; then all forty, and the tank runs dry.
  build_flood(g) {
    const T = this.T, { panels, points, selected } = this.sensorMap(g), f = this.d.figures;
    const loop = this.faces[selected].map((k) => this.dv[k].clone().lerp(this.C, -0.02).lerp(points[selected], 0.22));
    loop.push(loop[0]);
    const water = new Flow(T, { paths: [loop], count: 12, size: 0.04, length: 0.14, color: 0x58b8ff });
    g.add(water.g);
    const at = points[selected].clone().lerp(this.C, -0.18);
    const hot = this.tag(g, "TOO HOT", at, 0.24, "#ff8a5c");
    const wet = this.tag(g, `FLOODED · ${f.one_gpm} GAL/MIN · ${f.one_min} MIN`, at, 0.2, TEAL);
    const all = this.tag(g, `ALL 40 · TANK EMPTY IN ${f.all_min} MIN`,
      this.C.clone().setZ(this.C.z + this.R * 1.22), 0.24, GOLD);
    const cue = this.cues({ hot: ["too hot", 0.18], flood: ["floods it", 0.36], all: ["all forty", 0.62] });
    return (p, t) => {
      const c = cue(), heat = span(p, c.hot - 0.04, c.hot + 0.04), flood = span(p, c.flood, c.flood + 0.06);
      const every = span(p, c.all, c.all + 0.05);
      hot.visible = heat > 0.5 && flood < 0.5;
      wet.visible = flood >= 0.5 && every < 0.5;
      all.visible = every >= 0.5;
      water.pose(flood, t);
      this.tint(panels, (i) => i === selected
        ? mix(HOT.map((v) => v * heat * pulse(t)), WATER, flood)
        : WATER.map((v) => v * every * (0.55 + 0.45 * Math.cos(2 * t + i))));
    };
  }

  // Smoke: out through the crown, intake shut. Carbon monoxide: exhaust out the top, fresh air in at the rim.
  build_air(g) {
    const T = this.T, { panels, points } = this.sensorMap(g), band = this.heights(points), f = this.d.figures;
    const up = new T.Vector3(0, 0, 1), crown = this.C.clone().addScaledVector(up, this.R * 0.98);
    // The intake is drawn on the side facing the lens, where the fresh air can be seen going in.
    const toward = this.facing.clone().setZ(0).normalize();
    const rim = { out: toward }, inlet = this.C.clone().addScaledVector(toward, this.R * 0.95).setZ(this.C.z + 0.35);
    const out = [...Array(8).keys()].map((i) => {
      const a = i * Math.PI / 4, r = this.R * 0.45;
      const low = this.C.clone().add(new T.Vector3(Math.cos(a) * r, Math.sin(a) * r, 0.5));
      const high = crown.clone().add(new T.Vector3(Math.cos(a) * 0.9, Math.sin(a) * 0.9, 1.6));
      return [low, low.clone().lerp(crown, 0.6).setZ(crown.z - 0.4), crown, high];
    });
    const smoke = new Flow(T, { paths: out, count: 5, size: 0.06, length: 0.20, color: 0x8d8d8d });
    const exhaust = new Flow(T, { paths: out, count: 5, size: 0.05, length: 0.20, color: 0xff9a4a });
    const fresh = new Flow(T, { paths: [...Array(5).keys()].map((i) => {
      const side = this.across.clone().multiplyScalar((i - 2) * 0.35);
      const start = inlet.clone().addScaledVector(rim.out, 2.2).add(side);
      return [start, inlet.clone().add(side), this.C.clone().add(side).setZ(this.C.z + 0.8)];
    }), count: 5, size: 0.045, length: 0.18, color: 0x7ff3ea });
    g.add(smoke.g, exhaust.g, fresh.g);
    const top = crown.clone().addScaledVector(up, 2.0), low = this.C.clone().addScaledVector(this.across, this.R * 0.95)
      .addScaledVector(toward, this.R * 0.55).setZ(this.C.z + this.R * 0.55);   // beside the dome, clear of the subtitles
    const tSmoke = this.tag(g, "SMOKE · OUT THE TOP", top, 0.32, GOLD);
    const tShut = this.tag(g, "INTAKE SHUT", low, 0.28, "#ff8a5c");
    const tCo = this.tag(g, "CARBON MONOXIDE · EXHAUST", top, 0.32, "#ffb07a");
    const tIn = this.tag(g, `FRESH AIR IN · ${f.room_m3} M³`, low, 0.26, TEAL);
    const cue = this.cues({ smoke: ["Smoke detected", 0.06], intake: ["intake at the rim", 0.24],
      co: ["Carbon monoxide detected", 0.45] });
    return (p, t) => {
      const c = cue(), s = span(p, c.smoke, c.smoke + 0.05) * (1 - span(p, c.co - 0.03, c.co)), co = span(p, c.co, c.co + 0.05);
      smoke.pose(s, t); exhaust.pose(co, t); fresh.pose(co, t);
      tSmoke.visible = s > 0.5; tShut.visible = s > 0.5 && p >= c.intake;
      tCo.visible = tIn.visible = co > 0.5;
      this.tint(panels, (i) => band[i] === 0 ? (s > 0.5 ? GOLD_RGB : AMBER).map((v) => v * Math.max(s, co) * pulse(t + i))
        : band[i] === 2 && co > 0.5 ? CYAN.map((v) => v * co * 0.7) : [0, 0, 0]);
    };
  }

  // The situations, one after another: rain to the tank, cool above the dew point, fog, lift.
  build_modes(g) {
    const T = this.T, { panels, points } = this.sensorMap(g), band = this.heights(points), f = this.d.figures;
    const sun = this.across.clone();
    const sunny = points.map((v) => v.clone().sub(this.C).normalize().dot(sun) > 0.15);
    const crown = this.C.clone().setZ(this.C.z + this.R);
    const rain = new Flow(T, { paths: points.filter((_, i) => band[i] === 0).map((v) =>
      [v.clone().lerp(this.C, -0.06), v.clone().lerp(this.C, -0.06).setZ(this.C.z + 0.05)]),
      count: 3, size: 0.03, length: 0.2, color: 0x6fc4ff });
    g.add(rain.g);
    const fog = new T.Mesh(new T.SphereGeometry(this.R * 0.9, 24, 16),
      new T.MeshBasicMaterial({ color: 0xdfe6ec, transparent: true, opacity: 0.0, depthWrite: false }));
    fog.position.copy(this.C); g.add(fog);
    const label = (text, color) => this.tag(g, text, crown.clone().setZ(crown.z + 0.9), 0.24, color);
    const tags = [label(`RAIN · ${f.rain_gal} GAL A YEAR`, TEAL), label(`COOL · ABOVE ${f.dew_c} °C DEW POINT`, TEAL),
      label(`INTRUDER · FOG IN ${f.fog_s} S`, GOLD), label(`FLOOD · ${f.float_x}× LIFT`, GOLD)];
    const cue = this.cues({ rain: ["Rainstorm", 0.05], humid: ["Humid afternoon", 0.30],
      intrusion: ["breaking in", 0.55], flood: ["Water coming up", 0.75] });
    return (p, t) => {
      const c = cue(), at = [c.rain, c.humid, c.intrusion, c.flood];
      const k = at.reduce((n, q, i) => p >= q ? i : n, -1);
      tags.forEach((m, i) => m.visible = i === k);
      rain.pose(k === 0 ? 1 : 0, t);
      fog.material.opacity = k === 2 ? 0.55 * span(p, c.intrusion, c.intrusion + 0.06) : 0;
      this.tint(panels, (i) =>
        k === 0 ? WATER.map((v) => v * (0.35 + 0.35 * Math.cos(4 * t - 3 * band[i]))) :
        k === 1 ? (sunny[i] ? CYAN.map((v) => v * 0.8 * pulse(t + i)) : [0, 0, 0]) :
        k === 2 ? WHITE.map((v) => v * 0.25) :
        k === 3 ? (band[i] === 2 ? AMBER.map((v) => v * pulse(t + i)) : [0, 0, 0]) : [0, 0, 0]);
    };
  }

  // The interlocks: two conflicting commands flash red and are refused; then the valve count.
  build_rules(g) {
    const { panels, points } = this.sensorMap(g), f = this.d.figures;
    const crown = this.C.clone().setZ(this.C.z + this.R + 0.9);
    const tag = (text, color, dz = 0) => this.tag(g, text, crown.clone().setZ(crown.z + dz), 0.22, color);
    const tags = [tag("FOG + FRESH-AIR FANS · REFUSED", "#ff8a5c"), tag("FLOOD + OUTSIDE INTAKE · REFUSED", "#ff8a5c"),
      tag("CHECKED BEFORE ANY VALVE MOVES", TEAL), tag(`${f.valves} VALVES · OR ${f.valves_band} BY RING`, GOLD)];
    const cue = this.cues({ fog: ["fresh-air fans", 0.10], flood: ["Flood the walls", 0.40], check: ["before a single valve", 0.62],
      valves: ["isn't simple", 0.78] });
    return (p, t) => {
      const c = cue(), at = [c.fog, c.flood, c.check, c.valves];
      const k = at.reduce((n, q, i) => p >= q ? i : n, -1);
      tags.forEach((m, i) => m.visible = i === k);
      const flash = k === 0 || k === 1 ? Math.max(0, Math.cos(6 * t)) : 0;
      this.tint(panels, (i) => k <= 1 ? RED.map((v) => v * flash) : k === 2 ? CYAN.map((v) => v * 0.6 * pulse(t + i))
        : WATER.map((v) => v * 0.3 * pulse(t + 2 * i)));
    };
  }

  build_comfort(g) {
    this.deck(g); this.dome(g);
    const T = this.T, board = this.board(g, this.E.clone().setZ(1.25), [4.1, 2.45, 0]);
    // Use one actual solver face twice. Flatten its local basis onto the exhibit board.
    const [a, b, c] = this.faces[0].map((k) => this.dv[k]);
    const x = b.clone().sub(a).normalize(), n = x.clone().cross(c.clone().sub(a)).normalize();
    const y = n.clone().cross(x), mid = a.clone().add(b).add(c).multiplyScalar(1 / 3);
    const corners = [a, b, c].map((v) => new T.Vector3(v.clone().sub(mid).dot(x), 0, v.clone().sub(mid).dot(y)));
    const pair = [-1, 1].map((side) => {
      const panel = this.triMesh(...corners, this.own(0x283f52));
      panel.position.x = side; board.add(panel);
      this.tag(board, side < 0 ? "TEST LOOP" : "REFERENCE", new T.Vector3(side, 0, -0.92), 0.19, TEAL);
      return panel;
    });
    const path = corners.map((v) => v.clone().multiplyScalar(0.70).add(pair[0].position).setY(-0.04));
    path.push(path[0]);
    const flow = new Flow(T, { paths: [path], color: 0x71f4ff, count: 8, size: 0.032, length: 0.16 });
    board.add(flow.g);
    const cue = this.cues({ heat: ["a lamp", 0.24], cool: ["circulate", 0.38] });
    return (p, t) => {
      const { heat, cool } = cue();
      glow(pair, pair.map(() => span(p, heat - 0.10, heat + 0.1) * pulse(t)), [1, 0.30, 0.06]);
      flow.pose(span(p, cool, cool + 0.10), t);
    };
  }

  build_alarms(g) {
    this.deck(g); this.panels(g);
    const rim = this.doorRim(), builder = this.actor(g);
    const frame = this.edges.filter((_, i) => !this.goneSet.has(i)).map(([a, b]) => [this.dv[a], this.dv[b]]);
    g.add(this.struts(frame, 0.045, 0xc89a64));
    const start = this.C.clone().addScaledVector(rim.out, this.lm.deck_r + 0.2).setZ(0);
    const end = start.clone().addScaledVector(rim.out, 2.5);
    return (p, t) => {
      builder.pose({ at: start.toArray(), action: p < 0.64 ? "walk" : "phone", yaw: this.yawTo(start, end), t,
        walk: { from: start.toArray(), to: end.toArray(), t0: this.cueT(0), t1: this.cueT(0.60) } });
    };
  }

  build_vision(g) {
    this.deck(g); this.dome(g);
    const tool = chainsaw(this.T), builder = this.actor(g);
    tool.position.copy(this.lm.saw); tool.position.z += 0.1;
    tool.rotation.z = -Math.PI / 2 + Math.atan2(this.across.y, this.across.x); g.add(tool);
    const stand = this.lm.stump_top.clone().addScaledVector(this.across, -0.94).setZ(0);
    const box = new this.T.BoxHelper(tool, 0x70ffdb); g.add(box);
    const tag = this.tag(g, "SAW ON STUMP", tool.position.clone().addScaledVector(this.across, 0.32)
      .setZ(tool.position.z + 0.41), 0.14, TEAL);
    const site = this.tag(g, "zeanahlab.com/club", this.lm.stump_top.clone().setZ(1.45), 0.19, GOLD);
    const cue = this.cues({ mark: ["mark it", 0.27], lost: ["lost sight", 0.59] });
    const last = this.tag(g, "LAST SEEN HERE", tag.position, 0.14, GOLD);
    return (p, t) => {
      const { mark, lost } = cue();
      box.visible = tag.visible = p >= mark && p < lost;
      site.visible = this.chapter?.slug === "teaser_cta";
      last.visible = p >= lost && !site.visible;
      const action = site.visible ? "point" : this.chapter?.slug === "teaser_outreach" ? "cheer" :
        p < mark || p > lost ? "think" : "point";
      builder.pose({ at: stand.toArray(), action,
        yaw: this.yawTo(stand, tool.position), look: site.visible ? site.position : tool.position, t });
    };
  }
}
