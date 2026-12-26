"""A guided visit to the actual Dome Sketch UI in a temporary Chromium profile."""

from __future__ import annotations

from contextlib import ExitStack
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit


STEPS = (
    ("wedge", "Start with the wedge dome", "Use Preset to load a complete design, then look left for the stock and panel settings."),
    ("metric", "Switch units", "Click m to read the same dimensions in metres across the form, summary and cut list."),
    ("families", "Find matching wedges", "Choose Families to see which pieces share a cut."),
    ("card", "Follow a cut card", "Click a card in the cut list to highlight every matching piece in the dome."),
    ("isolate", "Check the selection", "Click Isolate under Entity Info to see just those pieces and where they repeat."),
    ("seams", "See how panels meet", "Choose Unhide all and then Seams to inspect the joints through the frame."),
    ("alternate", "Change the panel pattern", "Pick Alternating Wedge Dome to see the panel settings and cut cards update together."),
    ("zome", "Try a wedge zome", "Choose The Wedge Zome under Preset to switch from triangles to diamonds."),
    ("rows", "Read the rings", "Click Rows to see how the diamond panels change as they climb toward the peak."),
    ("top", "Look down the axis", "Choose Top to follow the twist of the zome from above."),
    ("panel", "Switch to framed panels", "Load the reference dome under Preset and look for the skin, window and door controls."),
    ("save", "Keep a baseline", "Open Designs, name the cabin and click Save to keep a copy in this browser."),
    ("skin", "Change the covering", "Choose Greenhouse under Skin and watch the interior appear through the clear panels."),
    ("compare", "Compare two designs", "Click Compare in Designs to see which quantities stay the same and how the cost estimate changes."),
    ("map", "Read the panel map", "Choose Panel map to locate matching panel shapes by colour."),
    ("frame", "Expose the frame", "Switch to Frame to remove the skin and glazing from view."),
    ("explode", "Separate the panels", "Click Exploded to see the individual frames and the gaps between them."),
    ("door", "Check the entrance", "Select Door to zoom in on the opening, then move the Door slider to swing it shut."),
    ("floor", "Inspect the floor plan", "Click Floor plan for a level section through the furnished dome."),
    ("interior", "Step inside", "Select Inside to look across the interior from the doorway."),
    ("base", "Start at the base", "Choose Build: base to see the first pieces in place."),
    ("halfway", "Follow the assembly", "Choose Build: halfway and watch the Build slider advance with the frame."),
    ("guide", "Open the build guide", "Click Build guide for the tools, instructions and checks that go with the model."),
    ("next", "Advance one step", "Click Next to follow the instructions and see which parts the step uses."),
    ("cost", "Read the materials estimate", "Open Materials and cost to compare the quantities with the estimated prices."),
    ("export", "Find the shop files", "Open Export to see the drawing, spreadsheet and model formats available for this design."),
    ("stove", "Try a steel design", "Choose Dome Wood Stove under Preset to see the steel plate settings."),
    ("plates", "Match steel plates", "Click Plates to match the colour groups to the cut cards."),
    ("clearances", "Inspect the layout", "Open Clearances for a top view of the stove in its room."),
    ("tank", "Explore the tank", "Pick Dome Water Tank to see the shell, floor plate and manway settings."),
    ("cutaway", "See the tank interior", "Choose Cut-away to see the water and shell in section."),
)

_PRESETS = {"alternate": "wedge-alt", "zome": "zome", "panel": "reference", "stove": "stove", "tank": "tank"}
_SCENES = {
    "families": "Families", "seams": "Seams", "rows": "Rows", "top": "Top",
    "map": "Panel map", "frame": "Frame", "explode": "Exploded", "door": "Door",
    "floor": "Floor plan", "interior": "Inside", "base": "Build: base", "halfway": "Build: halfway",
    "plates": "Plates", "clearances": "Clearances", "cutaway": "Cut-away",
}


def _server():
    """Serve the modeller on a free loopback port without exposing the owner's work."""
    from sketch_claude import server

    class TourHandler(server.Handler):
        def do_GET(self):
            path = urlsplit(self.path).path
            if path in ("/api/jobs", "/api/outputs"):
                return self._json([])
            if path in ("/", "/api/defaults") or path.startswith("/static/"):
                return super().do_GET()
            self.send_error(404)

        def do_POST(self):
            if urlsplit(self.path).path == "/api/model":
                return super().do_POST()
            self._err(403, "Open Dome Sketch from the launcher to create files.")

        def do_PUT(self):
            self.send_error(405)

    httpd = server.serve(0)
    httpd.RequestHandlerClass = TourHandler
    return httpd


class Sketch:
    """Run ordered steps on the calling thread. The presenter supplies the dwell."""

    def __init__(self, width, height, headless=False):
        self.width, self.height = width, height
        self.headless = headless
        self.page = None
        self._stack = ExitStack()

    def close(self):
        self.page = None
        self._stack.close()

    def _open(self):
        from playwright.sync_api import sync_playwright

        httpd = self._stack.enter_context(_server())
        Thread(target=httpd.serve_forever, daemon=True).start()
        self._stack.callback(httpd.shutdown)
        url = f"http://127.0.0.1:{httpd.server_port}/"
        driver = self._stack.enter_context(sync_playwright())
        # Use the full Chromium build for app mode, including headless checks.
        # Some Windows hosts redirect LOCALAPPDATA away from the installed cache.
        exe = Path(driver.chromium.executable_path)
        if not exe.is_file():
            cached = Path.home().joinpath("AppData/Local/ms-playwright", *exe.parts[-3:])
            if cached.is_file():
                exe = cached
        context = self._stack.enter_context(driver.chromium.launch_persistent_context(
            "", executable_path=exe, headless=self.headless, no_viewport=True, accept_downloads=False,
            args=[f"--app={url}", "--window-position=0,0", f"--window-size={self.width},{self.height}",
                  "--enable-unsafe-swiftshader"],
            ignore_default_args=["about:blank", "--enable-automation"],
        ))
        page = self.page = context.pages[0]
        page.set_default_timeout(15000)
        page.wait_for_function("window.domeSketch?.S.data && document.querySelector('#busy').hidden",
                               timeout=45000)
        page.add_style_tag(content="""
            [data-tour] {
                outline: 3px solid #007568 !important;
                outline-offset: 1px;
                box-shadow: 0 0 0 6px #52e3bf44;
                animation: tour-pulse .8s ease-out;
            }
            @keyframes tour-pulse { from { box-shadow: 0 0 0 12px #52e3bf99; } }
            @media (max-height: 800px) {
                #compare .cmp th img { max-width: clamp(90px, 100vh - 420px, 260px); }
                #compare .cmp td { padding: 1px 4px; }
            }
            @media (max-height: 680px) {
                .buildpanel { max-height: 65%; overflow-y: auto; }
                .menu-pop { max-height: 65vh; overflow-y: auto; }
            }
        """)
        if self.headless:
            page.locator("#shadows").uncheck()

    def _highlight(self, control):
        control.evaluate("""el => {
            document.querySelector('[data-tour]')?.removeAttribute('data-tour');
            el.scrollIntoView({block: 'nearest', inline: 'nearest'});
            el.setAttribute('data-tour', '');
        }""")
        return control

    def _click(self, selector):
        self._highlight(self.page.locator(selector)).click()

    def _change(self, selector, value):
        # The form debounces edits. Wait for the new solver response and UI
        # rather than accepting the old model during that interval.
        page = self.page
        with page.expect_response("**/api/model", timeout=45000) as solved:
            self._highlight(page.locator(selector)).select_option(value)
        if not solved.value.ok:
            raise RuntimeError(solved.value.text())
        page.locator("#busy").wait_for(state="hidden", timeout=45000)
        page.wait_for_function("""value => {
            const {defaults, data} = domeSketch.S;
            const preset = defaults.presets.find(p => p.key === value);
            return preset ? data.spec.kind === preset.spec.kind : data.spec.skin === value;
        }""", arg=value)
        self._highlight(page.locator(selector))

    def step(self, action_id):
        if self.page is None:
            try:
                self._open()
            except Exception:
                self.close()
                raise
        page = self.page
        if action_id in _PRESETS:
            if action_id == "stove":
                self._click("#export-btn")
                self._click("details:has(> #materials) > summary")
                page.locator(".tray.right").evaluate("el => el.scrollTop = 0")
            self._change("#preset", _PRESETS[action_id])
        elif action_id in _SCENES:
            if action_id == "families":
                self._click("#ftb-fold")
            if action_id == "seams":
                self._click("#unhide")
                page.keyboard.press("Escape")
            if action_id == "map":
                self._click("#cmp-x")
                self._click("details:has(> #designs) > summary")
                page.locator(".tray.left").evaluate("el => el.scrollTop = 0")
            name = _SCENES[action_id]
            self._highlight(page.locator("#scenes").get_by_role("button", name=name, exact=True)).click()
            page.wait_for_function("name => domeSketch.S.scene === name", arg=name)
            if action_id == "door":
                self._highlight(page.locator("#door")).press("Home")
                page.wait_for_function("domeSketch.S.door === 0")
        elif action_id == "wedge":
            self._highlight(page.locator("#preset"))
        elif action_id == "metric":
            self._click("#units [data-u=m]")
            self._highlight(page.locator("#units"))
        elif action_id == "card":
            card = page.locator("#cutlist .card[data-i][title^='Click']").first
            self._highlight(card).click()
            page.wait_for_function("domeSketch.S.selected.size > 0")
            self._highlight(card)
        elif action_id == "isolate":
            self._click("#isolate")
            page.wait_for_function("domeSketch.S.hidden.size > 0")
        elif action_id == "save":
            self._click("details:has(> #designs) > summary")
            page.locator("#ds-name").fill("Cabin")
            self._click("#ds-save")
            self._highlight(page.locator("#designs .ds").first)
        elif action_id == "skin":
            self._change("#fields select[data-key=skin]", "clear")
        elif action_id == "compare":
            self._click("#ds-cmp")
            self._highlight(page.locator("#compare .cmp"))
        elif action_id == "guide":
            self._click("#guide")
            page.locator("#buildpanel").wait_for()
        elif action_id == "next":
            self._click("#bp-next")
            page.wait_for_function("domeSketch.S.build.i === 1")
        elif action_id == "cost":
            self._click("#bp-close")
            page.locator("#scenes").get_by_role("button", name="Exterior", exact=True).click()
            self._click("details:has(> #materials) > summary")
            page.locator("#materials").evaluate("el => el.scrollIntoView({block: 'start'})")
            self._highlight(page.locator("#materials .mt-total"))
        elif action_id == "export":
            self._click("#export-btn")
            page.locator("#export-menu").wait_for()
        else:
            raise ValueError(f"Unknown Dome Sketch action {action_id!r}")
