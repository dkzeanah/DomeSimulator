"""Chapter model, lesson model, and the 2V masterclass timeline.

A *lesson* is a title, a tuple of chapters, and a table of scene painters.
The renderer in ``app.py`` knows how to play any of them; it has no
knowledge of which one it is playing.  New lessons live in their own
``lesson_*.py`` modules and are collected in ``lesson_registry.py``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Mapping


@dataclass(frozen=True)
class Chapter:
    slug: str
    number: str
    title: str
    promise: str
    narration: tuple[str, ...]
    equations: tuple[str, ...]
    duration: float
    camera: tuple[float, float, float]
    stage: str
    overlay: str | None = None
    """Override the lesson's style for this chapter alone.

    A sting dropped into a teaching lesson should not wear the
    teaching cards; set this to 'hype' and it goes full-frame for
    those few seconds and then hands the cards back.  'math' turns the
    chapter into a math screen: the picture stays live on the left and
    the chapter's equations are revealed step by step on a worksheet
    panel, with the last line presented as the conclusion."""
    callouts: tuple = ()
    """Figures that arrive with the words that say them: a tuple of
    :class:`two_v_demo.callouts.Callout` and :class:`~two_v_demo.callouts.Tally`.
    Empty for every film made before they existed, which is what keeps those
    films re-rendering exactly as they shipped."""

    mood: str = "neutral"
    """The register this chapter is in, for the project's mascot.

    A key into :data:`two_v_demo.mascot.MOODS` -- the character's colour, its
    expression and how much it moves. It is called *mood* rather than *tone*
    because :attr:`two_v_demo.callouts.Callout.tone` already exists one level
    down and two different tones in one codebase would be a real collision.

    The default is the character's resting skin, so a chapter that says nothing
    about its mood is not a special case.

    Deliberately trailing, and after ``callouts``: three lessons construct a
    Chapter with eleven positional arguments and ``callouts`` in slot eleven,
    so a field inserted before it would silently shift every one of them."""

    mascot: tuple = ()
    """When the character appears, what it says, what it does.

    A tuple of :class:`two_v_demo.mascot.MascotCue`. Empty for every film made
    before the mascot existed, and empty means the character is not in this
    chapter at all -- which is what keeps every shipped film re-rendering
    exactly as it shipped."""

    motion: Mapping[str, object] | None = None
    """What moves in this chapter's shot, for the film charter (``film_charter.json``):
    ``{"actor": "builder", "does": "rip", "camera": "track", ...}``. ``does`` names a cast
    action (sketch_claude/static/cast.js) or a process (sketch_claude/static/motion.js);
    ``camera`` names a move. ``None`` for every film made before the charter, which
    ``py -3.12 -m film_charter check`` reports rather than refuses."""


# A scene painter receives the live app, the two geometry batches it should
# fill, and the chapter's 0..1 progress.
ScenePainter = Callable[[object, object, object, float], None]


@dataclass(frozen=True)
class Lesson:
    """One complete teaching video: copy, timeline, and how to draw it."""

    key: str
    brand: str
    title: str
    chapters: tuple["Chapter", ...]
    scenes: Mapping[str, ScenePainter] = field(default_factory=dict)
    equations: Callable[[object, str], list[str]] | None = None
    selftest: Callable[[], None] | None = None
    report: Callable[[], str] | None = None
    snapshot_prefix: str = "lesson"
    style: str = "teaching"
    """``teaching`` draws the cards; ``hype`` goes full-frame with one
    line of type and no chrome."""
    voice_rate: str | None = None
    """Speech rate for this lesson, when it wants its own pacing."""
    audio_bed: str | None = None
    """Soundboard key for a bed mixed under the whole narration,
    ducked beneath speech. Missing sounds leave the track dry."""
    audio_bed_gain: float = 0.16
    camera_fn: Callable[..., tuple] | None = None
    """Full camera control, for lessons the orbit rig cannot express.

    Called as ``camera_fn(app, chapter, progress, width, height)`` and
    returns ``(eye, target, fov_degrees)``.  A lesson that leaves this
    ``None`` keeps the orbit camera and the renderer's own field of
    view, so every previously published film renders unchanged."""
    label_layout: str = "raw"
    """``raw`` places world labels exactly where they project, letting
    them overlap. ``declutter`` keeps the overlap but nudges labels far
    enough apart that text never lands on text. ``raw`` is the default
    so that re-rendering an already published video reproduces it."""
    frame_fit: str = "auto"
    """``auto`` re-fits the film to a screen of another shape -- a phone
    frame for a landscape film, or the reverse -- by giving the camera room
    and stacking the overlays (see :mod:`two_v_demo.frame`). ``off`` keeps
    the authored framing exactly, for a lesson that composes its own shots
    for each frame size, like the book's plates."""
    profile: str = ""
    """Which stylization register this cut is in.

    A key into :data:`two_v_demo.style_profiles.PROFILES` -- camera behaviour,
    pacing, how much of the mascot it uses, and what is laid over the finished
    frame. One script can therefore be cut two ways without a word of it
    changing.

    Empty is the default and means "as shipped": the house camera, the house
    pace, no treatment, no character. Every film made before profiles existed
    behaves exactly like the empty profile, which is why one exists and why it
    is a no-op rather than the first real register."""

    ground: str = "grid"
    """``grid`` lays the renderer's dark plate and grid under every scene.
    ``off`` leaves the stage bare, for a lesson whose subjects bring their
    own ground -- a Dome Creator building arrives standing on its own
    foundation, and the plate only cuts across it. ``grid`` is the default so
    every film made before this existed renders exactly as it shipped."""

    beat_badge: bool = True
    """Burn the chapter number into the top-left of every frame.

    On for everything, on purpose. It is what lets somebody watching a cut say
    "beat 11 is wrong" and have that point at exactly one chapter -- the same
    number the narration script, the thumbnails and the chapter list use.

    This is the one default in this class that deliberately does NOT preserve
    how older films rendered: every re-render gains the badge, because a
    reference mark nobody can see is not a reference mark."""

    backdrop: Callable[..., object] | None = None
    """A painted picture behind the scene -- a sky, hills, a horizon.

    Called as ``backdrop(app, eye, target, mvp, width, height)`` and returns
    an ``(height, width, 3)`` float array, top row first. The Cabin World
    films use it for their sunset (:mod:`two_v_demo.cabin_world`). ``None``
    clears to the renderer's own colour, as every earlier film did."""

    light: tuple[float, float, float] | None = None
    """Direction the light travels, when a lesson brings its own sun.
    ``None`` keeps the renderer's house light."""

    ui_fn: Callable[..., object] | None = None
    """Optional transparent overlay painter (app, width, height), for directed
    productions with their own caption and framing typography."""

    engine: str = "any"
    """Which renderer can draw it. ``any`` is every film made before the web
    engine: moderngl by default, the web engine on ``--engine web``. ``web``
    is a film whose pictures exist only on the web engine
    (``sketch_claude/static/lessonstage.js``): ``film make`` renders it there
    without being told, and it gets no moderngl Cabin World re-render."""

    club_promo: bool = True
    """New web dome films close with the club tour. A non-dome feature can opt out.
    Existing scripts keep their original cuts (segments.compose_web)."""

    def validate(self) -> None:
        """Fail loudly at load time rather than mid-render."""
        if not self.chapters:
            raise ValueError(f"lesson {self.key!r} has no chapters")
        if self.engine not in ("any", "web"):
            raise ValueError(f"lesson {self.key!r} has unknown engine {self.engine!r}")
        if self.label_layout not in ("raw", "declutter"):
            raise ValueError(
                f"lesson {self.key!r} has unknown label layout "
                f"{self.label_layout!r}"
            )
        if self.frame_fit not in ("auto", "off"):
            raise ValueError(
                f"lesson {self.key!r} has unknown frame fit {self.frame_fit!r}"
            )
        if self.ground not in ("grid", "off"):
            raise ValueError(
                f"lesson {self.key!r} has unknown ground {self.ground!r}"
            )
        for chapter in self.chapters:
            if chapter.overlay not in (None, "teaching", "hype", "math", "plate", "title"):
                raise ValueError(
                    f"lesson {self.key!r} chapter {chapter.number} has "
                    f"unknown overlay {chapter.overlay!r}"
                )
        if self.style not in ("teaching", "hype", "plate"):
            raise ValueError(
                f"lesson {self.key!r} has unknown style {self.style!r}"
            )
        numbers = [chapter.number for chapter in self.chapters]
        if len(set(numbers)) != len(numbers):
            raise ValueError(f"lesson {self.key!r} repeats a chapter number")
        for chapter in self.chapters:
            if chapter.duration <= 0.5:
                raise ValueError(
                    f"lesson {self.key!r} chapter {chapter.number} is too short"
                )
            if not chapter.narration:
                raise ValueError(
                    f"lesson {self.key!r} chapter {chapter.number} has no narration"
                )
        # Callouts are checked here, at load, because a figure cued to words the
        # voice never says, or a tally that does not add up, is exactly the kind of
        # fault that otherwise surfaces ninety minutes into a render.
        if any(chapter.callouts for chapter in self.chapters):
            from .callouts import validate_chapter
            for chapter in self.chapters:
                if chapter.callouts:
                    validate_chapter(chapter, self.style != "hype")

        # The mascot is checked for the same reason: a mood that is not in the
        # table, or a line cued to words nobody says, is a fault that would
        # otherwise appear as a character standing silently in the wrong colour
        # an hour and a half into a render.
        if any(getattr(chapter, "mascot", ()) for chapter in self.chapters):
            from .mascot import MOODS, validate_cues
            for chapter in self.chapters:
                if getattr(chapter, "mood", "neutral") not in MOODS:
                    raise ValueError(
                        f"lesson {self.key!r} chapter {chapter.number} has "
                        f"unknown mood {chapter.mood!r}")
                if getattr(chapter, "mascot", ()):
                    validate_cues(chapter)


CHAPTERS: tuple[Chapter, ...] = (
    Chapter(
        "welcome", "01", "The question hidden in two boards",
        "Your 72 in and 63.5 in members are already telling us the sphere.",
        (
            "A 2V dome does not ask its two strut classes to be in the golden ratio.",
            "It inherits phi in the parent icosahedron, then changes the edge geometry",
            "when straight midpoints are projected back to a sphere.",
        ),
        ("measured ratio = 72 / 63.5 = 1.133858", "phi = 1.618034  (not the target)"),
        10.0, (28.0, 24.0, 14.5), "hero",
    ),
    Chapter(
        "triangles", "02", "Why domes triangulate",
        "A triangle carries load without changing shape; a square needs a brace.",
        (
            "Push the top node: the force resolves into axial paths along the edges.",
            "Triangulation trades bending-prone panels for a network of tension and",
            "compression members. Real joints and foundations still require engineering.",
        ),
        ("F = F_compression + F_tension", "geometry explains form; engineering sizes members"),
        10.0, (35.0, 30.0, 15.0), "rigidity",
    ),
    Chapter(
        "platonic", "03", "The five regular starting points",
        "The icosahedron wins because twenty small faces begin closest to a sphere.",
        (
            "Each Platonic solid has one regular face type and one vertex arrangement.",
            "More evenly distributed vertices mean a smaller correction when we project",
            "the surface outward. The icosahedron gives twenty equilateral launch pads.",
        ),
        ("faces: 4, 6, 8, 12, 20", "2V means: divide every parent edge into 2 segments"),
        12.0, (32.0, 27.0, 18.0), "platonic",
    ),
    Chapter(
        "phi", "04", "Where the golden ratio really lives",
        "Phi builds the twelve parent vertices—not the finished strut ratio.",
        (
            "The coordinate families (0, ±1, ±phi), (±1, ±phi, 0), and",
            "(±phi, 0, ±1) place twelve points at one common radius.",
            "Any neighboring pair is exactly 2 units apart before normalization.",
        ),
        ("phi = (1 + sqrt(5)) / 2", "R_raw = sqrt(1 + phi^2)", "edge_raw = 2"),
        12.0, (30.0, 22.0, 16.0), "coordinates",
    ),
    Chapter(
        "normalize", "05", "Put the icosahedron on a unit sphere",
        "One division turns raw coordinates into reusable chord factors.",
        (
            "Normalize each vertex by its distance from the origin.",
            "Now the sphere radius is exactly one. Every measured edge is a multiplier",
            "that can later be scaled to inches, feet, meters, or any other unit.",
        ),
        ("v_hat = v / ||v||", "parent chord = 2 / sqrt(1 + phi^2) = 1.051462 R"),
        10.0, (27.0, 25.0, 14.0), "icosahedron",
    ),
    Chapter(
        "subdivide", "06", "Split every parent edge in half",
        "Thirty parent edges create thirty new midpoint candidates.",
        (
            "The arithmetic midpoint is easy: average the two endpoint vectors.",
            "But that point lies inside the sphere. Leaving it there makes a faceted",
            "icosahedron subdivision—not a geodesic sphere.",
        ),
        ("m = (a + b) / 2", "||m|| = 0.850651 < 1"),
        11.0, (30.0, 24.0, 14.0), "midpoints",
    ),
    Chapter(
        "project", "07", "Project the midpoints outward",
        "Normalization is the exact radial projection back to the sphere.",
        (
            "Each midpoint travels on a ray from the origin until its radius is one.",
            "The new point changes the chord distances inside every subdivided face.",
            "That single operation is where the two finished lengths appear.",
        ),
        ("p = m / ||m||", "projection distance = 1 - ||m|| = 0.149349 R"),
        12.0, (29.0, 22.0, 14.0), "projection",
    ),
    Chapter(
        "classes", "08", "Measure and group every chord",
        "120 sphere edges collapse into exactly two numerical classes.",
        (
            "SHORT connects a parent vertex to a projected midpoint.",
            "LONG connects two projected midpoints. Color grouping is numerical:",
            "equal lengths receive equal colors—no letter convention is required.",
        ),
        ("SHORT = 0.546533 R", "LONG = 0.618034 R", "LONG / SHORT = 1.130826"),
        13.0, (31.0, 25.0, 14.0), "classes",
    ),
    Chapter(
        "derive", "09", "Four routes to the same answer",
        "Coordinates, dot products, central angles, and the chord formula agree.",
        (
            "Coordinate route: subtract endpoint vectors and take the magnitude.",
            "Angle route: theta = acos(u dot v), then chord = 2R sin(theta/2).",
            "Law of cosines, a spreadsheet, Python, and CAD must reproduce the same values.",
        ),
        ("c = ||R u - R v||", "theta = acos(u . v)", "c = 2 R sin(theta / 2)"),
        13.0, (29.0, 24.0, 13.0), "derivations",
    ),
    Chapter(
        "your_dome", "10", "Audit the 72 in / 63.5 in dome",
        "Your ratio is close; the two measurements imply radii only fractions apart.",
        (
            "Use each member independently to estimate radius, then use a least-squares",
            "fit when both measurements contain cutting, hub, or tape error.",
            "Center-to-center geometry must be separated from physical cut length.",
        ),
        ("R_long = 72 / 0.618034", "R_short = 63.5 / 0.546533", "best R minimizes both residuals"),
        14.0, (28.0, 25.0, 16.0), "audit",
    ),
    Chapter(
        "cut_list", "11", "From radius to a cut list",
        "Scale the unit model once; then apply a documented connector deduction.",
        (
            "A hemisphere contains 65 unique structural edges and 40 triangular faces.",
            "The theoretical lengths are hub-center to hub-center. Tube, timber, tabs,",
            "and commercial hubs each need their own verified end allowance.",
        ),
        ("center length = chord factor x R", "cut length = center length - connector deduction"),
        13.0, (31.0, 25.0, 15.0), "cutlist",
    ),
    Chapter(
        "triangles_build", "12", "Panels, hubs, and build sequence",
        "Two triangle families repeat; hub angles are connector-system dependent.",
        (
            "Make full-size gauges for SHORT and LONG, batch-cut, and label every part.",
            "Dry-build repeating triangles before raising rings from the base upward.",
            "PVC, timber, and tube share centerlines—not end cuts or structural capacity.",
        ),
        ("30 x SHORT-SHORT-LONG panels", "10 x LONG-LONG-LONG panels", "base ring: 10 vertices"),
        13.0, (34.0, 28.0, 14.0), "assembly",
    ),
    Chapter(
        "verify", "13", "Close the measurement loop",
        "A good build is calculated, fabricated, measured, and corrected.",
        (
            "Check member gauges, base decagon diagonals, hub-center radius, and level.",
            "Small repeated errors accumulate around a ring. Correct them before the apex.",
            "For occupied or load-bearing structures, use local code and an engineer.",
        ),
        ("check: length -> triangle -> ring -> radius -> height", "expected dome height = R"),
        12.0, (30.0, 24.0, 14.0), "verification",
    ),
    Chapter(
        "finale", "14", "The whole transformation",
        "Phi chooses the parent points; projection chooses the finished members.",
        (
            "Raw phi coordinates become a normalized icosahedron.",
            "Midpoints move outward, two chord factors emerge, and one scale factor",
            "turns the unit geometry into a buildable 2V dome.",
        ),
        ("phi -> icosahedron -> 2V subdivision -> projection -> SHORT + LONG -> scale"),
        12.0, (30.0, 28.0, 14.0), "finale",
    ),
)


TOTAL_DURATION = sum(chapter.duration for chapter in CHAPTERS)


def prose(lines: tuple[str, ...], per_paragraph: int = 2) -> tuple[str, ...]:
    """Reflow authored source lines into whole-sentence paragraphs.

    The teaching card prints one narration item per paragraph, so source
    hard-wrapped to fit an editor appears on screen as a ragged column
    of fragments.  Joining the lines and re-splitting them at sentence
    ends lets the source stay readable at 79 columns and the card stay
    readable at 1080p.  Speech and subtitles are built from the same
    text either way.
    """
    text = " ".join(line.strip() for line in lines if line.strip())
    sentences: list[str] = []
    current = ""
    for word in text.split():
        current = f"{current} {word}".strip()
        if word.endswith((".", "?", "!")):
            sentences.append(current)
            current = ""
    if current:
        sentences.append(current)
    return tuple(
        " ".join(sentences[index:index + per_paragraph])
        for index in range(0, len(sentences), per_paragraph)
    )


def math_shift(app, amount: float = 4.6) -> float:
    """How far to slide a wide picture toward screen left, or zero.

    The math overlay takes the right 42% of the frame, so a scene laid
    out as a row would run underneath it on its own math chapter.  Those
    painters ask this, and with the camera on +Y (screen left is +X)
    they move that way.  A selftest stand-in has no chapters and gets
    zero.
    """
    chapters = getattr(app, "chapters", None)
    index = getattr(app, "chapter_index", None)
    if not chapters or index is None:
        return 0.0
    try:
        chapter = chapters[index]
    except (IndexError, TypeError, KeyError):
        return 0.0
    return amount if getattr(chapter, "overlay", None) == "math" else 0.0


def timeline_duration(
    durations: tuple[float, ...] | None = None,
    chapters: tuple[Chapter, ...] = CHAPTERS,
) -> float:
    values = durations or tuple(chapter.duration for chapter in chapters)
    if len(values) != len(chapters):
        raise ValueError("chapter duration count does not match chapter count")
    return sum(values)


def chapter_at_time(
    timeline_seconds: float,
    durations: tuple[float, ...] | None = None,
    chapters: tuple[Chapter, ...] = CHAPTERS,
) -> tuple[int, float]:
    """Return (chapter index, 0..1 local progress) for a looped timeline."""
    if not chapters:
        return 0, 0.0
    values = durations or tuple(chapter.duration for chapter in chapters)
    total = timeline_duration(values, chapters)
    timeline_seconds %= total
    cursor = 0.0
    for index, duration in enumerate(values):
        if timeline_seconds < cursor + duration:
            return index, (timeline_seconds - cursor) / duration
        cursor += duration
    return len(chapters) - 1, 1.0


def chapter_start(
    index: int,
    durations: tuple[float, ...] | None = None,
    chapters: tuple[Chapter, ...] = CHAPTERS,
) -> float:
    values = durations or tuple(chapter.duration for chapter in chapters)
    return sum(values[:index])


def _two_v_selftest() -> None:
    from .geometry import validate_geometry

    validate_geometry()


def _two_v_report() -> str:
    from .geometry import calculation_report

    return calculation_report()


TWO_V_LESSON = Lesson(
    key="2v",
    brand="2V / GEODESIC MASTERCLASS",
    title="2V Geodesic Masterclass",
    chapters=CHAPTERS,
    selftest=_two_v_selftest,
    report=_two_v_report,
    snapshot_prefix="2v",
)
