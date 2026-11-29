"""The brush reel: every element of the brush set for ten frames, one scan-through video.

    py -3.12 -m brushset reel            # (or py -3.12 brushreel.py) everything, into a new numbered deliverable
    py -3.12 brushreel.py --web-only     # just the web engine's elements
    py -3.12 brushreel.py --limit 5      # five moderngl scenes only
    py -3.12 brushreel.py --trial ...    # into tmp/brushreel/trial/, no library folder, database untouched
    py -3.12 brushreel.py --reuse-gl     # redraw the web half, reuse the last run's moderngl frames
    py -3.12 brushreel.py --no-outro     # the elements alone, no outro

Two halves, one video:

* **web** -- characters, cast actions, motion processes, camera moves and stage looks, drawn by
  ``sketch_claude/static/brushreel.js`` in a headless Chrome, frames saved through the Dome Sketch
  server (``/api/brushreel-frame``);
* **moderngl** -- every scene painter the scan found, drawn by the films' own renderer
  (``MasterclassApp.render_shots``), one worker process per lesson.

Each element gets ten frames at 30 fps -- a third of a second -- swept from the start of its motion
to the end, so a scan shows what moves and how. The reel runs in :data:`REEL_ORDER` -- whole looks
first, the small pieces (actions, camera moves, the cast) last -- and ends on the outro every film
ends on (:data:`two_v_demo.segments.OUTRO`, voiced in the house voice). Under it all is a fast bed
from :func:`two_v_demo.score.pop_bed`, one beat per element, a crash at every change of kind,
resolving into the outro. Every frame is labelled with the element's kind,
name, id and file:line. The video lands in a new numbered folder (``deliverables/NNNN-brush-reel``),
a thumbnail per element in ``brushset/thumbs/``, and each element's place in the reel is written
back to the brush-set database, so the viewer can jump to it.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import brushset as BS  # noqa: E402

WORK = ROOT / "tmp" / "brushreel"
W, H = 1280, 720

#: The reel's order by kind (the owner, 2026-11-28: the cast and the small pieces go last, just
#: before the outro). Kinds not named here go after the named ones, in scan order.
REEL_ORDER = ("look", "process", "set", "scene", "pose", "icon", "mood", "action", "camera", "character")


def in_reel_order(segments: list[dict], items_by_id: dict) -> list[dict]:
    rank = {k: i for i, k in enumerate(REEL_ORDER)}
    return sorted(segments, key=lambda s: rank.get(items_by_id[s["id"]]["kind"], len(REEL_ORDER)))


def gl_reuse(items: list[dict]) -> list[dict]:
    """The last run's moderngl frames, in the order they were drawn (the jobs files say which
    element each folder holds), for elements the scan still has."""
    have = {e["id"]: e for e in items}
    jobs = {}
    for jf in sorted((WORK / "gl").glob("jobs-*.json")):
        for _lesson, js in json.loads(jf.read_text(encoding="utf-8")).items():
            for j in js:
                jobs[j["out"]] = j["id"]
    out = []
    for folder in sorted(jobs):
        ff = Path(folder) / "frames.json"
        if jobs[folder] in have and ff.exists():
            out.append({"id": jobs[folder], "frames_files": json.loads(ff.read_text(encoding="utf-8")),
                        "element": have[jobs[folder]]})
    log(f"moderngl half: {len(out)} scenes reused from the last run")
    return out


def outro_worker(out_dir: str, seconds: str) -> int:
    """In its own process: the outro every film ends on, drawn by the films' renderer, its one
    chapter stretched over ``seconds`` (the voice and a breath after it) at the reel's frame rate."""
    from two_v_demo.app import MasterclassApp
    from two_v_demo.lessons import Lesson, chapter_start
    from two_v_demo.segments import OUTRO
    lesson = Lesson(key="brush_reel_outro", brand="DOMESIM", title=OUTRO.title, chapters=OUTRO.chapters,
                    scenes=dict(OUTRO.scenes), snapshot_prefix="outro")
    app = MasterclassApp(size=(W, H), fullscreen=False, hidden=True, lesson=lesson)
    # drawn as a film's export draws it ("NARRATED EXPORT", not the studio's "PAUSED")
    app.exporting, app.narration_active, app.export_fps = True, True, BS.FPS
    dur = float(app.chapter_durations[0])
    start = chapter_start(0, tuple(app.chapter_durations), lesson.chapters)
    n = int(round(float(seconds) * BS.FPS))
    times = [start + dur * min(0.999, (k + 0.5) / n) for k in range(n)]
    # render_shots names a frame by its time to the hundredth of a second: alternate frames go to two
    # folders, so even a long voice over a short chapter never gives two frames one name
    even = app.render_shots(times[0::2], Path(out_dir) / "a")
    odd = app.render_shots(times[1::2], Path(out_dir) / "b")
    paths = [even[k // 2] if k % 2 == 0 else odd[k // 2] for k in range(n)]
    assert len(set(paths)) == n, "two outro frames share a name"
    (Path(out_dir) / "frames.json").write_text(json.dumps([str(p) for p in paths]), encoding="utf-8")
    return 0


def make_outro() -> dict | None:
    """The outro: its line voiced (waiting out the speech service), then drawn for as long as it
    is spoken plus a breath. None if the voice cannot be had."""
    from two_v_demo import audio as A
    from two_v_demo.audio import resolve_executable
    from two_v_demo.segments import OUTRO
    from sketch_claude import voice_fill
    text = A.spoken_chapter_text(0, OUTRO.chapters, True)
    mp3 = voice_fill.line(text, log=log, name="outro")
    if mp3 is None:
        log("outro: no voice (the speech service refused for an hour); the reel ends without it")
        return None
    wav = WORK / "outro" / "voice.wav"
    shutil.rmtree(WORK / "outro", ignore_errors=True)
    wav.parent.mkdir(parents=True)
    subprocess.run([resolve_executable("ffmpeg"), "-y", "-v", "error", "-i", str(mp3), "-ar", "44100", "-ac", "2", str(wav)],
                   check=True)
    import wave
    with wave.open(str(wav)) as w:
        voice_s = w.getnframes() / w.getframerate()
    seconds = voice_s + 1.6                               # a lead-in of 0.4 s and a breath after
    frames_dir = WORK / "outro" / "frames"
    r = subprocess.run([sys.executable, str(Path(__file__)), "--outro-worker", str(frames_dir), f"{seconds:.3f}"],
                       cwd=str(ROOT), capture_output=True, text=True)
    ff = frames_dir / "frames.json"
    if r.returncode or not ff.exists():
        raise RuntimeError(f"the outro did not draw: {(r.stderr or r.stdout)[-400:]}")
    log(f"outro: {voice_s:.1f} s of voice, {seconds:.1f} s drawn")
    return {"frames": json.loads(ff.read_text(encoding="utf-8")), "voice": wav, "voice_at": 0.4, "seconds": seconds}


def soundtrack(sections: list[float], elements_s: float, outro: dict | None, path: Path) -> Path:
    """The bed under the elements, locked to their grid, and the outro's voice over its resolve."""
    import wave
    import numpy as np
    from two_v_demo import score
    tail = outro["seconds"] if outro else 3.0
    # the bed sits well under the outro's voice (measured: at 0.8 the voice came out 10 dB under the music)
    music = score.pop_bed(elements_s, beat=BS.FRAMES / BS.FPS, sections=sections, end_at=elements_s, tail=tail) * 0.3
    if outro:
        with wave.open(str(outro["voice"])) as w:
            v = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").reshape(-1, 2) / 32768.0
        at = int((elements_s + outro["voice_at"]) * score.SAMPLE_RATE)
        end = min(len(music), at + len(v))
        # the music steps back under the voice
        t = np.arange(len(music)) / score.SAMPLE_RATE
        duck = 1 - 0.6 * np.clip((t - elements_s) / 0.4, 0, 1)
        music *= duck[:, None]
        music[at:end] += v[:end - at] * 0.95
    peak = float(np.max(np.abs(music))) or 1.0
    return score.write_wav(music / max(1.0, peak / 0.95), path)


def _lufs(path: Path) -> float:
    """Integrated loudness (EBU R128) as ffmpeg measures it."""
    import re
    from two_v_demo.audio import resolve_executable
    r = subprocess.run([resolve_executable("ffmpeg"), "-hide_banner", "-i", str(path), "-af", "ebur128=framelog=quiet",
                        "-f", "null", "-"], capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1]) if m else -14.0


LOUDNESS = -14.0                 # LUFS: where the platforms play it back


def encode_audio(wav: Path, out: Path) -> Path:
    """The soundtrack as AAC at the platforms' loudness. AAC rings past full scale on the brightest
    transients (measured: 1.27 peaks at 192k), so the encode is decoded and measured, and the gain
    backed off until no sample of what a player hears passes 0.95."""
    import math
    import numpy as np
    import soundfile as sf
    from two_v_demo.audio import resolve_executable
    ff = resolve_executable("ffmpeg")
    gain = LOUDNESS - _lufs(wav)
    check = out.with_suffix(".check.wav")
    for _ in range(4):
        subprocess.run([ff, "-y", "-v", "error", "-i", str(wav), "-af",
                        f"volume={gain:.2f}dB,lowpass=f=16000,alimiter=limit=0.89:level=false",
                        "-c:a", "aac", "-b:a", "256k", str(out)], check=True)
        subprocess.run([ff, "-y", "-v", "error", "-i", str(out), "-c:a", "pcm_f32le", str(check)], check=True)
        peak = float(np.max(np.abs(sf.read(str(check))[0])))
        if peak <= 0.95:
            break
        gain -= 20 * math.log10(peak / 0.93)
    check.unlink(missing_ok=True)
    log(f"soundtrack: {_lufs(out):.1f} LUFS, decoded peak {peak:.2f}")
    return out


def log(s):
    print(s, flush=True)


# ----------------------------------------------------------------------
# the web half
# ----------------------------------------------------------------------

def web_half(timeout_s: float = 3600) -> list[dict]:
    from two_v_demo.book_export import _chrome_path
    from sketch_claude import server as SV
    shutil.rmtree(WORK / "web", ignore_errors=True)
    httpd = SV.serve(0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}/static/brushreel.html?autorun=1&w={W}&h={H}"
    profile = tempfile.mkdtemp(prefix="brushreel-chrome-")
    proc = subprocess.Popen([_chrome_path(), "--headless=new", f"--user-data-dir={profile}", f"--window-size={W},{H}",
                             "--mute-audio", "--enable-gpu", "--ignore-gpu-blocklist", "--use-angle=d3d11",
                             "--enable-unsafe-swiftshader", "--disable-background-timer-throttling",
                             "--disable-renderer-backgrounding", "--enable-logging=stderr", "--v=0", url],
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    result: dict = {}

    def relay():
        for line in proc.stderr:
            if "[brushreel" in line:
                msg = "[brushreel" + line.split("[brushreel", 1)[1].split('", source')[0].rstrip()
                if msg.startswith("[brushreel-done]"):
                    result["done"] = json.loads(msg.split("] ", 1)[1].replace('\\"', '"'))
                elif msg.startswith("[brushreel-failed]"):
                    result["failed"] = msg
                else:
                    log(msg)
    threading.Thread(target=relay, daemon=True).start()
    t0 = time.time()
    while not result and proc.poll() is None and time.time() - t0 < timeout_s:
        time.sleep(1)
    proc.kill()
    httpd.shutdown()
    shutil.rmtree(profile, ignore_errors=True)
    if "failed" in result or "done" not in result:
        raise RuntimeError(result.get("failed", "the brush reel page did not finish"))
    frames = sorted((WORK / "web").glob("*.jpg"))
    log(f"web half: {len(frames)} frames, {sum(1 for x in result['done']['index'] if not x.get('skipped'))} elements")
    skipped = [x["id"] for x in result["done"]["index"] if x.get("skipped") and ".set." not in x["id"]]
    if skipped:
        log(f"web half: no drawing in brushreel.js for {', '.join(skipped)} (catalogued only)")
    return [{**x, "frames_files": [str(WORK / "web" / f"{n:05d}.jpg") for n in range(x["start"], x["start"] + x["frames"])]}
            for x in result["done"]["index"] if not x.get("skipped")]


# ----------------------------------------------------------------------
# the moderngl half
# ----------------------------------------------------------------------

def gl_worker(jobs_file: str) -> int:
    """In its own process: for each lesson in the jobs file, draw each (element, chapter) for ten
    swept frames. The registry loads once per worker (it takes a minute), not once per lesson."""
    from two_v_demo.app import MasterclassApp
    from two_v_demo.lesson_registry import get_lesson
    from two_v_demo.lessons import chapter_start
    plan = json.loads(Path(jobs_file).read_text(encoding="utf-8"))
    for lesson_key, jobs in plan.items():
        t0 = time.time()
        try:
            lesson = get_lesson(lesson_key)
            app = MasterclassApp(size=(W, H), fullscreen=False, hidden=True, lesson=lesson)
        except Exception as exc:                  # a lesson that will not open is reported, not fatal
            for job in jobs:
                Path(job["out"]).mkdir(parents=True, exist_ok=True)
                (Path(job["out"]) / "error.txt").write_text(f"{type(exc).__name__}: {exc}", encoding="utf-8")
            continue
        durs = tuple(app.chapter_durations)
        slugs = [c.slug for c in lesson.chapters]
        for job in jobs:
            out = Path(job["out"])
            out.mkdir(parents=True, exist_ok=True)
            try:
                i = slugs.index(job["chapter"])
                start = chapter_start(i, durs, lesson.chapters)
                times = [start + durs[i] * (0.04 + 0.92 * f / (BS.FRAMES - 1)) for f in range(BS.FRAMES)]
                paths = app.render_shots(times, out)
                (out / "frames.json").write_text(json.dumps([str(p) for p in paths]), encoding="utf-8")
            except Exception as exc:              # one broken painter must not stop the reel
                (out / "error.txt").write_text(f"{type(exc).__name__}: {exc}", encoding="utf-8")
        try:
            app.pygame.quit()
        except Exception:
            pass
        print(f"{lesson_key}: {len(jobs)} scenes in {time.time() - t0:.0f} s", flush=True)
    return 0


def gl_half(items: list[dict], limit: int | None = None, workers: int = 2) -> list[dict]:
    scenes = [e for e in items if e["kind"] == "scene" and e["engine"] == "moderngl"]
    if limit:
        scenes = scenes[:limit]
    by_lesson: dict[str, list] = {}
    for e in scenes:
        by_lesson.setdefault(e["params"]["lesson"], []).append(e)
    shutil.rmtree(WORK / "gl", ignore_errors=True)
    (WORK / "gl").mkdir(parents=True)
    # the jobs, numbered in reel order; the lessons dealt to the workers, biggest first
    order, k = [], 0
    for lesson, es in by_lesson.items():
        for e in es:
            order.append((lesson, e, str(WORK / "gl" / f"{k:04d}")))
            k += 1
    groups = [dict() for _ in range(max(1, workers))]
    loads = [0] * len(groups)
    for lesson in sorted(by_lesson, key=lambda l: -len(by_lesson[l])):
        g = loads.index(min(loads))
        groups[g][lesson] = [{"id": e["id"], "chapter": e["params"]["chapter"], "out": out}
                             for (l, e, out) in order if l == lesson]
        loads[g] += len(by_lesson[lesson])
    procs = []
    t0 = time.time()
    for n, plan in enumerate(groups):
        if not plan:
            continue
        jf = WORK / "gl" / f"jobs-{n}.json"
        jf.write_text(json.dumps(plan), encoding="utf-8")
        logf = open(WORK / "gl" / f"worker-{n}.log", "w", encoding="utf-8")
        procs.append((subprocess.Popen([sys.executable, str(Path(__file__)), "--gl-worker", str(jf)], cwd=str(ROOT),
                                       stdout=logf, stderr=subprocess.STDOUT), logf))
    log(f"moderngl: {len(scenes)} scenes from {len(by_lesson)} lessons, {len(procs)} workers")
    while any(p.poll() is None for p, _f in procs):
        time.sleep(30)
        done = sum(1 for _l, _e, out in order if (Path(out) / "frames.json").exists() or (Path(out) / "error.txt").exists())
        log(f"  moderngl: {done} of {len(order)} scenes drawn ({time.time() - t0:.0f} s)")
    for _p, f in procs:
        f.close()
    out = []
    for lesson, e, folder in order:
        ff = Path(folder) / "frames.json"
        if ff.exists():
            out.append({"id": e["id"], "frames_files": json.loads(ff.read_text(encoding="utf-8")), "element": e})
        else:
            err = Path(folder) / "error.txt"
            log(f"  {e['id']}: not drawn ({err.read_text(encoding='utf-8')[:140] if err.exists() else 'no output'})")
    log(f"moderngl half: {len(out)} of {len(order)} scenes drawn in {time.time() - t0:.0f} s")
    return out


# ----------------------------------------------------------------------
# one video, thumbnails, the database
# ----------------------------------------------------------------------

def _label(img, e: dict, f: int):
    from PIL import ImageDraw, ImageFont
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, H - 74, W, H], fill=(8, 10, 16, 200))
    try:
        big = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22)
        small = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 16)
    except OSError:
        big = small = ImageFont.load_default()
    d.text((24, H - 66), f"{e['kind'].upper()}  ·  {e['name']}   ({e['family']})", fill=(255, 210, 122), font=big)
    d.text((24, H - 32), f"{e['id']}   {e['file']}:{e['line']}"[:150], fill=(201, 193, 178), font=small)
    d.rectangle([W - 164, H - 58, W - 24, H - 54], fill=(255, 255, 255, 120))
    d.rectangle([W - 164, H - 58, W - 164 + 14 * (f + 1), H - 54], fill=(255, 210, 122))
    return img


def assemble(segments: list[dict], items_by_id: dict, trial: bool = False,
             outro: dict | None = None) -> tuple[Path, dict]:
    from PIL import Image
    import medialib
    from two_v_demo.audio import resolve_executable
    seq = WORK / "seq"
    shutil.rmtree(seq, ignore_errors=True)
    seq.mkdir(parents=True)
    thumbs = BS.OUT / "thumbs"
    shutil.rmtree(thumbs, ignore_errors=True)
    thumbs.mkdir(parents=True)
    n = 0
    reel = {}
    for idx, s in enumerate(segments):
        e = items_by_id[s["id"]]
        start = n
        for f, src in enumerate(s["frames_files"][:BS.FRAMES]):
            img = Image.open(src).convert("RGB")
            if img.size != (W, H):
                img = img.resize((W, H))
            if e["engine"] == "moderngl":
                img = _label(img, e, f)
            img.save(seq / f"{n:06d}.jpg", quality=88)
            if f == BS.FRAMES // 2:
                name = f"{idx:04d}.jpg"
                img.resize((320, 180)).save(thumbs / name, quality=82)
                thumb = f"thumbs/{name}"
            n += 1
        reel[s["id"]] = {"reel_index": idx, "reel_start_s": start / BS.FPS, "reel_frames": n - start, "thumb": thumb}
    elements_s = n / BS.FPS
    # where each kind begins: the music's sections
    kinds = [items_by_id[s["id"]]["kind"] for s in segments]
    sections = [reel[segments[i]["id"]]["reel_start_s"] for i in range(len(segments)) if i == 0 or kinds[i] != kinds[i - 1]]
    for src in (outro or {}).get("frames", []):
        img = Image.open(src).convert("RGB")
        if img.size != (W, H):
            img = img.resize((W, H))
        img.save(seq / f"{n:06d}.jpg", quality=88)
        n += 1
    if trial:
        folder = WORK / "trial"
        folder.mkdir(parents=True, exist_ok=True)
        video = folder / "brush-reel-trial.mp4"
    else:
        folder = medialib.new_folder("brush-reel")
        video = folder / f"{folder.name.split('-', 1)[1]}.mp4"
    ff = resolve_executable("ffmpeg")
    audio = encode_audio(soundtrack(sections, elements_s, outro, WORK / "soundtrack.wav"), WORK / "soundtrack.m4a")
    r = subprocess.run([ff, "-y", "-v", "error", "-framerate", str(BS.FPS), "-i", str(seq / "%06d.jpg"), "-i", str(audio),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-c:a", "copy",
                        "-shortest", "-movflags", "+faststart", str(video)],
                       capture_output=True, text=True)
    if r.returncode or not video.exists():
        raise RuntimeError(r.stderr[-400:])
    (folder / "README.md").write_text(
        f"# The brush reel\n\nEvery element of the brush set ({len(segments)} drawn), ten frames each at {BS.FPS} fps, "
        f"swept from start to finish: a video to scan, not to watch. In this order: {', '.join(dict.fromkeys(kinds))}"
        f"{', then the outro' if outro else ''}. Under it, a bed from `two_v_demo.score.pop_bed`, one beat per element "
        f"and a crash at each new kind. Browse it with `brushset/viewer.html`, which jumps to each element's frames. "
        f"Made by `py -3.12 -m brushset reel` on {time.strftime('%Y-%m-%d')}.\n",
        encoding="utf-8")
    log(f"reel: {video.relative_to(ROOT)} ({n} frames, {n / BS.FPS:.0f} s)")
    return video, reel


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "--gl-worker":
        return gl_worker(args[1])
    if args and args[0] == "--outro-worker":
        return outro_worker(args[1], args[2])
    limit = int(args[args.index("--limit") + 1]) if "--limit" in args else None
    items, _meta = BS.rows()
    if not items:
        BS.store(BS.scan())
        items, _meta = BS.rows()
    by_id = {e["id"]: e for e in items}
    segments = [] if "--gl-only" in args else web_half()
    if "--web-only" not in args:
        segments += gl_reuse(items) if "--reuse-gl" in args else gl_half(items, limit)
    segments = in_reel_order(segments, by_id)
    trial = "--trial" in args
    outro = None if "--no-outro" in args else make_outro()
    video, reel = assemble(segments, by_id, trial, outro)
    if trial:                      # a look, not a release: nothing claimed, nothing written back
        log(f"trial reel: {video}")
        return 0
    # the scan again (the code may have moved on), then the reel's places written into it
    fresh = BS.scan(include_gl="--web-only" not in args)
    BS.store(fresh, reel)
    import sqlite3
    con = sqlite3.connect(BS.DB)
    for k, v in {"reel": os.path.relpath(video, BS.OUT).replace(os.sep, "/"), "reel_fps": str(BS.FPS),
                 "reel_made": time.strftime("%Y-%m-%dT%H:%M:%S")}.items():
        con.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (k, v))
    con.commit()
    con.close()
    BS.export()
    try:
        import medialib
        medialib.write_index()
    except Exception as exc:
        log(f"library index not refreshed ({exc})")
    log(f"brush reel made: {len(reel)} elements in the reel, the rest catalogued only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
