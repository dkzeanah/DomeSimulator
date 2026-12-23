// The Programmable Dome. Reuse Cabin World's stage, solver panels, cast and motion.
// The floor is a sensor overlay on the existing deck. Flow illustrates messages or
// a closed test loop, not the routing of physical cables or pipework.
import { Stage as Cabin } from "/static/stage_asbuilt.js";
import { chainsaw, Flow, glow, span } from "/static/motion.js";
export { buildWorld } from "/static/stage_thousand.js";

const BLUE = [0.10, 0.65, 1.0], GOLD = "#ffd27a", TEAL = "#94e6e7";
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
    if (stage === "alarms") return shot(this.C.clone().addScaledVector(this.doorRim().out, 2.8).setZ(1.35),
      3.15, this.doorRim().out.addScaledVector(this.across, 0.25).setZ(0.29), 10);
    return shot(this.C.clone().addScaledVector(up, this.R * 0.48), this.lm.deck_r, front, 11.6);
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
