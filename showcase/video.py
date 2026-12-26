"""Web canvas stage for screen-based lessons. Capture sources through Fan,
then move over the actual UI with a second detail view on phones."""
from __future__ import annotations

import base64
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess

import cv2
import numpy as np

from two_v_demo.lesson_showcase import TOUR, SECTIONS, FPS, KEY, frames, CLUB_URL
from .plan import PAGES

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "tmp" / "showcase"
SHORT = ("sketch:map", "forge:panel", "infill:saw", "world:start", "drawing:living", "club:1")
TITLES = {"drawing": "Drawing studio", "sketch": "Dome Sketch", "world": "DomeSim world",
          "jig": "Jig Focus World", "views": "2V Multiview", "gallery": "Projection gallery",
          "scout": "Live scout", "director": "Director", "cabin": "Cabin World",
          "seeds": "Seed park", "club": CLUB_URL, "welcome": "Guided tour"}


def shots(short=False):
    all_shots = []
    for i, (key, title, promise, cues) in enumerate(SECTIONS, 1):
        for c in cues:
            name = c.action
            if c.app == "launcher":
                name = "fabrication" if c.choice == "fabrication" else "launcher"
            all_shots.append((i, title, c, name))
    if not short:
        return all_shots
    by_id = {f"{c.chapter}:{name}": (c, name) for _, _, c, name in all_shots}
    return [(i, "Tour highlights", *by_id[key]) for i, key in enumerate(SHORT, 1)]


def paths(folder, cue, name):
    if cue.chapter == "club":
        return [ROOT / "assets/images/readme/raw-wedge-dome.jpg"]
    from .worlds import WORLDS
    count = 6 if cue.app in WORLDS else 1
    return [folder / f"{cue.chapter}-{name}-{k}.jpg" for k in range(count)]


@contextmanager
def stage():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as client:
        exe = Path(client.chromium.executable_path)
        if not exe.exists():
            exe = Path.home().joinpath("AppData/Local/ms-playwright", *exe.parts[-3:])
        with client.chromium.launch(executable_path=exe) as browser:
            page = browser.new_page()
            page.set_content(Path(__file__).with_name("stage.html").read_text(encoding="utf8"))
            yield page


def layout(page, shot, phone, short):
    i, chapter, c, name = shot
    app = TITLES.get(c.chapter) or PAGES[c.chapter][0]
    hint = c.hint
    if c.chapter == "welcome":
        hint = TOUR.chapters[0].promise
    if short and c.chapter == "club":
        hint = "What would you build? Watch the full DomeSim tour."
    data = page.evaluate("opts => stage(opts)", dict(phone=phone, section=f"{i:02}",
        chapter=chapter, app=app, title=c.title, hint=hint,
        tag="DOMESIM    /    WORKSHOP TOUR", total=len(SHORT if short else SECTIONS)))
    return cv2.imdecode(np.frombuffer(base64.b64decode(data), np.uint8), cv2.IMREAD_COLOR), hint


def camera(src, out, scale, aim):
    h, w = src.shape[:2]
    H, W = out.shape[:2]
    zoom = scale * max(W/w, H/h)
    x = (W-w*zoom)*aim
    y = (H-h*zoom)*.5
    cv2.warpAffine(src, np.float32([[zoom,0,x],[0,zoom,y]]), (W,H),
                   dst=out, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def draw(frame, src, cue, t, progress, phone):
    # Keep the complete window above a magnified view of the tool or subject.
    aim = .5
    if cue.app == "launcher":
        aim = .04
    elif cue.action in ("cost", "card", "isolate", "export"):
        aim = .99
    elif cue.action in ("profile", "skin", "save", "metric", "inventory"):
        aim = .04
    elif cue.app in ("forge", "drawing", "infill"):
        aim = .69
    if phone:
        cv2.resize(src, (864,390), dst=frame[168:558], interpolation=cv2.INTER_LINEAR)
        camera(src, frame[649:1142], 1.24+.1*t, aim)
    elif cue.chapter != "club":
        height = min(692, round(1536 * src.shape[0] / src.shape[1]))
        top = (692-height)//2
        cv2.resize(src, (1536,height), dst=frame[top:top+height])
    else:
        camera(src, frame[:692], 1+.036*t, aim)
    frame[-8:, :int(frame.shape[1]*progress)] = (109,195,255)
    return frame


def review(page, folder):
    for phone in (False, True):
        sheet = np.zeros((7*180, 2*320, 3), np.uint8) if not phone else np.zeros((2*256,7*144,3),np.uint8)
        for idx, (_, _, _, rows) in enumerate(SECTIONS):
            chosen = [s for s in shots() if s[0] == idx+1]
            shot = chosen[len(rows)//2]
            _, _, cue, name = shot
            source = cv2.imread(str(paths(folder, cue, name)[-1]))
            canvas, _ = layout(page, shot, phone, False)
            draw(canvas, source, cue, .5, .5, phone)
            w,h,cols = (144,256,7) if phone else (320,180,2)
            y,x = idx//cols*h,idx%cols*w
            sheet[y:y+h,x:x+w] = cv2.resize(canvas,(w,h),interpolation=cv2.INTER_AREA)
        cv2.imwrite(str(CACHE / ("portrait.jpg" if phone else "landscape.jpg")), sheet)


def stamp(n):
    sec, rem = divmod(n, FPS)
    return f"{sec//3600:02}:{sec//60%60:02}:{sec%60:02},{rem*1000//FPS:03}"


def encoder(target, phone):
    return subprocess.Popen(["ffmpeg","-nostdin","-n","-loglevel","error","-f","rawvideo",
        "-pix_fmt","bgr24","-video_size","864x1536" if phone else "1536x864",
        "-framerate",str(FPS),"-i","pipe:0","-c:v","libx264","-threads","4","-crf","17",
        "-preset","veryfast","-pix_fmt","yuv420p","-movflags","+faststart",str(target)],
        stdin=subprocess.PIPE)


def render(page, folder, short):
    import medialib
    from two_v_demo.release import build_release
    slug = "web-domesim-guided-tour" + ("-teaser" if short else "")
    dest, version = medialib.new_output(slug)
    cut = dest / medialib.versioned(slug+".mp4",version)
    phone = cut.with_stem(cut.stem+"-vertical")
    print("Making",cut,flush=True)
    script = shots(short)
    total = sum(frames(c) for _,_,c,_ in script)
    tick, captions = 0, []
    with encoder(cut, False) as wide, encoder(phone, True) as tall:
        for j, shot in enumerate(script, 1):
            _, _, c, name = shot
            if j % 10 == 1:
                print(j, "/",len(script), c.title,flush=True)
            full, hint = layout(page,shot,False,short)
            narrow, _ = layout(page,shot,True,short)
            count = frames(c)
            captions.append(f"{j}\n{stamp(tick)} --> {stamp(tick+count)}\n{c.title}\n{hint}\n\n")
            images = [cv2.imread(str(p)) for p in paths(folder,c,name)]
            for n in range(count):
                t = n/(count-1)
                src = images[min(len(images)-1,int(t*len(images)))]
                tick += 1
                for frame, stream, portrait in ((full,wide,False),(narrow,tall,True)):
                    draw(frame,src,c,t,tick/total,portrait)
                    stream.stdin.write(memoryview(frame))
    if wide.returncode or tall.returncode:
        raise RuntimeError("Encoding failed")
    cut.with_suffix(".srt").write_text("".join(captions),encoding="utf8")
    cut.with_name(cut.stem+"-narration-plan.json").write_text(json.dumps({
        "chapter_durations": [frames(s[2])/FPS for s in script] if short else [c.duration for c in TOUR.chapters],
        "club_promo":True}),encoding="utf8")
    release = build_release("teaser_"+KEY if short else KEY, video=cut, portrait=phone)
    print("Release", release.folder,flush=True)
    return cut


def player(full, teaser):
    """Keep the player local and portable with the two sibling release folders."""
    cuts = []
    for short, path in enumerate((full, teaser)):
        steps, chapters = [], []
        tick = 0
        captions = path.with_suffix(".srt").read_text(encoding="utf8").strip().split("\n\n")
        for (section, title, cue, _), block in zip(shots(short), captions, strict=True):
            _, timing, label, hint = block.splitlines()
            assert timing.startswith(stamp(tick))
            steps.append((tick/FPS, label, hint))
            if section > len(chapters):
                chapters.append((tick/FPS, label if short else title, hint))
            tick += frames(cue)
        files = [Path(os.path.relpath(p, full.parent)).as_posix()
                 for p in (path, path.with_stem(path.stem+"-vertical"))]
        cuts.append(dict(files=files, steps=steps, chapters=chapters))
    template = Path(__file__).with_name("watch.html").read_text(encoding="utf8")
    with (full.parent/"watch.html").open("x", encoding="utf8") as f:
        f.write(template.replace("__CUTS__", json.dumps(cuts).replace("</", "<\\/")))


def run(cmd):
    TOUR.selftest()
    if cmd == "show":
        print(TOUR.report())
        return 0
    cv2.setNumThreads(3)
    folder = Path(os.environ.get("DOMESIM_SOURCE", CACHE / "sources"))
    if not folder.is_dir():
        from .capture import collect
        collect(folder)
    for _,_,c,name in shots():
        for p in paths(folder,c,name):
            if not p.exists():
                raise FileNotFoundError(p)
    with stage() as page:
        if cmd == "stills":
            review(page,folder)
            return 0
        if cmd == "make":
            full = render(page,folder,False)
        teaser = render(page,folder,True)
        if cmd == "make":
            player(full, teaser)
    import medialib
    medialib.write_index()
    print("film made")
    return 0
