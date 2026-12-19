"""Put a finished film on the owner's YouTube channel, and tell the website where it is.

    py -3.12 website/scripts/youtube_upload.py deliverables/0610-web-why-a-wedge-stays-true --dry-run
    py -3.12 website/scripts/youtube_upload.py deliverables/0610-web-why-a-wedge-stays-true --privacy public
    py -3.12 website/scripts/youtube_upload.py record <film slug> https://youtu.be/<id>     # uploaded by hand
    py -3.12 website/scripts/youtube_upload.py list                                         # what the site knows

An upload sends the folder's main cut with the title, description and hashtags of its own release
copy (release/description.md, the "## YouTube" block, so YouTube says what the film says), then its
captions (the .srt beside the cut) and a chapter still as the thumbnail. It then writes the video's
id to website/youtube.json, which the film pages read: commit and push that file and the film's page
plays it from YouTube. A film the site does not list yet (a new one) is added from the same copy.

Setup, once (website/private/ is never committed):
  1. Google Cloud console: a project with "YouTube Data API v3" enabled; consent screen External,
     your own Google account a test user; an OAuth client of type "Desktop app". Save its JSON as
     website/private/youtube-client.json.
  2. py -3.12 -m pip install google-api-python-client google-auth-oauthlib
The first upload opens a browser to sign in to the channel; the sign-in is kept in
website/private/youtube-token.json.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
ROOT = SITE.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT))

import export_episodes as EP  # noqa: E402  (the release-copy reader and the series rules the films list uses)

TABLE = SITE / "youtube.json"
PRIVATE = SITE / "private"
CLIENT = PRIVATE / "youtube-client.json"
TOKEN = PRIVATE / "youtube-token.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl"]
TITLE_MAX, DESCRIPTION_MAX, THUMB_MAX = 100, 5000, 2_000_000
ID = re.compile(r"(?:youtu\.be/|v=|/shorts/|/embed/|/live/)([\w-]{11})|^([\w-]{11})$")


def slug_of(folder: Path) -> str:
    """The film's name in the library: the folder without its number or version (medialib's slug)."""
    return re.sub(r"-v\d+$", "", re.sub(r"^\d{4}-", "", folder.name))


def main_cut(folder: Path) -> Path:
    cuts = [p for p in folder.glob("*.mp4") if "vertical" not in p.name and "teaser" not in p.name and " - Copy" not in p.name]
    if not cuts:
        sys.exit(f"no main cut (.mp4, not vertical or teaser) in {folder}")
    return max(cuts, key=lambda p: p.stat().st_size)


def youtube_copy(folder: Path) -> dict:
    """Title, the whole YouTube description (chapters and hashtags included) and its hashtags as tags."""
    src = folder / "release" / "description.md"
    if not src.is_file():
        sys.exit(f"no release copy at {src}: a film made by `film make` has one; write one before uploading")
    text = src.read_text(encoding="utf-8", errors="replace")
    copy = EP.release_copy(folder)
    block = re.search(r"##\s*YouTube\s*```\s*\n(.*?)```", text, re.S)
    body = (block.group(1) if block else copy.get("description", "")).strip()
    tags = re.findall(r"#(\w+)", body)
    title = copy.get("title") or EP._pretty(slug_of(folder))
    return {"title": title[:TITLE_MAX], "description": body[:DESCRIPTION_MAX], "tags": tags,
            "summary": copy.get("description", ""), "chapters": copy.get("chapters", [])}


def thumbnail(folder: Path) -> Path | None:
    stills = sorted((folder / "release" / "thumbnails").glob("*.jpg"))
    return next((p for p in stills if p.stat().st_size <= THUMB_MAX), None)


def load_table() -> dict:
    return json.loads(TABLE.read_text(encoding="utf-8")) if TABLE.is_file() else {}


def save_table(table: dict) -> None:
    out = {"_about": "Each film's YouTube copy, by its library slug. Written by website/scripts/youtube_upload.py; "
                     "the film pages play these. A film not in episodes.json also carries its own title and copy."}
    out.update({k: table[k] for k in sorted(k for k in table if not k.startswith("_"))})
    TABLE.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {TABLE.relative_to(ROOT)}: commit and push it, and the film's page plays the YouTube copy")


def published() -> set[str]:
    return {e["slug"] for e in json.loads((SITE / "src" / "generated" / "episodes.json").read_text(encoding="utf-8"))["episodes"]}


def entry(slug: str, video_id: str, folder: Path | None) -> dict:
    """The site's record. A film the site does not list yet also carries what its page needs."""
    e = {"id": video_id}
    if folder is not None and slug not in published():
        copy = youtube_copy(folder)
        info = EP.ffprobe(main_cut(folder))
        e.update(title=copy["title"], description=copy["summary"], chapters=copy["chapters"],
                 duration=round(info["duration"], 1), made=date.fromtimestamp(main_cut(folder).stat().st_mtime).isoformat(),
                 series=EP.series_of(slug, (folder / "release").is_dir(), {}))
    return e


def service():
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError:
        sys.exit("install the libraries first: py -3.12 -m pip install google-api-python-client google-auth-oauthlib")
    if not CLIENT.is_file():
        sys.exit(f"no OAuth client at {CLIENT}: see the setup at the top of this file")
    creds = Credentials.from_authorized_user_file(str(TOKEN), SCOPES) if TOKEN.is_file() else None
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except Exception:
            creds = None                      # a testing-mode sign-in lasts 7 days: sign in again
    if not creds or not creds.valid:
        creds = InstalledAppFlow.from_client_secrets_file(str(CLIENT), SCOPES).run_local_server(port=0)
        PRIVATE.mkdir(exist_ok=True)
        TOKEN.write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds)


def upload(folder: Path, privacy: str, dry: bool, slug: str | None) -> None:
    from_folder = slug_of(folder)
    slug = slug or from_folder
    cut, copy, thumb = main_cut(folder), youtube_copy(folder), thumbnail(folder)
    srt = cut.with_suffix(".srt")
    table = load_table()
    print(f"film     {slug}{'' if slug in published() else '  (new to the site)'}")
    print(f"cut      {cut.name}  {cut.stat().st_size / 1e6:.0f} MB")
    print(f"title    {copy['title']}")
    print(f"copy     {len(copy['description'])} characters, {len(copy['chapters'])} chapters, tags: {', '.join(copy['tags']) or 'none'}")
    print(f"captions {srt.name if srt.is_file() else 'none'}")
    print(f"thumb    {thumb.name if thumb else 'none (YouTube picks a frame)'}")
    print(f"privacy  {privacy}")
    if slug in table:
        print(f"note     the site already has https://youtu.be/{table[slug]['id']} for this film; uploading again makes a second copy")
    if dry:
        print("dry run: nothing uploaded")
        return
    from googleapiclient.http import MediaFileUpload
    yt = service()
    body = {"snippet": {"title": copy["title"], "description": copy["description"], "tags": copy["tags"][:30],
                        "categoryId": "27", "defaultLanguage": "en", "defaultAudioLanguage": "en"},  # 27: Education
            "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}}
    request = yt.videos().insert(part="snippet,status", body=body,
                                 media_body=MediaFileUpload(str(cut), mimetype="video/mp4", chunksize=16 * 1024 * 1024, resumable=True))
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"  uploading {status.progress() * 100:.0f}%", flush=True)
    video_id = response["id"]
    print(f"uploaded https://youtu.be/{video_id}")
    table[slug] = entry(slug, video_id, folder)
    save_table(table)                         # kept even if the captions or thumbnail fail below
    if srt.is_file():
        try:
            yt.captions().insert(part="snippet", body={"snippet": {"videoId": video_id, "language": "en", "name": "English"}},
                                 media_body=MediaFileUpload(str(srt), mimetype="application/octet-stream")).execute()
            print("captions added")
        except Exception as exc:  # noqa: BLE001 -- the video is up; say what did not land
            print(f"captions not added ({exc}); add {srt.name} in YouTube Studio > Subtitles")
    if thumb:
        try:
            yt.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(str(thumb), mimetype="image/jpeg")).execute()
            print("thumbnail set")
        except Exception as exc:  # noqa: BLE001
            print(f"thumbnail not set ({exc}); custom thumbnails need a phone-verified channel")


def record(slug: str, link: str, folder: Path | None) -> None:
    m = ID.search(link.strip())
    if not m:
        sys.exit(f"not a YouTube link or id: {link}")
    if slug not in published() and folder is None:
        sys.exit(f"{slug} is not on the site yet: pass --folder deliverables/<its folder> so its page has a title and copy")
    table = load_table()
    table[slug] = entry(slug, m.group(1) or m.group(2), folder)
    save_table(table)


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    argv = sys.argv[1:]
    if argv[:1] == ["record"]:
        ap = argparse.ArgumentParser(prog="youtube_upload.py record")
        ap.add_argument("slug", help="the film's slug, as in its site address (/films/<slug>)")
        ap.add_argument("link", help="its YouTube link or id")
        ap.add_argument("--folder", type=Path, help="its deliverables folder, for a film the site does not list yet")
        a = ap.parse_args(argv[1:])
        record(a.slug, a.link, a.folder.resolve() if a.folder else None)
    elif argv[:1] == ["list"]:
        t = load_table()
        for s in sorted(k for k in t if not k.startswith("_")):
            print(f"  https://youtu.be/{t[s]['id']}  {s}{'' if s in published() else '  (new to the site)'}")
    else:
        ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
        ap.add_argument("folder", type=Path, help="the film's numbered folder in deliverables/")
        ap.add_argument("--privacy", choices=("public", "unlisted", "private"), default="private",
                        help="default private: look it over in Studio, then make it public there")
        ap.add_argument("--slug", help="the site's name for the film, when it differs from the folder's")
        ap.add_argument("--dry-run", action="store_true", help="show what would be sent, upload nothing")
        a = ap.parse_args(argv)
        folder = a.folder.resolve()
        if not folder.is_dir():
            sys.exit(f"no folder {folder}")
        upload(folder, a.privacy, a.dry_run, a.slug)
