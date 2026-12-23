"""The Programmable Dome. A design study on the web engine, not a controller.

The panel count and CAN node model are cell_wall.bus()'s. Floor zones are
logical locations on the deck, independent of its structural framing. The
behaviours (flood a hot triangle, reverse the air for smoke or carbon monoxide,
the situations and the interlocks that refuse conflicting commands) and every
figure they state are cell_wall's: fire(), fog(), rain(), cooling(),
flotation(), complexity(), SCENARIOS and check_scenario(). The flood and the
air are shown as what the house does while people leave, never instead of it. The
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

# Every figure the behaviour chapters state, computed by the cell wall's model.
FIRE = cell_wall.fire()          # one triangle flooded, all forty, and an ember defence
ROOM = cell_wall.fog()           # the room's air volume and how fast fog fills it
RAIN = cell_wall.rain()
COOL = cell_wall.cooling()
FLOAT = cell_wall.flotation()
VALVES = cell_wall.complexity()
REFUSED = {
    "fog": cell_wall.check_scenario({"fog": "fog", "air_in": "supply"}),
    "flood": cell_wall.check_scenario({"water": "flood", "filter": "intake"}),
}
FIGURES = {
    "one_gpm": f"{FIRE['one_gpm']:.1f}", "one_min": f"{FIRE['one_min']:.0f}",
    "tank_gal": f"{FIRE['tank_gal']:.0f}", "all_min": f"{FIRE['tank_min']:.1f}",
    "ember_tanks": f"{FIRE['ember_tanks']:.0f}", "room_m3": f"{ROOM['volume_m3']:.0f}",
    "fog_s": f"{ROOM['seconds']:.0f}", "rain_gal": f"{RAIN['gal_year']:,.0f}",
    "dew_c": f"{COOL['dew_c']:.1f}", "float_x": f"{FLOAT['ratio']:.2f}",
    "spare_pct": f"{(FLOAT['ratio'] - 1) * 100:.0f}",
    "valves": f"{VALVES['valves_every_cell']}", "valves_band": f"{VALVES['valves_by_band']}",
}
F = FIGURES

SHEET_TITLES = {
    "panels": "THE DESIGN BRIEF",
    "bus": "READING A MESSAGE",
    "floor": "THE FLOOR PLAN",
    "flood": "GETTING HOT",
    "air": "SMOKE OR CARBON MONOXIDE",
    "modes": "THE PROGRAMMABLE HOUSE",
    "rules": "THE INTERLOCKS",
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
             ("The dynamic house. The programmable house. The mechanical house. "
              "The smart home of smart homes. It starts with one idea.",
              "I'd give every panel in this dome a little board to report its temperature.",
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
    _chapter("flood", "Getting hot? Flood that triangle",
             "Every triangle has its own water loop, so the house can wet just one.",
             ("Say one panel on the sunny side gets too hot, far hotter than the sun could make it.",
              f"The house opens that one loop and floods it. One triangle takes about {F['one_gpm']} gallons "
              f"a minute, so a {F['tank_gal']} gallon tank keeps it wet for {F['one_min']} minutes.",
              f"Flood all forty at once and that tank is empty in {F['all_min']} minutes. Holding off embers "
              f"from a wildfire would take about {F['ember_tanks']} tanks.",
              "So the flood buys a wall some time. It is not a sprinkler system, and it never replaces getting out."),
             (f"One triangle   {F['one_gpm']} gal/min", f"{F['tank_gal']} gal tank   {F['one_min']} min for one",
              f"All 40   empty in {F['all_min']} min", f"Embers   about {F['ember_tanks']} tanks"),
             "push", "flow,glow", "water loop"),
    _chapter("air", "Smoke or carbon monoxide",
             "When the air goes bad, the house turns its air flow around.",
             ("Smoke detected. The vents at the top open and the fans pull air up and out. "
              "The intake at the rim stays shut, so no outside smoke is drawn in.",
              "Carbon monoxide detected. The house exhausts the indoor air hard and pulls fresh air in at the rim. "
              f"The room holds about {F['room_m3']} cubic metres of air to replace.",
              "Either way, the house works on the air while you walk out the door. It never asks you to stay."),
             ("Smoke   out the top, intake shut", "CO   exhaust out, fresh air in",
              f"Room air   {F['room_m3']} m3", "People   outside first"),
             "crane", "flow,glow", "air"),
    _chapter("modes", "One house, many programs",
             "Every situation is a program the house runs on its own skin.",
             (f"Rainstorm. The outer channel catches rain for the tank, about {F['rain_gal']} gallons a year off this roof.",
              f"Humid afternoon. The room-side panels run cool, but stay above the {F['dew_c']} degree dew point, "
              "so they never sweat.",
              f"Somebody breaking in. The room fills with fog in about {F['fog_s']} seconds.",
              "Water coming up. Bladders around the lowest ring inflate, with enough lift to float the dome "
              f"and {F['spare_pct']} percent to spare."),
             (f"Rain   {F['rain_gal']} gal/yr", f"Cool   above {F['dew_c']} C dew point",
              f"Intruder fog   {F['fog_s']} s", f"Flood lift   {F['float_x']}x the weight"),
             "orbit", "glow,flow,rain", "panels"),
    _chapter("rules", "Rules it can't break",
             "A programmable house needs rules it refuses to break.",
             ("Some commands fight each other. Fog with the fresh-air fans running just blows the fog away, "
              "so the house refuses it.",
              "Flood the walls while the intake pulls outside air in, and you pull wildfire air straight inside. Refused.",
              "Every situation is checked against those rules before a single valve moves.",
              f"That's the mechanical house, and it isn't simple. Making every cell addressable takes "
              f"{F['valves']} valves. Grouping them by ring takes {F['valves_band']}."),
             ("Fog + fans   refused", "Flood + intake   refused",
              f"Every cell   {F['valves']} valves", f"By ring   {F['valves_band']} valves"),
             "orbit", "glow", "panels"),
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
             ("Everything the house does in a fire is extra. The flood and the fans buy time; they don't protect people.",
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
        "sectors": SECTORS, "bands": list(BANDS), "figures": FIGURES,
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
    # the behaviours come from the model's rules: the real situations pass, the conflicts are refused
    assert all(not cell_wall.check_scenario(m) for _k, _w, m in cell_wall.SCENARIOS)
    assert REFUSED["fog"] and REFUSED["flood"]
    assert FIRE["one_min"] > 60 > 10 > FIRE["tank_min"], "one triangle lasts, all forty do not"
    said = " ".join(" ".join(c.narration) for c in CHAPTERS)
    for phrase in ("too hot", "floods it", "all forty", "Smoke detected", "intake at the rim",
                   "Carbon monoxide detected", "Rainstorm", "Humid afternoon", "breaking in",
                   "Water coming up", "fresh-air fans", "Flood the walls", "before a single valve", "isn't simple"):
        assert phrase in said, f"the stage cues on {phrase!r}"


SMART_DOME_LESSON = Lesson(
    key="smart_dome", brand="ZEANAH LAB / DESIGN STUDY", title="The Programmable Dome",
    chapters=CHAPTERS, selftest=_selftest, snapshot_prefix="smart_dome", engine="web", ground="off",
)
