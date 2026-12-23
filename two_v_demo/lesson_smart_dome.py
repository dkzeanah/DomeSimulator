"""The Programmable Dome. A design study on the web engine, not a controller.

The panel count and CAN node model are cell_wall.bus()'s. Floor zones are
logical locations on the deck, independent of its structural framing. The
shots use the as-built film's solver mesh and the Cabin World landmarks.

References for the narration:
* https://can-cia.org/can-knowledge/can-cc
* https://www.usfa.fema.gov/prevention/home-fires/prepare-for-fire/home-fire-escape-plans/
* https://www.cpsc.gov/Safety-Education/Safety-Education-Centers/Carbon-Monoxide-Information-Center

    py -3.12 -m film show smart_dome
    py -3.12 -m film stills smart_dome
    py -3.12 -m film make smart_dome
"""

from __future__ import annotations

from . import cell_wall
from .lessons import Chapter, Lesson

# Declared in the opening worksheet before the floor and alarm chapters.
SECTORS = 12                       # Owner's floor plan, independent of the rim hub count.
BANDS = ("core", "middle", "outer")  # Owner's names moving out from the centre.
US_EMERGENCY = "911"               # US standard, see CPSC above.
PANELS = cell_wall.bus()["nodes"]
ZONES = SECTORS * len(BANDS)

SHEET_TITLES = {
    "panels": "THE DESIGN BRIEF",
    "bus": "READING A MESSAGE",
    "floor": "THE FLOOR PLAN",
    "comfort": "A TEST FOR THE WORKSHOP",
    "alarms": "FIRE OR CARBON MONOXIDE",
    "vision": "A WORKSHOP EXPERIMENT",
}


def _chapter(slug: str, title: str, promise: str, lines: tuple[str, ...], sheet: tuple[str, ...],
             camera: str, action: str, actor: str) -> Chapter:
    number = list(SHEET_TITLES).index(slug) + 1
    seconds = len(" ".join((promise, *lines)).split()) / 2.6 + 2
    return Chapter(slug, f"{number:02}", title, promise, lines, sheet, seconds,
                   (0.35, -0.9, 0.34), slug, overlay="math",
                   motion={"actor": actor, "does": action, "camera": camera})


CHAPTERS = (
    _chapter("panels", "The missing triangle",
             f"If {PANELS} triangles could talk, could you hear one go quiet?",
             ("I'd give every panel in this dome a little board to report its temperature.",
              "Watch the blue lights check in. Now one goes dark. Is that patch of the roof cold?",
              "I can't tell. The last reading could be hours old. I want the house to show me exactly "
              "where the data stopped. Here's the design I'd like to test."),
             (f"Model   {PANELS} triangular panels", f"Owner   {SECTORS} floor sectors",
              f"Owner   {len(BANDS)} bands per sector", f"US emergency number   {US_EMERGENCY}"),
             "orbit", "glow", "panels"),
    _chapter("bus", "One shared wire pair",
             "The boards would share a controller area network, or CAN bus.",
             ("Imagine a panel sending a temperature report. Other boards on that bus can hear the same message.",
              "The identifier tells them what kind of report it is. I'd put the location in the data, "
              "so the display knows which triangle to light.",
              "If a report stops arriving, the display marks the reading stale. Finding out whether the fault "
              "is the sensor, the wiring or the board is still my job."),
             ("Message ID   temperature report", "Data   panel label + reading",
              "Missing update   mark stale"),
             "track", "flow,glow", "bus"),
    _chapter("floor", "A map underfoot",
             "Now look straight down at the deck.",
             (f"I've divided the floor plan into {SECTORS} sectors. Follow the lit path from the core "
              "through the middle to the outer edge.",
              f"Repeat that shape all the way around and you get {ZONES} places to check.",
              "Say there's a damp patch near the door. The map can point me to the outer section that "
              "reported it. I still have to find the leak."),
             ("Core  /  middle  /  outer", f"{SECTORS} x {len(BANDS)} = {ZONES} floor sections",
              f"{PANELS} panels + {ZONES} sections", f"= {PANELS + ZONES} locations on the map"),
             "crane", "glow", "floor"),
    _chapter("comfort", "Follow the afternoon sun",
             "Could I cool just the patch above my desk?",
             ("I'd start with a mock panel in the shop. Let a lamp warm one corner.",
              "Then circulate cool water through a sealed loop behind the panel and log how its temperature changes.",
              "Leave the next panel alone for comparison. Does the difference last? Does moisture collect? "
              "Until I've run that test, I can't promise a cooler room or a smaller bill."),
             ("Test   warm a small patch", "Compare   loop on versus off",
              "Log   temperature and moisture", "Cooling performance   unknown"),
             "push", "glow,flow", "thermal loop"),
    _chapter("alarms", "When the alarm sounds",
             "Smoke and carbon monoxide alarms have to work independently of this experiment.",
             ("I wouldn't put fire protection in the hands of a prototype or count on a fan or a flooded panel.",
              "If there's a fire or a carbon monoxide alarm sounds, get everyone outside to fresh air immediately. "
              f"In the United States, call {US_EMERGENCY} from outside. Stay out until responders clear the building."),
             ("Use independent alarms", "Get outside immediately", f"US   call {US_EMERGENCY} from outside",
              "Stay out until cleared"),
             "pull", "walk,phone", "builder"),
    _chapter("vision", "Where did I leave the saw?",
             "The first thing I want my workshop to learn is where I put things.",
             ("I'd show a camera the saw on the stump, mark it in the picture, and correct the model when "
              "it guessed wrong.",
              "Then I'd try a fresh view. If the camera lost sight of the saw, I'd want the last confirmed "
              "location and the time it saw it. That's the same lesson as the silent panel.",
              "What would you want your workshop to remember?"),
             ("Label a tool in a frame", "Check it from a different angle",
              "Keep the last confirmed sighting"),
             "orbit", "point,think", "builder"),
)


def web_stage() -> dict:
    from .lesson_cloth_ground import web_stage as cabin_stage

    cabin = cabin_stage()
    return {
        "module": "/static/stage_smart.js",
        "lm": cabin["lm"], "dome": cabin["dome"], "door": cabin["door"], "pines": cabin["pines"],
        "sectors": SECTORS, "bands": list(BANDS),
        "notes": {"bus": "MESSAGE PATHS, SCHEMATIC", "floor": "SENSOR ZONES ON THE DECK",
                  "comfort": "PROPOSED TEST", "vision": "SIMULATED DETECTION"},
    }


def web_equations() -> dict[str, list[str]]:
    return {chapter.slug: list(chapter.equations) for chapter in CHAPTERS}


def _selftest() -> None:
    SMART_DOME_LESSON.validate()
    stage = web_stage()
    assert PANELS == len(stage["dome"]["faces"]) == 40
    assert stage["sectors"] * len(set(stage["bands"])) == ZONES == 36
    assert stage["bands"] == ["core", "middle", "outer"]
    assert not cell_wall.check_scenario({"thermal": "cool"})
    assert tuple(SHEET_TITLES) == tuple(c.stage for c in CHAPTERS)
    for c in CHAPTERS:
        assert c.motion and c.motion["does"] and c.motion["camera"]
        assert len(c.equations) <= 4 and all(len(row) <= 38 for row in c.equations)
    assert US_EMERGENCY in CHAPTERS[0].equations[-1]


SMART_DOME_LESSON = Lesson(
    key="smart_dome", brand="ZEANAH LAB / DESIGN STUDY", title="The Programmable Dome",
    chapters=CHAPTERS, selftest=_selftest, snapshot_prefix="smart_dome", engine="web", ground="off",
)
