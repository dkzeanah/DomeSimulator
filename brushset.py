"""The brush set: every drawable thing the films are made of, catalogued, stored and shown.

The films are painted with a growing set of brushes -- characters and their actions, processes
(a saw ripping, cloth wetting, rain, a chart building), camera moves, stage looks on the web
engine, and hundreds of scene painters on the moderngl engine, plus poses, icons and moods. This
module finds them all *in the code* (so the list cannot drift from what exists), stores them in a
database, and writes what a person and a model need to plan the next film:

* ``brushset/brushes.sqlite`` -- the database (schema below; one row per element);
* ``brushset/BRUSHES.md`` -- one line per element (id, kind, file:line, what it is): the cheap way
  for a new session to know the line-up before writing a film;
* ``brushset/brushes.js`` + ``brushset/viewer.html`` -- a standalone viewer (open the file;
  no server): filter, search, read the code, see the thumbnail, jump into the reel;
* the **reel** (``py -3.12 -m brushset reel``): every element for ten frames at 30 fps, swept
  from start to finish so its motion reads at a glance -- a video to scan, not to watch.

    py -3.12 -m brushset                 # scan the code, write the database, the list and the viewer
    py -3.12 -m brushset list [kind]     # the line-up as text (kinds: see KINDS)
    py -3.12 -m brushset reel            # render the scan reel into a new numbered deliverable
    py -3.12 -m brushset view            # open the viewer (served, so the reel can seek)

Schema (brushes.sqlite):

    element(id PRIMARY KEY, kind, engine, family, name, file, line, symbol, summary,
            animates, params JSON, code, used_by JSON, reel_index, reel_start_s, reel_frames,
            thumb, scanned)
    meta(key PRIMARY KEY, value)          -- scanned_at, reel, reel_fps, counts
"""

from __future__ import annotations

import inspect
import json
import re
import sqlite3
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "brushset"
DB = OUT / "brushes.sqlite"
STATIC = ROOT / "sketch_claude" / "static"
FPS = 30
FRAMES = 10

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

KINDS = {
    "character": "a cast member (web engine): look, height, colours, voice",
    "action": "something a character does on camera (web engine cast)",
    "process": "something that happens in the world (web engine motion.js)",
    "camera": "a camera move (web engine cine.js shot library)",
    "look": "a whole stage look a web lesson chapter draws",
    "set": "an episode set piece (web engine set.js)",
    "scene": "a moderngl scene painter: what one lesson chapter draws",
    "pose": "a pose of the moderngl articulated figure (figure.py)",
    "icon": "a pictogram the moderngl films draw beside a number (icons.py)",
    "mood": "a register of the project's mascot (mascot.py)",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS element (
  id TEXT PRIMARY KEY, kind TEXT, engine TEXT, family TEXT, name TEXT, file TEXT, line INTEGER,
  symbol TEXT, summary TEXT, animates TEXT, params TEXT, code TEXT, used_by TEXT,
  reel_index INTEGER, reel_start_s REAL, reel_frames INTEGER, thumb TEXT, scanned TEXT);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE INDEX IF NOT EXISTS element_kind ON element(kind);
"""


def _rel(path) -> str:
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except Exception:
        return str(path)


def _lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines()


def _block(lines: list[str], start: int, limit: int = 40) -> str:
    """Source from a line until its indentation closes (or ``limit`` lines)."""
    first = lines[start]
    indent = len(first) - len(first.lstrip())
    out = [first]
    for ln in lines[start + 1:start + limit]:
        if ln.strip() and len(ln) - len(ln.lstrip()) <= indent and not ln.lstrip().startswith((")", "}", "]")):
            break
        out.append(ln)
    return "\n".join(out)


def el(kind, engine, family, name, file, line, symbol, summary, animates, params=None, code="", used_by=None):
    return {"id": f"{engine}.{kind}.{family}.{name}" if family else f"{engine}.{kind}.{name}", "kind": kind,
            "engine": engine, "family": family, "name": name, "file": _rel(file), "line": line, "symbol": symbol,
            "summary": summary.strip(), "animates": animates, "params": params or {}, "code": code,
            "used_by": used_by or []}


# ----------------------------------------------------------------------
# The web engine, read from its JavaScript
# ----------------------------------------------------------------------

def web_characters() -> list[dict]:
    f = STATIC / "cast.js"
    L = _lines(f)
    out = []
    for i, ln in enumerate(L):
        m = re.match(r"\s*(\w+):\s*\{\s*name:\s*\"([^\"]+)\",\s*role:\s*\"([^\"]+)\"", ln)
        if m:
            body = ln + (" " + L[i + 1].strip() if i + 1 < len(L) else "") + (" " + L[i + 2].strip() if i + 2 < len(L) and "}" not in ln + L[i + 1] else "")
            params = dict(re.findall(r"(\w+):\s*\"?([#\w.+%-]+)\"?", body))
            out.append(el("character", "web", "cast", m.group(1), f, i + 1, f"CAST.{m.group(1)}",
                          f"{m.group(2)}: {m.group(3)}", "idle breathing, talk, walk, and every cast action",
                          {k: params[k] for k in ("height", "shirt", "pants", "hairStyle", "voice") if k in params}, body))
    return out


def web_actions() -> list[dict]:
    f = STATIC / "cast.js"
    L = _lines(f)
    out = []
    for i, ln in enumerate(L):
        for m in re.finditer(r'case "([a-z_]+)":', ln):
            code = ln.strip() if "break" in ln else _block(L, i, 6)
            periodic = re.findall(r"Math\.sin\(t \* ([\d.]+)\)", code + " ")
            out.append(el("action", "web", "cast", m.group(1), f, i + 1, f"Character.update case {m.group(1)!r}",
                          f"a character's '{m.group(1)}' pose", ("periodic: sin(t x " + ", ".join(periodic) + ")") if periodic
                          else "eases into the pose and holds", {"joints": sorted(set(re.findall(r"P\.(\w+)", code)))}, code))
    for extra, what in (("walk", "the walk cycle: legs and arms swing with distance travelled"),
                        ("idle", "breathing, a slow sway")):
        out.append(el("action", "web", "cast", extra, f, 1, f"Character.update ({extra})", what, "cycle", {}, ""))
    return out


def web_processes() -> list[dict]:
    f = STATIC / "motion.js"
    L = _lines(f)
    text = "\n".join(L)
    block = re.search(r"export const PROCESSES\s*=\s*\{(.*?)\n\};", text, re.S).group(1)
    out = []
    for m in re.finditer(r'^\s*([a-z_]+):\s*"([^"]*)"', block, re.M):
        name = m.group(1)
        # a process is a class named for it (rip -> Rip) or, failing that, a function (drop_in -> dropIn)
        camel = re.sub(r"_([a-z])", lambda x: x.group(1).upper(), name)
        cap = camel[:1].upper() + camel[1:]
        cls = cap if any(re.search(rf"export class {cap}\b", ln) for ln in L) else None
        fn = None if cls else camel
        pat = rf"export class {cls}\b" if cls else rf"export function {fn}\b"
        line = next((i for i, ln in enumerate(L) if re.search(pat, ln)), 0)
        code = _block(L, line, 60)
        ctor = re.search(r"constructor\(T, \{([^}]*)\}", code)
        opts = re.sub(r"\[[^\]]*\]", "", ctor.group(1)) if ctor else ""     # drop bracketed defaults
        params = {"options": [p.split("=")[0].strip() for p in opts.split(",") if p.strip()]} if ctor else {}
        pose = re.search(r"\n\s*pose\(([^)]*)\)", code)
        if pose:
            params["pose"] = pose.group(1)
        out.append(el("process", "web", "motion", name, f, line + 1, cls or fn, m.group(2),
                      "a pure function of (p, t): " + (pose.group(1) if pose else "its arguments"), params, code))
    return out


def web_cameras() -> list[dict]:
    f = STATIC / "cine.js"
    L = _lines(f)
    start = next(i for i, ln in enumerate(L) if "export function makeShots" in ln)
    out = []
    for i in range(start, len(L)):
        m = re.match(r"\s{4}(\w+)\(\{([^}]*)\}\)\s*\{", L[i])
        if m:
            comment = L[i + 1].strip().lstrip("/ ").strip() if L[i + 1].strip().startswith("//") else ""
            out.append(el("camera", "web", "cine", m.group(1), f, i + 1, f"makeShots().{m.group(1)}",
                          comment or f"the {m.group(1)} shot", "camera position and aim as a function of t in [0, 1]",
                          {"options": [p.strip() for p in m.group(2).split(",")]}, _block(L, i, 14)))
    mf = STATIC / "motion.js"
    ML = _lines(mf)
    i = next(i for i, ln in enumerate(ML) if "export function cameraMove" in ln)
    for word in re.findall(r"^\s{4}(\w+): \(\) =>", "\n".join(ML[i:i + 30]), re.M):
        out.append(el("camera", "web", "charter", word, mf, i + 1, f"cameraMove('{word}')",
                      f"the film charter's camera word '{word}' (a chapter's motion.camera)",
                      "pure function of the chapter's progress", {}, ""))
    return out


def web_looks() -> list[dict]:
    out = []
    for fname, family in (("stage_thousand.js", "thousand"), ("lessonstage.js", "lessonstage")):
        f = STATIC / fname
        L = _lines(f)
        for i, ln in enumerate(L):
            m = re.match(r"\s{2}build_(\w+)\(g\)", ln)
            if m:
                code = _block(L, i, 70)
                uses = sorted(set(re.findall(r"new (Rip|Spray|Rain|Pie|Flow|Band|Actor)\b", code))
                | set(re.findall(r"\b(dropIn|flip|glow)\(", code)))
                acts = sorted(set(re.findall(r'action: (?:[^"]*?)"(\w+)"', code)))
                out.append(el("look", "web", family, m.group(1), f, i + 1, f"Stage.build_{m.group(1)}",
                              f"the '{m.group(1)}' look ({family})", "posed by (p, t): " + (", ".join(uses) or "static geometry"),
                              {"processes": uses, "actions": acts}, code))
    return out


def web_set() -> list[dict]:
    f = STATIC / "set.js"
    L = _lines(f)
    out = []
    for i, ln in enumerate(L):
        m = re.match(r"\s{2}([a-z]\w*)\(([^)]*)\)\s*\{", ln)
        if m and m.group(1) not in ("constructor", "mat", "box", "update", "reset"):
            out.append(el("set", "web", "episode", m.group(1), f, i + 1, f"EpisodeSet.{m.group(1)}",
                          f"episode set piece '{m.group(1)}'", "driven by the episode engine", {"args": m.group(2)}, _block(L, i, 20)))
    return out


# ----------------------------------------------------------------------
# The moderngl engine, read from the live registry
# ----------------------------------------------------------------------

def gl_scenes() -> list[dict]:
    from two_v_demo.lesson_registry import LESSONS
    seen: dict[str, dict] = {}
    for key, lesson in LESSONS.items():
        if key.startswith("teaser_") or (key.startswith("cabin_") and key[6:] in LESSONS) or lesson.engine == "web":
            continue
        for chapter in lesson.chapters:
            fn = (lesson.scenes or {}).get(chapter.stage)
            if fn is None:
                continue
            try:
                src, line = inspect.getsourcefile(fn), inspect.getsourcelines(fn)[1]
            except (TypeError, OSError):
                src, line = "?", 0
            ident = f"{_rel(src)}:{line}:{getattr(fn, '__qualname__', '?')}"
            if ident in seen:
                seen[ident]["used_by"].append(f"{key}/{chapter.slug}")
                continue
            try:
                code = "".join(inspect.getsourcelines(fn)[0][:40])
            except (TypeError, OSError):
                code = ""
            doc = (inspect.getdoc(fn) or "").split("\n")[0]
            reads_p = bool(re.search(r"\bp\b|progress", code))
            e = el("scene", "moderngl", key, chapter.stage, src, line, getattr(fn, "__qualname__", "?"),
                   doc or f"{lesson.title}: {chapter.title}",
                   "draws with the chapter's progress p" if reads_p else "a still picture (ignores progress)",
                   {"lesson": key, "chapter": chapter.slug, "seconds": round(float(chapter.duration), 1)}, code,
                   [f"{key}/{chapter.slug}"])
            e["_render"] = {"lesson": key, "chapter": chapter.slug}
            seen[ident] = e
    return list(seen.values())


def gl_small() -> list[dict]:
    out = []
    from two_v_demo import figure, icons, mascot
    f = Path(inspect.getsourcefile(figure))
    L = _lines(f)
    for name, pose in figure.POSES.items():
        line = next((i for i, ln in enumerate(L) if f'"{name}": Pose(' in ln), 0)
        out.append(el("pose", "moderngl", "figure", name, f, line + 1, f"figure.POSES[{name!r}]", f"the figure's '{name}' pose",
                      "blended with Pose.blend; walk_pose cycles stride/stride_pass",
                      {k: v for k, v in vars(pose).items() if v}, _block(L, line, 8)))
    f = Path(inspect.getsourcefile(icons))
    L = _lines(f)
    for key, icon in icons.ICONS.items():
        line = next((i for i, ln in enumerate(L) if f'"{key}"' in ln), 0)
        out.append(el("icon", "moderngl", "icons", key, f, line + 1, f"icons.ICONS[{key!r}]",
                      getattr(icon, "label", "") or getattr(icon, "describe", "") or key, "drawn beside a callout figure",
                      {}, L[line].strip() if L else ""))
    f = Path(inspect.getsourcefile(mascot))
    L = _lines(f)
    for key, mood in mascot.MOODS.items():
        line = next((i for i, ln in enumerate(L) if f'"{key}"' in ln), 0)
        out.append(el("mood", "moderngl", "mascot", key, f, line + 1, f"mascot.MOODS[{key!r}]", f"the mascot in its '{key}' register",
                      "colour, expression and how much it moves", {}, L[line].strip() if L else ""))
    return out


# ----------------------------------------------------------------------
# The database and what it writes
# ----------------------------------------------------------------------

def scan(include_gl: bool = True, log=print) -> list[dict]:
    t0 = time.time()
    items = web_characters() + web_actions() + web_processes() + web_cameras() + web_looks() + web_set()
    log(f"web engine: {len(items)} elements")
    if include_gl:
        gl = gl_scenes() + gl_small()
        log(f"moderngl engine: {len(gl)} elements")
        items += gl
    seen = set()
    unique = []
    for e in items:
        if e["id"] in seen:
            e["id"] += f"@{e['line']}"
        seen.add(e["id"])
        unique.append(e)
    log(f"scanned {len(unique)} elements in {time.time() - t0:.0f} s")
    return unique


def store(items: list[dict], reel: dict | None = None) -> None:
    OUT.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    con.executescript(SCHEMA)
    old = {r[0]: r[1:] for r in con.execute("SELECT id, reel_index, reel_start_s, reel_frames, thumb FROM element")}
    con.execute("DELETE FROM element")
    now = time.strftime("%Y-%m-%dT%H:%M:%S")
    for e in items:
        ri = (reel or {}).get(e["id"]) or (dict(zip(("reel_index", "reel_start_s", "reel_frames", "thumb"), old[e["id"]]))
                                            if e["id"] in old else {})
        con.execute("INSERT INTO element VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
            e["id"], e["kind"], e["engine"], e["family"], e["name"], e["file"], e["line"], e["symbol"], e["summary"],
            e["animates"], json.dumps(e["params"]), e["code"], json.dumps(e["used_by"]),
            ri.get("reel_index"), ri.get("reel_start_s"), ri.get("reel_frames"), ri.get("thumb"), now))
    counts = {}
    for e in items:
        counts[e["kind"]] = counts.get(e["kind"], 0) + 1
    for k, v in {"scanned_at": now, "counts": json.dumps(counts), "kinds": json.dumps(KINDS)}.items():
        con.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (k, v))
    con.commit()
    con.close()
    export()


def rows(kind: str | None = None) -> list[dict]:
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    q = "SELECT * FROM element" + (" WHERE kind = ?" if kind else "") + " ORDER BY kind, family, name"
    out = [dict(r) for r in con.execute(q, (kind,) if kind else ())]
    meta = {r["key"]: r["value"] for r in con.execute("SELECT * FROM meta")}
    con.close()
    for r in out:
        r["params"] = json.loads(r["params"] or "{}")
        r["used_by"] = json.loads(r["used_by"] or "[]")
    return out if kind is not None else out, meta


def export() -> None:
    """BRUSHES.md (one line each, for a model) and brushes.js (for the viewer)."""
    items, meta = rows()
    counts = json.loads(meta.get("counts", "{}"))
    md = ["# The brush set", "",
          f"Every drawable element the films are made from, scanned from the code {meta.get('scanned_at', '')}. "
          "Generated by `py -3.12 -m brushset` -- do not edit by hand. Open `brushset/viewer.html` to browse with "
          "code, parameters, thumbnails and the reel.", "",
          "Counts: " + ", ".join(f"{v} {k}" for k, v in sorted(counts.items())) + ".", ""]
    for kind, what in KINDS.items():
        sub = [r for r in items if r["kind"] == kind]
        if not sub:
            continue
        md += [f"## {kind} ({len(sub)}): {what}", ""]
        for r in sub:
            where = f"{r['file']}:{r['line']}"
            md.append(f"- `{r['id']}` {where} -- {r['summary'][:110]}")
        md.append("")
    (OUT / "BRUSHES.md").write_text("\n".join(md), encoding="utf-8")
    slim = [{k: r[k] for k in ("id", "kind", "engine", "family", "name", "file", "line", "symbol", "summary", "animates",
                                "params", "code", "used_by", "reel_index", "reel_start_s", "reel_frames", "thumb")}
            for r in items]
    (OUT / "brushes.js").write_text("window.BRUSHES = " + json.dumps({"meta": meta, "kinds": KINDS, "items": slim})
                                    + ";\n", encoding="utf-8")


def view(port: int = 8786, open_browser: bool = True) -> None:
    """Serve the repository so the viewer can play and seek the reel (the browser seeks a video only
    when the server answers byte ranges, which Python's plain http.server does not), and open it.
    Opening brushset/viewer.html straight from disk works too."""
    import os
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    class Ranged(SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=str(ROOT), **k)

        def log_message(self, *a):
            pass

        def send_head(self):
            rng = self.headers.get("Range")
            path = self.translate_path(self.path)
            if not rng or not os.path.isfile(path):
                return super().send_head()
            size = os.path.getsize(path)
            a, _, b = rng.replace("bytes=", "").partition("-")
            start = int(a) if a else max(0, size - int(b))
            end = min(size - 1, int(b)) if (a and b) else size - 1
            f = open(path, "rb")
            f.seek(start)
            self.send_response(206)
            self.send_header("Content-Type", self.guess_type(path))
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.send_header("Content-Length", str(end - start + 1))
            self.end_headers()
            self._left = end - start + 1
            return f

        def copyfile(self, source, outputfile):
            left = getattr(self, "_left", None)
            if left is None:
                return super().copyfile(source, outputfile)
            while left > 0:
                chunk = source.read(min(65536, left))
                if not chunk:
                    break
                outputfile.write(chunk)
                left -= len(chunk)

        def end_headers(self):
            if not self.headers.get("Range"):
                self.send_header("Accept-Ranges", "bytes")
            super().end_headers()

    server = ThreadingHTTPServer(("127.0.0.1", port), Ranged)
    url = f"http://127.0.0.1:{port}/brushset/viewer.html"
    print(f"the brush set at {url}  (Ctrl+C to stop)", flush=True)
    if open_browser:
        import webbrowser
        webbrowser.open(url)
    server.serve_forever()


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "view":
        view(open_browser="--no-browser" not in args)
        return 0
    if args and args[0] == "list":
        items, _meta = rows(args[1] if len(args) > 1 else None)
        for r in items:
            print(f"{r['id']:60s} {r['file']}:{r['line']}  {r['summary'][:80]}")
        return 0
    if args and args[0] == "reel":
        import brushreel
        return brushreel.main(args[1:])
    items = scan(include_gl="--web-only" not in args)
    store(items)
    print(f"wrote {_rel(DB)}, {_rel(OUT / 'BRUSHES.md')}, {_rel(OUT / 'brushes.js')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
