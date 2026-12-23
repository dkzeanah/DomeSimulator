"""Batch-post the finished films to YouTube, Facebook, Instagram and TikTok, each with its own copy and cover.

    py -3.12 website/scripts/social_upload.py manifest                 # list every film, its latest cut, what it is missing
    py -3.12 website/scripts/social_upload.py copy                     # write copy for films that have no release copy (DeepSeek, from captions)
    py -3.12 website/scripts/social_upload.py covers                   # pick or make a cover for every film
    py -3.12 website/scripts/social_upload.py status                   # what is posted where, what is left
    py -3.12 website/scripts/social_upload.py post youtube --limit 6 --dry-run
    py -3.12 website/scripts/social_upload.py post youtube --limit 6   # private by default
    py -3.12 website/scripts/social_upload.py post facebook --limit 10 # unpublished by default
    py -3.12 website/scripts/social_upload.py post tiktok --limit 5    # to your TikTok drafts (inbox) by default
    py -3.12 website/scripts/social_upload.py post instagram --limit 5 --public   # Instagram has no private mode
    py -3.12 website/scripts/social_upload.py playlist                 # the Level With Me episodes as one public YouTube playlist
    py -3.12 website/scripts/social_upload.py check meta|tiktok        # are the saved sign-ins good

What goes where (the manifest's `platforms` column, which you may edit by hand and which a rebuild keeps):
  youtube, facebook   the landscape cut, with the release copy's YouTube / Facebook block, captions and a cover image
  instagram, tiktok   the vertical cut (a film without one is left off), with the Instagram block as the caption

Nothing is ever posted twice: website/private/social/ledger.json records every post, and `post` skips what is in it.
Nothing is written into deliverables/ (it is append-only): copy and covers made here live in website/private/social/.

The library is G:/DomeSim/deliverables when that drive is present (it holds the renders), else this clone's
deliverables/; pass --library to choose. Setup for each platform is in website/SOCIAL_UPLOAD.md.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
ROOT = SITE.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT))

import export_episodes as EP  # noqa: E402  (release-copy reader, series rules, NOT_FILMS)
import medialib  # noqa: E402  (folder names: number, slug, version)

PRIVATE = SITE / "private"
WORK = PRIVATE / "social"
MANIFEST = WORK / "manifest.csv"
LEDGER = WORK / "ledger.json"
QUOTA = WORK / "youtube-quota.json"
COPY_DIR = WORK / "copy"
COVER_DIR = WORK / "covers"
META_FILE = PRIVATE / "meta.json"          # {"page_id", "page_token", "ig_user_id"}
TIKTOK_FILE = PRIVATE / "tiktok.json"      # {"client_key", "client_secret", "access_token", "refresh_token", ...}

DEFAULT_LIBRARIES = (Path("G:/DomeSim/deliverables"), ROOT / "deliverables")
PLATFORMS = ("youtube", "facebook", "instagram", "tiktok")
GRAPH = "https://graph.facebook.com/v23.0"
GRAPH_VIDEO = "https://graph-video.facebook.com/v23.0"
TIKTOK_API = "https://open.tiktokapis.com/v2"

# Platform limits the manifest checks against (seconds).
IG_MAX, TIKTOK_MAX = 15 * 60, 10 * 60
# YouTube Data API: default 10,000 units a day; an upload costs 1,600, captions 400, a thumbnail 50.
YT_DAY_UNITS, YT_UPLOAD_UNITS = 10_000, 1_600 + 400 + 50

FIELDS = ["seq", "slug", "version", "kind", "series", "title", "folder", "landscape", "vertical",
          "duration", "vertical_duration", "captions", "copy", "cover", "platforms", "note"]


# ---------------------------------------------------------------- small helpers

def library(arg: str | None) -> Path:
    if arg:
        p = Path(arg)
        if not p.is_dir():
            sys.exit(f"no library at {p}")
        return p
    for p in DEFAULT_LIBRARIES:
        if p.is_dir() and any(p.glob("0*-*")):
            return p
    sys.exit("no deliverables library found; pass --library <path>")


def probe(path: Path) -> dict:
    return EP.ffprobe(path)


def load_json(path: Path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else default


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def read_manifest() -> list[dict]:
    if not MANIFEST.is_file():
        sys.exit(f"no manifest yet: run `{Path(__file__).name} manifest` first")
    with MANIFEST.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_manifest(rows: list[dict]) -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    with MANIFEST.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------- the manifest

def build_manifest(lib: Path) -> None:
    """The newest finished iteration of every film, with its cuts, captions, copy and cover."""
    overrides = load_json(SITE / "episodes.overrides.json", {})
    exclude = EP.NOT_FILMS | set(overrides.get("exclude", []))
    titles = overrides.get("titles", {})
    old = {r["slug"]: r for r in read_manifest()} if MANIFEST.is_file() else {}

    by_slug: dict[str, list[tuple[int, int, Path]]] = {}
    for p in lib.iterdir():
        parsed = medialib.parse_folder(p.name) if p.is_dir() else None
        if parsed:
            seq, slug, version = parsed
            by_slug.setdefault(slug, []).append((version, seq, p))

    rows, skipped = [], []
    for slug, its in by_slug.items():
        if slug.startswith(".") or "silent" in slug:
            skipped.append((slug, "silent render")); continue
        if slug in exclude:
            skipped.append((slug, "not a film (export_episodes.NOT_FILMS or overrides)")); continue
        its.sort(key=lambda t: (-t[0], -t[1]))
        chosen = None
        for version, seq, folder in its:
            top = list(folder.glob("*.mp4"))
            mains = [p for p in top if "vertical" not in p.name and not p.name.startswith(".")]
            verts = [p for p in top if "vertical" in p.name and not p.name.startswith(".")]
            if mains or verts:
                chosen = (version, seq, folder, mains, verts); break
        if not chosen:
            continue                              # books, sheets, stills: not videos
        version, seq, folder, mains, verts = chosen
        main = max(mains, key=lambda p: (p.stem.startswith(slug), p.stat().st_size)) if mains else None
        vert = max(verts, key=lambda p: p.stat().st_size) if verts else None
        info = probe(main) if main else {"duration": 0}
        vinfo = probe(vert) if vert else {"duration": 0}
        dur = info["duration"] or vinfo["duration"]
        if dur < 10:
            skipped.append((slug, f"{dur:.0f} s long")); continue
        kind = "teaser" if "teaser" in slug else "film"
        srt = next((p for p in ([main.with_suffix(".srt")] if main else []) + sorted(folder.glob("*.srt"))
                    + sorted((folder / "release").glob("*.srt")) if p.is_file()), None)
        has_release = (folder / "release" / "description.md").is_file()
        copy_state = "release" if has_release else ("written" if (COPY_DIR / f"{slug}.md").is_file() else "missing")
        cover = cover_for(slug, folder)
        title = titles.get(slug) or EP.release_copy(folder).get("title") or EP._pretty(slug)

        # default platforms: films everywhere their cuts fit; teasers only on the vertical platforms
        plats = []
        if kind == "film":                       # a film with only a vertical cut still goes to YouTube and Facebook
            plats += ["youtube", "facebook"]
        if vert and vinfo["duration"] <= IG_MAX:
            plats.append("instagram")
        if vert and vinfo["duration"] <= TIKTOK_MAX:
            plats.append("tiktok")
        if kind == "teaser":
            plats = []                           # opt in by hand: a teaser beside its film is a duplicate post
        notes = []
        if version != its[0][0]:
            notes.append(f"v{its[0][0]} has no finished cut; v{version} used")
        if not srt:
            notes.append("no captions")
        if not vert:
            notes.append("no vertical cut")
        prev = old.get(slug, {})
        rows.append({
            "seq": f"{seq:04d}", "slug": slug, "version": version, "kind": kind,
            "series": EP.series_of(slug, has_release, overrides), "title": title,
            "folder": str(folder), "landscape": main.name if main else "", "vertical": vert.name if vert else "",
            "duration": f"{info['duration']:.0f}", "vertical_duration": f"{vinfo['duration']:.0f}" if vert else "",
            "captions": str(srt) if srt else "", "copy": copy_state, "cover": str(cover) if cover else "",
            # a hand edit of `platforms` survives a rebuild
            "platforms": prev.get("platforms", " ".join(plats)) if prev else " ".join(plats),
            "note": "; ".join(notes),
        })
    # an original that was re-made in the Cabin World or on the web engine is off by default: posting both is a duplicate
    slugs = {r["slug"] for r in rows}
    for r in rows:
        remake = next((f"{p}{r['slug']}" for p in ("cabin-", "web-") if f"{p}{r['slug']}" in slugs), None)
        if remake and r["slug"] not in old:
            r["platforms"] = ""
            r["note"] = "; ".join(filter(None, [f"re-made as {remake}; off by default", r["note"]]))
    rows.sort(key=lambda r: r["seq"])
    write_manifest(rows)
    films = [r for r in rows if r["kind"] == "film"]
    print(f"library   {lib}")
    print(f"manifest  {MANIFEST}")
    print(f"films     {len(films)}  (+ {len(rows) - len(films)} teasers, off by default)")
    print(f"copy      {sum(r['copy'] == 'release' for r in films)} from release copy, "
          f"{sum(r['copy'] == 'written' for r in films)} written here, {sum(r['copy'] == 'missing' for r in films)} missing")
    print(f"captions  {sum(bool(r['captions']) for r in films)} of {len(films)}")
    print(f"vertical  {sum(bool(r['vertical']) for r in films)} of {len(films)}")
    print(f"covers    {sum(bool(r['cover']) for r in films)} of {len(films)}")
    for p in PLATFORMS:
        print(f"  {p:<10} {sum(p in r['platforms'].split() for r in rows)} planned")
    silent = sum(why == "silent render" for _, why in skipped)
    print(f"skipped   {silent} silent renders, and (older versions are not counted):")
    for s, why in sorted(skipped):
        if why != "silent render":
            print(f"  {s:<60} {why}")


# ---------------------------------------------------------------- copy

def sections(text: str) -> dict[str, str]:
    """The copy under each '## <Platform>' heading of a description.md: its fenced block, or the plain text to the next heading."""
    out = {}
    parts = re.split(r"^##\s+(.+?)\s*$", text, flags=re.M)
    for name, body in zip(parts[1::2], parts[2::2]):
        key = name.strip().lower()
        if key not in PLATFORMS:
            continue
        fenced = re.search(r"```[^\n]*\n(.*?)```", body, re.S)
        out[key] = (fenced.group(1) if fenced else body).strip()
    return out


def copy_for(row: dict) -> dict[str, str]:
    """{'youtube': ..., 'facebook': ..., 'instagram': ..., 'tiktok': ...} for a manifest row."""
    folder = Path(row["folder"])
    src = folder / "release" / "description.md"
    if not src.is_file():
        src = COPY_DIR / f"{row['slug']}.md"
    if not src.is_file():
        return {}
    s = sections(src.read_text(encoding="utf-8", errors="replace"))
    s = {k: re.sub(r"^\*\*Title:\*\*.*\n+", "", v) for k, v in s.items()}   # a markdown title line is not copy
    if "instagram" not in s and "facebook" in s:
        s["instagram"] = s["facebook"]
    if "tiktok" not in s and "instagram" in s:
        s["tiktok"] = s["instagram"].replace("Full film in bio.", "Full film on YouTube.")
    return s


def srt_text(path: Path, limit: int = 60_000) -> str:
    lines = [ln.strip() for ln in path.read_text(encoding="utf-8", errors="replace").splitlines()]
    words = [ln for ln in lines if ln and not ln.isdigit() and "-->" not in ln]
    return " ".join(words)[:limit]


COPY_SYSTEM = """You write the social copy for short educational films about building geodesic and wedge domes from \
whole trees with hand tools. The voice is the films' own: plain, concrete, exact, slightly dry; no hype, no emoji, \
no exclamation marks, no clickbait. Every claim and every number must come from the transcript; never add a figure \
the transcript does not say. Hashtags: 6 to 9, lower case, each one word with no spaces (#wholetrees, not #whole trees), all on the last line."""

COPY_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["title", "youtube", "facebook", "instagram", "tiktok"],
    "properties": {
        "title": {"type": "string", "description": "the film's title, at most 90 characters"},
        "youtube": {"type": "string", "description": "a hook line, a 2-4 sentence summary, a short 'In this film:' list, then the hashtags on the last line"},
        "facebook": {"type": "string", "description": "a hook line, the summary, then the hashtags"},
        "instagram": {"type": "string", "description": "a hook line, up to three short lines, 'Full film in bio.', then the hashtags; under 2,000 characters"},
        "tiktok": {"type": "string", "description": "one or two short lines and 4-6 hashtags; under 300 characters"},
    },
}


def fix_tags(text: str) -> str:
    """A hashtag line where a model wrote '#whole trees': join each tag's words so every tag is one word."""
    lines = text.rstrip().splitlines()
    if lines and lines[-1].lstrip().startswith("#"):
        tags = [re.sub(r"[^\w]", "", t) for t in lines[-1].split("#")]
        lines[-1] = " ".join(f"#{t.lower()}" for t in tags if t)
    return "\n".join(lines)


def write_copy(rows: list[dict], only: set[str], dry: bool) -> None:
    todo = [r for r in rows if r["copy"] == "missing" and (not only or r["slug"] in only)
            and r["platforms"].strip()]
    print(f"{len(todo)} films have no release copy")
    if not todo or dry:
        for r in todo:
            print(f"  {r['slug']}{'' if r['captions'] else '  (no captions: copy from the title only)'}")
        return
    from project_agent import config as llm      # the repo's DeepSeek settings: DEEPSEEK_API_KEY, base, model
    import urllib.error
    import urllib.request
    if not llm.llm_api_key():
        sys.exit("no DeepSeek key: set DEEPSEEK_API_KEY")
    schema = {k: v["description"] for k, v in COPY_SCHEMA["properties"].items()}
    COPY_DIR.mkdir(parents=True, exist_ok=True)
    for r in todo:
        transcript = srt_text(Path(r["captions"])) if r["captions"] else ""
        prompt = (f"Film title (working): {r['title']}\nSeries: {r['series']}\nLength: {int(float(r['duration'] or 0)) // 60} min\n\n"
                  + (f"Transcript of the narration:\n<transcript>\n{transcript}\n</transcript>" if transcript else
                     "There is no transcript. Write short, modest copy from the title alone and make no specific claims.")
                  + "\n\nReply with one JSON object with exactly these string fields:\n" + json.dumps(schema, indent=1))
        body = {"model": llm.llm_model(), "temperature": 0.7, "max_tokens": 4000, "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": COPY_SYSTEM + " Output only the JSON object."},
                             {"role": "user", "content": prompt}]}
        req = urllib.request.Request(llm.llm_api_base() + "/chat/completions", data=json.dumps(body).encode("utf-8"),
                                     headers={"Authorization": f"Bearer {llm.llm_api_key()}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                text = json.loads(resp.read().decode("utf-8"))["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as exc:
            print(f"  {r['slug']}: DeepSeek error {exc.code}: {exc.read()[:200]!r}"); continue
        except urllib.error.URLError as exc:
            sys.exit(f"network error reaching DeepSeek: {exc.reason}")
        m = re.search(r"\{.*\}", text, re.S)
        text = m.group(0) if m else text
        try:
            c = json.loads(text)
            missing = [k for k in COPY_SCHEMA["required"] if not isinstance(c.get(k), str) or not c[k].strip()]
        except json.JSONDecodeError:
            missing = ["(not JSON)"]
        if missing:
            print(f"  {r['slug']}: reply lacked {', '.join(missing)}; skipped (run again to retry)"); continue
        md = [f"# {c['title'].strip()} -- release copy", "",
              f"Written by DeepSeek ({llm.llm_model()}) from the film's captions ({Path(r['captions']).name if r['captions'] else 'none'}) "
              f"by website/scripts/social_upload.py on {now()[:10]}. Check it before posting.", ""]
        for name in ("YouTube", "Facebook", "Instagram", "TikTok"):
            md += [f"## {name}", "", "```", fix_tags(c[name.lower()].strip()), "```", ""]
        (COPY_DIR / f"{r['slug']}.md").write_text("\n".join(md), encoding="utf-8")
        r["copy"] = "written"
        print(f"  {r['slug']}: written")
        write_manifest(rows)                      # keep progress if stopped part way


# ---------------------------------------------------------------- covers

def cover_for(slug: str, folder: Path) -> Path | None:
    made = COVER_DIR / f"{slug}.jpg"
    if made.is_file():
        return made
    return None


def _detail(img) -> float:
    """How much there is to look at: edge energy on a small grey copy (title cards and black frames score low)."""
    from PIL import ImageFilter, ImageStat
    g = img.convert("L").resize((320, 180))
    edges = ImageStat.Stat(g.filter(ImageFilter.FIND_EDGES)).mean[0]
    light = ImageStat.Stat(g).mean[0]
    return edges * (0.3 if light < 35 or light > 225 else 1.0)


def _frames(video: Path, duration: float, n: int = 8) -> list:
    from PIL import Image
    import io
    out = []
    for i in range(n):
        t = duration * (0.12 + 0.76 * i / max(n - 1, 1))
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1",
                            "-f", "image2pipe", "-vcodec", "mjpeg", "-"], capture_output=True)
        if r.returncode == 0 and r.stdout:
            out.append(Image.open(io.BytesIO(r.stdout)).convert("RGB"))
    return out


def _title_card(img, title: str):
    """1280x720 with the title set large over a dark band at the bottom: readable at phone-thumbnail size."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1280, 720
    img = img.copy()
    img.thumbnail((W * 2, H * 2))
    scale = max(W / img.width, H / img.height)
    img = img.resize((math.ceil(img.width * scale), math.ceil(img.height * scale)))
    left, top = (img.width - W) // 2, (img.height - H) // 2
    img = img.crop((left, top, left + W, top + H))
    shade = Image.new("L", (1, H))
    for y in range(H):
        shade.putpixel((0, y), int(215 * max(0.0, (y - H * 0.45) / (H * 0.55)) ** 1.3))
    img.paste(Image.new("RGB", (W, H), (8, 8, 10)), (0, 0), shade.resize((W, H)))
    draw = ImageDraw.Draw(img)
    font_path = next((p for p in ("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf") if Path(p).is_file()), None)
    size = 92
    while True:
        font = ImageFont.truetype(font_path, size) if font_path else ImageFont.load_default()
        words, lines, cur = title.split(), [], ""
        for w in words:
            trial = f"{cur} {w}".strip()
            if draw.textlength(trial, font=font) <= W - 120:
                cur = trial
            else:
                lines.append(cur); cur = w
        lines.append(cur)
        if len(lines) <= 3 or size <= 52:
            break
        size -= 8
    y = H - 60 - len(lines) * int(size * 1.12)
    for ln in lines:
        draw.text((60 + 3, y + 3), ln, font=font, fill=(0, 0, 0))
        draw.text((60, y), ln, font=font, fill=(250, 246, 236))
        y += int(size * 1.12)
    return img


def make_covers(rows: list[dict], force: bool) -> None:
    from PIL import Image
    COVER_DIR.mkdir(parents=True, exist_ok=True)
    for r in rows:
        if not r["platforms"].strip() or (r["cover"] and not force):
            continue
        folder = Path(r["folder"])
        stills = sorted((folder / "release" / "thumbnails").glob("*.jpg"))
        candidates = []
        for p in stills:
            try:
                candidates.append(Image.open(p).convert("RGB"))
            except OSError:
                pass
        video = folder / (r["landscape"] or r["vertical"])
        if len(candidates) < 3 and video.is_file():
            candidates += _frames(video, float(r["duration"] or r["vertical_duration"] or 60))
        if not candidates:
            print(f"  {r['slug']}: no frame to use"); continue
        best = max(candidates, key=_detail)
        out = COVER_DIR / f"{r['slug']}.jpg"
        _title_card(best, r["title"]).save(out, "JPEG", quality=88, optimize=True)
        r["cover"] = str(out)
        print(f"  {r['slug']}: {out.name} ({out.stat().st_size // 1024} KB, from {'a chapter still' if stills else 'the cut'})")
        write_manifest(rows)


# ---------------------------------------------------------------- the ledger

def ledger() -> dict:
    return load_json(LEDGER, {})


def record(slug: str, platform: str, entry: dict) -> None:
    led = ledger()
    led.setdefault(slug, {})[platform] = {**entry, "at": now()}
    save_json(LEDGER, led)


# ---------------------------------------------------------------- YouTube

def yt_quota_left() -> int:
    q = load_json(QUOTA, {})
    # the quota resets at midnight Pacific; UTC-8 is near enough to keep under it
    key = (datetime.now(timezone.utc).timestamp() - 8 * 3600) // 86400
    return YT_DAY_UNITS - (q.get("used", 0) if q.get("day") == key else 0)


def yt_spend(units: int) -> None:
    key = (datetime.now(timezone.utc).timestamp() - 8 * 3600) // 86400
    q = load_json(QUOTA, {})
    used = q.get("used", 0) if q.get("day") == key else 0
    save_json(QUOTA, {"day": key, "used": used + units})


def post_youtube(row: dict, copy: dict, privacy: str) -> dict:
    import youtube_upload as YU
    from googleapiclient.http import MediaFileUpload
    from googleapiclient.errors import HttpError
    # No guessing at the quota: upload until YouTube itself refuses (quota or the channel's daily upload limit).
    yt = YU.service()
    body_text = copy.get("youtube", "")
    tags = re.findall(r"#(\w+)", body_text)
    body = {"snippet": {"title": row["title"][:100], "description": body_text[:5000], "tags": tags[:30],
                        "categoryId": "27", "defaultLanguage": "en", "defaultAudioLanguage": "en"},
            "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}}
    cut = Path(row["folder"]) / (row["landscape"] or row["vertical"])
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(cut), mimetype="video/mp4", chunksize=16 << 20, resumable=True))
    resp = None
    try:
        while resp is None:
            status, resp = req.next_chunk()
            if status:
                print(f"    {status.progress() * 100:.0f}%", end="\r", flush=True)
    except HttpError as exc:
        reason = (exc.error_details[0].get("reason", "") if exc.error_details else "") or str(exc)
        if exc.resp.status in (400, 403) and any(k in reason for k in ("quotaExceeded", "uploadLimitExceeded", "rateLimitExceeded", "quota")):
            raise QuotaDone(f"YouTube says the day's limit is reached ({reason}); run the same command tomorrow") from exc
        raise
    yt_spend(1600)
    vid = resp["id"]
    entry = {"id": vid, "url": f"https://youtu.be/{vid}", "privacy": privacy, "file": cut.name}
    record(row["slug"], "youtube", entry)
    if row["captions"]:
        try:
            yt.captions().insert(part="snippet", body={"snippet": {"videoId": vid, "language": "en", "name": "English"}},
                                 media_body=MediaFileUpload(row["captions"], mimetype="application/octet-stream")).execute()
            yt_spend(400)
        except Exception as exc:  # noqa: BLE001 -- the video is up; say what did not land
            print(f"    captions not added: {exc}")
    if row["cover"]:
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(row["cover"], mimetype="image/jpeg")).execute()
            yt_spend(50)
        except Exception as exc:  # noqa: BLE001
            print(f"    cover not set (custom thumbnails need a phone-verified channel): {exc}")
    # the website plays films from youtube.json: record it there too
    table = YU.load_table()
    if row["slug"] not in table:
        table[row["slug"]] = {"id": vid} if row["slug"] in YU.published() else {
            "id": vid, "title": row["title"], "description": EP.release_copy(Path(row["folder"])).get("description", ""),
            "chapters": EP.release_copy(Path(row["folder"])).get("chapters", []),
            "duration": float(row["duration"] or 0), "series": row["series"]}
        YU.save_table(table)
    return entry


# ---------------------------------------------------------------- Meta: Facebook Page and Instagram

def meta() -> dict:
    m = load_json(META_FILE, {})
    if not m.get("page_token") or not m.get("page_id"):
        sys.exit(f"no Meta sign-in at {META_FILE}: see website/SOCIAL_UPLOAD.md")
    return m


def _requests():
    import requests
    return requests


def _ok(resp) -> dict:
    try:
        data = resp.json()
    except ValueError:
        data = {"raw": resp.text[:300]}
    if resp.status_code >= 400 or (isinstance(data, dict) and "error" in data):
        err = data.get("error", data) if isinstance(data, dict) else data
        raise RuntimeError(f"HTTP {resp.status_code}: {err}")
    return data


def post_facebook(row: dict, copy: dict, publish: bool) -> dict:
    """The landscape cut to the Page, uploaded in chunks; unpublished unless --public."""
    rq, m = _requests(), meta()
    cut = Path(row["folder"]) / (row["landscape"] or row["vertical"])
    size = cut.stat().st_size
    url = f"{GRAPH_VIDEO}/{m['page_id']}/videos"
    tok = {"access_token": m["page_token"]}
    start = _ok(rq.post(url, data={**tok, "upload_phase": "start", "file_size": size}, timeout=60))
    session, vid = start["upload_session_id"], start["video_id"]
    lo, hi = int(start["start_offset"]), int(start["end_offset"])
    with cut.open("rb") as f:
        while lo < hi:
            f.seek(lo)
            chunk = f.read(hi - lo)
            for attempt in range(5):
                try:
                    r = _ok(rq.post(url, data={**tok, "upload_phase": "transfer", "upload_session_id": session,
                                                "start_offset": lo}, files={"video_file_chunk": ("chunk", chunk)}, timeout=600))
                    break
                except (RuntimeError, OSError) as exc:
                    if attempt == 4:
                        raise
                    print(f"    retrying chunk at {lo}: {exc}"); time.sleep(5 * (attempt + 1))
            lo, hi = int(r["start_offset"]), int(r["end_offset"])
            print(f"    {lo * 100 // size}%", end="\r", flush=True)
    _ok(rq.post(url, data={**tok, "upload_phase": "finish", "upload_session_id": session,
                           "title": row["title"][:250], "description": copy.get("facebook", copy.get("youtube", "")),
                           "published": "true" if publish else "false"}, timeout=120))
    if row["cover"]:
        try:
            with open(row["cover"], "rb") as img:
                _ok(rq.post(f"{GRAPH}/{vid}/thumbnails", data={**tok, "is_preferred": "true"},
                            files={"source": ("cover.jpg", img, "image/jpeg")}, timeout=120))
        except RuntimeError as exc:
            print(f"    cover not set: {exc}")
    entry = {"id": vid, "url": f"https://www.facebook.com/{vid}", "published": publish, "file": cut.name}
    record(row["slug"], "facebook", entry)
    return entry


def post_instagram(row: dict, copy: dict) -> dict:
    """The vertical cut as a Reel. Instagram has no private or draft state: this is public when it finishes."""
    rq, m = _requests(), meta()
    if not m.get("ig_user_id"):
        sys.exit(f"no ig_user_id in {META_FILE}: see website/SOCIAL_UPLOAD.md")
    cut = Path(row["folder"]) / row["vertical"]
    tok = m["page_token"]
    caption = copy.get("instagram", "")[:2200]
    container = _ok(rq.post(f"{GRAPH}/{m['ig_user_id']}/media", data={
        "access_token": tok, "media_type": "REELS", "upload_type": "resumable", "caption": caption,
        "share_to_feed": "true", "thumb_offset": str(cover_offset_ms(row))}, timeout=60))
    cid = container["id"]
    with cut.open("rb") as f:
        _ok(rq.post(container["uri"], data=f, timeout=1800, headers={
            "Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(cut.stat().st_size)}))
    for _ in range(120):                         # Instagram processes the video before it can be published
        st = _ok(rq.get(f"{GRAPH}/{cid}", params={"fields": "status_code,status", "access_token": tok}, timeout=60))
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram could not process it: {st.get('status')}")
        time.sleep(10)
    else:
        raise RuntimeError("Instagram was still processing after 20 minutes; run again later")
    media = _ok(rq.post(f"{GRAPH}/{m['ig_user_id']}/media_publish", data={"creation_id": cid, "access_token": tok}, timeout=120))
    link = _ok(rq.get(f"{GRAPH}/{media['id']}", params={"fields": "permalink", "access_token": tok}, timeout=60)).get("permalink", "")
    entry = {"id": media["id"], "url": link, "published": True, "file": cut.name}
    record(row["slug"], "instagram", entry)
    return entry


def cover_offset_ms(row: dict) -> int:
    """Instagram and TikTok take a moment of the video as the cover, not an image: a third of the way in."""
    d = float(row["vertical_duration"] or row["duration"] or 30)
    return int(d * 1000 / 3)


# ---------------------------------------------------------------- TikTok

def tiktok_token() -> str:
    t = load_json(TIKTOK_FILE, {})
    if not t.get("access_token"):
        sys.exit(f"no TikTok sign-in at {TIKTOK_FILE}: run `{Path(__file__).name} login tiktok` (see website/SOCIAL_UPLOAD.md)")
    if t.get("expires_at", 0) - 300 < time.time() and t.get("refresh_token"):
        rq = _requests()
        r = _ok(rq.post(f"{TIKTOK_API}/oauth/token/", data={
            "client_key": t["client_key"], "client_secret": t["client_secret"],
            "grant_type": "refresh_token", "refresh_token": t["refresh_token"]}, timeout=60))
        t.update(access_token=r["access_token"], refresh_token=r.get("refresh_token", t["refresh_token"]),
                 expires_at=time.time() + int(r.get("expires_in", 86400)))
        save_json(TIKTOK_FILE, t)
    return t["access_token"]


def tiktok_login() -> None:
    """One-time sign-in: opens TikTok in your browser and catches the redirect on localhost (PKCE, desktop app)."""
    import base64, hashlib, http.server, secrets, urllib.parse, webbrowser
    t = load_json(TIKTOK_FILE, {})
    if not t.get("client_key") or not t.get("client_secret"):
        import getpass
        print("From developers.tiktok.com -> your app -> App details (Sandbox or Production):")
        t["client_key"] = re.sub(r"\s", "", input("  Client key: "))
        t["client_secret"] = re.sub(r"\s", "", getpass.getpass("  Client secret (hidden): "))
        if not t["client_key"] or not t["client_secret"]:
            sys.exit("both the client key and the client secret are needed")
        TIKTOK_FILE.write_text(json.dumps(t, indent=2), encoding="utf-8")
    port = int(t.get("redirect_port", 8789))
    redirect = f"http://localhost:{port}/callback/"
    verifier = secrets.token_urlsafe(64)
    challenge = hashlib.sha256(verifier.encode()).hexdigest()      # TikTok's desktop PKCE uses the hex digest
    state = secrets.token_urlsafe(16)
    url = "https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode({
        "client_key": t["client_key"], "scope": "user.info.basic,video.upload,video.publish",
        "response_type": "code", "redirect_uri": redirect, "state": state,
        "code_challenge": challenge, "code_challenge_method": "S256"})
    got: dict = {}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            got.update({k: v[0] for k, v in q.items()})
            self.send_response(200); self.end_headers()
            self.wfile.write(b"Signed in to TikTok. You can close this tab.")

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", port), H)
    print(f"opening {url[:80]}...")
    webbrowser.open(url)
    srv.handle_request()
    if got.get("state") != state or "code" not in got:
        sys.exit(f"TikTok did not sign in: {got}")
    rq = _requests()
    r = _ok(rq.post(f"{TIKTOK_API}/oauth/token/", data={
        "client_key": t["client_key"], "client_secret": t["client_secret"], "code": got["code"],
        "grant_type": "authorization_code", "redirect_uri": redirect, "code_verifier": verifier}, timeout=60))
    t.update(access_token=r["access_token"], refresh_token=r.get("refresh_token"), open_id=r.get("open_id"),
             scope=r.get("scope"), expires_at=time.time() + int(r.get("expires_in", 86400)))
    save_json(TIKTOK_FILE, t)
    print(f"signed in; scopes: {t['scope']}")


def post_tiktok(row: dict, copy: dict, direct: bool, privacy: str) -> dict:
    """The vertical cut to TikTok. Default: your drafts (inbox), where you add sounds and post it yourself.
    --direct posts it, at SELF_ONLY privacy unless --public (an unaudited app can only post SELF_ONLY)."""
    rq, tok = _requests(), tiktok_token()
    cut = Path(row["folder"]) / row["vertical"]
    size = cut.stat().st_size
    chunk = size if size <= 64 << 20 else 32 << 20
    count = max(1, size // chunk)
    source = {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": chunk, "total_chunk_count": count}
    head = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8"}
    if direct:
        info = _ok(rq.post(f"{TIKTOK_API}/post/publish/creator_info/query/", headers=head, timeout=60))["data"]
        allowed = info.get("privacy_level_options", [])
        level = privacy if privacy in allowed else ("SELF_ONLY" if "SELF_ONLY" in allowed else allowed[0])
        body = {"post_info": {"title": copy.get("tiktok", row["title"])[:2200], "privacy_level": level,
                              "video_cover_timestamp_ms": cover_offset_ms(row)}, "source_info": source}
        init = _ok(rq.post(f"{TIKTOK_API}/post/publish/video/init/", headers=head, json=body, timeout=60))["data"]
    else:
        init = _ok(rq.post(f"{TIKTOK_API}/post/publish/inbox/video/init/", headers=head,
                           json={"source_info": source}, timeout=60))["data"]
    with cut.open("rb") as f:
        for i in range(count):
            lo = i * chunk
            hi = size - 1 if i == count - 1 else lo + chunk - 1   # the last chunk takes the remainder
            f.seek(lo)
            data = f.read(hi - lo + 1)
            r = rq.put(init["upload_url"], data=data, timeout=1800, headers={
                "Content-Type": "video/mp4", "Content-Length": str(len(data)), "Content-Range": f"bytes {lo}-{hi}/{size}"})
            if r.status_code not in (200, 201, 206):
                raise RuntimeError(f"TikTok upload chunk {i + 1}/{count}: HTTP {r.status_code} {r.text[:200]}")
            print(f"    {(i + 1) * 100 // count}%", end="\r", flush=True)
    status = {}
    for _ in range(60):
        status = _ok(rq.post(f"{TIKTOK_API}/post/publish/status/fetch/", headers=head,
                             json={"publish_id": init["publish_id"]}, timeout=60)).get("data", {})
        if status.get("status") in ("SEND_TO_USER_INBOX", "PUBLISH_COMPLETE", "FAILED"):
            break
        time.sleep(10)
    if status.get("status") == "FAILED":
        raise RuntimeError(f"TikTok: {status.get('fail_reason')}")
    entry = {"id": init["publish_id"], "status": status.get("status"), "mode": "direct" if direct else "drafts",
             "file": cut.name, "caption": "" if direct else copy.get("tiktok", "")}
    record(row["slug"], "tiktok", entry)
    return entry


# ---------------------------------------------------------------- post

class QuotaDone(Exception):
    pass


def post(platform: str, rows: list[dict], a) -> None:
    led = ledger()
    on_site = set()
    if platform == "youtube":       # a film the site already plays from YouTube is already up, uploaded by hand or by youtube_upload.py
        import youtube_upload as YU
        on_site = {k for k, v in YU.load_table().items() if not k.startswith("_") and isinstance(v, dict) and v.get("id")}
    queue = [r for r in rows if platform in r["platforms"].split() and platform not in led.get(r["slug"], {})
             and r["slug"] not in on_site and (not a.only or r["slug"] in a.only)]
    need = "vertical" if platform in ("instagram", "tiktok") else "landscape"
    ready, blocked = [], []
    for r in queue:
        c = copy_for(r)
        why = ("no copy (run `copy`)" if not c else "no cover (run `covers`)" if platform in ("youtube", "facebook") and not r["cover"]
               else f"no {need} cut" if not (r[need] or (need == "landscape" and r["vertical"])) else "")
        (blocked if why else ready).append((r, c, why))
    if platform == "instagram" and not a.public and not a.dry_run:
        sys.exit("Instagram has no private or draft upload: every Reel goes live when it finishes. "
                 "Pass --public to post, after checking the copy in `post instagram --dry-run`.")
    print(f"{platform}: {len(ready)} ready, {len(blocked)} blocked, {sum(platform in v for v in led.values())} already posted")
    for r, _, why in blocked:
        print(f"  blocked  {r['slug']}: {why}")
    ready = ready[: a.limit] if a.limit else ready
    if platform == "youtube":
        print("  YouTube: uploading until YouTube reports the day's limit; the rest go tomorrow")
    for r, c, _ in ready:
        cut = r[need] or r["vertical"]
        head = (c.get(platform) or c.get("youtube", "")).splitlines()[0] if c else ""
        print(f"  {'would post' if a.dry_run else 'posting'}  {r['slug']}  [{cut}]  {head[:70]}")
        if a.dry_run:
            if a.verbose:
                print("    " + (c.get(platform) or "").replace("\n", "\n    ")[:1500])
            continue
        try:
            if platform == "youtube":
                e = post_youtube(r, c, "public" if a.public else a.privacy)
            elif platform == "facebook":
                e = post_facebook(r, c, a.public)
            elif platform == "instagram":
                e = post_instagram(r, c)
            else:
                e = post_tiktok(r, c, a.direct, "PUBLIC_TO_EVERYONE" if a.public else "SELF_ONLY")
            print(f"    done     {e.get('url') or e.get('status') or e['id']}")
            if e.get("caption"):
                print("    in TikTok, open Drafts and paste this caption:\n      " + e["caption"].replace("\n", "\n      "))
        except QuotaDone as exc:
            print(f"  stopped: {exc}"); return
        except Exception as exc:  # noqa: BLE001 -- one film failing must not stop the batch; the ledger keeps it unposted
            print(f"    FAILED   {exc}")
        if a.gap:
            time.sleep(a.gap)


def status(rows: list[dict]) -> None:
    led = ledger()
    print(f"{'film':<58} " + " ".join(f"{p[:4]:>5}" for p in PLATFORMS))
    for r in rows:
        if not r["platforms"].strip():
            continue
        cells = []
        for p in PLATFORMS:
            cells.append("  yes" if p in led.get(r["slug"], {}) else ("    ." if p in r["platforms"].split() else "     "))
        print(f"{r['slug'][:58]:<58} " + " ".join(cells))
    for p in PLATFORMS:
        planned = sum(p in r["platforms"].split() for r in rows)
        print(f"  {p:<10} {sum(p in v for v in led.values())} of {planned} posted")


def meta_login(app_id: str = "") -> None:
    """Turn a short-lived user token from Graph API Explorer into a Page token that does not expire,
    find the Page's Instagram account, and save meta.json. Everything is typed here, never pasted into a chat."""
    import getpass
    rq = _requests()
    print("From developers.facebook.com -> your app -> App settings -> Basic:")
    while not re.fullmatch(r"\d{10,20}", app_id):
        if app_id:
            print(f"  '{app_id}' is not an App ID: it is a long number (15-16 digits) at the top of App settings -> Basic")
        app_id = re.sub(r"\s", "", input("  App ID: "))
    print(f"  App ID {app_id}")
    secret = ""
    while not re.fullmatch(r"[0-9a-f]{32}", secret):
        if secret:
            print(f"  that App secret is {len(secret)} characters; it should be 32 letters and digits (click Show, then copy it)")
        secret = re.sub(r"\s", "", getpass.getpass("  App secret (hidden): ")).lower()
    print("From Graph API Explorer (that app, the permissions in SOCIAL_UPLOAD.md, Generate Access Token):")
    short = ""
    while len(short) < 100:
        if short:
            print(f"  that token is only {len(short)} characters; copy the whole Access Token box (it starts EAA)")
        short = re.sub(r"\s", "", getpass.getpass("  User access token (hidden): "))
    long = _ok(rq.get(f"{GRAPH}/oauth/access_token", params={
        "grant_type": "fb_exchange_token", "client_id": app_id, "client_secret": secret,
        "fb_exchange_token": short}, timeout=60))["access_token"]
    pages = _ok(rq.get(f"{GRAPH}/me/accounts", params={
        "fields": "id,name,access_token,tasks,instagram_business_account{id,username}", "access_token": long},
        timeout=60)).get("data", [])
    if not pages:
        sys.exit("that token sees no Pages: tick your Page when Facebook asks which Pages the app may use")
    for i, pg in enumerate(pages, 1):
        ig = pg.get("instagram_business_account") or {}
        print(f"  {i}. {pg['name']}  (Instagram: {'@' + ig['username'] if ig.get('username') else 'none linked'})")
    pick = pages[0] if len(pages) == 1 else pages[int(input("Which Page? ").strip()) - 1]
    ig = pick.get("instagram_business_account") or {}
    if "CREATE_CONTENT" not in pick.get("tasks", []):
        print(f"  warning: your role on {pick['name']} cannot create content ({', '.join(pick.get('tasks', [])) or 'no tasks'})")
    data = {"page_id": pick["id"], "page_name": pick["name"], "page_token": pick["access_token"],
            "ig_user_id": ig.get("id", ""), "ig_username": ig.get("username", ""), "app_id": app_id}
    META_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"saved {META_FILE} (Page {pick['name']}" + (f", Instagram @{ig['username']})" if ig else ", no Instagram linked)"))
    if not ig:
        print("Instagram: link a Business or Creator account to this Page, then run `login meta` again")


def check(which: str) -> None:
    rq = _requests()
    if which == "meta":
        m = meta()
        page = _ok(rq.get(f"{GRAPH}/{m['page_id']}", params={"fields": "name", "access_token": m["page_token"]}, timeout=30))
        print(f"Facebook Page: {page.get('name')}")
        info = _ok(rq.get(f"{GRAPH}/debug_token", params={"input_token": m["page_token"], "access_token": m["page_token"]},
                          timeout=30)).get("data", {})
        have = set(info.get("scopes", []))
        print(f"Token: {info.get('type', '?')} token, expires {'never' if not info.get('expires_at') else datetime.fromtimestamp(info['expires_at']).isoformat(' ', 'minutes')}")
        need = ["pages_show_list", "pages_read_engagement", "pages_manage_posts",
                "instagram_basic", "instagram_content_publish"]
        print("Permissions: " + ", ".join(f"{s} {'ok' if s in have else 'MISSING'}" for s in need)
              + (", publish_video ok" if "publish_video" in have else ""))
        if m.get("ig_user_id"):
            ig = _ok(rq.get(f"{GRAPH}/{m['ig_user_id']}", params={"fields": "username", "access_token": m["page_token"]}, timeout=30))
            print(f"Instagram: @{ig.get('username')}")
    elif which == "tiktok":
        head = {"Authorization": f"Bearer {tiktok_token()}"}
        u = _ok(rq.get(f"{TIKTOK_API}/user/info/", params={"fields": "display_name"}, headers=head, timeout=30))
        print(f"TikTok: {u['data']['user'].get('display_name')}")
    elif which == "youtube":
        import youtube_upload as YU
        ch = YU.service().channels().list(part="snippet", mine=True).execute()
        print(f"YouTube: {ch['items'][0]['snippet']['title']}")


# ---------------------------------------------------------------- command line

# ---------------------------------------------------------------- playlists

PLAYLISTS = SITE / "playlists.json"   # committed: the site reads it for the series page's play-all player


def make_playlist(series: str, key: str, title: str, description: str, privacy: str, dry: bool) -> None:
    """One YouTube playlist holding a series' episodes in episode order, made once and topped up after.
    Its id goes in website/playlists.json under `key`, where the site's series page finds it."""
    import youtube_upload as YU
    eps = [e for e in json.loads((SITE / "src" / "generated" / "episodes.json").read_text(encoding="utf-8"))["episodes"]
           if e["series"] == series]
    table = YU.load_table()
    ids = [(e["slug"], (table.get(e["slug"]) or {}).get("id")) for e in eps]
    missing = [s for s, i in ids if not i]
    ids = [i for _, i in ids if i]
    print(f"{series}: {len(eps)} episodes, {len(ids)} on YouTube" + (f"; not yet: {', '.join(missing)}" if missing else ""))
    if not ids:
        sys.exit("nothing to put in a playlist")
    lists = load_json(PLAYLISTS, {})
    have = lists.get(key, {})
    cost = (0 if have.get("id") else 50) + 1 + 50 * len(ids) + 1
    if dry:
        print(f"would {'top up ' + have['id'] if have.get('id') else 'create'} \"{title}\" ({privacy}); at most {cost} quota units")
        return
    if yt_quota_left() < cost:
        sys.exit(f"needs up to {cost} quota units; {yt_quota_left()} left today")
    yt = YU.service()
    # a video that is not public shows to nobody else in a public playlist: say so
    st = yt.videos().list(part="status", id=",".join(ids)).execute(); yt_spend(1)
    seen = {v["id"]: v["status"]["privacyStatus"] for v in st.get("items", [])}
    for i in ids:
        if seen.get(i) != "public":
            print(f"  note: {i} is {seen.get(i, 'not found')}, so viewers will not see it in the playlist")
    pid = have.get("id")
    if pid:
        yt.playlists().update(part="snippet,status", body={"id": pid, "snippet": {"title": title, "description": description,
                              "defaultLanguage": "en"}, "status": {"privacyStatus": privacy}}).execute(); yt_spend(50)
    else:
        r = yt.playlists().insert(part="snippet,status", body={"snippet": {"title": title, "description": description,
                                  "defaultLanguage": "en"}, "status": {"privacyStatus": privacy}}).execute(); yt_spend(50)
        pid = r["id"]
        print(f"made playlist {pid}")
        lists[key] = {"series": series, "id": pid, "title": title}      # kept at once: a rerun tops this one up
        PLAYLISTS.write_text(json.dumps(lists, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    from googleapiclient.errors import HttpError
    already: list[str] = []
    for wait in (0, 10, 20, 30, 60):              # a new playlist takes a little while to be found
        time.sleep(wait)
        try:
            items = yt.playlistItems().list(part="contentDetails", playlistId=pid, maxResults=50).execute(); yt_spend(1)
            already = [it["contentDetails"]["videoId"] for it in items.get("items", [])]
            break
        except HttpError as exc:
            if exc.resp.status != 404:
                raise
            print(f"  playlist {pid} not found yet; waiting")
    else:
        sys.exit(f"YouTube still cannot find playlist {pid}; run this again in a few minutes")
    for n, vid in enumerate(ids):
        if vid in already:
            continue
        yt.playlistItems().insert(part="snippet", body={"snippet": {"playlistId": pid, "position": n,
                                  "resourceId": {"kind": "youtube#video", "videoId": vid}}}).execute(); yt_spend(50)
        print(f"  added {n + 1:2d}  {vid}")
    lists[key] = {"series": series, "id": pid, "title": title, "description": description, "privacy": privacy,
                  "videos": ids, "url": f"https://www.youtube.com/playlist?list={pid}", "at": now()}
    PLAYLISTS.write_text(json.dumps(lists, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {PLAYLISTS.relative_to(SITE.parent)}: https://www.youtube.com/playlist?list={pid}")


def main() -> None:
    sys.stdout.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("manifest"); m.add_argument("--library")
    c = sub.add_parser("copy"); c.add_argument("--only", nargs="*", default=[]); c.add_argument("--dry-run", action="store_true")
    v = sub.add_parser("covers"); v.add_argument("--force", action="store_true", help="remake covers already made")
    sub.add_parser("status")
    k = sub.add_parser("check"); k.add_argument("which", choices=("youtube", "meta", "tiktok"))
    lg = sub.add_parser("login"); lg.add_argument("which", choices=("tiktok", "meta")); lg.add_argument("--app-id", default="")
    p = sub.add_parser("post")
    p.add_argument("platform", choices=PLATFORMS)
    p.add_argument("--limit", type=int, default=0, help="at most this many this run")
    p.add_argument("--only", nargs="*", default=[], help="these slugs only")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--verbose", action="store_true", help="with --dry-run, print each caption")
    p.add_argument("--public", action="store_true", help="publish publicly (default: YouTube private, Facebook unpublished, TikTok drafts)")
    p.add_argument("--privacy", choices=("private", "unlisted"), default="private", help="YouTube, when not --public")
    p.add_argument("--direct", action="store_true", help="TikTok: post instead of sending to drafts")
    p.add_argument("--gap", type=int, default=20, help="seconds between posts")
    pl = sub.add_parser("playlist", help="a YouTube playlist of one series, in episode order")
    pl.add_argument("--series", default="Level With Me")
    pl.add_argument("--key", default="level-with-me", help="its name in website/playlists.json")
    pl.add_argument("--title", default="Level With Me, Season 1")
    pl.add_argument("--description", default="")
    pl.add_argument("--privacy", choices=("public", "unlisted", "private"), default="public")
    pl.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if getattr(a, "only", None):
        a.only = set(a.only)
    if a.cmd == "manifest":
        build_manifest(library(a.library))
    elif a.cmd == "copy":
        write_copy(read_manifest(), a.only, a.dry_run)
    elif a.cmd == "covers":
        make_covers(read_manifest(), a.force)
    elif a.cmd == "status":
        status(read_manifest())
    elif a.cmd == "check":
        check(a.which)
    elif a.cmd == "login":
        meta_login(a.app_id) if a.which == "meta" else tiktok_login()
    elif a.cmd == "playlist":
        make_playlist(a.series, a.key, a.title, a.description, a.privacy, a.dry_run)
    else:
        post(a.platform, read_manifest(), a)


if __name__ == "__main__":
    main()
