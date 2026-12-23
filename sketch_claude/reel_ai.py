"""Level With Me, the AI reel: 2:59 of the series, cut to a beat, with the owner explaining
in plain words how AI made it -- for Instagram Reels (9:16, under three minutes).

Nothing here is redrawn. Every shot is a moment of a finished episode (the newest cut of each,
from the library on G: when it is connected, else this repository's), cropped out of its
letterbox and its own subtitles and set in a vertical frame over a blurred copy of itself,
pushing in. The talk is spoken in the owner's voice (``local_voice_studio.my_voice``), fitted to
the reel; the music is synthesised (``two_v_demo.score.pop_bed``), one beat per half cut; the
captions are the talk itself, a few words at a time.

    py -3.12 -m sketch_claude.reel_ai voice     # speak the talk (cached, line by line)
    py -3.12 -m sketch_claude.reel_ai stills    # one frame per shot, to check the picks
    py -3.12 -m sketch_claude.reel_ai make      # the reel, in a new numbered library folder

``make`` runs ``voice`` first. The reel goes in ``deliverables/<NNNN>-level-with-me-ai-reel/``
beside its captions and its Instagram copy; nothing that exists is overwritten.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import medialib  # noqa: E402

SLUG = "level-with-me-ai-reel"
WORK = ROOT / "tmp" / "reel-ai"
LIBRARIES = (Path("G:/DomeSim/deliverables"), medialib.LIBRARY)

W, H, FPS = 1080, 1920, 30
BEAT = 0.45                     # 133 bpm: the bed's grid
CLIP = 8 * BEAT                 # one shot = two bars
INTRO = CLIP                    # the opening card, over the first shot
OUTRO = 9.8                     # the end card, over the last
TOTAL = 179.0                   # 2:59, inside Instagram's three-minute reel

# The picture inside each episode frame: the letterbox (1920x804 from y=138, measured with
# cropdetect) less the band its own subtitles sit in (a two-line subtitle starts at y=818, so the
# crop stops at 778), and a centre a phone can read.
ACTIVE = dict(x=260, y=138, w=1400, h=640)
FG_W = 1140                     # the shot's width in the reel (a little wider than the frame)
FG_Y = 880                      # the shot's centre, top to bottom

EPISODES = {1: "half-the-fold", 2: "load-path", 3: "frequency", 4: "play-house", 5: "debugging",
            6: "tension-and-compression", 7: "the-hub-that-isn-t-there", 8: "pinwheel",
            9: "the-last-panel", 10: "the-storm"}
TITLES = {1: "Half the Fold", 2: "Load Path", 3: "Frequency", 4: "Play House", 5: "Debugging",
          6: "Tension and Compression", 7: "The Hub That Isn't There", 8: "Pinwheel",
          9: "The Last Panel", 10: "The Storm"}

# (episode, second the shot starts): the season in order, from the TV set to the finished dome.
OPENING = (1, 0)
SHOTS = [
    (1, 48), (1, 96), (1, 132), (1, 204), (1, 300), (1, 336),
    (2, 72), (2, 84), (2, 168), (2, 204), (2, 288),
    (3, 48), (3, 96), (3, 108), (3, 252),
    (4, 36), (4, 84), (4, 168),
    (5, 36), (5, 192),
    (6, 24), (6, 48), (6, 168), (6, 192),
    (7, 12), (7, 60), (7, 108), (7, 204), (7, 212),
    (8, 0), (8, 108), (8, 120), (8, 156), (8, 264),
    (9, 12), (9, 168), (9, 204), (9, 228),
    (10, 60), (10, 108), (10, 144), (10, 184), (10, 264),
    (4, 204), (6, 282), (2, 300),
]
CLOSING = (10, 240)

# The talk, in sections (each starts a new section of the music). Each line is
# (spoken, shown): what the voice says, and what the caption prints.
TALK = [
    [("I made a cartoon. Ten episodes. And I didn't draw a single frame.",) * 2,
     ("Everything you're watching was drawn by code. Code that A.I. wrote for me.",
      "Everything you're watching was drawn by code. Code that AI wrote for me."),
     ("I build domes. And you don't need to be a programmer for this. So here's how I did it, in plain English.",) * 2],
    [("It's called Level With Me. A family that never agrees, a dad with a home improvement show, "
      "and a geodesic dome going up in the backyard.",) * 2,
     ("It's inspired by Home Improvement, the nineties sitcom. It's basically a kids show. "
      "And every episode sneaks in a little dome building.",) * 2],
    [("Step one. I described it like I was talking to a friend. The family, the backyard, the jokes, "
      "and what the dome should look like.",) * 2,
     ("Step two. The A.I. didn't make a video. It wrote a program that makes videos. "
      "Characters, cameras, lights, and the dome itself, all built from code.",
      "Step two. The AI didn't make a video. It wrote a program that makes videos. "
      "Characters, cameras, lights, and the dome itself, all built from code."),
     ("That's the trick. A video is a one time thing. A program is something you keep. "
      "Run it again tomorrow, change one line, and you get a new episode.",) * 2],
    [("Step three. Look, then talk. It shows me still pictures before anything renders. "
      "If the camera's too close, or the dome is lost in the fog, I just say so. In plain words. And it fixes the code.",) * 2,
     ("Step four. Write your rules down once. I keep a list of how every film should work. "
      "The camera always moves. Every number on screen comes from the math. "
      "The A.I. reads it every time, so I never repeat myself.",
      "Step four. Write your rules down once. I keep a list of how every film should work. "
      "The camera always moves. Every number on screen comes from the math. "
      "The AI reads it every time, so I never repeat myself."),
     ("The voices are synthesized. The music is synthesized. And the dome on screen is solved by the "
      "same dome program I use to plan real builds.",) * 2],
    [("So if you've never touched A.I., here's what I'd tell you.",
      "So if you've never touched AI, here's what I'd tell you."),
     ("Start small. Ask for one picture, not a whole movie.",) * 2,
     ("Be specific. Say what's wrong, not just that it's wrong.",) * 2,
     ("Ask it to explain anything you don't understand. It never gets tired of that.",) * 2,
     ("And ask for things you can keep. Files, programs, a command you can run again. "
      "That's how A.I. turns into something real and usable, instead of a chat that disappears.",
      "And ask for things you can keep. Files, programs, a command you can run again. "
      "That's how AI turns into something real and usable, instead of a chat that disappears.")],
    [("Me? I just want more people thinking about geodesic domes. Strong, light, and honestly kind of fun.",) * 2,
     ("Ten episodes, about forty eight minutes. If you get bored, give it a go.",
      "Ten episodes, about 48 minutes. If you get bored, give it a go."),
     ("Level With Me. The whole season is on YouTube. And how I made it, with an easy prompt to build your own, "
      "is at zeanahlab dot com slash A.I.",
      "Level With Me. The whole season is on YouTube. And how I made it, with an easy prompt to build your own, "
      "is at zeanahlab.com/ai")],
]

SPEECH_FROM, SPEECH_TO = 0.5, TOTAL - 2.0     # where the talk may sit
LINE_GAP, SECTION_GAP = 0.18, 0.55             # pauses, before fitting
MIN_TEMPO = 1.15                               # the owner's voice, a little quicker: a reel, not a lecture
GOLD, INK = "&H0057C8F2&", "&H00FFFFFF&"       # ASS colours are &HBBGGRR&


def run(cmd, **kw):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **kw)
    if r.returncode:
        raise SystemExit(f"failed: {' '.join(map(str, cmd))[:300]}\n{r.stderr[-2000:]}")
    return r.stdout


def duration(path: Path) -> float:
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]))


# ---------------------------------------------------------------- the episodes

def episode(n: int) -> Path:
    """The newest finished landscape cut of episode ``n``."""
    slug = f"sketch-claude-level-with-me-s01e{n:02d}-{EPISODES[n]}"
    found = []
    for lib in LIBRARIES:
        if not lib.is_dir():
            continue
        for f in lib.iterdir():
            p = medialib.parse_folder(f.name) if f.is_dir() else None
            if p and p[1] == slug:
                mp4 = [m for m in f.glob("*.mp4") if "vertical" not in m.name]
                if mp4:
                    found.append((p[2], mp4[0]))
    if not found:
        raise SystemExit(f"episode {n} ({slug}) is not in {', '.join(map(str, LIBRARIES))}")
    return max(found)[1]


# ---------------------------------------------------------------- the talk

def lines() -> list[tuple[int, str, str]]:
    return [(s, spoken, shown) for s, sec in enumerate(TALK) for spoken, shown in sec]


def voice() -> list[Path]:
    """Every line in the owner's voice, one clip each (cached by text)."""
    from local_voice_studio import my_voice as mv
    out = WORK / "voice"
    out.mkdir(parents=True, exist_ok=True)
    script = {"lesson": SLUG, "chapters": [{"title": f"line {i + 1}", "duration": 0.0, "text": spoken}
                                           for i, (_, spoken, _) in enumerate(lines())]}
    (out / "script.json").write_text(json.dumps(script, indent=1), encoding="utf-8")
    # the voice model's own Python: .venv-voice here, or wherever VOICE_PYTHON says it is
    import os
    python = next((str(p) for p in (Path(os.environ.get("VOICE_PYTHON", "")), mv.VENV_PYTHON)
                   if str(p) not in ("", ".") and p.is_file()), sys.executable)
    code = subprocess.run([python, "-m", "local_voice_studio.my_voice", "narrate",
                           "--script", str(out / "script.json"), "--out", str(out)], cwd=str(ROOT)).returncode
    if code:
        raise SystemExit("speaking the talk failed; see the lines above")
    return [out / f"chapter_{i + 1:03d}.wav" for i in range(len(lines()))]


def fit(clips: list[Path]) -> tuple[float, list[tuple[float, float]]]:
    """The talk's tempo and each line's (start, length) in the reel."""
    natural = [duration(c) for c in clips]
    secs = [s for s, _, _ in lines()]
    gaps = [0.0] + [SECTION_GAP if secs[i] != secs[i - 1] else LINE_GAP for i in range(1, len(secs))]
    window = SPEECH_TO - SPEECH_FROM
    tempo = max(MIN_TEMPO, (sum(natural) + sum(gaps)) / window)
    if tempo > 1.45:
        raise SystemExit(f"the talk is too long for {TOTAL:.0f} s: it would need x{tempo:.2f}; cut some words")
    spoken = [d / tempo for d in natural]
    # what is left goes in the pauses, most of it at the section breaks, where the music hits
    slack = max(0.0, window - sum(spoken) - sum(gaps))
    weight = [4.0 if g == SECTION_GAP else 1.0 if g else 0.0 for g in gaps]
    t, out = SPEECH_FROM, []
    for g, w, d in zip(gaps, weight, spoken):
        t += g + slack * w / (sum(weight) or 1)
        out.append((t, d))
        t += d
    return tempo, out


def speech_track(clips: list[Path], tempo: float, at: list[tuple[float, float]]) -> np.ndarray:
    import soundfile as sf
    from two_v_demo.score import SAMPLE_RATE
    track = np.zeros((int(TOTAL * SAMPLE_RATE), 2))
    fast = WORK / "voice-fit"
    fast.mkdir(parents=True, exist_ok=True)
    for c, (start, _) in zip(clips, at):
        f = fast / f"{c.stem}-x{tempo:.3f}.wav"
        if not f.is_file():
            run(["ffmpeg", "-v", "error", "-y", "-i", c, "-af", f"atempo={tempo:.4f},aresample={SAMPLE_RATE}",
                 "-ac", "2", f])
        a, sr = sf.read(str(f), always_2d=True)
        i = int(start * SAMPLE_RATE)
        n = min(len(a), len(track) - i)
        track[i:i + n] += a[:n]
    return track


def music(at: list[tuple[float, float]]) -> np.ndarray:
    from two_v_demo import score
    firsts, seen = [], set()
    for (s, _, _), (start, _) in zip(lines(), at):
        if s not in seen:
            seen.add(s)
            firsts.append(round(start / BEAT) * BEAT if s else 0.0)
    bed = score.pop_bed(TOTAL - 3.0, BEAT, sections=tuple(firsts), tail=3.0)
    n = int(TOTAL * score.SAMPLE_RATE)
    return np.pad(bed, ((0, max(0, n - len(bed))), (0, 0)))[:n]


def mix(speech: np.ndarray, bed: np.ndarray) -> np.ndarray:
    from two_v_demo.score import SAMPLE_RATE
    env = np.abs(speech).max(axis=1)
    k = int(0.25 * SAMPLE_RATE)                    # a quarter-second window: the bed ducks under words
    env = np.convolve(env, np.ones(k) / k, mode="same")
    env = np.clip(env / (env.max() or 1) * 3.0, 0, 1)
    gain = 0.40 - 0.28 * env                        # the bed sits well under the voice (0.12 under words)
    out = speech * 1.0 + bed * gain[:, None]
    return out / (np.abs(out).max() or 1) * 0.93


# ---------------------------------------------------------------- the pictures

def plan() -> list[dict]:
    shots = [dict(ep=OPENING[0], at=OPENING[1], d=INTRO, kind="intro")]
    shots += [dict(ep=e, at=t, d=CLIP, kind="shot") for e, t in SHOTS]
    shots.append(dict(ep=CLOSING[0], at=CLOSING[1], d=OUTRO, kind="outro"))
    total = sum(s["d"] for s in shots)
    assert abs(total - TOTAL) < 0.01, f"the shots add up to {total:.2f} s, not {TOTAL}"
    t = 0.0
    for i, s in enumerate(shots):
        s["start"], s["i"] = t, i
        t += s["d"]
    return shots


def segment(s: dict, out: Path) -> Path:
    if out.is_file():
        return out
    a = ACTIVE
    d = s["d"]
    grow = 90 if s["kind"] == "shot" else 50
    flash = ",fade=t=in:st=0:d=0.12:color=white" if s["kind"] == "shot" and s["i"] % 4 == 1 else ""
    graph = (f"[0:v]crop={a['w']}:{a['h']}:{a['x']}:{a['y']},split[a][b];"
             f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:2,"
             f"eq=brightness=-0.22:saturation=0.7[bg];"
             f"[b]scale=w='trunc(({FG_W}+{grow}*t/{d})/2)*2':h=-2:eval=frame[fg];"
             f"[bg][fg]overlay=x='(W-w)/2':y='{FG_Y}-h/2':eval=frame,fps={FPS},format=yuv420p{flash}[v]")
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s['at']:.3f}", "-t", f"{d:.3f}", "-i", episode(s["ep"]),
         "-filter_complex", graph, "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "18", "-r", str(FPS), out])
    return out


def pictures(shots: list[dict]) -> Path:
    seg = WORK / "segments"
    seg.mkdir(parents=True, exist_ok=True)
    names = []
    for s in shots:
        crop = "x".join(str(v) for v in ACTIVE.values())   # a new crop never reuses an old segment
        name = f"{s['i']:02d}-e{s['ep']:02d}-{s['at']:03d}-{s['d']:.2f}-{crop}.mp4"
        segment(s, seg / name)
        names.append(name)
        print(f"  shot {s['i'] + 1:2d}/{len(shots)}  episode {s['ep']:2d} at {s['at']:3d} s", flush=True)
    (seg / "list.txt").write_text("".join(f"file '{n}'\n" for n in names), encoding="utf-8")
    base = WORK / "pictures.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy",
         base.resolve()], cwd=str(seg))
    return base


# ---------------------------------------------------------------- the words on screen

def _ts(t: float) -> str:
    h, r = divmod(max(0.0, t), 3600)
    m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def chunks(text: str, most: int = 4) -> list[str]:
    """A line in caption-sized pieces: at most ``most`` words, broken after punctuation."""
    out, cur = [], []
    for w in text.split():
        cur.append(w)
        if len(cur) >= most or re.search(r"[.,!?:]$", w):
            out.append(" ".join(cur))
            cur = []
    if cur:
        out.append(" ".join(cur))
    return out


def _accent(text: str) -> str:
    """AI and every number in gold."""
    return re.sub(r"\b(AI|\d[\d,]*)\b", lambda m: "{\\c" + GOLD + "}" + m.group(1) + "{\\c" + INK + "}", text)


def captions(at: list[tuple[float, float]], shots: list[dict]) -> tuple[str, str]:
    """The burned-in captions (ASS) and a plain SRT of the talk."""
    head = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\n\n"
        "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Cap,Arial Black,84,{INK},{INK},&H00000000&,&H90000000&,0,0,0,0,100,100,0,0,1,7,3,5,60,60,0,1\n"
        f"Style: Head,Arial Black,70,{INK},{INK},&H00000000&,&H90000000&,0,0,0,0,100,100,1,0,1,6,2,8,50,50,150,1\n"
        f"Style: Tag,Segoe UI Black,40,{GOLD},{GOLD},&H00000000&,&H90000000&,0,0,0,0,100,100,2,0,1,4,0,8,50,50,500,1\n"
        f"Style: Big,Arial Black,118,{INK},{INK},&H00000000&,&H90000000&,0,0,0,0,100,100,0,0,1,9,4,5,50,50,0,1\n"
        f"Style: Foot,Segoe UI Black,40,{INK},{INK},&H00000000&,&H90000000&,0,0,0,0,100,100,1,0,1,4,0,2,50,50,120,1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    ev, srt = [], []
    pop = "{\\fscx118\\fscy118\\t(0,110,\\fscx100\\fscy100)}"
    end_intro, start_outro = INTRO, TOTAL - OUTRO
    # the opening card and the end card
    ev.append(f"Dialogue: 1,{_ts(0.15)},{_ts(end_intro)},Big,,0,0,0,,{{\\pos(540,420)}}{pop}I MADE A\\NCARTOON")
    ev.append(f"Dialogue: 1,{_ts(0.6)},{_ts(end_intro)},Big,,0,0,0,,{{\\pos(540,1430)\\c{GOLD}}}{pop}WITH AI")
    ev.append(f"Dialogue: 1,{_ts(start_outro)},{_ts(TOTAL)},Big,,0,0,0,,{{\\pos(540,330)}}{pop}LEVEL\\NWITH ME")
    ev.append(f"Dialogue: 1,{_ts(start_outro + 0.4)},{_ts(TOTAL)},Head,,0,0,0,,{{\\an5\\pos(540,1390)\\c{GOLD}}}"
              f"FULL SEASON ON YOUTUBE")
    ev.append(f"Dialogue: 1,{_ts(start_outro + 0.8)},{_ts(TOTAL)},Foot,,0,0,0,,{{\\an5\\pos(540,1490)}}"
              f"zeanahlab.com/level-with-me")
    ev.append(f"Dialogue: 1,{_ts(start_outro + 1.2)},{_ts(TOTAL)},Foot,,0,0,0,,{{\\an5\\pos(540,1560)}}"
              f"How I made it: zeanahlab.com/ai/levelwithme")
    # the header and each shot's episode, through the middle
    ev.append(f"Dialogue: 0,{_ts(end_intro)},{_ts(start_outro)},Head,,0,0,0,,HOW I MADE A CARTOON\\N{{\\c{GOLD}}}WITH AI")
    for s in shots:
        if s["kind"] == "shot":
            ev.append(f"Dialogue: 0,{_ts(s['start'])},{_ts(s['start'] + s['d'])},Tag,,0,0,0,,"
                      f"LEVEL WITH ME  ·  EP {s['ep']}  ·  {TITLES[s['ep']].upper()}")
    ev.append(f"Dialogue: 0,{_ts(end_intro)},{_ts(start_outro)},Foot,,0,0,0,,Level With Me  ·  full season on YouTube")
    # the talk, a few words at a time, between the shot and the foot (over the cards: lower)
    for n, ((_, _, shown), (start, d)) in enumerate(zip(lines(), at)):
        srt.append(f"{n + 1}\n{_ts(start).replace('.', ',')}0 --> {_ts(start + d).replace('.', ',')}0\n{shown}\n")
        parts = chunks(shown)
        weights = [len(p) + 3 for p in parts]
        t = start
        for p, w in zip(parts, weights):
            dt = d * w / sum(weights)
            y = 1640 if (t < end_intro or t >= start_outro) else 1400
            ev.append(f"Dialogue: 2,{_ts(t)},{_ts(t + dt)},Cap,,0,0,0,,{{\\pos(540,{y})}}{pop}{_accent(p.upper())}")
            t += dt
    srt_text = "\n".join(srt)
    return head + "\n".join(ev) + "\n", srt_text


# ---------------------------------------------------------------- the whole reel

def instagram_copy() -> str:
    return ("I made a cartoon with AI, and I can't draw. Ten episodes of Level With Me, inspired by Home "
            "Improvement: a dad with a home improvement show, a family that never agrees, and a geodesic "
            "dome going up in the backyard. It's basically a kids show \U0001F602\n\n"
            "The AI didn't make the videos. It wrote the program that makes them. I just described what I "
            "wanted, looked at the pictures, and said what was wrong in plain English.\n\n"
            "Full season on YouTube. How I made it: zeanahlab.com/ai/levelwithme\n\n"
            "#ai #aitools #animation #geodesicdome #domehome #diy #homeimprovement #cartoon #levelwithme")


def make(stills_only: bool = False) -> Path | None:
    WORK.mkdir(parents=True, exist_ok=True)
    shots = plan()
    if stills_only:
        from PIL import Image
        seg = WORK / "check"
        seg.mkdir(parents=True, exist_ok=True)
        ims = []
        for s in shots:
            f = seg / f"{s['i']:02d}.png"
            run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s['at'] + s['d'] / 2:.2f}", "-i", episode(s["ep"]),
                 "-frames:v", "1", "-vf", f"crop={ACTIVE['w']}:{ACTIVE['h']}:{ACTIVE['x']}:{ACTIVE['y']},scale=280:-1", f])
            ims.append(Image.open(f))
        w, h = ims[0].size
        sheet = Image.new("RGB", (w * 8, h * -(-len(ims) // 8)))
        for i, im in enumerate(ims):
            sheet.paste(im, ((i % 8) * w, (i // 8) * h))
        sheet.save(WORK / "shots.jpg", quality=85)
        print(f"wrote {WORK / 'shots.jpg'}")
        return None
    import soundfile as sf
    from two_v_demo.score import SAMPLE_RATE
    clips = voice()
    tempo, at = fit(clips)
    print(f"talk: {len(clips)} lines at x{tempo:.2f}, {at[0][0]:.1f} s to {at[-1][0] + at[-1][1]:.1f} s")
    audio = WORK / "audio.wav"
    sf.write(str(audio), mix(speech_track(clips, tempo, at), music(at)), SAMPLE_RATE, subtype="PCM_16")
    ass, srt = captions(at, shots)
    (WORK / "captions.ass").write_text(ass, encoding="utf-8")
    base = pictures(shots)
    folder, version = medialib.new_output(SLUG)
    name = medialib.versioned(f"{SLUG}.mp4", version)
    out = folder / name
    run(["ffmpeg", "-v", "error", "-y", "-i", base.resolve(), "-i", audio.resolve(),
         "-vf", "subtitles=captions.ass", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium",
         "-crf", "19", "-pix_fmt", "yuv420p",
         # Instagram's level (-14 LUFS) under a true-peak ceiling. The synthesised bed has energy near
         # the top of the band that makes the AAC encoder overshoot by several dB (measured: +2 to +4 dBFS
         # with a limiter alone); cutting above 16 kHz, inaudible on a phone, stops it (-1.2 dBFS).
         "-af", "lowpass=f=16000,loudnorm=I=-14:TP=-2:LRA=11,alimiter=limit=0.70:attack=5:release=60:level=false",
         "-ar", "44100",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
         "-t", f"{TOTAL:.3f}", out], cwd=str(WORK))
    out.with_suffix(".srt").write_text(srt, encoding="utf-8")
    (folder / "instagram.md").write_text("# Level With Me, the AI reel -- Instagram copy\n\n```\n"
                                         + instagram_copy() + "\n```\n", encoding="utf-8")
    shutil.copy(WORK / "captions.ass", folder / f"{out.stem}.ass")
    print(f"made {out} ({duration(out):.1f} s)")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="sketch_claude.reel_ai", description=__doc__.split("\n\n")[0])
    ap.add_argument("what", choices=("voice", "stills", "make"))
    a = ap.parse_args(argv)
    if a.what == "voice":
        tempo, at = fit(voice())
        print(f"talk fits at x{tempo:.2f}")
    elif a.what == "stills":
        make(stills_only=True)
    else:
        make()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
