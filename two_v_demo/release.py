"""Everything that has to happen *after* a render, done once and the same way.

A finished film is not a deliverable on its own. What actually gets published
is a small folder: the landscape cut, the phone cut, a set of thumbnails cut
out of the video, and the copy that goes in the box underneath it. Until this
module, all of that was hand work done differently every time, which is how a
film ends up on a platform with a description that disagrees with the film.

So it is generated, from the same lesson the renderer played:

* **The description writes itself from the script.** Every chapter already has
  a title, a promise and its narration; the promise lines are the beats, and
  the chapter list is the timestamps. Nothing is re-typed, so the copy cannot
  drift from the cut.
* **Timestamps are real.** They come from the narration plan the exporter
  wrote -- the actual per-chapter seconds of the finished file -- not from the
  authored durations, which are only the silent timeline.
* **Thumbnails come out of the video**, one per chapter at its midpoint, so
  they are frames that exist rather than a separate render that might not
  match.
* **The plug-in segments are already in the cut.** ``compose_segments`` splices
  the call to action, the outro and the party stinger during the export; this
  module only records which ones went in, so the description can mention them.

Run it after an export::

    py -3.12 -m two_v_demo.release --lesson dome_park

or let the launcher's Render tab do it by ticking "build the release folder".
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
import re
from pathlib import Path

from .audio import resolve_executable
from .deliverables import DELIVERABLE_BY_LESSON, OUTPUT_DIR
from .lesson_loader import get_lesson

RELEASE_DIR = Path("deliverables/releases")

HASHTAG_BANK: dict[str, tuple[str, ...]] = {
    "domesim_tour": ("#DomeSim", "#DomeSketch", "#GeodesicDome", "#Woodworking", "#MacroAutomate"),
    "sketch_gpt_pilot": ("#NearlyLevel", "#SketchGPT", "#FamilyComedy", "#DomeLife", "#DIYComedy", "#AnimatedSitcom"),
    "seed_pitch": (
        # The owner's own five come first, in their order.
        "#diy", "#construction", "#geodesicdome", "#realestate", "#tinyhome",
        "#stemcelldome", "#tinyhouse", "#kickstarter", "#modularhousing",
        "#affordablehousing", "#housingcrisis", "#offgrid", "#homestead",
        "#boatbuilding", "#fiberglass", "#timberframe", "#starterhome",
        "#prefab", "#passiveincome", "#landowner",
    ),
    "seam": (
        "#geodesicdome", "#rainwaterharvesting", "#offgrid", "#diy",
        "#timberframe", "#dehumidifier", "#peltier", "#thermoelectric",
        "#ventilation", "#buildingscience", "#vapourbarrier", "#homestead",
        "#watercapture", "#tinyhome", "#construction", "#dometech",
        "#passivehouse", "#rainwater", "#selfbuild", "#stemcelldome",
    ),
    "smart_dome": (
        "#geodesicdome", "#smarthome", "#canbus", "#homeautomation", "#tinyhome",
        "#embeddedengineering", "#computervision", "#workshop", "#zeanahlab",
    ),
    "dome_park": (
        "#domepark", "#geodesicdome", "#tinyhome", "#offgrid", "#homestead",
        "#nomad", "#vanlife", "#rvlife", "#kickstarter", "#opensource",
        "#alternativehousing", "#housingcrisis", "#solar", "#diy",
        "#owneroccupied", "#modularhousing",
    ),
    "byod_snarky": (
        "#bringyourownhome", "#domepark", "#geodesicdome", "#tinyhome",
        "#starterhome", "#affordablehousing", "#housingcrisis", "#renting",
        "#landlord", "#diy", "#offgrid", "#modularhousing", "#kickstarter",
        "#shorts", "#reels", "#mascot",
    ),
    "byod_polished": (
        "#bringyourownhome", "#domepark", "#geodesicdome", "#tinyhome",
        "#starterhome", "#affordablehousing", "#offgrid", "#solar",
        "#modularhousing", "#openbuilding", "#kickstarter", "#housingcrisis",
        "#diy", "#domehome", "#alternativehousing", "#homestead",
    ),
    "byod": (
        "#bringyourownhome", "#domepark", "#geodesicdome", "#tinyhome",
        "#starterhome", "#affordablehousing", "#offgrid", "#solar",
        "#modularhousing", "#rvpark", "#kickstarter", "#housingcrisis",
        "#diy", "#domehome", "#alternativehousing", "#seminomadic",
    ),
    "byod_deepseek": (
        "#bringyourownhome", "#domepark", "#geodesicdome", "#tinyhome",
        "#starterhome", "#affordablehousing", "#offgrid", "#solar",
        "#modularhousing", "#openbuilding", "#kickstarter", "#housingcrisis",
        "#diy", "#domehome", "#alternativehousing", "#homestead",
    ),
    "cabin_shop": (
        "#cncplasma", "#plasmacutter", "#cncrouter", "#diycnc", "#metalwork",
        "#welding", "#geodesicdome", "#kickstarter", "#maker", "#fabrication",
    ),
    "cabin_panel_method": (
        "#geodesicdome", "#domehome", "#3vdome", "#zome", "#woodworking",
        "#timberframe", "#diy", "#buildyourowncabin", "#tinyhome", "#glamping",
    ),
    "cabin_linseed_oil": (
        "#geodesicdome", "#domehome", "#linseedoil", "#woodfinishing",
        "#timberframe", "#woodworking", "#buildingscience", "#diy",
    ),
    "cabin_irori": (
        "#irori", "#japanesearchitecture", "#minka", "#geodesicdome", "#domehome",
        "#hearth", "#woodheat", "#buildingscience", "#offgrid", "#diy",
    ),
    "cabin_ten_thousand_days": (
        "#geodesicdome", "#domehome", "#debtfree", "#mortgagefree", "#chainsawmilling",
        "#offgrid", "#homestead", "#buildyourowncabin", "#affordablehousing", "#diy",
    ),
    "cabin_cloth_and_ground": (
        "#geodesicdome", "#domehome", "#canvas", "#waterproofing", "#siliconecoating",
        "#chainsawmilling", "#foundation", "#offgrid", "#buildyourowncabin", "#diy",
    ),
    "cabin_mark_out": (
        "#geodesicdome", "#domehome", "#canvas", "#sailmaking", "#layout", "#measuring",
        "#offgrid", "#buildyourowncabin", "#diy",
    ),
    "cabin_pumpkin_suit": (
        "#geodesicdome", "#domehome", "#canvas", "#sailmaking", "#waterproofing", "#layering",
        "#arctic", "#offgrid", "#buildyourowncabin", "#diy",
    ),
    "cabin_wedge_explained": (
        "#geodesicdome", "#domehome", "#timberframe", "#chainsawmilling",
        "#offgrid", "#3dprinting", "#dehumidifier", "#buildyourowncabin",
        "#tinyhome", "#diy",
    ),
    "cabin_seam_climate": (
        "#geodesicdome", "#buildingscience", "#dehumidifier", "#peltier",
        "#molecularsieve", "#moisturecontrol", "#offgrid", "#timberframe",
        "#domehome", "#diy",
    ),
    "cabin_cell_wall": (
        "#geodesicdome", "#buildingscience", "#smarthome", "#offgrid",
        "#rainwaterharvesting", "#wildfire", "#firesafety", "#faradaycage",
        "#livingwall", "#sips", "#domehome", "#diy", "#futureofhousing",
    ),
    "cabin_sky_web": (
        "#geodesicdome", "#treehouse", "#rigging", "#wirerope", "#arborist",
        "#offgrid", "#buildyourowncabin", "#domehome", "#cabinbuild", "#diy",
        "#engineering",
    ),
    "cabin_styles": (
        "#geodesicdome", "#domehome", "#cabinbuild", "#tinyhome", "#interiordesign",
        "#buildyourowncabin", "#offgrid", "#homedesign", "#diy",
    ),
    "cabin_triangle_fill": (
        "#geodesicdome", "#woodworking", "#chainsawmilling", "#logbuilding", "#joinery",
        "#buildyourowncabin", "#offgrid", "#domehome", "#diy",
    ),
    "cabin_promo": (
        "#tinyhome", "#offgrid", "#affordablehousing", "#geodesicdome", "#chainsaw",
        "#woodworking", "#buildyourown", "#goldenratio", "#homestead", "#veterans", "#diy",
    ),
    "cabin_staple": (
        "#affordablehousing", "#tinyhome", "#firsthome", "#geodesicdome", "#domehome",
        "#housingcrisis", "#buildyourowncabin", "#offgrid", "#familyproject",
        "#veterans", "#diy",
    ),
    "cabin_wedge_beyond": (
        "#zome", "#woodworking", "#chainsawmilling", "#timberframe", "#joinery",
        "#geodesicdome", "#buildyourowncabin", "#offgrid", "#veterans",
        "#tinyhome", "#diy",
    ),
    "cabin_every_piece": (
        "#geodesicdome", "#woodworking", "#mitresaw", "#chainsawmilling",
        "#cutlist", "#deckbuilding", "#floorframing", "#logbuilding",
        "#buildyourowncabin", "#domehome", "#diy", "#offgrid",
    ),
    "cabin_cold_open": (
        "#geodesicdome", "#cabinbuild", "#chainsawmilling", "#timberframe",
        "#buildyourowncabin", "#offgrid", "#woodworking", "#tinyhome",
        "#domehome", "#diy",
    ),
    "rings": (
        "#woodworking", "#woodmovement", "#lumber", "#woodgrain", "#quartersawn",
        "#chainsawmilling", "#framing", "#geodesicdome", "#buildingscience",
        "#buildyourowncabin", "#offgrid", "#diy",
    ),
    "_default": (
        "#geodesicdome", "#domebuilding", "#diy", "#woodworking",
        "#opensource", "#tinyhome", "#offgrid", "#homestead",
    ),
}
"""Per-film tags, because a generic set is worth nothing on any platform.

Kept here rather than in the lesson so that copy can be tuned without
touching a film's source, and so a film that has no entry still gets a
sensible default instead of nothing."""


# ----------------------------------------------------------------------
# Timings
# ----------------------------------------------------------------------

def _plan_path(video: Path) -> Path:
    """The narration plan the cut was rendered with: beside it, or -- for a cut in the
    owner's voice -- in its ``<stem>-myvoice*`` folder beside it."""
    direct = video.with_name(f"{video.stem}-narration-plan.json")
    if direct.is_file():
        return direct
    for folder in sorted(video.parent.glob(f"{video.stem}-myvoice*")):
        if (folder / "narration-plan.json").is_file():
            return folder / "narration-plan.json"
    return direct


def _club_lines(video: Path | None) -> list[str]:
    if video is None:
        return []
    # Only link a tour that actually played, even when rebuilding a historical cut.
    try:
        recorded = json.loads(_plan_path(video).read_text(encoding="utf-8"))
        if recorded.get("club_promo"):
            from .segments import CLUB_URL
            return [f"Build along at https://{CLUB_URL}", ""]
    except (OSError, ValueError, AttributeError):
        pass
    return []


def chapter_marks(lesson, video: Path) -> list[tuple[float, str, str]]:
    """(start seconds, title, promise) for every chapter of the finished cut.

    Prefers the narration plan the exporter wrote, because narration stretches
    a chapter past its authored duration and a timestamp taken from the script
    would be wrong by minutes by the end of a film.
    """
    plan = _plan_path(video)
    starts: list[float] = []
    if plan.is_file():
        try:
            data = json.loads(plan.read_text(encoding="utf-8"))
            # The exporter records the stretched per-chapter length under
            # "chapter_durations". That is the only honest source for a
            # timestamp: narration pushes every chapter past its authored
            # duration, and the error compounds all the way down the list.
            # "chapter_durations" is the stretched, as-rendered length of
            # every entry on the finished timeline, segments included; it
            # sums to the file's duration. "chapter_starts", when present, is
            # the same information already accumulated.
            recorded = data.get("chapter_starts")
            spans = [float(v) for v in data.get("chapter_durations", [])]
            if recorded and len(recorded) == len(spans):
                starts = [float(v) for v in recorded]
            else:
                cursor = 0.0
                for span in spans:
                    starts.append(cursor)
                    cursor += span
        except (OSError, ValueError, TypeError, AttributeError):
            starts = []
    chapters = lesson.chapters
    if starts and len(starts) != len(chapters):
        # The exporter plays the *composed* lesson -- the film plus the call
        # to action, outro and stingers spliced in -- so its plan has more
        # entries than the lesson does. Rebuild the same composition and the
        # counts line up again, segment titles included.
        try:
            from .segments import compose, compose_web
            composed = compose_web(lesson) if data.get("club_promo") else compose(lesson)
            if len(composed.chapters) == len(starts):
                chapters = composed.chapters
        except (ImportError, ValueError):
            pass
    if len(starts) != len(chapters):
        # No plan, or a plan that still does not match: fall back to the
        # authored timeline, which is only right for a silent cut.
        starts, cursor = [], 0.0
        chapters = lesson.chapters
        for chapter in chapters:
            starts.append(cursor)
            cursor += chapter.duration
    return [(starts[i], c.title, c.promise)
            for i, c in enumerate(chapters)]


def stamp(seconds: float) -> str:
    total = int(round(seconds))
    hours, rest = divmod(total, 3600)
    minutes, secs = divmod(rest, 60)
    return (f"{hours}:{minutes:02d}:{secs:02d}" if hours
            else f"{minutes}:{secs:02d}")


# ----------------------------------------------------------------------
# Copy
# ----------------------------------------------------------------------

def _beats(lesson, limit: int = 6) -> list[str]:
    """The promises, which are already one line each and already the point.

    Spread across the film rather than taken off the front. On a
    thirty-nine chapter cut the first six promises are the first fifteen
    per cent of it, so a reader deciding whether to watch saw the opening
    argument and never the ending -- which on the campaign film is the
    price, what the money buys and who it is for.

    The first is always kept, because it is the hook.
    """
    # The spliced call-to-action and outro are not beats of the film. Their
    # promises are generic by design ("Follow the experiments"), and an
    # inclusive spread lands on them every time, so a reader deciding
    # whether to watch got the outro as the last thing they read.
    from .teasers import _segment_slugs

    spliced = _segment_slugs()
    seen: list[str] = []
    for chapter in lesson.chapters:
        if chapter.slug in spliced:
            continue
        line = chapter.promise.strip()
        if line and line not in seen:
            seen.append(line)
    if len(seen) <= limit:
        return seen
    # Even steps through what is left, after the hook, and INCLUSIVE of the
    # last one -- a spread that stops four chapters short still misses the
    # ending, which is where a campaign film keeps its price.
    rest, picks = seen[1:], [seen[0]]
    span = len(rest) - 1
    steps = max(1, limit - 2)
    for index in range(limit - 1):
        picks.append(rest[min(span, int(round(index * span / steps)))])
    # A rounding collision would repeat a line; walk forward instead.
    out: list[str] = []
    for line in picks:
        if line in out:
            for candidate in rest:
                if candidate not in out:
                    line = candidate
                    break
        out.append(line)
    return out[:limit]


def hashtags(lesson_key: str) -> tuple[str, ...]:
    if lesson_key not in HASHTAG_BANK and lesson_key.startswith("cabin_"):
        # A Cabin World re-render is the same film: it keeps its original's tags.
        lesson_key = lesson_key[len("cabin_"):]
    return HASHTAG_BANK.get(lesson_key, HASHTAG_BANK["_default"])


def youtube_description(lesson, video: Path) -> str:
    marks = chapter_marks(lesson, video)
    tags = hashtags(lesson.key)
    lines = [lesson.chapters[0].promise.strip(), "", *_club_lines(video)]
    lines.append(lesson.chapters[0].narration[0].strip())
    lines.extend(["", "In this film:", ""])
    lines.extend(f"- {beat}" for beat in _beats(lesson))
    lines.extend([
        "",
        "Every figure on screen is computed by the model that drew the "
        "picture, and the numbers that argue against the idea are in here "
        "with the ones that argue for it.",
        "",
        "Chapters",
        "",
    ])
    lines.extend(f"{stamp(start)} {title}" for start, title, _ in marks)
    lines.extend(["", " ".join(tags)])
    return "\n".join(lines)


def short_description(lesson, limit: int = 2200, *, video: Path | None = None) -> str:
    """Facebook: the opening, the beats, the tags. No timestamps."""
    tags = hashtags(lesson.key)
    lines = [lesson.chapters[0].promise.strip(), "", *_club_lines(video)]
    lines.append(lesson.chapters[0].narration[0].strip())
    lines.extend(["", *[f"- {beat}" for beat in _beats(lesson, 4)], ""])
    lines.append(" ".join(tags))
    text = "\n".join(lines)
    return text[:limit].rstrip()


def caption(lesson, limit: int = 2200, *, video: Path | None = None) -> str:
    """Instagram: one hook, a few lines, tags in a block at the end."""
    tags = hashtags(lesson.key)
    lines = [lesson.chapters[0].promise.strip(), "", *_club_lines(video)]
    lines.extend(f"{beat}" for beat in _beats(lesson, 3))
    lines.extend(["", "Full film in bio.", "", " ".join(tags)])
    return "\n".join(lines)[:limit].rstrip()


POSTSCRIPTS: dict[str, tuple[str, ...]] = {
    "seed_pitch": (
        "A note on how this was made, because somebody always asks.",
        "",
        "These presentations are rendered out of code. I describe what I "
        "want explained, and the argument, the geometry and the figures are "
        "produced from the model that holds them -- no editing timeline, no "
        "compositing, no hand-set captions. Every number you just watched "
        "was read off that model while the frame was being drawn, which is "
        "also why the three chapters that argue against the pitch could not "
        "quietly be left out of it.",
        "",
        "It is not always perfect. It is an extremely reasonable trade for "
        "being able to say what I want rendered and have it come out, and it "
        "is an ongoing project in its own right.",
    ),
}
"""A closing note appended to a film's release copy.

Not part of the film -- this is what goes under the video on the platform,
where a reader has time for it and where the question actually gets asked.
Keyed by lesson, so a film without one is unaffected."""


def description_document(lesson, video: Path) -> str:
    """All three, in one file, so a person copies rather than writes."""
    parts = [
        f"# {lesson.title} -- release copy",
        "",
        f"Generated from `{lesson.key}` and `{video.name}`. Every line here "
        "comes out of the film's own script, so it cannot disagree with the "
        "cut.",
        "",
        "## YouTube",
        "",
        "```",
        youtube_description(lesson, video),
        "```",
        "",
        "## Facebook",
        "",
        "```",
        short_description(lesson, video=video),
        "```",
        "",
        "## Instagram",
        "",
        "```",
        caption(lesson, video=video),
        "```",
        "",
    ]
    postscript = POSTSCRIPTS.get(lesson.key)
    if postscript:
        parts += ["## Postscript, for any platform", "", "```"]
        parts += list(postscript)
        parts += ["```", ""]
    return "\n".join(parts)


# ----------------------------------------------------------------------
# Thumbnails
# ----------------------------------------------------------------------

def grab_thumbnails(video: Path, out_dir: Path, marks, ffmpeg: str = "",
                    width: int = 1280) -> list[Path]:
    """One frame per chapter, taken out of the finished file.

    Out of the video rather than re-rendered, so a thumbnail is guaranteed to
    be a frame somebody can actually scrub to.
    """
    exe = ffmpeg or resolve_executable("ffmpeg")
    out_dir.mkdir(parents=True, exist_ok=True)
    made: list[Path] = []
    for index, (start, title, _promise) in enumerate(marks, start=1):
        slug = "".join(c if c.isalnum() else "-" for c in title.lower())
        slug = "-".join(part for part in slug.split("-") if part)[:48]
        target = out_dir / f"{index:02d}-{slug}.jpg"
        # A second in, so the frame is the chapter rather than its first
        # frame, which is often mid-transition.
        at = max(0.0, start + 1.5)
        try:
            subprocess.run(
                [exe, "-y", "-loglevel", "error", "-ss", f"{at:.2f}",
                 "-i", str(video), "-frames:v", "1",
                 "-vf", f"scale={width}:-2", str(target)],
                check=True, capture_output=True)
        except (OSError, subprocess.CalledProcessError):
            continue
        if target.is_file():
            made.append(target)
    return made


# ----------------------------------------------------------------------
# The release folder
# ----------------------------------------------------------------------

@dataclass
class Release:
    lesson_key: str
    folder: Path
    video: Path
    portrait: Path | None
    thumbnails: list[Path]
    description: Path
    captions: Path | None

    def summary(self) -> str:
        lines = [f"release: {self.folder}",
                 f"  landscape   {self.video.name}"]
        lines.append(f"  portrait    "
                     f"{self.portrait.name if self.portrait else '(none)'}")
        lines.append(f"  thumbnails  {len(self.thumbnails)}")
        lines.append(f"  description {self.description.name}")
        if self.captions:
            lines.append(f"  captions    {self.captions.name}")
        return "\n".join(lines)


def latest_cut(lesson_key: str, root: Path = OUTPUT_DIR) -> Path:
    """The newest version of this film's deliverable, -v3 beating -v2."""
    item = DELIVERABLE_BY_LESSON.get(lesson_key)
    if item is None:
        raise ValueError(f"{lesson_key!r} has no deliverable entry")
    import medialib
    name = Path(item.filename)
    found = medialib.latest(medialib.slug_of(name.name), name.suffix)
    if found is None:
        raise FileNotFoundError(f"no rendered cut for {lesson_key!r} in the library")
    return found


def newest_version(path: Path) -> Path:
    """The file an append-only export actually wrote for this requested name.

    An export asked for ``film.mp4`` writes ``film-v3.mp4`` when two cuts
    already exist, and says so only on the console. The newest sibling that
    shares the requested stem is the one that just finished. Phone cuts and
    hidden temporaries are not candidates.
    """
    import medialib
    path = medialib.locate(Path(path))
    if not path.parent.is_dir():
        return path
    found = [item for item in path.parent.glob(f"{path.stem}*{path.suffix}")
             if not item.name.startswith(".")
             and "-vertical" not in item.stem[len(path.stem):]]
    if not found:
        return path
    return max(found, key=lambda item: item.stat().st_mtime)



_VERSION = re.compile(r"-v(\d+)$")


def portrait_candidates(cut: Path) -> tuple[Path, ...]:
    """Every name the phone cut beside ``cut`` could reasonably have.

    The version suffix lands on the END of a name, so re-rendering a film
    gives ``film-v2.mp4`` and ``film-vertical-v2.mp4`` -- and looking for
    ``{stem}-vertical`` against a stem of ``film-v2`` asks for
    ``film-v2-vertical``, which nothing is ever called. Every re-rendered
    film silently lost its phone cut out of its release folder.
    """
    suffixes = ("-portrait", "-vertical", "-phone")
    names = [f"{cut.stem}{suffix}" for suffix in suffixes]
    match = _VERSION.search(cut.stem)
    if match:
        # film-v7.mp4 pairs with film-vertical-v7.mp4, because the version
        # goes on the end of whatever the name already was.
        base, version = cut.stem[:match.start()], match.group(0)
        names += [f"{base}{suffix}{version}" for suffix in suffixes]
    # Deliberately NOT falling back to an unversioned "{base}-vertical".
    # That only ever matches a phone cut from a DIFFERENT, earlier render,
    # and it did: the v7 release paired itself with a portrait cut of the
    # film before it and said nothing. A release with no phone cut is a
    # thing somebody notices; a release with the wrong one is not.
    return tuple(cut.with_name(name + cut.suffix) for name in names)


def build_release(lesson_key: str, video: Path | None = None,
                  root: Path = RELEASE_DIR, ffmpeg: str = "",
                  portrait: Path | None = None) -> Release:
    """Assemble the publishable folder for one film.

    ``portrait`` names the phone cut when the caller knows it -- the exporter
    does, and the versioned name it gets (``film-vertical-v2``) cannot be
    guessed from the landscape cut's (``film-v3``).
    """
    lesson = get_lesson(lesson_key)
    cut = video or latest_cut(lesson_key)
    import medialib
    # A cut in the library keeps its release in its own item folder.
    folder = medialib.release_dir(cut) if medialib.is_library_path(cut) else root / cut.stem
    if folder.is_dir() and any(folder.iterdir()):
        folder = medialib.free(folder)         # a rebuilt release sits beside the first: release-v2
    folder.mkdir(parents=True, exist_ok=True)

    marks = chapter_marks(lesson, cut)
    thumbs = grab_thumbnails(cut, folder / "thumbnails", marks, ffmpeg)

    description = folder / "description.md"
    description.write_text(description_document(lesson, cut), encoding="utf-8")

    srt = cut.with_suffix(".srt")
    captions = folder / srt.name if srt.is_file() else None
    if captions:
        captions.write_bytes(srt.read_bytes())

    # The phone cut: named by the caller, or found beside the landscape one.
    if portrait is not None and not Path(portrait).is_file():
        portrait = None
    for candidate in portrait_candidates(cut):
        if portrait is None and candidate.is_file():
            portrait = candidate

    (folder / "video.txt").write_text(
        f"landscape: {cut.resolve()}\n"
        + (f"portrait:  {portrait.resolve()}\n" if portrait else
           "portrait:  not exported -- re-run with orientation=both\n"),
        encoding="utf-8")
    return Release(lesson_key, folder, cut, portrait, thumbs, description,
                   captions)


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--lesson", required=True)
    parser.add_argument("--video", default="",
                        help="a specific cut; default is the newest")
    parser.add_argument("--ffmpeg", default="")
    args = parser.parse_args(argv)
    release = build_release(args.lesson,
                            Path(args.video) if args.video else None,
                            ffmpeg=args.ffmpeg)
    print(release.summary())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


def validate_release() -> None:
    """The phone cut a release pairs itself with has to be this film's.

    Both halves of this were live at once. The version suffix goes on the
    end of a name, so a re-rendered film's portrait is ``film-vertical-v2``
    and the lookup asked for ``film-v2-vertical`` -- which nothing is ever
    called, so every re-render shipped a release with no phone cut in it.
    And the fallback that was meant to help matched an UNVERSIONED cut from
    an earlier render, so the v7 release quietly paired itself with the
    portrait of the film before it.

    A release with no phone cut is a thing somebody notices. A release with
    the wrong one is not.
    """
    import tempfile

    with tempfile.TemporaryDirectory() as folder:
        base = Path(folder)
        cut = base / "film-v7.mp4"

        # A phone cut from an earlier render must not be picked up.
        stale = base / "film-vertical.mp4"
        stale.write_bytes(b"")
        names = [item.name for item in portrait_candidates(cut)]
        assert stale.name not in names, (
            f"{stale.name} is a phone cut of a different render and "
            f"{cut.name} must not pair with it")

        # The three names this project's own tools actually produce.
        for name in ("film-v7-phone.mp4", "film-vertical-v7.mp4",
                     "film-v7-vertical.mp4"):
            assert name in names, f"{name} is not looked for"

        # An unversioned film still finds its own.
        plain = [item.name for item in portrait_candidates(base / "film.mp4")]
        assert "film-vertical.mp4" in plain, plain
        assert "film-phone.mp4" in plain, plain

    # And every deliverable's hashtags exist, since a release writes them.
    from .deliverables import DELIVERABLES

    for item in DELIVERABLES:
        assert hashtags(item.lesson), item.lesson
