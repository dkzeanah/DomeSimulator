"""Live DomeSim windows for the guided tour.

Run one named world per child process. The parent sends one step ID per line
and waits for SHOWCASE DONE after the app has presented the result. No keyboard
or mouse input is sent to the desktop.
"""

from __future__ import annotations

import argparse
from collections import Counter
from contextlib import chdir, redirect_stdout
import os
from pathlib import Path
from queue import Empty, SimpleQueue
import sys
from tempfile import TemporaryDirectory
from threading import Thread


# ID, chapter title, teaching point, pygame keys. A few widgets only have
# mouse controls. @ names call those controls' callbacks in _widget below.
_TOUR = {
    "creator": (
        ("start", "Dome Creator", "Start in orbit view and drag around the building to check its exterior.", ""),
        ("roof", "Look into the rooms", "Press R to hide the roof and see the floor layout.", "r"),
        ("inventory", "Find furnishings", "Press I to inspect the inventory of objects you can place.", "i"),
        ("suite", "Change the design", "Close the inventory with I, then press M for the dome design controls.", "i m"),
        ("power", "Inspect the utilities", "Close the suite with M and use N to open the power controls.", "m n"),
        ("six", "Compare viewpoints", "Close the suite and press Tab to see the building from several directions.", "m r TAB"),
    ),
    "forge": (
        ("start", "Dome Forge", "Use the layer controls to examine the frame and the panels that enclose it.", ""),
        ("inside", "Inside the shell", "Press 2 for an inside view with the cutaway enabled.", "2"),
        ("groups", "Panel groups", "Return with 1, toggle the cutaway with C and press M to inspect a pentagon.", "1 c m"),
        ("hourglass", "Compare panel groups", "Press Tab to switch to hourglasses and Right to step through them.", "TAB RIGHT"),
        ("panel", "Panel Creator", "Press M to put one triangle on the bench and compare its edge profiles.", "m"),
        ("profile", "Try a different strut", "Select an edge and press Left to change its profile without changing the other edges.", "@edge LEFT"),
        ("roll", "Turn the stock", "Press R to roll the selected strut and check which face meets the panel.", "r"),
        ("patterns", "Cover Patterns", "Press M for the flat layout and choose Add a piece to see the available shapes.", "m"),
        ("pieces", "Spot the overhang", "Add both triangle shapes and look for the point hanging below the edge of the sheet.", "@pieces"),
        ("arrange", "Fit the sheet", "Choose Auto-arrange to put the triangles side by side and check the fit message.", "@arrange"),
        ("jigs", "Jig Shop", "Press M to see how the jig locates the struts during assembly.", "m"),
        ("advance", "Follow the build", "Use Right to advance the jig instructions and watch what changes on the bench.", "RIGHT RIGHT"),
        ("swap", "Compare jigs", "Press Tab to see the same step on the other jig.", "TAB"),
    ),
    "composer": (
        ("start", "Dome Composer", "Start in the furnished store and use Tab to switch rooms.", ""),
        ("home", "Plan a home", "Press Tab to open the home layout and X to hide its shell.", "TAB x"),
        ("pick", "Choose furniture", "Use E to change category and D to preview the next piece.", "e d"),
        ("turn", "Check the fit", "Use the arrow keys to move the preview and R to turn it before placing it.", "RIGHT RIGHT r"),
        ("fit", "Read the placement result", "Press Enter to try the placement and check the message for a fit or a collision.", "RETURN"),
    ),
    "raw": (
        ("start", "Raw Wedge Dome", "Use F2 to hide the controls and see how complete triangles form the frame.", ""),
        ("seam", "Read a seam", "Press 2 to select a short seam and follow the highlighted edge between the panels.", "@seam 2"),
        ("explode", "Separate the triangles", "Press X repeatedly to open gaps between complete panels.", "x x x"),
        ("solo", "Inspect one panel", "Use Q to isolate a triangle and Y to advance to another panel.", "@solo q y"),
        ("skin", "Close the shell", "Press Q to restore the frame, C to close the gaps and P to show the skin.", "@overview q c p"),
        ("cost", "Seed Console", "Press F3 for the cost estimate and read the breakdown beside the model.", "F3"),
        ("prices", "Check the inputs", "Select Prices to see which rates the estimate uses.", "@prices"),
        ("levers", "Explore the estimate", "Choose Levers to compare how the available changes affect cost.", "@levers"),
    ),
    "jig": (
        ("start", "Jig Focus World", "Use F3 for an angled view of the fixture and the panel it produces.", ""),
        ("top", "Read the stops", "Press F6 to look down on the jig and 9 to step back through its build.", "F6 9 9"),
        ("corner", "Inspect a corner", "Press Space for a close view of the joint and its guides.", "SPACE"),
        ("trim", "Follow the trim", "Press 0 to advance to the flush-cut stage and compare the overhanging ends.", "0"),
        ("finish", "Lift off the panel", "Advance with 0 and press F3 to see the finished panel and fixture.", "0 F3"),
    ),
    "views": (
        ("start", "2V Multiview", "Compare the same dome in the elevation, perspective and plan views.", ""),
        ("top", "Read the plan", "Press 5 to inspect the footprint directly from above.", "5"),
        ("wire", "Trace the frame", "Press 4 to see the struts on both sides in wireframe.", "4"),
        ("perspective", "Check depth", "Press 2 for perspective and F to toggle the faces.", "2 f"),
        ("all", "Compare projections", "Press 0 to return to the complete grid.", "0"),
    ),
    "gallery": (
        ("start", "Projection gallery", "Use the projection viewer to compare different ways of drawing the same dome.", ""),
        ("page", "Browse the gallery", "Press Right to page through the next group of projections.", "RIGHT"),
        ("detail", "Enlarge one projection", "Press 1 to expand the first view on this page.", "1"),
        ("grid", "Compare the next group", "Press 0 to restore the grid and Tab to advance another page.", "0 TAB"),
    ),
    "legacy": (
        ("start", "Earlier raw wedge viewer", "Open the older single-file simulator to compare its original joint display.", ""),
        ("orient", "Turn the wedge", "Press U to cycle the orientation and follow the coloured faces.", "u"),
        ("hand", "Reverse the joints", "Press K to reverse the direction in which the members meet.", "k"),
        ("apart", "Examine the edges", "Press X to separate neighbouring panels and expose the wedge faces.", "x x"),
    ),
    "infill": (
        ("start", "Triangle Infill", "Choose a triangle and match its numbered pieces to the list of cuts.", ""),
        ("under", "Inspect the underside", "Press U to turn the triangle over and see the other side of the infill.", "u"),
        ("piece", "Read a piece", "Press U to return to the top and Down to select the next piece and its cutting notes.", "u DOWN"),
        ("saw", "Review the cut", "Use the step arrows to select a cut, then watch the piece and offcut in the Saw view.", "@saw"),
        ("explode", "See how it fits", "Return to Panel and choose Explode to separate the numbered pieces.", "@explode"),
        ("cover", "Compare a cover", "Switch Fill or cover to Cover and inspect the layout over the open side.", "@cover"),
        ("floor", "Floor base", "Change Make to Floor base and check the platform layout, spans and pier positions.", "@floor"),
        ("build", "Follow the sequence", "Choose Build it to watch the platform come together piece by piece.", "@build"),
    ),
    "zome": (
        ("start", "Wedge Zome", "Use the person for scale and follow the diamonds as they twist toward the top.", ""),
        ("row", "Isolate a row", "Press 2 to isolate the second row and X to open gaps between panels.", "2 x x"),
        ("sticks", "Compare stock", "Press C to close the gaps, 0 for all rows and M for square sticks.", "c 0 m"),
        ("jig", "Check the jig", "Press L to visit the jig and 9 to remove the last stick.", "l 9"),
        ("finish", "Close the diamond", "Press 0 to place the last stick and read the step on the jig.", "0"),
        ("skin", "Enclose the zome", "Press R for the front view and P to show the skin.", "r p"),
    ),
    "world": (
        ("start", "DomeSim world", "From Wedge Zome, open the whole world to see the dome, foundation and zome together.", ""),
        ("skins", "Compare layers", "Press P to show the deck and skins over the frames.", "p"),
        ("dome_jig", "Dome jig", "Press L to inspect the panel fixture beside the dome.", "l"),
        ("zome_jig", "Zome jig", "Press L again to compare the zome table with the dome jig.", "l"),
        ("base_jig", "Foundation layout", "Press L once more to see the layout jig for the base.", "l"),
        ("alternate", "Alternating wedges", "Press K to see which wedge orientations meet along each seam.", "k"),
        ("pattern", "Compare seam patterns", "Press M and check the new orientation pattern against the seam readout.", "m"),
        ("bands", "Build in bands", "Press N to start at the ground and add the next row of panels.", "n n"),
        ("cloth", "Cloth study", "Press H to compare the cloth on the frame with the flat pattern on the roll.", "@cloth p h"),
        ("fit", "Test coverage", "Press C to change the face target and F2 to see the fabric fit report.", "c F2"),
    ),
    "park": (
        ("start", "Dome Park", "Use the site overview to find the selected pad and its bill.", ""),
        ("focus", "Visit another pad", "Use ] to select the next pad and F to move in for a closer view.", "RIGHTBRACKET f"),
        ("deck", "Compare surfaces", "Press D to change the deck material and check how the bill changes.", "d"),
        ("utilities", "Check services", "Press U to toggle the utility column for this pad.", "u"),
        ("site", "Return to the site", "Press Home to see the edited pad in the wider network.", "HOME"),
    ),
    "seeds": (
        ("start", "Seed park", "In Dome Park, choose the seed layout to compare fit-outs on serviced pads.", ""),
        ("focus", "Visit a seed", "Press F to focus on the selected unit and its bill.", "f"),
        ("open", "Look under the shell", "Press L to open the shell and bring the crane to the selected pad.", "l"),
        ("remove", "Inspect the fit-out", "Press K to hide the shell and see how the interior uses the space.", "k"),
        ("next", "Try another fit-out", "Press N to cycle through the units that fit this pad.", "n"),
    ),
    "simple": (
        ("start", "Assembly Line Simple", "Follow the build as it travels between stations.", ""),
        ("speed", "Speed up the line", "Press ] to move through the assembly stages more quickly.", "RIGHTBRACKET RIGHTBRACKET"),
        ("cutaway", "Watch the interior", "Press C to see the work inside the shell.", "c"),
        ("follow", "Stay at a station", "Press F to leave the camera in place as the build moves on.", "f"),
    ),
    "factory": (
        ("start", "Assembly Line", "Watch station progress and the crew working on the current build.", ""),
        ("follow", "Follow production", "Press ] to speed up the simulation and V for the cinematic camera.", "RIGHTBRACKET RIGHTBRACKET v"),
        ("xray", "See through the shell", "Press X for the X-ray view of work inside the dome.", "x"),
        ("compare", "Compare buildings", "Press B to frame the comparison area and read the benchmark panel.", "x b"),
    ),
    "scout": (
        ("start", "Live cinematic scout", "From the director, choose Live scout to check a scene at walking height.", ""),
        ("drone", "Scout from above", "Press 2 for drone mode and Home for its starting view.", "2 HOME"),
        ("play", "Preview the timeline", "Press Space to watch the episode through its planned camera moves.", "SPACE"),
        ("frame", "Check a frame", "Press Space to pause and Right to step forward one frame.", "SPACE RIGHT"),
    ),
    "presenter": (
        ("start", "Presenter Studio", "Open a presentation in the Scene Composer and inspect its first shot.", ""),
        ("stage", "Inspect the stage", "Press Tab to see which objects the scene uses.", "TAB"),
        ("scene", "Inspect the scene", "Press Tab again to see the scene and presentation settings.", "TAB"),
        ("shot", "Select a shot", "Return with Tab, then press Right to select the next shot in the timeline.", "TAB RIGHT"),
        ("play", "Preview the motion", "Press Space to preview the presentation in the editor.", "SPACE"),
    ),
    "masterclass": (
        ("start", "2V Masterclass", "Use the chapter controls to move between the geometry and the finished frame.", ""),
        ("split", "Subdivide the faces", "Press 6 to see each parent edge divided in half.", "6"),
        ("sphere", "Form the dome", "Press 7 to see the new points projected onto the sphere.", "7"),
        ("chord", "Read the struts", "Press 8 to group the chords by length and U to switch units.", "8 u"),
    ),
    "cabin": (
        ("start", "Cabin World Pilot", "Use Home to start at the log that supplies the frame.", ""),
        ("frame", "Follow the material", "Press 2 to jump to the dome and watch the crown panels go into place.", "2"),
    ),
}

WORLDS = {slug: tuple(step[:3] for step in steps) for slug, steps in _TOUR.items()}


def _frame_raw(app, view):
    """Aim at solver landmarks so the selected seam and solo face stay visible."""
    from geodesic_raw_wedge_dome_dihedral import aim_camera, figure_anchor
    model = app.model
    app.camera.fly_mode = True
    radius = model.topology.sphere_radius_in
    if view == "@seam":
        index = next(i for i, seam in enumerate(model.seams) if seam.edge_type == "B")
        anchor = figure_anchor(model, f"seam:{index}")
        aim_camera(app, anchor, radius * 0.86, 16, 12, "radial")
    elif view == "@solo":
        # Y advances one face when the window handles this step's key events.
        anchor = figure_anchor(model, f"face:{app.jig_panel + 1}")
        aim_camera(app, anchor, radius * 0.83, 8, 10, "radial")
    else:
        aim_camera(app, figure_anchor(model, "dome"), radius * 2.1, 24, 20)


def _widget(app, action):
    """Use the same callbacks as the desktop widgets, independent of DPI."""
    if action == "@edge":
        app.bench_selection = {app.bench_edge}
    elif action == "@pieces":
        app._add_piece("single_iso")
        app._add_piece("single_equi")
    elif action == "@arrange":
        app._auto_arrange()
    elif action in ("@seam", "@solo", "@overview"):
        _frame_raw(app, action)
    elif action == "@cloth":
        app.world.doc.visible.update(dome_cover=True, cloth_pattern=True)
    elif action in ("@prices", "@levers"):
        app.toggle_seed_console(action[1:])
    elif action == "@saw":
        steps = app.recipes[app.selected].steps
        cut = next(i for i, step in enumerate(steps)
                   if step.anim and step.anim.get("type") in ("mitre", "freehand"))
        app._set_step(cut)
    elif action == "@explode":
        app._set_view("panel")
        app._toggle_explode()
    elif action == "@cover":
        app._toggle_explode()
        app._cycle("mode", ["fill", "cover"], 1)
    elif action == "@floor":
        app._set_make()
    elif action == "@build":
        app._start_build()
    else:
        raise ValueError(f"Missing widget action {action}")


def _open(slug, size, scratch):
    """Construct the real app. Bypass CLI entry points that consume tickets."""
    if slug == "creator":
        from dome_creator import DomeCreatorApp
        return DomeCreatorApp()
    if slug == "forge":
        from dome_forge.app import DomeForgeApp
        return DomeForgeApp(size=size)
    if slug == "composer":
        from two_v_demo.composer_app import ComposerApp
        return ComposerApp(size=size)
    if slug in ("raw", "legacy", "jig"):
        import seed_model
        seed_model.OVERRIDE_PATH = scratch / "seed_prices.json"
        if slug == "legacy":
            import geodesic_raw_wedge_dome_single as raw
        else:
            import geodesic_raw_wedge_dome_dihedral as raw
        # The raw viewers automatically save their config on normal exit.
        raw.CONFIG_PATH = scratch / "dome_config.json"
        raw.EXPORT_DIR = scratch / "exports"
        if slug == "jig":
            from jig_focus_world import JigFocusWorldApp
            app = JigFocusWorldApp()
        else:
            app = raw.DomeWorldApp()
            app.show_head_overfit = app.show_jig = app.show_ideal = app.show_pinwheel_joints = False
            _frame_raw(app, "@overview")
        app.width, app.height = size
        app.show_hud = False
        app._capture_mouse(False)
        return app
    if slug in ("views", "gallery"):
        if slug == "views":
            from geodesic_2v_multiview import App
        else:
            from geodesic_2v_114_views import App
        app = App()
        app.window_size = size
        return app
    if slug == "infill":
        from infill.app3d import App
        return App(size=size)
    if slug == "zome":
        from wedge_zome import app as zome
        zome.CONFIG = scratch / "settings.json"
        app = zome.ZomeWorldApp()
        app.width, app.height = size
        app.state.legend = False
        app.rebuild()
        app._capture(False)
        return app
    if slug == "world":
        from world3d import document, window
        # Document.load binds the user's saved path as a default argument.
        # Use a fresh solution even on machines with a saved edit log.
        document.Document.load = lambda self: False
        app = window.App()
        app.width, app.height = size
        app.show_help = app.show_hud = False
        app.world.doc.visible.update(dome_cover=False, cloth_pattern=False)
        window._aim(app.cam, *window.VIEWS["overview"])
        app.cam.fly_mode = True
        app._capture(False)
        # A failed frame must reach the controller, not be logged and retried.
        def fail(exc):
            raise exc
        app.report = fail
        return app
    if slug in ("park", "seeds"):
        from dome_park import DomeParkApp
        from park_world import seed_park
        return DomeParkApp(size=size, park=seed_park() if slug == "seeds" else None)
    if slug in ("factory", "simple"):
        if slug == "factory":
            from assembly_line import AssemblyLineApp
        else:
            from assembly_line_simple import AssemblyLineApp
        return AssemblyLineApp(windowed=True, size=size)
    if slug == "scout":
        from world3d.cinema import default_episode
        from world3d.cinema_live import Scout
        app = Scout(episode=default_episode(), size=size)
        app.capture(False)
        return app
    if slug == "presenter":
        from presenter.studio import StudioApp
        from presentations.airflow_dome import build
        return StudioApp(build(), size=size)
    if slug in ("masterclass", "cabin"):
        from two_v_demo.app import MasterclassApp
        if slug == "cabin":
            from two_v_demo.lesson_cabin_pilot import CABIN_PILOT_LESSON
            return MasterclassApp(size=size, lesson=CABIN_PILOT_LESSON)
        return MasterclassApp(size=size)
    raise ValueError(slug)


def _read_commands(commands):
    try:
        for line in sys.stdin:
            commands.put(line.strip())
            if line.strip() == "quit":
                return
    finally:
        commands.put("quit")  # EOF also releases an orphaned window.


def _play(slug, size, scratch, output, *, hidden=False):
    """Adapt pygame in this disposable child only. Each app owns its run loop."""
    import pygame as pg

    set_mode = pg.display.set_mode
    def window(_requested, flags=0, *args, **kwargs):
        flags &= ~(pg.FULLSCREEN | pg.RESIZABLE)
        flags |= pg.HIDDEN if hidden else pg.NOFRAME
        surface = set_mode(size, flags, *args, **kwargs)
        if not hidden:
            from pygame._sdl2.video import Window
            Window.from_display_module().position = (0, 0)
        return surface

    pg.display.set_mode = window
    pg.event.set_grab = lambda enabled: None
    pg.mouse.set_visible = lambda visible: True
    pg.key.get_mods = lambda: 0
    pg.key.get_pressed = Counter  # continuous movement keys must also stay idle
    app = _open(slug, size, scratch)
    program = {key: command for key, _, _, command in _TOUR[slug]}
    commands = SimpleQueue()
    Thread(target=_read_commands, args=(commands,), daemon=True).start()

    # Intercept only this process's events. Real input must not edit a design,
    # start an export, move the camera or deliver keystrokes to another app.
    get_events = pg.event.get
    flip = pg.display.flip
    reply = "READY"
    current, sample = "", 0
    capture = os.getenv("DOMESIM_PLATES")

    def events():
        nonlocal reply, current, sample
        for event in get_events():
            if (event.type == pg.QUIT or
                    (event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE)):
                return [pg.event.Event(pg.QUIT)]
        if reply:
            return []
        try:
            action = commands.get_nowait()
        except Empty:
            return []
        if action == "quit":
            return [pg.event.Event(pg.QUIT)]
        keys = []
        for key in program[action].split():
            if key.startswith("@"):
                _widget(app, key)
            else:
                keys.append(pg.event.Event(pg.KEYDOWN, key=getattr(pg, "K_" + key),
                                           mod=0, unicode=key if len(key) == 1 else ""))
        current, sample = action, 0
        reply = "DONE"
        return keys

    def present():
        nonlocal reply, sample
        if capture and reply == "DONE":
            from .capture import gl_plate
            gl_plate(slug, current, size, sample)
            sample += 1
            if sample < 6:
                flip()
                return
        flip()
        if reply:
            print(f"SHOWCASE {reply}", file=output, flush=True)
            reply = None

    pg.event.get = events
    pg.display.flip = present
    if slug == "factory":
        app.run_loop()
    else:
        app.run()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug", choices=WORLDS)
    parser.add_argument("width", type=int)
    parser.add_argument("height", type=int)
    parser.add_argument("--hidden", action="store_true", help="Exercise the tour without showing a window.")
    args = parser.parse_args()
    if min(args.width, args.height) < 1:
        parser.error("window dimensions must be positive")

    # Some apps use relative filenames for their databases or presets. Keep
    # all of them outside the working tree and ignore inherited smoke runs.
    os.environ.pop("SDL_VIDEO_CENTERED", None)
    os.environ.update(SDL_VIDEO_WINDOW_POS="0,0",
                      SDL_AUDIODRIVER="dummy", PYGAME_HIDE_SUPPORT_PROMPT="1",
                      AL_DB=":memory:", DOME_SMOKE="0")
    os.environ.pop("AL_PRICING_FILE", None)
    os.environ.pop("DOME_SHOT_DIR", None)
    output = sys.stdout
    with TemporaryDirectory(prefix="domesim-tour-") as folder, chdir(folder), redirect_stdout(sys.stderr):
        _play(args.slug, (args.width, args.height), Path(folder), output, hidden=args.hidden)


if __name__ == "__main__":
    main()
