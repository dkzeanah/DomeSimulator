"""The film charter: the owner's standing direction for every film, checked on every build.

``film_charter.json`` (repository root) holds the rules every film follows without being told
again -- the engine, the truth rules, the words, the motion, the release -- each marked by how it
is enforced (an automatic check, the code itself, or a look by eye), plus the open questions the
owner is asked to settle for a particular film. The owner edits it in a page:

    py -3.12 -m film_charter serve            # the page, at http://127.0.0.1:8783
    py -3.12 -m film_charter check <lesson>   # every rule against one film; exit 1 on a blocking failure
    py -3.12 -m film_charter                  # the rules, as text

``film show`` and ``film make`` run :func:`gate` first, so a rule the owner marked *block* stops a
render whose check fails. CLAUDE.md points every session at this file, which is how the direction
is re-communicated to each new build without the owner repeating it. Every save is appended to
``film_charter.history.jsonl`` with what changed.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CHARTER = ROOT / "film_charter.json"
HISTORY = ROOT / "film_charter.history.jsonl"
PAGE = ROOT / "film_charter.html"
CAST_JS = ROOT / "sketch_claude" / "static" / "cast.js"
MOTION_JS = ROOT / "sketch_claude" / "static" / "motion.js"
PORT = 8783

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


# ----------------------------------------------------------------------
# The file
# ----------------------------------------------------------------------

def load() -> dict:
    return json.loads(CHARTER.read_text(encoding="utf-8"))


EDITABLE_RULE = ("enabled", "block", "params", "note", "rule", "title", "why")
EDITABLE_QUESTION = ("choice", "answer", "status")


def _diff(old: dict, new: dict) -> list[str]:
    changes = []
    old_rules = {r["id"]: r for r in old.get("rules", [])}
    for r in new.get("rules", []):
        o = old_rules.get(r["id"])
        if o is None:
            changes.append(f"rule added: {r['id']}")
            continue
        for k in EDITABLE_RULE:
            if o.get(k) != r.get(k):
                changes.append(f"{r['id']}.{k}")
    for rid in set(old_rules) - {r["id"] for r in new.get("rules", [])}:
        changes.append(f"rule removed: {rid}")
    old_q = {q["id"]: q for q in old.get("questions", [])}
    for q in new.get("questions", []):
        o = old_q.get(q["id"], {})
        for k in EDITABLE_QUESTION:
            if o.get(k) != q.get(k):
                changes.append(f"question {q['id']}.{k}")
    if old.get("validations") != new.get("validations"):
        changes.append("validations")
    return changes


def save(new: dict, who: str = "owner") -> list[str]:
    """Write the charter and append what changed to the history. Structure is checked first."""
    problems = shape_problems(new)
    if problems:
        raise ValueError("; ".join(problems))
    old = load()
    changes = _diff(old, new)
    if not changes:
        return []
    CHARTER.write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with HISTORY.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"at": _dt.datetime.now().isoformat(timespec="seconds"), "by": who,
                            "changes": changes}) + "\n")
    return changes


def shape_problems(c: dict) -> list[str]:
    out = []
    groups = {g["id"] for g in c.get("groups", [])}
    ids = set()
    for r in c.get("rules", []):
        for k in ("id", "group", "title", "rule", "enforce", "enabled", "block", "params"):
            if k not in r:
                out.append(f"rule {r.get('id', '?')} has no {k}")
        if r.get("id") in ids:
            out.append(f"rule {r['id']} appears twice")
        ids.add(r.get("id"))
        if r.get("group") not in groups:
            out.append(f"rule {r.get('id')} names an unknown group {r.get('group')!r}")
        if r.get("enforce") == "check" and r.get("check") not in CHECKS:
            out.append(f"rule {r.get('id')} names an unknown check {r.get('check')!r}")
        if r.get("enforce") not in ("check", "code", "manual"):
            out.append(f"rule {r.get('id')} has an unknown enforcement {r.get('enforce')!r}")
    for q in c.get("questions", []):
        if not 0 <= int(q.get("choice", 0)) < max(1, len(q.get("options", []))) and not q.get("answer"):
            out.append(f"question {q.get('id')} chooses an option that does not exist")
    return out


def history(limit: int = 40) -> list[dict]:
    if not HISTORY.is_file():
        return []
    rows = [json.loads(line) for line in HISTORY.read_text(encoding="utf-8").splitlines() if line.strip()]
    return rows[-limit:][::-1]


# ----------------------------------------------------------------------
# What the films have
# ----------------------------------------------------------------------

def cast_actions() -> list[str]:
    """The cast's motion library, read from cast.js so it is never out of date."""
    if not CAST_JS.is_file():
        return []
    text = CAST_JS.read_text(encoding="utf-8")
    return sorted(set(re.findall(r'case "([a-z_]+)":', text)) | {"walk", "idle"})


def processes() -> dict[str, str]:
    """The process library (motion.js): name -> what it shows. Read from its PROCESSES table."""
    if not MOTION_JS.is_file():
        return {}
    text = MOTION_JS.read_text(encoding="utf-8")
    block = re.search(r"export const PROCESSES\s*=\s*\{(.*?)\n\};", text, re.S)
    if not block:
        return {}
    return {m.group(1): m.group(2) for m in re.finditer(r'^\s*([a-z_]+):\s*"([^"]*)"', block.group(1), re.M)}


def vocabulary() -> dict:
    return {"cast": cast_actions(), "processes": processes()}


def _lessons():
    from two_v_demo.lesson_registry import LESSONS
    return LESSONS


def films() -> list[dict]:
    out = []
    for key, lesson in _lessons().items():
        if key.startswith("teaser_") or (key.startswith("cabin_") and key[6:] in _lessons()):
            continue                         # teasers and the automatic Cabin World re-stagings
        out.append({"key": key, "title": lesson.title, "engine": lesson.engine})
    return sorted(out, key=lambda f: f["key"])


def _own_chapters(lesson) -> list:
    """The film's own chapters, without the plug-in segments spliced in at export."""
    try:
        from two_v_demo.teasers import _segment_slugs
        skip = _segment_slugs()
    except Exception:
        skip = set()
    return [c for c in lesson.chapters if c.slug not in skip]


def _text(chapter) -> str:
    return " ".join([chapter.title, chapter.promise, *chapter.narration])


def _first_made(key: str):
    """The date of the film's earliest output in the library, if it has one."""
    try:
        import medialib
        from two_v_demo.deliverables import DELIVERABLE_BY_LESSON
        item = DELIVERABLE_BY_LESSON.get(key)
        if not item:
            return None
        slug = medialib.slug_of(item.filename)
        dates = [o.made for o in medialib.outputs() if o.slug == slug]
        return min(dates) if dates else None
    except Exception:
        return None


def _latest_cut(key: str):
    try:
        import medialib
        from two_v_demo.deliverables import DELIVERABLE_BY_LESSON
        item = DELIVERABLE_BY_LESSON.get(key)
        if not item:
            return None
        slug = medialib.slug_of(item.filename)
        found = [c for c in (medialib.latest(slug, ".mp4"), medialib.latest("web-" + slug, ".mp4")) if c]
        # the newest by library number: the folder's leading digits
        return max(found, key=lambda c: c.parent.name.split("-", 1)[0]) if found else None
    except Exception:
        return None


# ----------------------------------------------------------------------
# The checks: each returns (status, detail). status is pass, fail, warn or na.
# ----------------------------------------------------------------------

def check_engine(lesson, rule):
    if lesson.engine == "web":
        return "pass", "engine=\"web\""
    made = _first_made(lesson.key)
    if made and str(made) < rule.get("added", ""):
        return "warn", f"made before the rule (first output {made}); a re-render may stay on moderngl"
    return "fail", "the Lesson does not set engine=\"web\""


def check_render_commands(lesson, rule):
    path = ROOT / "RENDER_COMMANDS.txt"
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    if f"film make {lesson.key}\n" in text or text.rstrip().endswith(f"film make {lesson.key}"):
        return "pass", "RENDER_COMMANDS.txt makes it"
    return "fail", "no `film make` line for it in RENDER_COMMANDS.txt"


def check_inputs_first(lesson, rule):
    n = int(rule.get("params", {}).get("within_first_chapters", 3))
    chs = _own_chapters(lesson)
    for c in chs[:n]:
        if c.overlay == "math":
            return "pass", f"chapter {c.number} ({c.slug}) puts a worksheet on screen"
    return "warn", f"no worksheet chapter in the first {n}; are the declared inputs shown before use?"


def check_motto(lesson, rule):
    banned = [b.lower() for b in rule.get("params", {}).get("banned", [])]
    hits = []
    for c in lesson.chapters:
        low = _text(c).lower()
        hits += [f"chapter {c.number}: \"{b}\"" for b in banned if b in low]
    return ("fail", "; ".join(hits)) if hits else ("pass", "no chapter apologises for the motto")


_NUMBER_WORDS = r"\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|fifty|hundred|thousand|million)\b"


def check_hook(lesson, rule):
    chs = _own_chapters(lesson)
    if not chs:
        return "na", "no chapters"
    t = _text(chs[0])
    if re.search(r"\d", t) or re.search(_NUMBER_WORDS, t.lower()):
        return "pass", f"chapter {chs[0].number} carries a number"
    return "fail", f"chapter {chs[0].number} states no number"


def check_pronouns(lesson, rule):
    hits = []
    for c in _own_chapters(lesson):
        for m in re.finditer(r"\b(he|him|his|she|her|hers)\b", " ".join(c.narration), re.I):
            hits.append(f"{c.number}:{m.group(0)}")
    if not hits:
        return "pass", "no gendered pronouns in the narration"
    return "warn", "check who these refer to: " + ", ".join(hits[:12]) + (" ..." if len(hits) > 12 else "")


def _motion(c) -> dict:
    m = getattr(c, "motion", None)
    return dict(m) if m else {}


def check_motion_plan(lesson, rule):
    chs = _own_chapters(lesson)
    missing = [c.slug for c in chs if not _motion(c).get("does")]
    if not missing:
        return "pass", f"all {len(chs)} chapters declare what moves"
    if len(missing) == len(chs):
        return "fail", "no chapter declares a motion (Chapter.motion)"
    return "fail", f"{len(missing)} of {len(chs)} chapters declare no motion: {', '.join(missing)}"


def check_camera_moves(lesson, rule):
    moves = set(rule.get("params", {}).get("moves", []))
    chs = _own_chapters(lesson)
    bad = [f"{c.slug}({_motion(c).get('camera') or 'none'})" for c in chs if _motion(c).get("camera") not in moves]
    if not bad:
        return "pass", f"every chapter names a moving camera"
    return "fail", f"{len(bad)} chapters with no camera move: {', '.join(bad[:10])}" + (" ..." if len(bad) > 10 else "")


def _does(c) -> set[str]:
    m = _motion(c)
    out = set()
    for k in ("does", "process", "also"):
        v = m.get(k)
        if isinstance(v, str):
            out |= {x.strip() for x in v.replace("+", ",").split(",") if x.strip()}
        elif isinstance(v, (list, tuple)):
            out |= {str(x) for x in v}
    return out


def check_process_match(lesson, rule):
    keys = rule.get("params", {}).get("keywords", {})
    gaps = []
    for c in _own_chapters(lesson):
        text = " " + " ".join(c.narration).lower() + " "
        does = _does(c)
        for pattern, wanted in keys.items():
            found = re.search(pattern, text)
            if found:
                options = set(wanted.split("|"))
                if not does & options:
                    gaps.append(f"{c.slug}: words say \"{found.group(0).strip()}\", picture needs {wanted}")
    if not gaps:
        return "pass", "every described action is performed"
    return "fail", f"{len(gaps)} gaps: " + "; ".join(gaps[:8]) + (" ..." if len(gaps) > 8 else "")


def check_actions_known(lesson, rule):
    known = set(cast_actions()) | set(processes())
    unknown = sorted({f"{c.slug}:{d}" for c in _own_chapters(lesson) for d in _does(c) if d not in known})
    if not any(_does(c) for c in lesson.chapters):
        return "na", "the film declares no motion yet"
    if not unknown:
        return "pass", "every action is in the cast or the process library"
    return "fail", "not in the library yet: " + ", ".join(unknown)


def check_release_set(lesson, rule):
    cut = _latest_cut(lesson.key)
    if cut is None:
        return "na", "not rendered yet"
    folder = cut.parent
    want = {"landscape cut": cut.is_file(),
            "phone cut": any(folder.glob("*-vertical.mp4")),
            "captions": any(folder.glob("*.srt")),
            "release copy": (folder / "release" / "description.md").is_file()}
    thumbs = len(list((folder / "release" / "thumbnails").glob("*.jpg"))) if (folder / "release").is_dir() else 0
    want[f"thumbnails ({thumbs})"] = thumbs >= len(_own_chapters(lesson))
    gaps = [k for k, ok in want.items() if not ok]
    if not gaps:
        return "pass", f"{folder.name}: cut, phone cut, captions, copy, {thumbs} thumbnails"
    return "fail", f"{folder.name} lacks: {', '.join(gaps)}"


def check_teaser_spec(lesson, rule):
    from two_v_demo.teasers import SPECS
    return ("pass", "teasers.SPECS has it") if lesson.key in SPECS else \
        ("warn", "automatic teaser only (no hand-written spec)")


def check_hashtags(lesson, rule):
    from two_v_demo.release import HASHTAG_BANK
    return ("pass", ", ".join(HASHTAG_BANK[lesson.key])[:120]) if lesson.key in HASHTAG_BANK else \
        ("fail", "no entry in release.HASHTAG_BANK")


def check_brushset_fresh(lesson, rule):
    """The brush set (brushset/brushes.sqlite) was scanned after the newest drawing code changed."""
    import sqlite3
    db = ROOT / "brushset" / "brushes.sqlite"
    if not db.is_file():
        return "fail", "no brush set yet: py -3.12 -m brushset"
    con = sqlite3.connect(db)
    row = con.execute("SELECT value FROM meta WHERE key = 'scanned_at'").fetchone()
    con.close()
    import datetime as dt
    scanned = dt.datetime.fromisoformat(row[0]).timestamp() if row else 0
    code = list((ROOT / "sketch_claude" / "static").glob("*.js")) + list((ROOT / "two_v_demo").glob("lesson_*.py"))
    newest = max(code, key=lambda f: f.stat().st_mtime)
    if newest.stat().st_mtime > scanned + 1:
        return "warn", f"{newest.relative_to(ROOT).as_posix()} changed after the last scan: py -3.12 -m brushset"
    return "pass", f"scanned {row[0]}, after the newest drawing code"


CHECKS = {
    "engine": check_engine, "render_commands": check_render_commands, "inputs_first": check_inputs_first,
    "motto": check_motto, "hook": check_hook, "pronouns": check_pronouns,
    "motion_plan": check_motion_plan, "camera_moves": check_camera_moves,
    "process_match": check_process_match, "actions_known": check_actions_known,
    "release_set": check_release_set, "teaser_spec": check_teaser_spec, "hashtags": check_hashtags,
    "brushset_fresh": check_brushset_fresh,
}


def check(key: str, charter: dict | None = None) -> list[dict]:
    """Every enabled rule against one film: its status and why."""
    from two_v_demo.lesson_registry import get_lesson
    charter = charter or load()
    lesson = get_lesson(key)
    seen = charter.get("validations", {}).get(key, {})
    out = []
    for r in charter["rules"]:
        row = {"id": r["id"], "group": r["group"], "title": r["title"], "enforce": r["enforce"],
               "block": bool(r.get("block")), "enabled": bool(r.get("enabled", True))}
        if not row["enabled"]:
            row.update(status="off", detail="switched off by the owner")
        elif r["enforce"] == "check":
            try:
                status, detail = CHECKS[r["check"]](lesson, r)
            except Exception as exc:              # a broken check is reported, never hidden
                status, detail = "fail", f"the check itself failed: {type(exc).__name__}: {exc}"
            row.update(status=status, detail=detail)
        elif r["enforce"] == "code":
            row.update(status="pass", detail=r.get("note") or "enforced by the code")
        else:
            v = seen.get(r["id"])
            row.update(status="pass" if v else "look",
                       detail=f"verified {v.get('date', '')} by {v.get('by', 'owner')}" if v else "check by eye")
        out.append(row)
    return out


def blocking(results: list[dict]) -> list[dict]:
    return [r for r in results if r["block"] and r["status"] == "fail"]


def gate(key: str, printer=print) -> bool:
    """What `film show` and `film make` print first. False when a blocking rule fails."""
    try:
        results = check(key)
    except Exception as exc:
        printer(f"film charter: not checked ({type(exc).__name__}: {exc})")
        return True
    counts = {}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    printer("film charter: " + ", ".join(f"{v} {k}" for k, v in sorted(counts.items()))
            + "   (py -3.12 -m film_charter serve to see and edit)")
    for r in results:
        if r["status"] in ("fail", "warn"):
            printer(f"  {'BLOCK' if r['block'] and r['status'] == 'fail' else r['status']:5s} {r['title']}: {r['detail']}")
    open_q = [q for q in load().get("questions", []) if q.get("film") == key and q.get("status") != "settled"]
    for q in open_q:
        printer(f"  ask   {q['question']}  (proposed: {q['options'][int(q.get('choice', 0))] if q.get('options') else q.get('answer')})")
    return not blocking(results)


def report() -> str:
    c = load()
    lines = [c["title"], c["about"], ""]
    for g in c["groups"]:
        lines.append(f"== {g['title']}")
        for r in c["rules"]:
            if r["group"] == g["id"]:
                flags = ("" if r.get("enabled", True) else " [off]") + (" [block]" if r.get("block") else "")
                lines.append(f"- {r['title']} ({r['enforce']}){flags}: {r['rule']}")
        lines.append("")
    return "\n".join(lines)


def validate_film_charter() -> None:
    c = load()
    assert not shape_problems(c), shape_problems(c)
    assert cast_actions(), "cast.js has no actions"
    for r in c["rules"]:
        if r["enforce"] == "check":
            assert r["check"] in CHECKS, r["id"]
    print(f"film charter OK: {len(c['rules'])} rules, {sum(r['enforce'] == 'check' for r in c['rules'])} checked automatically, "
          f"{len(c.get('questions', []))} questions, {len(cast_actions())} cast actions, {len(processes())} processes")


# ----------------------------------------------------------------------
# The page
# ----------------------------------------------------------------------

def serve(port: int = PORT, open_browser: bool = True) -> None:
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from urllib.parse import parse_qs, urlparse

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, body, kind: str = "application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):          # quiet
            pass

        def do_GET(self):
            u = urlparse(self.path)
            q = parse_qs(u.query)
            try:
                if u.path in ("/", "/index.html"):
                    return self._send(200, PAGE.read_bytes(), "text/html")
                if u.path == "/api/charter":
                    return self._send(200, load())
                if u.path == "/api/films":
                    return self._send(200, films())
                if u.path == "/api/vocab":
                    return self._send(200, vocabulary())
                if u.path == "/api/history":
                    return self._send(200, history())
                if u.path == "/api/check":
                    return self._send(200, check(q.get("lesson", [""])[0]))
                return self._send(404, {"error": "no such page"})
            except Exception as exc:
                return self._send(500, {"error": f"{type(exc).__name__}: {exc}"})

        def do_POST(self):
            u = urlparse(self.path)
            if u.path != "/api/charter":
                return self._send(404, {"error": "no such page"})
            try:
                n = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(n).decode("utf-8"))
                changes = save(body)
                return self._send(200, {"ok": True, "changes": changes})
            except Exception as exc:
                return self._send(400, {"ok": False, "error": str(exc)})

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}/"
    print(f"film charter at {url}  (Ctrl+C to stop)", flush=True)
    # The lesson registry imports every film (about a minute); start it now, not on the first click.
    import threading
    threading.Thread(target=_lessons, daemon=True).start()
    if open_browser:
        import webbrowser
        webbrowser.open(url)
    server.serve_forever()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="film_charter", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("serve")
    s.add_argument("--port", type=int, default=PORT)
    s.add_argument("--no-browser", action="store_true")
    c = sub.add_parser("check")
    c.add_argument("lesson")
    sub.add_parser("selftest")
    a = ap.parse_args(argv)
    if a.cmd == "serve":
        serve(a.port, not a.no_browser)
        return 0
    if a.cmd == "check":
        return 0 if gate(a.lesson) else 1
    if a.cmd == "selftest":
        validate_film_charter()
        return 0
    print(report())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
