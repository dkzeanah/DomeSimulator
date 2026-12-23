"""Carry a moderngl lesson whose scenes are Dome Creator buildings onto the web engine.

Many of the films draw their pictures entirely with :func:`creator_bridge.draw` -- pads, domes,
bathhouses, a whole park -- plus floating labels. Those scenes need no new drawing code to move to
the web engine: this module runs each scene painter with a recording app at a handful of points
through its chapter, keeps every building it asked for (its mesh and construction record, once
each) and where it stood, and hands the web stage (``sketch_claude/static/stage_port.js``) the lot.

The web stage replays the samples: a building that moves between samples slides there, one whose
draw limits grow goes up in its own construction order, one that appears is assembled or dropped
in, labels come up as the words reach them, and the builder walks to the subject and does what the
chapter says (``Chapter.motion``). The camera frames what the scene frames and makes the
chapter's own move. Nothing here invents a picture: every mesh and position is the painter's.

    from two_v_demo import web_port
    web_port.stage(LESSON)          # the stage data, for sketch_claude/lesson_web.WEB_STAGES
"""

from __future__ import annotations

import base64
import hashlib
import math

import numpy as np

from . import creator_bridge as creator

#: Where in each chapter the painter is sampled. Ten points catch a pad going up, a dome flying
#: between pads and a label arriving, at about a megabyte a scene.
SAMPLES = (0.0, 0.12, 0.25, 0.37, 0.5, 0.62, 0.75, 0.87, 1.0)


def _b64(a: np.ndarray) -> str:
    return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode("ascii")


def pack(pos, nrm, col) -> dict:
    """Vertex arrays, quantised for the browser (sketch_claude/static/stage_port.js unpacks them):
    positions in int16 at ``ps`` steps a metre (1 cm, or 2 cm past 320 m), normals in int8, colours in uint8.
    About a third the size of the same numbers written out as JSON."""
    pos = np.asarray(pos, dtype=np.float64).reshape(-1, 3)
    nc = int(np.asarray(col).shape[-1])
    ps = 100.0 if (not len(pos) or np.abs(pos).max() < 320) else 50.0
    return {"q": 1, "ps": ps, "nc": nc,
            "pos": _b64(np.clip(np.round(pos * ps), -32767, 32767).astype("<i2")),
            "nrm": _b64(np.clip(np.round(np.asarray(nrm, dtype=np.float64) * 127), -127, 127).astype("i1")),
            "col": _b64(np.clip(np.round(np.asarray(col, dtype=np.float64) * 255), 0, 255).astype("u1"))}


class _Recorder:
    """The app a painter draws into: creator draws, world labels and static layers, with the chapter's
    own camera so a painter that composes against it (``lesson_dome_park._shift``) composes the same."""

    def __init__(self, lesson, index: int):
        self.world_labels: list = []
        self.world_icons: list = []
        self.creator_draws: list = []
        self.chapters = lesson.chapters
        self.chapter_index = index
        cam = tuple(lesson.chapters[index].camera or (90.0, 20.0, 40.0))
        self.camera_yaw, self.camera_pitch, self.camera_distance = (tuple(cam) + (90.0, 20.0, 40.0))[:3]
        self.static: dict = {}

    def static_layer(self, key, builder, subject_points=None):
        if key not in self.static:
            self.static[key] = builder()


def _tri(vertices) -> dict | None:
    """A triangle batch for the browser: non-indexed, position, normal and RGBA per vertex."""
    v = np.asarray(vertices, dtype=np.float64).reshape(-1, 10)
    if not len(v):
        return None
    return {"tri": True, "n": len(v), **pack(v[:, 0:3], v[:, 3:6], v[:, 6:10])}


def _put(builds: dict, mesh_: dict | None) -> str | None:
    if mesh_ is None:
        return None
    k = "t" + hashlib.sha1((mesh_["pos"] + mesh_["col"]).encode()).hexdigest()[:11]
    builds.setdefault(k, mesh_)
    return k


def _key(build) -> str:
    return hashlib.sha1(str(build.key).encode()).hexdigest()[:12]


def mesh(build) -> dict:
    """A Creator build for the browser: positions, normals, colours (metres, z up), index lists and
    the construction record as index counts."""
    v = np.asarray(build.mesh.vertices, dtype=np.float64)
    steps = []
    for e in build.events:
        label = str(e["label"]).lower()
        kind = ("pad" if any(w in label for w in ("site", "pad", "footing", "foundation", "slab", "pier", "platform",
                                                    "deck", "gravel", "trench", "rim"))
                else "strut" if "strut" in label else "panel")
        steps.append([int(e["opaque"]), int(e["transparent"]), kind,
                      [round(float(x), 3) for x in e["pos"]], round(float(e["hours"]), 2)])
    frame_done = max((i for i, st in enumerate(steps) if st[2] == "strut"), default=0)
    packed = pack(v[:, 0:3], v[:, 3:6], v[:, 6:9]) if len(v) else pack(np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 3)))
    return {**packed,
            "opaque": _b64(np.asarray(build.mesh.opaque, dtype="<u4")), "transparent": _b64(np.asarray(build.mesh.transparent, dtype="<u4")),
            "nOpaque": len(build.mesh.opaque), "nTransparent": len(build.mesh.transparent),
            "steps": steps, "frameDone": frame_done, "apex": round(float(build.apex), 3),
            "radius": round(float(build.radius), 3), "name": build.name}


def _rgb(c) -> str:
    c = tuple(int(x) for x in (c or (255, 247, 232))[:3])
    return "#%02x%02x%02x" % c


def capture(lesson, stage: str, index: int, builds: dict) -> dict:
    """One scene, sampled through its chapter: what it drew at each point, and how to frame it."""
    painter = lesson.scenes[stage]
    samples, pts = [], []
    from .render_kit import TriangleBatch
    statics: dict = {}
    for p in SAMPLES:
        app = _Recorder(lesson, index)
        opaque, transparent = TriangleBatch(), TriangleBatch()
        painter(app, opaque, transparent, p)
        for key, batch in app.static.items():
            if key not in statics:
                statics[key] = _put(builds, _tri(batch.vertices))
        tris = [_put(builds, _tri(opaque.vertices)), _put(builds, _tri(transparent.vertices))]
        if abs(p - 0.5) < 1e-9:
            for b in (opaque, transparent):
                if b.vertices:
                    q = np.asarray(b.vertices, dtype=np.float32).reshape(-1, 10)[::7, :3]
                    pts.append(q)
        draws = []
        for d in app.creator_draws:
            if d.build.key == "environment":
                continue                       # the web world is the ground
            k = _key(d.build)
            if k not in builds:
                builds[k] = mesh(d.build)
            draws.append({"k": k, "at": [round(float(x), 3) for x in d.offset], "yaw": round(float(d.yaw or 0.0), 2),
                          "s": round(float(d.scale), 3),
                          "lim": list(d.limits) if d.limits else None,
                          "cut": None if d.cut_z is None else round(float(d.cut_z), 3)})
            if abs(p - 0.5) < 1e-9 and not d.is_backdrop:
                q = d.points()
                if len(q):
                    pts.append(q)
        labels = [{"at": [round(float(x), 3) for x in np.asarray(l.point).ravel()[:3]],
                   "text": str(l.text), "color": _rgb(l.color)} for l in app.world_labels]
        samples.append({"p": p, "draws": draws, "labels": labels, "tris": tris})
    if pts:
        allp = np.concatenate(pts)
        lo, hi = allp.min(0), allp.max(0)
    else:
        lo, hi = np.array([-4.0, -4.0, 0.0]), np.array([4.0, 4.0, 3.0])
    centre = (lo + hi) / 2
    half = float(max(hi[0] - lo[0], hi[1] - lo[1]) / 2)
    return {"samples": samples, "statics": [k for k in statics.values() if k],
            "frame": {"target": [round(float(centre[0]), 3), round(float(centre[1]), 3), round(float(max(0.8, centre[2] * 0.8)), 3)],
                      "half": round(max(2.5, half) + 0.8, 3), "halfH": round(float(hi[2] - lo[2]) / 2 + 0.6, 3)}}


def stage(lesson, *, world: str = "field") -> dict:
    """The web stage data for a lesson whose scenes are Creator buildings."""
    builds: dict = {}
    looks: dict = {}
    for i, ch in enumerate(lesson.chapters):
        if ch.stage in looks or ch.stage not in lesson.scenes:
            continue
        looks[ch.stage] = capture(lesson, ch.stage, i, builds)
    return {"module": "/static/stage_port.js", "world": world, "builds": builds, "looks": looks}


def equations(lesson) -> dict[str, list[str]]:
    return {c.slug: list(c.equations) for c in lesson.chapters if c.equations}


del math
