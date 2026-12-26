"""The screen tour uses the live MacroAutomate itinerary as its edit list."""
from showcase.plan import itinerary, Cue
from .lessons import Chapter, Lesson
from .segments import CLUB_HIGHLIGHTS, CLUB_URL

KEY = "domesim_tour"
FPS = 10
VISITS = itinerary()
PARTS = (
    ("welcome", "Find your way around", f"Explore {len({c.action for c in VISITS if c.app == 'launcher'})} launcher pages and follow a dome from design to the shop."),
    ("sketch", "Design in Dome Sketch", "Follow a cut card back to the model and compare two skins."),
    ("drawing", "Inspect and edit the frame", "Pick a real member, split it and undo the edit."),
    ("forge", "Make a panel", "Try another edge profile, lay out a cover and follow the jig."),
    ("infill", "Plan the cuts", "Inspect numbered pieces, offcuts and the floor base."),
    ("raw", "Read the wedge joints", "Open a seam, isolate a triangle and inspect the fixture."),
    ("world", "Walk the site", "Compare the foundation, dome, zome and jigs."),
    ("views", "Compare projections", "Look at the same frame from several angles."),
    ("composer", "Furnish the dome", "Check the fit of furniture and compare serviced pads."),
    ("simple", "Follow production", "Watch the factory line and inspect its cost model."),
    ("masterclass", "Teach the geometry", "Follow a triangle from subdivision to a finished dome."),
    ("director", "Set up a shot", "Check camera moves in landscape and portrait."),
    ("voice", "Review and publish", "Locate the narration, review, book and library tools."),
    ("club", "What would you build?", f"Explore the workshop at https://{CLUB_URL}"),
)


def groups():
    for key, title, promise in PARTS:
        if key == "club":
            rows = [Cue("club", "club", str(i), label, line)
                    for i, (label, line) in enumerate(CLUB_HIGHLIGHTS)]
        else:
            rows = []
        yield key, title, promise, rows


SECTIONS = list(groups())
index = 0
for cue in VISITS:
    if cue.chapter == PARTS[index+1][0]:
        index += 1
    SECTIONS[index][3].append(cue)


def frames(cue):
    return round(FPS * max(3.3, len(cue.hint.split()) / 3.65))


def lesson():
    chapters = []
    for number, (key, title, promise, rows) in enumerate(SECTIONS, 1):
        chapters.append(Chapter(key, f"{number:02}", title, promise,
            tuple(c.hint for c in rows), (), sum(map(frames, rows))/FPS,
            (0, 0, 1), key, motion={"actor":"interface", "does":"point", "camera":"push"}))
    return Lesson(KEY, "DOMESIM", "DomeSim in practice | From model to workshop",
                  tuple(chapters), engine="web", ground="off", selftest=selftest,
                  snapshot_prefix=KEY, report=lambda: "\n".join(c.title for c in chapters))


def selftest():
    TOUR.validate()
    assert [c for *_, rows in SECTIONS[:-1] for c in rows] == VISITS
    assert all(rows for *_, rows in SECTIONS)
    assert len({c.slug for c in TOUR.chapters}) == len(SECTIONS)
    print(f"Tour OK: {len(VISITS)} cues, {len(SECTIONS)} chapters")


TOUR = lesson()
