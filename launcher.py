"""DomeSim Launcher — one GUI for every standalone tool in this project.

Dome Creator, Assembly Line (and its earlier Simple variant), Presenter
Studio, the Masterclass lessons, Local Voice Studio, and the project
Flatten utility all used to be configured with command-line flags.
That CLI surface has been removed from every tool; this launcher is now
the only supported way to set them.

Mechanism: each tab writes a one-shot JSON "launch ticket"
(``launcher_common.write_config``) describing what you chose, then
spawns the tool with **no command-line arguments at all**. The tool
reads and deletes that ticket at startup (``consume_config``) and acts
on it instead of parsing ``sys.argv``. Running a tool directly, without
this launcher, finds no ticket and falls back to a sensible default
(the plain windowed/fullscreen app) — the scripts still run standalone,
they just no longer accept flags to change their behavior.

Every launch streams the tool's stdout/stderr into the log pane at the
bottom of this window, so console-only actions (self-tests, exports,
diagnostics, batch renders) are visible without opening a terminal.
"""

from __future__ import annotations

import os
from pathlib import Path

import launcher_common as lc

ROOT = Path(__file__).resolve().parent

#: The domes the launcher's sketch-claude tab can draw a plan set for (the app offers any size).
_SKETCH_SIZES = {
    "16 ft reference (4.88 m)": {},
    "4 m": {"diameter_m": 4.0},
    "15 ft (4.57 m)": {"diameter_m": 4.572},
    "5 m": {"diameter_m": 5.0},
    "6 m": {"diameter_m": 6.0},
    "2V hemisphere, 4 m": {"frequency": 2, "cut": "1/2", "diameter_m": 4.0},
}

#: The sidebar's groups, in order, and which tools sit in each. A tool not
#: listed lands in "Other", so adding a tab never makes it disappear.
NAV_GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Design & build", ("Dome Creator", "Dome Forge", "Dome Composer", "sketch-gpt", "sketch-claude",
                        "Raw Wedge Dome", "Assembly Line",
                        "Assembly Line (Simple)", "Flatten Utility")),
    ("Films & media", ("Masterclass", "Re-render Queue", "My Voice", "Presenter Studio",
                       "Video Review", "Beat Studio", "Local Voice Studio")),
    ("Books", ("Wedge Method Book", "Book: 40 Hour Cabin")),
    ("Park & network", ("Dome Park",)),
    ("Research", ("Research & Keywords",)),
    ("Agents", ("Project Agent",)),
)


def make_tool_nav(tk, ttk):
    """A grouped sidebar that stands in for the old strip of seventeen tabs.

    It offers exactly what the launcher used from ``ttk.Notebook`` --
    ``add``, ``tabs``, ``tab(id, "text")``, ``select`` and the
    ``<<NotebookTabChanged>>`` event -- so every tool's page is built
    unchanged; only how you get to it is new.
    """

    class ToolNav(ttk.Frame):
        WIDTH = 196
        BG = "#1d2a24"

        def __init__(self, master):
            super().__init__(master)
            # The sidebar scrolls, so no tool can ever fall off the bottom of
            # a short screen; on a normal one it all fits and never moves.
            self.side_canvas = tk.Canvas(self, bg=self.BG, width=self.WIDTH,
                                         highlightthickness=0, bd=0)
            self.side_canvas.pack(side="left", fill="y")
            self.side = tk.Frame(self.side_canvas, bg=self.BG)
            self.side_canvas.create_window((0, 0), window=self.side, anchor="nw",
                                           width=self.WIDTH)
            self.side.bind("<Configure>", lambda _e: self.side_canvas.configure(
                scrollregion=self.side_canvas.bbox("all")))
            self.side_canvas.bind("<Enter>", lambda _e: self.side_canvas.bind_all(
                "<MouseWheel>", self._wheel))
            self.side_canvas.bind("<Leave>", lambda _e: self.side_canvas.unbind_all(
                "<MouseWheel>"))
            self.content = ttk.Frame(self)
            self.content.pack(side="left", fill="both", expand=True, padx=(10, 0))
            self._pages: list[tuple[str, object, str]] = []
            self._buttons: dict[str, object] = {}
            self._current: str = ""
            self._groups: dict[str, object] = {}
            for title, _members in NAV_GROUPS + (("Other", ()),):
                box = tk.Frame(self.side, bg=self.BG)
                tk.Label(box, text=title.upper(), bg=self.BG, fg="#9fb3a8",
                         font=("Segoe UI", 8, "bold"), anchor="w").pack(
                    fill="x", padx=12, pady=(7, 1))
                self._groups[title] = box

        def _wheel(self, event) -> None:
            if self.side.winfo_height() > self.side_canvas.winfo_height():
                self.side_canvas.yview_scroll(int(-event.delta / 120), "units")

        def _order(self, text: str) -> int:
            for _title, members in NAV_GROUPS:
                if text in members:
                    return members.index(text)
            return 999

        def _group_of(self, text: str) -> str:
            for title, members in NAV_GROUPS:
                if text in members:
                    return title
            return "Other"

        def add(self, frame, text: str = "") -> None:
            page_id = str(frame)
            self._pages.append((page_id, frame, text))
            box = self._groups[self._group_of(text)]
            button = tk.Button(
                box, text=text, anchor="w", relief="flat", bd=0,
                bg=self.BG, fg="#e4ece7", activebackground="#2e4238",
                activeforeground="#ffffff", font=("Segoe UI", 9),
                padx=14, pady=2, cursor="hand2",
                command=lambda: self.select(page_id))
            self._buttons[page_id] = button
            # Keep each group in the order NAV_GROUPS lists, whatever order
            # the pages happen to be built in.
            siblings = sorted(((self._order(t), pid) for pid, _f, t in self._pages
                               if self._group_of(t) == self._group_of(text)))
            for _rank, pid in siblings:
                self._buttons[pid].pack_forget()
            for _rank, pid in siblings:
                self._buttons[pid].pack(fill="x")
            if not box.winfo_ismapped():
                self._show_groups()
            if not self._current:
                self.select(page_id)

        def _show_groups(self) -> None:
            for box in self._groups.values():
                box.pack_forget()
            for title, box in self._groups.items():
                if any(self._group_of(t) == title for _i, _f, t in self._pages):
                    box.pack(fill="x")

        def tabs(self) -> tuple[str, ...]:
            return tuple(page_id for page_id, _f, _t in self._pages)

        def tab(self, page_id, option: str = "text"):
            for pid, _f, text in self._pages:
                if pid == str(page_id):
                    return text
            raise KeyError(page_id)

        def select(self, page_id=None):
            if page_id is None:
                return self._current
            page_id = str(page_id)
            for pid, frame, _t in self._pages:
                if pid == page_id:
                    frame.pack(in_=self.content, fill="both", expand=True)
                    self._buttons[pid].configure(bg="#c8792b", fg="#1a1007")
                else:
                    frame.pack_forget()
                    self._buttons[pid].configure(bg="#1d2a24", fg="#e4ece7")
            if page_id != self._current:
                self._current = page_id
                self.event_generate("<<NotebookTabChanged>>")
            return page_id

    return ToolNav


def main(*, tour=None) -> int:
    # Building the stills presets evaluates the full lesson library. A live
    # tour never exports a film and shouldn't wait for those calculations.
    if tour is None:
        import render_presets
    w = lc.build_widgets()
    tk, ttk = w["tk"], w["ttk"]
    LabeledEntry, LabeledCombo = w["LabeledEntry"], w["LabeledCombo"]
    CheckRow, PathRow = w["CheckRow"], w["PathRow"]
    add_tooltip = w["add_tooltip"]

    root = tk.Tk()
    root.title("DomeSim Launcher")
    root.geometry("1180x780")
    root.minsize(860, 620)

    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    # The clam theme's background is a light warm grey (#dcdad5); the
    # muted blue-greys tried earlier read as washed-out against it.
    # Named styles here use genuinely dark, high-contrast foregrounds —
    # Intro gets a distinct tinted callout background so each tab's
    # opening description reads as one clear block; Note stays on the
    # normal background since it's threaded between form fields.
    INTRO_BG, INTRO_FG = "#d7e3ea", "#12242f"
    NOTE_FG = "#33404a"
    LIVE_FG = "#0d2b12"
    LIVE_BG = "#d9e8da"
    style.configure("Intro.TLabel", background=INTRO_BG,
                    foreground=INTRO_FG, font=("Segoe UI", 10),
                    padding=(10, 8))
    style.configure("Note.TLabel", foreground=NOTE_FG,
                    font=("Segoe UI", 9))
    style.configure("Live.TLabel", background=LIVE_BG, foreground=LIVE_FG,
                    font=("Segoe UI", 9, "bold"), padding=(8, 6))

    header = ttk.Label(
        root, text="DomeSim Launcher",
        font=("Segoe UI", 13, "bold"))
    header.pack(anchor="w", padx=12, pady=(8, 0))
    if tour is None:
        ttk.Button(root, text="Guided tour", command=lambda: run_module(
            "showcase", [], "MacroAutomate guided tour")).place(
                relx=1, x=-12, y=4, anchor="ne")
    header_help = ttk.Label(
        root, text="Pick a tool on the left, set it up, press its button. "
                   "3-D tools open fullscreen: Escape releases the mouse, "
                   "Escape again quits back here.",
        wraplength=1000, justify="left",
        foreground=NOTE_FG)
    header_help.pack(anchor="w", padx=12, pady=(0, 6))

    notebook = make_tool_nav(tk, ttk)(root)
    notebook.pack(fill="both", expand=True, padx=12, pady=(0, 6))
    manual_reference_panels = []

    log_frame = ttk.LabelFrame(root, text="Log")
    log_frame.pack(fill="both", expand=False, padx=12, pady=(0, 12))
    # Reserve the log's space before allocating the expandable tab content.
    log_frame.pack_configure(side="bottom", before=notebook)
    log = tk.Text(log_frame, height=7, bg="#12141a", fg="#d8dee9",
                  insertbackground="#d8dee9", font=("Consolas", 9),
                  wrap="word")
    log.pack(fill="both", expand=True, side="left")
    scroll = ttk.Scrollbar(log_frame, command=log.yview)
    scroll.pack(fill="y", side="right")
    log.configure(yscrollcommand=scroll.set)
    log.insert("end", "Ready. Configure a tab, then click its launch "
                      "button.\n")
    log.configure(state="disabled")

    def append_log(line: str) -> None:
        def do():
            log.configure(state="normal")
            log.insert("end", line + "\n")
            log.see("end")
            log.configure(state="disabled")
        root.after(0, do)

    smoketest = os.environ.get("LAUNCHER_SMOKETEST") == "1"
    launched: list[tuple[str, str, dict]] = []

    def run(script: str, tool: str, cfg: dict, name: str) -> None:
        append_log(f"--- launching {name} " + "-" * 40)
        append_log(f"    interpreter = {lc.python_for(tool)}")
        for key, value in cfg.items():
            append_log(f"    {key} = {value!r}")
        if smoketest:
            # record instead of spawning a real process
            launched.append((name, script, dict(cfg)))
            return

        def on_exit(code: int) -> None:
            append_log(f"--- {name} exited (code {code}) " + "-" * 30)
        try:
            lc.launch_tool(script, tool, cfg, on_line=append_log,
                           on_exit=on_exit, cwd=ROOT)
        except Exception as exc:  # noqa: BLE001 - surface to the log pane
            append_log(f"!!! failed to launch {name}: {exc}")

    smoke_callbacks: list[tuple[str, object]] = []

    def tab(title: str) -> "ttk.Frame":
        frame = ttk.Frame(notebook, padding=14)
        notebook.add(frame, text=title)
        return frame

    def intro(parent, text):
        """Plain-language 'what is this and why would I use it' blurb
        that belongs at the top of every tab, before any fields. Shown
        as a distinct tinted callout so it reads as one clear block."""
        ttk.Label(parent, text=text, wraplength=730, justify="left",
                 style="Intro.TLabel").pack(anchor="w", fill="x",
                                            pady=(0, 10))

    def section(parent, text):
        ttk.Label(parent, text=text, font=("Segoe UI", 10, "bold")).pack(
            anchor="w", pady=(10, 3))

    def note(parent, text):
        """Small explanatory text under a field or group of fields —
        format examples, which fields matter only for which Action.
        Never load-bearing, only clarifying, so it always wraps and
        never fights for space."""
        ttk.Label(parent, text=text, wraplength=740, justify="left",
                 style="Note.TLabel").pack(anchor="w", pady=(0, 6))

    def action_help(parent, combo, help_map: dict):
        """Wire a dropdown to a live one-line explanation of whatever
        is CURRENTLY selected, plus a hover tooltip on the dropdown
        listing every option with its own explanation.

        Fixes a real bug: a single static block of text describing
        every option at once still reads as correct no matter what is
        selected, which looks exactly like the explanation not
        updating at all when you change the dropdown. This makes the
        visible text track the actual selection, and moves the full
        reference listing into a tooltip instead of permanently
        occupying space for options you didn't pick.

        ``help_map`` is ``{value: one-line explanation}``, in the same
        order as the dropdown's own values (that order is what the
        tooltip listing uses)."""
        live = ttk.Label(parent, wraplength=730, justify="left",
                         style="Live.TLabel")
        live.pack(anchor="w", fill="x", pady=(2, 8))

        def refresh(*_a):
            value = combo.get()
            text = help_map.get(value, "(no description for this value)")
            live.configure(text=f"{value or '(blank)'} — {text}")
        combo.var.trace_add("write", refresh)
        refresh()

        listing = "\n\n".join(
            f"{value or '(blank)'} — {text}"
            for value, text in help_map.items())
        add_tooltip(combo.widget, "Every option:\n\n" + listing)

    def launch_button(parent, text, command):
        ttk.Button(parent, text=text, command=command).pack(
            anchor="w", pady=(12, 4))
        smoke_callbacks.append((text, command))

    def scrollable_tab(title: str, parent_notebook=None):
        """A tab whose launch button lives in a fixed footer instead of
        at the bottom of its (scrollable) field list. Some tabs carry
        every option a tool used to accept as CLI flags, plus the
        explanatory text a non-coder needs to use them; without this,
        the button that actually launches the tool can end up scrolled
        out of view below all of it."""
        if parent_notebook is None:
            t = tab(title)
        else:
            t = ttk.Frame(parent_notebook, padding=8)
            parent_notebook.add(t, text=title)
        footer = ttk.Frame(t)
        footer.pack(side="bottom", fill="x")
        canvas_area = ttk.Frame(t)
        canvas_area.pack(side="top", fill="both", expand=True)
        canvas = tk.Canvas(canvas_area, highlightthickness=0)
        vscroll = ttk.Scrollbar(canvas_area, orient="vertical",
                                command=canvas.yview)
        body = ttk.Frame(canvas)
        body.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=body, anchor="nw")
        canvas.configure(yscrollcommand=vscroll.set)
        canvas.pack(side="left", fill="both", expand=True)
        vscroll.pack(side="right", fill="y")

        def _wheel(event) -> None:
            canvas.yview_scroll(-1 * int(event.delta / 120), "units")
        # Bind on the whole tab, not on canvas/body: those have gaps
        # between packed rows where the pointer briefly crosses back
        # onto body's own background, which would fire Leave/Enter (and
        # toggle the binding) on every row boundary. t's area is always
        # fully covered by a descendant, so it only sees Enter/Leave at
        # the tab's own edge.
        t.bind("<Enter>", lambda _e: canvas.bind_all("<MouseWheel>",
                                                      _wheel))
        t.bind("<Leave>", lambda _e: canvas.unbind_all("<MouseWheel>"))
        return t, body, footer

    # ---- Dome Creator ---------------------------------------------------

    t, body, foot = scrollable_tab("Dome Creator")
    intro(body,
         "The full interactive dome designer: build a dome's frame "
         "and panels, add insulation/wiring/plumbing layers, lay out "
         "rooms and furniture, place solar/power equipment, and manage "
         "a whole site of domes — all with the mouse, no typing "
         "required. This is the tool to reach for if you want to "
         "actually design a dome and see it change in real time. It "
         "always opens fullscreen and has no launcher options to set; "
         "everything is controlled once it's open (mouse to look "
         "around and click things, a layers/build menu on screen, "
         "Escape twice to quit).")
    ttk.Separator(foot).pack(fill="x")
    launch_button(foot, "Launch Dome Creator",
                  lambda: run("dome_creator.py", "dome_creator", {},
                             "Dome Creator"))

    # ---- Dome Forge -------------------------------------------------------

    t, body, foot = scrollable_tab("Dome Forge")
    intro(body,
         "A single dome, built up out of layers — the way an image is "
         "built up out of layers in a paint program. Every part is its "
         "own layer you can hide, fade with a slider, reorder, "
         "duplicate, delete, and tune with its own named controls: the "
         "strut frame, the hubs, the panels, liners and insulation, and "
         "the water-harvesting parts. Unlike the Dome Creator tab, "
         "there is no site and no factory here — just one dome you can "
         "study from every angle, like a character creator aimed at a "
         "building.\n\n"
         "It opens with the rain-capture idea already switched on: "
         "panels dished inward like golf-ball dimples so rain runs to a "
         "low point instead of sheeting off the seams, a micro-drain at "
         "each of those low points, and a network of veins running "
         "along the inside of every seam — held clear of the outer skin "
         "by a deliberate gap — that carries water down to a collector "
         "ring, through a downpipe, into a cistern under the dome. Turn "
         "on Cutaway view (or press C) to watch the water actually move "
         "through it.")
    note(body, "The frame is built the hubless way: 40 separate "
               "triangles, each three boards mitered at the corners and "
               "bolted to its neighbours, so every seam ends up two "
               "boards thick and there are no hub connectors anywhere.")
    note(body, "Click any triangle in the 3D view to select it, then "
               "change what that one triangle is made of — its fill "
               "(window, vent, solar panel, mirror, Fresnel lens, "
               "shingles, planks, stone, fabric, an AC unit, a door, and "
               "more) and the strut on each of its three edges "
               "separately. The three edges do not have to match, which "
               "is how real split-log builds actually go together.")
    note(body, "Press [m] for GROUPS — edit whole sub-assemblies instead "
               "of single triangles. A pentagon is the five triangles "
               "ringing a five-way vertex (six per dome); an hourglass "
               "is two equilateral triangles touching at exactly one "
               "point, waist in the middle (ten per dome), filling the "
               "gaps between the pentagons. Tab swaps between the two, "
               "arrows step through them, and the selected group lights "
               "up. For hourglasses you also choose how the two points "
               "are actually joined: metal banding, square wooden "
               "braces bridging the sides that form the points, a "
               "monolithic single-piece waist, a steel gusset plate, or "
               "a bolted lap.")
    note(body, "Press [m] again for COVER PATTERNS — flatten the curved "
               "dome into cuttable shapes for a fabric, poly, or "
               "fiberglass cover, the way a sailmaker or stitch-and-glue "
               "boatbuilder develops a curved surface. Pick a shape "
               "(single/double/triple triangle, a whole pentagon, a "
               "hexagon), set your dome's long strut and your sheet size "
               "(e.g. 25 x 10 ft), and it lays the flat pattern on the "
               "sheet to scale with real dimensions, fold lines, the "
               "wrap/seam slack, and the dart that pulls a pentagon up "
               "into the dome's curve. It is a nesting layout, not a "
               "single view: add several pieces onto the material, drag "
               "them around, or Auto-arrange to pack them onto as many "
               "sheets as needed. A whole pentagon that won't fit your "
               "sheet ships as a 3-piece + 2-piece split that nests side "
               "by side, so you can maximize a roll and split coverage "
               "across two pieces on purpose. Save each sheet as an "
               "image to print or take to the shop.")
    note(body, "Press [m] again for the PANEL CREATOR — design one panel "
               "on a bench out of any three struts from the library "
               "(split logs, 2x2/2x4/2x6, PVC, steel and aluminium tube, "
               "square tube and angle, bamboo, plastic) plus any fill, "
               "then push it to the selected triangle or to the whole "
               "dome.")
    note(body, "Press [m] for the JIG SHOP — a second world that walks "
               "through building the two jigs you need to mass-produce "
               "those triangles (only two shapes exist: 10 equilateral "
               "and 30 isosceles). Nine steps, each with the exact cut "
               "list: board lengths, the miter angle for each corner, "
               "the bevel to rip along each edge, and why the mitered "
               "tips do not meet flat at a vertex. Every number follows "
               "the dome radius you set.")
    note(body, "Mouse: drag to orbit, scroll to zoom. Click any layer to "
               "select it, click its small square to hide/show it, drag "
               "the bar under its name to fade it. Keys: [m] switch "
               "between the dome and the jig shop, [space] pause/play "
               "the water, [c] cutaway, [1-4] jump to preset views "
               "(outside / inside / top-down / ground level), [s] save "
               "your dome, [l] load it back, [Escape] quit. In the jig "
               "shop: [left]/[right] step through the build, [Tab] "
               "switch between the two jigs.")
    section(body, "Launch")
    df_action = LabeledCombo(body, "Action",
                             ["run", "selftest", "shots"], "run")
    df_action.pack(fill="x", pady=3)
    action_help(body, df_action, {
        "run": "open the dome builder (the default).",
        "selftest": "internal checks, printed to the log below, no "
                    "window — confirms the dome geometry and every "
                    "layer type still build correctly.",
        "shots": "render four still images of the current dome "
                 "(outside, cutaway, top-down, ground level) to a "
                 "folder without opening a window — handy for putting "
                 "the design in a document.",
    })
    df_start = LabeledCombo(body, "Starting dome",
                            ["default", "splitlog"], "default")
    df_start.pack(fill="x", pady=3)
    action_help(body, df_start, {
        "default": "the water-harvesting dome: dished panels, seam "
                   "veins, cistern, framed in 2x4.",
        "splitlog": "a split-log frame — half-round logs on the long "
                    "seams, quarter-round on the short ones, and 2x2 "
                    "on the ten equilateral caps. A trunk halved gives "
                    "two half-rounds; halving those again gives four "
                    "quarter-rounds per log.",
    })
    df_preset = PathRow(body, "Dome preset (optional)", "", mode="open",
                        filetypes=(("Dome Forge preset", "*.json"),
                                   ("All files", "*.*")),
                        placeholder="e.g. my-dome.json (saved with [s])")
    df_preset.pack(fill="x", pady=3)
    note(body, "Optional: reopen a dome you saved earlier. Leave it "
               "empty to start from the built-in water-harvesting dome.")
    df_size = LabeledEntry(body, "Window size", "1600x900",
                           placeholder="1600x900")
    df_size.pack(fill="x", pady=3)
    df_shotdir = PathRow(body, "Image folder", "dome_forge_shots", mode="dir",
                         placeholder="dome_forge_shots")
    df_shotdir.pack(fill="x", pady=3)
    note(body, "Only used by the 'shots' action — where to write the "
               "four still images.")
    df_full = CheckRow(body, "Open fullscreen", False)
    df_full.pack(fill="x", pady=3)

    def go_dome_forge():
        cfg = {"action": df_action.get(), "size": df_size.get() or "1600x900",
               "fullscreen": df_full.get(), "start": df_start.get()}
        if df_preset.get():
            cfg["preset"] = df_preset.get()
        if df_shotdir.get():
            cfg["shot_dir"] = df_shotdir.get()
        run("dome_forge.py", "dome_forge", cfg, "Dome Forge")
    ttk.Separator(foot).pack(fill="x")
    launch_button(foot, "Launch Dome Forge", go_dome_forge)

    # ---- Assembly Line ----------------------------------------------------

    def build_assembly_tab(title, script, tool, has_extras):
        t, body, foot = scrollable_tab(title)
        if has_extras:
            intro(body,
                 "Watch a dome home get built, station by station, on "
                 "a real factory line — and see the real numbers "
                 "behind it: live profit and loss, bill of materials, "
                 "a cost comparison against conventional construction, "
                 "and a production ledger. This is the 'investor demo' "
                 "version — everything on screen is computed from this "
                 "project's own cost model, not decorative.")
        else:
            intro(body,
                 "The same 15-station dome factory line, without the "
                 "cost/data panels — just the build itself, camera "
                 "controls, and nothing else to configure. Use this "
                 "one if you only want to watch a dome get built.")
        section(body, "Run mode")
        windowed = CheckRow(body, "Windowed (unchecked = fullscreen)",
                            False)
        windowed.pack(anchor="w")
        action = LabeledCombo(body, "Action", ["run", "selftest", "shots"],
                              "run")
        action.pack(fill="x", pady=3)
        action_help(body, action, {
            "run": "open the live simulation (the default).",
            "selftest": "run this tool's internal checks and print "
                        "the result — for troubleshooting, not for "
                        "watching.",
            "shots": "save still images at chosen moments instead of "
                     "opening a window (see below).",
        })
        section(body, "Offscreen stills (action = shots)")
        shots = LabeledEntry(body, "Times (seconds, comma-sep)",
                             "4,60,120", placeholder="e.g. 4,60,120")
        shots.pack(fill="x", pady=3)
        note(body, "Seconds into the simulation to capture. The "
                   "example saves three PNGs: one 4 seconds in, one at "
                   "60, one at 120.")
        shot_dir = PathRow(body, "Output directory", "shots", mode="dir")
        shot_dir.pack(fill="x", pady=3)
        extras = {}
        if has_extras:
            section(body, "Display (any Action)")
            speed = LabeledEntry(body, "Shot render speed", "3.0",
                                 placeholder="e.g. 3.0")
            speed.pack(fill="x", pady=3)
            note(body, "How many simulated seconds pass per real "
                       "second — higher numbers reach later build "
                       "stages sooner in the stills above.")
            panel = LabeledCombo(
                body, "Dock panel to show", ["", "pnl", "throughput",
                                             "bom", "benchmark", "value",
                                             "scale", "ledger"], "")
            panel.pack(fill="x", pady=3)
            action_help(body, panel, {
                "": "whatever the simulation last had open — pick one "
                    "below to choose explicitly.",
                "pnl": "live profit and loss for the dome currently "
                       "on the line.",
                "throughput": "production rate and which station is "
                              "the bottleneck.",
                "bom": "full bill of materials and cost breakdown.",
                "benchmark": "box vs dome cost comparison, bare-shed "
                            "and finished-home tiers.",
                "value": "the finished dome's off-grid story — "
                        "solar, battery, insulation, embodied "
                        "carbon.",
                "scale": "what running 1, 3, or 6 production lines "
                        "looks like, plus break-even.",
                "ledger": "cumulative production and sales history.",
            })
            extras = {"speed": speed, "panel": panel}

        def go():
            cfg = {"action": action.get(), "windowed": windowed.get(),
                  "shots": shots.get(), "shot_dir": shot_dir.get()}
            if extras:
                cfg["shot_speed"] = float(extras["speed"].get() or 3.0)
                if extras["panel"].get():
                    cfg["shot_panel"] = extras["panel"].get()
            run(script, tool, cfg, title)
        ttk.Separator(foot).pack(fill="x")
        launch_button(foot, f"Launch {title}", go)

    build_assembly_tab("Assembly Line", "assembly_line.py",
                      "assembly_line", True)
    build_assembly_tab("Assembly Line (Simple)", "assembly_line_simple.py",
                      "assembly_line_simple", False)

    # ---- Presenter Studio ------------------------------------------------

    t, body, ps_footer = scrollable_tab("Presenter Studio")
    intro(body,
         "Presenter Studio makes narrated 3-D explainer videos. It has "
         "a built-in movie maker — the Scene Composer — where you "
         "build a film from nothing: a timeline you drag shots around "
         "on, a library of domes, doors, wood stoves, tanks, batteries "
         "and appliances you drop onto a stage, camera controls, and "
         "boxes to type what gets said out loud. It renders the "
         "finished video itself. Every argument video for 2V dome "
         "housing shipped with this project (see 'Built-in demo' "
         "below) was made this way, and every number those videos show "
         "comes from this project's own cost and geometry code, not "
         "typed in by hand.")
    note(body, "To make something of your own, set Action (further "
               "down) to 'compose', leave all three Source boxes "
               "empty, and click Launch. That opens the Scene "
               "Composer on an empty movie.")

    section(body, "Source — fill in at most one of these three")
    note(body, "Leave all three empty to start a brand-new movie in the "
               "Scene Composer. Fill in exactly one to open or watch "
               "something that already exists: the easiest is to pick a "
               "built-in demo, which alone is enough to click Launch.")
    demo = LabeledCombo(body, "Built-in demo",
                        ["", "airflow", "housing_case", "accessibility",
                         "case_manufacturing", "case_bare_shell",
                         "case_more_room", "case_triangles",
                         "case_benchmark", "case_energy",
                         "case_resilience", "case_financing",
                         "case_utility_core", "case_market_fit"],
                        "")
    demo.pack(fill="x", pady=3)
    action_help(body, demo, {
        "": "nothing selected. With Action = compose that starts a "
            "brand-new empty movie, which is what you want when "
            "making your own. With Action = run it plays the airflow "
            "demo.",
        "airflow": "The Dome That Breathes: a perimeter-plenum "
                  "ventilation system, one leaf blower holding a "
                  "whole dome at negative pressure.",
        "housing_case": "The full pro-dome argument for 2V housing, "
                        "in one video.",
        "accessibility": "A Home That Meets You Halfway: why a single-"
                         "level dome suits wheelchair users and anyone "
                         "with limited mobility — a wheelchair rolls up "
                         "the ramp, turns in place, and tours the open "
                         "floor.",
        "case_manufacturing": "Argument 1/10: the standardized-"
                              "product/manufacturing case.",
        "case_bare_shell": "Argument 2/10: the bare-shell cost "
                           "comparison (shed tier).",
        "case_more_room": "Argument 3/10: the finished-home "
                          "comparison — a small honest price gap, a "
                          "real volume win.",
        "case_triangles": "Argument 4/10: the structural-rigidity "
                          "case, built from a first-principles "
                          "count.",
        "case_benchmark": "Argument 5/10: vs. a conventional "
                          "manufactured home, plus factory "
                          "throughput/break-even.",
        "case_energy": "Argument 6/10: the hedged off-grid/solar "
                       "energy case.",
        "case_resilience": "Argument 7/10: the hedged wind/seismic "
                           "structural case.",
        "case_financing": "Argument 8/10: real financing math "
                          "across every product tier.",
        "case_utility_core": "Argument 9/10: the curved-wall "
                             "objection and how it's solved.",
        "case_market_fit": "Argument 10/10: honest market fit — "
                           "where this is, and isn't, the right "
                           "product.",
    })
    script_path = PathRow(body, "...or a presentation script", "",
                          mode="open",
                          filetypes=(("Presentation", "*.json *.py"),
                                     ("All files", "*.*")),
                          placeholder="e.g. deliverables/presenter/my_script.json")
    script_path.pack(fill="x", pady=3)
    note(body, "Advanced: a Python file that defines a build() "
               "function, or a .json file previously saved with the "
               "'Save as JSON' option below. Leave this blank unless "
               "you already have one of those files.")
    prompt = LabeledEntry(
        body, "...or a production brief", "", width=50,
        placeholder="e.g. seven scenes each of three shots, a close "
                    "up, macro, and ultra wide shot of elements 1, 2 "
                    "and 3")
    prompt.pack(fill="x", pady=3)
    note(body, "Describe a video in one plain-English sentence and "
               "this drafts a rough version of it — no scripting "
               "required. It understands how many scenes and shots "
               "you asked for, camera-lens words (close up / macro / "
               "wide / ultra wide), and phrases like 'elements 1, 2 "
               "and 3' to decide what the camera looks at (list those "
               "object names in the Focus objects field below).")
    environment = LabeledEntry(
        body, "Environment prompt (for brief)", "",
        placeholder="e.g. on a beach at a lake in the desert")
    environment.pack(fill="x", pady=3)
    note(body, "Only used together with the brief above — sets the "
               "backdrop. Understood words include beach, desert, "
               "snow, tropical, tsunami, tornado, storm, forest, "
               "mountains, night, dusk, and fog, in any combination.")
    focus = LabeledEntry(
        body, "Focus objects (comma list, for brief)", "",
        placeholder="e.g. dome, plenum, blower")
    focus.pack(fill="x", pady=3)
    note(body, "Only used together with the brief above — the object "
               "names that 'elements 1, 2, 3...' in the brief refer "
               "to, in that order.")

    section(body, "Output")
    action = LabeledCombo(body, "Action",
                          ["compose", "run", "shots", "export",
                           "export_all", "selftest"], "compose")
    action.pack(fill="x", pady=3)
    action_help(body, action, {
        "compose": "open the Scene Composer and build a movie yourself: "
                   "a timeline you drag clips on, a library of domes, "
                   "doors, stoves and appliances to drop on stage, and "
                   "boxes to type the narration into. Leave all three "
                   "Source boxes above empty to start from nothing, or "
                   "pick one to open it for editing.",
        "run": "play a finished video live in a window (use this to "
               "just watch something).",
        "shots": "save still frames at chosen moments instead of a "
                 "video.",
        "export": "render one complete narrated video to the MP4 "
                  "path below (takes several minutes; the log pane "
                  "at the bottom of this window shows progress).",
        "export_all": "render EVERY built-in demo to its own MP4 in the "
                      "folder below, one after another. This takes a "
                      "long time — thirteen videos — so start it when "
                      "you do not need the machine.",
        "selftest": "run this tool's internal checks and print the "
                    "result — for troubleshooting, not for "
                    "watching.",
    })
    overlay = LabeledCombo(body, "Writing on the picture",
                           ["full", "no_captions", "titles_only", "clean"],
                           "full")
    overlay.pack(fill="x", pady=3)
    action_help(body, overlay, {
        "full": "title, the spoken lines as captions, the info panel "
                "and a progress bar — the finished-explainer look.",
        "no_captions": "everything EXCEPT the spoken lines written "
                       "across the bottom. Use this when you do not "
                       "want the words people are hearing also printed "
                       "on screen.",
        "titles_only": "just the title and the progress bar. No "
                       "captions, no info panel.",
        "clean": "nothing written on the picture at all — only the 3-D "
                 "scene. Best if you plan to add your own titles in "
                 "another editor.",
    })
    note(body, "The voiceover is spoken either way, and a matching "
               ".srt subtitle file is always saved next to the video, "
               "so a caption-free video can still be subtitled later.")
    export_path = PathRow(body, "Export MP4 path (action = export)",
                          "deliverables/presenter/presentation.mp4", mode="save",
                          filetypes=(("MP4 video", "*.mp4"),))
    export_path.pack(fill="x", pady=3)
    export_dir = PathRow(body, "Folder for all videos "
                               "(action = export_all)",
                         "deliverables/presenter/all", mode="dir")
    export_dir.pack(fill="x", pady=3)
    note(body, "Each built-in demo is saved in here under its own name, "
               "e.g. case_energy.mp4.")
    only_demos = LabeledEntry(
        body, "...only these demos (optional, comma list)", "",
        placeholder="e.g. airflow, case_energy")
    only_demos.pack(fill="x", pady=3)
    note(body, "Leave empty to render all thirteen. Use the same names "
               "listed in the 'Built-in demo' box above.")
    stills = LabeledEntry(
        body, "Still times (action = shots)", "4,40,90",
        placeholder="e.g. 4,40,90")
    stills.pack(fill="x", pady=3)
    note(body, "Seconds into the video to capture, separated by "
               "commas. The example saves three PNG images: one at 4 "
               "seconds in, one at 40, one at 90.")
    save_json = PathRow(body, "Save as JSON and exit (optional)", "",
                        mode="save", filetypes=(("JSON", "*.json"),),
                        placeholder="e.g. deliverables/presenter/my_script.json")
    save_json.pack(fill="x", pady=3)
    note(body, "Optional, any Action: also write the built scene/shot "
               "structure to this file so you can hand-edit it or "
               "reload it later with the script field above.")
    no_narration = CheckRow(body, "No narration (silent export)", False)
    no_narration.pack(anchor="w", pady=3)
    fullscreen = CheckRow(body, "Start full screen (compose & run)", True)
    fullscreen.pack(anchor="w")
    note(body, "On for Action = compose (the Scene Composer opens full "
               "screen; press F11 inside it, or its top-bar button, to "
               "drop to a resizable window) and Action = run. Ignored by "
               "the headless actions (shots / export / export_all).")
    fps = LabeledEntry(body, "FPS (export)", "30")
    fps.pack(fill="x", pady=3)
    size = LabeledEntry(body, "Size WxH", "1600x900")
    size.pack(fill="x", pady=3)
    note(body, "Size is WIDTH x HEIGHT in pixels, e.g. 1600x900. "
               "Larger sizes look sharper but take longer to export.")

    def go_presenter():
        cfg = {"action": action.get(), "no_narration": no_narration.get(),
              "fullscreen": fullscreen.get(), "size": size.get(),
              "overlay": overlay.get()}
        if export_dir.get():
            cfg["export_dir"] = export_dir.get()
        if only_demos.get():
            cfg["demos"] = only_demos.get()
        if demo.get():
            cfg["demo"] = demo.get()
        if script_path.get():
            cfg["script"] = script_path.get()
        if prompt.get():
            cfg["prompt"] = prompt.get()
        if environment.get():
            cfg["environment"] = environment.get()
        if focus.get():
            cfg["focus"] = focus.get()
        if export_path.get():
            cfg["export"] = export_path.get()
        if stills.get():
            cfg["shots"] = stills.get()
        if save_json.get():
            cfg["save_json"] = save_json.get()
        if fps.get():
            cfg["fps"] = int(fps.get())
        run("presenter_studio.py", "presenter", cfg, "Presenter Studio")
    ttk.Separator(ps_footer).pack(fill="x")
    launch_button(ps_footer, "Launch Presenter Studio", go_presenter)

    # ---- Masterclass lessons ----------------------------------------------

    t, body, mc_footer = scrollable_tab("Masterclass")
    intro(body,
         "Five self-contained teaching lessons that build a dome on "
         "screen from first principles, with the actual math shown at "
         "every step. Pick a Lesson, then an Action. Use this tab to "
         "watch a lesson live, export it as a narrated video, or "
         "export real cut-list/CAD files for physically building a "
         "dome. Everything below used to be a command-line flag; the "
         "Action decides which other fields actually matter.")

    # The preset row is built last, once every field it fills in
    # exists, but it belongs at the very top of the tab -- so its place
    # in the layout is reserved here.
    mc_preset_holder = ttk.Frame(body)
    mc_preset_holder.pack(fill="x")

    section(body, "Lesson")
    mc_lesson = LabeledCombo(
        body, "Lesson",
        ["2v", "build", "hex", "zome", "line", "cuts", "franken",
         "hype", "hype2", "hype3", "hype4", "hype5", "hype6",
         "kick", "kick2", "master", "world", "world_chatgpt",
         "scratch", "wedge", "why", "drama", "series"],
        "2v")
    mc_lesson.pack(fill="x", pady=3)
    action_help(body, mc_lesson, {
        "2v": "the original 14-chapter geometry lesson: why a 2V "
              "geodesic dome has exactly two strut lengths, and why "
              "their ratio is not the golden ratio.",
        "build": "46 chapters, start to finish: the same geometry, "
                 "then sizing, hub systems, end cuts, bevels, stock "
                 "and offcut, jigs, setting out, foundations, "
                 "raising, checking, skinning and openings, then "
                 "hubless framing and its compound cuts, the shell "
                 "used as a filter, the one-sheet micro shelter and "
                 "the mixed-stock franken-dome.",
        "hex": "20 chapters on hexagonal domes: the one-hexagon "
               "frame dome you can cut from a single strut length, "
               "why every hexagon cage needs exactly twelve "
               "pentagons, and what raising the frequency costs in "
               "extra sizes and warped panels.",
        "zome": "19 chapters on zomes: rooms swept from a star of "
                "directions, built from parallelograms, framed from "
                "one strut length, and closing on a point at the top.",
        "cuts": "18 chapters on the single hardest operation in a "
                "hubless dome: the compound cut. Both machines, the "
                "jig between them, every saw setting measured off the "
                "model, and the five ways it goes wrong.",
        "franken": "13 chapters on the mixed-stock dome: struts of "
                   "any section, V brackets folded from washing "
                   "machine casing, the slack that leaves no joint on "
                   "the sphere, and the settling that makes it stand.",
        "hype2": "the montage again, with the Teslabot and Psyche "
                 "asides spliced into the list of likes. Raw label "
                 "placement, exactly as it shipped.",
        "hype3": "the montage with the reason: why women specifically, "
                 "the single-parent years, Fuller's actual goal, and the "
                 "Inuit proof. Labels decluttered so overlapping text "
                 "stays readable.",
        "hype": "the Frankendome montage: not a lesson. Full-frame "
                "pictures, one line of type, a quicker voice, and the "
                "argument for treating a dome as a platform you keep "
                "upgrading rather than a house you finish once.",
        "hype4": "the montage with the brand segments, the party sting "
                 "and the shared contact outro spliced in.",
        "hype5": "the montage with the plain frankendome in place of the "
                 "party sting.",
        "hype6": "the montage, current version: themed shells, the four "
                 "product lines, a faster cadence and a beat under it.",
        "kick": "the campaign film: why a dome, what one costs to the "
                "dollar, and what a hundred thousand dollars buys.",
        "kick2": "the campaign film, current version: the overhanging "
                 "brim and its catchment, the pony wall, running cost, "
                 "radiative cooling paint and the ten points.",
        "master": "THE BIG ONE, 108 chapters and about 45 minutes: every "
                  "tool's 3D world, the whole construction masterclass, "
                  "the frankendome, the priced starter home and the "
                  "factory case — with 13 math screens that derive every "
                  "figure on camera and show the conclusion in plain "
                  "language.",
        "world": "all twelve Dome Creator presets, each rebuilt live from "
                 "the simulator's own modules and drawn at true relative "
                 "scale, with math screens for the frequency ladder, hub "
                 "versus hubless framing, price per square foot and "
                 "envelope efficiency.",
        "world_chatgpt": "the accountable master cut: ten real Dome "
                         "Creator presets with Dome Forge and Assembly "
                         "Line context, a per-build material breakdown, a "
                         "construction-event labor breakdown and a "
                         "modeled direct-sale price for each. The figures "
                         "are code-model outputs, not bids — site, "
                         "permits, freight, tax and local engineering sit "
                         "outside the model.",
        "series": "THE VANCE NETWORK: all six episodes of the "
                  "micro-drama back to back, 6.3 minutes. Each one is a "
                  "60-second vertical episode with a cold hook, an "
                  "escalation, a reveal and a cliffhanger the next "
                  "episode answers; the finale leaves one thread open. "
                  "Render at 1080x1920.",
        "drama": "EP_DOME_001, a 60-second vertical micro-drama shot "
                 "in the dome: four beats (cold hook, escalation, "
                 "reveal, cliffhanger), five archetype characters, and "
                 "a camera the script directs shot by shot. Render it "
                 "at 1080x1920 — the framing is computed for 9:16 and "
                 "a landscape frame throws it away.",
        "why": "THE COMBINED WEDGE FILM, 39 chapters, about 21 "
               "minutes. Where the method came from (the frankendome, "
               "strut-agnostic and joined edge to edge, and the V "
               "brackets that made it work), what it is (the mechanism "
               "chapters and three math screens borrowed whole from "
               "'wedge', so the two films cannot drift apart), and what "
               "it is worth. The economics are measured rather than "
               "estimated: two timed cutting sessions that agree with a "
               "geometric prediction to 12 percent, a wedge priced two "
               "independent ways that land 1 percent apart, and the "
               "store-bought overheads nobody counts -- culls, transit "
               "losses, truck runs and the hours they take. The "
               "structural claim is a crossover diameter, not a "
               "verdict: below about nine inches of trunk a wedge is "
               "the weaker stick and the film says so. 16 math screens, "
               "every geometric figure pulled from the raw-wedge "
               "simulator at render time.",
        "wedge": "29 chapters on building the dome straight from the "
                 "tree: raw 45-degree log sectors as structural members, "
                 "bark face outward and pith inward, forty independent "
                 "triangular frames whose three members pinwheel "
                 "end-to-side so every cut is a square crosscut, and "
                 "neighbouring panels that duplicate their edge member "
                 "and meet through a gasket rather than sharing or "
                 "shaving wood. Ten math screens derive the tree's "
                 "board feet, the packing, the kerf, the joint and the "
                 "dome the two trees size.",
        "scratch": "46 chapters answering one question end to end for "
                   "somebody who has never written code: what does a "
                   "computer actually calculate, from nothing, to put a "
                   "geodesic dome on a screen? The first half derives "
                   "the shape (one number, twelve points, subdivision, "
                   "projection, two strut lengths, a cut list). The "
                   "second half derives the picture (tubes, normals, "
                   "the vertex buffer, the camera, the view and "
                   "projection matrices, the divide by w, the viewport, "
                   "the depth buffer, culling, and the lighting sum). "
                   "18 math screens, every figure computed on camera.",
        "line": "24 chapters on the assembly line itself: an animated "
                "two-person crew walking, lifting, carrying and "
                "fastening every part of one dome, with the energy "
                "each motion costs them totalled per limb, per "
                "station and per shift.",
    })

    section(body, "Action")
    mc_action = LabeledCombo(
        body, "Action",
        ["run", "selftest", "report", "shots", "export_video",
         "render_beats",
         "voice_preview", "list_voices", "narration_only", "script",
         "build_packet", "list_lessons", "list_deliverables",
         "list_segments", "soundboard", "render_all"], "run")
    mc_action.pack(fill="x", pady=3)
    action_help(body, mc_action, {
        "run": "watch the interactive lesson live (the default).",
        "selftest": "internal checks, printed to the log below.",
        "report": "print a plain-text audit of every calculation "
                  "(strut lengths, ratios) with no window.",
        "shots": "save still images at chosen moments.",
        "render_beats": "render the film as SEPARATE short videos, one per "
                        "beat, into beats/ — then join them into sections and "
                        "a whole film without re-encoding. This is the one to "
                        "use while a film is still changing: fixing a chapter "
                        "re-renders thirty seconds instead of half a day, and "
                        "nothing already on disk is overwritten. Arrange the "
                        "results in the Beat Studio tab.",
        "export_video": "render the complete narrated lesson to an "
                        "MP4 (several minutes; progress shows in the "
                        "log).",
        "voice_preview": "generate a short MP3 sample of the chosen "
                         "voice, to audition it before a full "
                         "export.",
        "list_voices": "print every available narration voice to "
                       "the log.",
        "narration_only": "generate just the audio track, no "
                          "video.",
        "script": "write the narration text plus a subtitle file, "
                  "no audio or video.",
        "build_packet": "export real-world build files for "
                        "physically constructing a dome (cut list, "
                        "hub coordinates, CAD file, field guide) — "
                        "no window. Always the 2V dome, whichever "
                        "lesson is selected.",
        "list_segments": "print the reusable brand segments: what each "
                         "one is, where it inserts itself, whether it "
                         "is automatic, and what it plays.",
        "soundboard": "print the audio soundboard inventory by "
                      "category, and create the asset folders if they "
                      "do not exist yet. This repository ships no audio; "
                      "drop your own files into assets/audio/<category>/ "
                      "and they become available to segments as "
                      "category/name.",
        "list_deliverables": "print every video this repository "
                             "produces, which lesson makes it, and "
                             "whether its cached narration is present.",
        "render_all": "rebuild every deliverable in order, one at a "
                      "time. Skips anything already on disk unless "
                      "Force re-render is ticked. Sequential on "
                      "purpose: parallel exports make the speech "
                      "endpoint throttle and refuse connections.",
        "list_lessons": "print the available lessons and their "
                        "chapter counts to the log.",
    })
    mc_fullscreen = CheckRow(body, "Fullscreen (live run)", False)
    mc_fullscreen.pack(anchor="w")
    note(body, "Only matters when Action = run.")
    mc_size = LabeledEntry(body, "Size WxH", "1600x900")
    mc_size.pack(fill="x", pady=3)
    mc_fps = LabeledEntry(body, "FPS (export)", "30")
    mc_fps.pack(fill="x", pady=3)
    note(body, "Size is WIDTH x HEIGHT in pixels; FPS is frames per "
               "second for exported video. Both only matter when "
               "actually rendering (run / export_video / shots).")

    section(body, "Stills / video export")
    mc_shots = LabeledEntry(body, "Still times (action = shots)", "",
                            placeholder="e.g. 0,45,95")
    mc_shots.pack(fill="x", pady=3)
    note(body, "Seconds into the lesson to capture, comma-separated.")
    mc_export = PathRow(body, "Export MP4 (action = export_video)", "",
                        mode="save", filetypes=(("MP4 video", "*.mp4"),),
                        placeholder="e.g. two_v_demo_output/lesson.mp4")
    mc_export.pack(fill="x", pady=3)
    mc_review = PathRow(body, "Review packet (optional)", "", mode="open",
                        filetypes=(("Review JSON", "*.json"),),
                        placeholder="video_reviews/.../packet-0001/revision.json")
    mc_review.pack(fill="x", pady=3)
    note(body, "Video Review generates this handoff. It applies exact narration "
               "changes in memory; use a fresh output filename. Other edits "
               "are listed in the packet's next-build prompt.")
    section(body, "Auto-scene manager")
    mc_compose = CheckRow(
        body, "Auto-insert brand segments (outro, call to action)", False)
    mc_compose.pack(fill="x", pady=3)
    mc_seg_include = LabeledEntry(
        body, "Also insert (segment keys, comma-sep)", "")
    mc_seg_include.pack(fill="x", pady=3)
    mc_seg_exclude = LabeledEntry(
        body, "Never insert (segment keys, comma-sep)", "")
    mc_seg_exclude.pack(fill="x", pady=3)
    note(body, "Templated pieces that repeat across videos and do not "
               "change: the contact outro, the call to action, the "
               "who-am-I stack, and the Frankendome party sting. Ticking "
               "the box splices in everything marked auto; the two "
               "fields add or suppress individual ones. Run Action = "
               "list_segments to see the keys, what each does, and which "
               "soundboard cues it fires. Deliberately OFF by default: "
               "the nine videos already rendered were made before "
               "segments existed, and leaving it off is what lets them "
               "re-render byte-identical.")

    section(body, "Rebuild the whole set")
    mc_render_only = LabeledEntry(body, "Render only (lesson keys, comma-sep)", "")
    mc_render_only.pack(fill="x", pady=3)
    mc_force = CheckRow(body, "Force re-render (overwrite existing files)", False)
    mc_force.pack(fill="x", pady=3)
    note(body, "These two are for Action = render_all. Leave the filter "
               "empty to rebuild every deliverable in order. Files already "
               "on disk are skipped unless Force is ticked. Exact "
               "reproduction needs the *-voice-* cache directories: "
               "without them the narration is re-synthesized and chapter "
               "boundaries can shift by fractions of a second, which moves "
               "every frame after them. Run list_deliverables to see which "
               "caches you have.")

    mc_no_narration = CheckRow(body, "No narration (silent export)", False)
    mc_no_narration.pack(anchor="w")
    mc_local_plan = PathRow(
        body, "Local Voice Studio narration plan (optional)", "",
        mode="open", filetypes=(("JSON", "*.json"),),
        placeholder="e.g. MyVoice/outputs/dome/narration-plan.json")
    mc_local_plan.pack(fill="x", pady=3)
    note(body, "Optional: point this at a narration-plan.json built "
               "by the Local Voice Studio tab's Dome Narration step to "
               "use your own recorded/cloned voice instead of the "
               "cloud voice below. Leave blank to use the cloud voice.")

    section(body, "Voice (cloud narration — ignored if a Local Voice "
                 "Studio plan is set above)")
    mc_voice = LabeledEntry(body, "Voice", "en-US-AndrewMultilingualNeural")
    mc_voice.pack(fill="x", pady=3)
    note(body, "A Microsoft Edge neural voice name. Use Action = "
               "list_voices to print every available name and locale "
               "to the log below, then paste one here.")
    mc_rate = LabeledEntry(body, "Rate", "-3%")
    mc_rate.pack(fill="x", pady=3)
    mc_pitch = LabeledEntry(body, "Pitch", "-2Hz")
    mc_pitch.pack(fill="x", pady=3)
    mc_volume = LabeledEntry(body, "Volume", "+0%")
    mc_volume.pack(fill="x", pady=3)
    note(body, "Rate and Volume are percentages, e.g. -10% or +5%; "
               "Pitch is in Hz, e.g. -2Hz or +3Hz. Negative "
               "slows/lowers, positive speeds up/raises. The defaults "
               "give a relaxed, natural-sounding narrator.")
    mc_locale = LabeledEntry(body, "Voice locale (list_voices)", "en-US")
    mc_locale.pack(fill="x", pady=3)
    note(body, "Only used with Action = list_voices, to filter the "
               "printed list to one language/region, e.g. en-US, "
               "en-GB, es-ES.")
    mc_voice_preview = PathRow(
        body, "Voice preview MP3 (action = voice_preview)", "",
        mode="save", filetypes=(("MP3 audio", "*.mp3"),),
        placeholder="e.g. two_v_demo_output/voice-preview.mp3")
    mc_voice_preview.pack(fill="x", pady=3)
    mc_narration_only = PathRow(
        body, "Narration-only M4A (action = narration_only)", "",
        mode="save", filetypes=(("M4A audio", "*.m4a"),),
        placeholder="e.g. two_v_demo_output/narration.m4a")
    mc_narration_only.pack(fill="x", pady=3)

    section(body, "Export helpers")
    note(body, "Leave both blank unless ffmpeg is not already "
               "installed on this computer's PATH — that's the normal "
               "case and these two fields are rarely needed.")
    mc_ffmpeg = PathRow(body, "ffmpeg path (blank = on PATH)", "",
                        mode="open",
                        placeholder="e.g. C:\\ffmpeg\\bin\\ffmpeg.exe")
    mc_ffmpeg.pack(fill="x", pady=3)
    mc_ffprobe = PathRow(body, "ffprobe path (blank = beside ffmpeg)", "",
                        mode="open",
                        placeholder="e.g. C:\\ffmpeg\\bin\\ffprobe.exe")
    mc_ffprobe.pack(fill="x", pady=3)
    mc_script = PathRow(body, "Narration script + SRT (action = script)",
                        "", mode="save", filetypes=(("Markdown", "*.md"),),
                        placeholder="e.g. two_v_demo_output/script.md")
    mc_script.pack(fill="x", pady=3)

    section(body, "Build packet (action = build_packet) — files for "
                 "physically building a real dome")
    mc_packet = PathRow(body, "Output directory", "", mode="dir",
                        placeholder="e.g. two_v_demo_output/build_packet")
    mc_packet.pack(fill="x", pady=3)
    note(body, "Writes a cut-list CSV (every strut, its length, and "
               "how many to cut), hub coordinates, a calculation "
               "workbook, an inch-unit CAD file (.obj), a JSON "
               "manifest, and a printable field guide — everything "
               "needed to actually build the dome this lesson "
               "describes.")
    mc_radius = LabeledEntry(body, "Radius (inches, blank = fit)", "",
                             placeholder="e.g. 60")
    mc_radius.pack(fill="x", pady=3)
    note(body, "The real-world radius of the dome to cut parts for, "
               "in inches. Leave blank to use the lesson's own "
               "example measurements instead of a specific size.")
    mc_deduction = LabeledEntry(body, "Connector deduction (inches)", "0.0",
                                placeholder="e.g. 0.75")
    mc_deduction.pack(fill="x", pady=3)
    note(body, "How much shorter to cut each strut to allow for the "
               "hub connectors you're using — measure this on your "
               "actual hardware. 0.0 means hub-center-to-hub-center "
               "lengths with no adjustment.")

    # ---- Video presets: one click reproduces a published render -------
    #
    # Every published video is a specific combination of lesson, action,
    # resolution, voice and segments. Selecting a preset fills all of
    # them in, so reproducing a render needs no prior knowledge of which
    # combination made which file.
    mc_preset_fields = {
        "lesson": mc_lesson, "action": mc_action, "size": mc_size,
        "fps": mc_fps, "shots": mc_shots, "export_video": mc_export,
        "compose_segments": mc_compose,
        "segments_include": mc_seg_include,
        "segments_exclude": mc_seg_exclude,
        "voice": mc_voice, "voice_rate": mc_rate, "voice_pitch": mc_pitch,
        "voice_volume": mc_volume, "no_narration": mc_no_narration,
        "fullscreen": mc_fullscreen, "voice_preview": mc_voice_preview,
    }

    def set_field(widget, value):
        """Write a value into whichever kind of row this is."""
        if isinstance(value, bool):
            widget.var.set(value)
            return
        text = "" if value is None else str(value)
        if hasattr(widget, "set"):
            widget.set(text)
            return
        widget.var.set(text)
        # PathRow shows grey placeholder text until something is typed;
        # writing the variable directly would leave a real path looking
        # like an example.
        entry = getattr(widget, "_placeholder_entry", None)
        if entry is not None and text:
            entry.configure(foreground="")

    def apply_preset(*_args):
        preset = render_presets.PRESET_BY_LABEL.get(mc_preset.get())
        if preset is None or preset.key == "custom":
            return
        for name, value in preset.applied().items():
            widget = mc_preset_fields.get(name)
            if widget is not None:
                set_field(widget, value)

    ttk.Separator(mc_preset_holder).pack(fill="x", pady=(0, 6))
    section(mc_preset_holder, "Video preset — reproduce a published render")
    preset_labels = ["(live tour)"] if tour else render_presets.PRESET_LABELS
    mc_preset = LabeledCombo(mc_preset_holder, "Video preset", preset_labels, preset_labels[0])
    mc_preset.pack(fill="x", pady=3)
    if tour:
        mc_preset.widget.configure(state="disabled")
    else:
        action_help(mc_preset_holder, mc_preset, {
            preset.label: preset.summary for preset in render_presets.PRESETS
        })
        mc_preset.var.trace_add("write", apply_preset)
    note(mc_preset_holder,
         "Pick one and every field below fills in with the exact setup "
         "that produced that video — lesson, action, size, frame rate, "
         "narration voice, rate and segments. Then press Launch "
         "Masterclass and you get the same file. The voice settings are "
         "part of the render, not decoration: chapter lengths are "
         "measured off the synthesized speech, so changing a voice or a "
         "rate moves every chapter boundary after it. You can still edit "
         "anything after applying a preset — the fields are only filled "
         "in, never locked.")
    ttk.Separator(mc_preset_holder).pack(fill="x", pady=(6, 2))

    def go_masterclass():
        cfg = {
            "action": mc_action.get(), "lesson": mc_lesson.get(),
            "fullscreen": mc_fullscreen.get(),
            "size": mc_size.get(), "no_narration": mc_no_narration.get(),
            "voice": mc_voice.get(), "voice_rate": mc_rate.get(),
            "voice_pitch": mc_pitch.get(), "voice_volume": mc_volume.get(),
            "voice_locale": mc_locale.get(),
        }
        if mc_fps.get():
            cfg["fps"] = int(mc_fps.get())
        if mc_shots.get():
            cfg["shots"] = mc_shots.get()
        if mc_export.get():
            cfg["export_video"] = mc_export.get()
        if mc_review.get():
            cfg["review_packet"] = mc_review.get()
        if mc_local_plan.get():
            cfg["local_narration_plan"] = mc_local_plan.get()
        if mc_voice_preview.get():
            cfg["voice_preview"] = mc_voice_preview.get()
        if mc_narration_only.get():
            cfg["narration_only"] = mc_narration_only.get()
        if mc_ffmpeg.get():
            cfg["ffmpeg"] = mc_ffmpeg.get()
        if mc_ffprobe.get():
            cfg["ffprobe"] = mc_ffprobe.get()
        if mc_script.get():
            cfg["script"] = mc_script.get()
        if mc_packet.get():
            cfg["build_packet"] = mc_packet.get()
        if mc_radius.get():
            cfg["radius_in"] = float(mc_radius.get())
        if mc_deduction.get():
            cfg["connector_deduction_in"] = float(mc_deduction.get())
        cfg["compose_segments"] = mc_compose.get()
        if mc_seg_include.get():
            cfg["segments_include"] = mc_seg_include.get()
        if mc_seg_exclude.get():
            cfg["segments_exclude"] = mc_seg_exclude.get()
        if mc_render_only.get():
            cfg["render_only"] = mc_render_only.get()
        cfg["force_rerender"] = mc_force.get()
        run("two_v_masterclass.py", "two_v_masterclass", cfg,
            f"Masterclass ({mc_lesson.get()})")
    ttk.Separator(mc_footer).pack(fill="x")
    launch_button(mc_footer, "Launch Masterclass", go_masterclass)

    # ---- Video Review ------------------------------------------------------

    review_tab = tab("Video Review")
    intro(review_tab, "Watch your generated videos, leave timestamped notes, "
          "and prepare the next build. Every review round preserves its "
          "script, prompt, notes and handoff history.")
    note(review_tab, "The workbench opens in your browser and saves locally "
         "under video_reviews/. Pick any video in this project, press N while "
         "watching to capture a note, then Generate handoff when ready.")
    note(review_tab, "Exact narration replacements produce a revised script "
         "and a render packet for the Masterclass tab. Visual, pacing, audio "
         "and cut requests become the next build's action list and prompt. "
         "Attach the next render to continue the same review across rounds.")
    def go_video_review():
        run("video_review.py", "video_review", {}, "Video Review")
    launch_button(review_tab, "Open Video Review", go_video_review)

    # ---- Local Voice Studio ------------------------------------------------

    voice_tab = tab("Local Voice Studio")
    voice_tabs = ttk.Notebook(voice_tab)
    voice_tabs.pack(fill="both", expand=True)
    from local_voice_studio.presentation_voice_gui import PresentationVoicePanel
    voice_options = {"library": tour.scratch / "takes"} if tour else {}
    presentation_voice = PresentationVoicePanel(
        voice_tabs, persist=not smoketest and tour is None, **voice_options)
    voice_tabs.add(presentation_voice, text="Presentation Voice — text to audio")
    t, body, foot = scrollable_tab("Local voice tools & recording", voice_tabs)

    def voice_tab_layout(_event=None):
        # The workbench has its own progress and errors. Give it the space
        # otherwise used by generic launch help and subprocess logs.
        is_voice = notebook.select() == str(voice_tab)
        is_workbench = is_voice and voice_tabs.select() == str(presentation_voice)
        if tour or is_workbench or any(visible() for visible in manual_reference_panels):
            header_help.pack_forget()
            log_frame.pack_forget()
        else:
            header_help.pack(anchor="w", padx=12, pady=(0, 8), after=header)
            log_frame.pack(side="bottom", fill="both", expand=False,
                           padx=12, pady=(0, 12), before=notebook)
        log.configure(height=3 if is_voice else 7)
    notebook.bind("<<NotebookTabChanged>>", voice_tab_layout, add="+")
    voice_tabs.bind("<<NotebookTabChanged>>", voice_tab_layout, add="+")

    def close_launcher():
        presentation_voice.close()
        root.destroy()
    root.protocol("WM_DELETE_WINDOW", close_launcher)
    intro(body,
         "These optional local tools record your own voice (or import audio you already own), "
         "turn it into a private, locked voice profile, and generate "
         "narration locally. For the videos' online neural narrator, "
         "use the Presentation Voice section above. These local tools are what the "
         "Masterclass and Presenter Studio tabs use for narration "
         "when you want your own voice instead of the built-in cloud "
         "one. It has its own full window once launched, with a "
         "left-to-right workflow across its tabs: Project (create one "
         "and confirm you own the voice) -> Record or Import & Segment "
         "(get clean audio in) -> Dataset (accept/transcribe clips) -> "
         "Voice Profile (lock in a reusable voice from ~15+ seconds "
         "of accepted clips) -> Synthesize (generate speech to test "
         "it) -> Dome Narration (generate a full narration set for "
         "the 2V lesson). Fine-tune and Logs are optional/advanced. "
         "The studio's own Project tab explains this same workflow "
         "again once it is open, plus what to do if a step below "
         "says something is not ready.")
    note(body, "Recording, importing, dataset curation, and building a "
               "voice profile always work with no extra install. Only "
               "Synthesize and Dome Narration need the optional "
               "Chatterbox Turbo backend, and only Fine-tune needs F5 "
               "(most people never need Fine-tune). If this tool "
               "reports either backend as not ready, run this once "
               "from the project folder, then launch Local Voice "
               "Studio again — it uses that environment automatically "
               "from then on, no matter which Python started this "
               "launcher window:\n"
               "local_voice_studio/setup-windows.ps1 -WithLocalAI\n"
               "The Log panel below shows exactly which Python "
               "interpreter gets used each time you click Launch.")
    section(body, "Launch")
    lvs_action = LabeledCombo(body, "Action",
                              ["run", "selftest", "diagnose", "rap_analyze",
                               "rap_preview", "rap_produce", "rap_selftest"],
                              "run")
    lvs_action.pack(fill="x", pady=3)
    action_help(body, lvs_action, {
        "run": "open the studio (the default). Its Rap Studio tab does "
               "everything the rap_* actions below do, with sliders.",
        "selftest": "internal checks, printed to the log below, no "
                    "window.",
        "diagnose": "print hardware/local-AI backend status and, if "
                    "anything is not ready, the exact command to fix "
                    "it — to the log below, no window.",
        "rap_analyze": "measure the instrumental below: tempo, bar "
                       "lines, how steady it is, and what key it is "
                       "in. Needs only the Instrumental field.",
        "rap_preview": "measure how far off the beat and off the note "
                       "your vocal already is, without rendering "
                       "anything. Needs both audio fields.",
        "rap_produce": "the whole chain — snap the timing, tune the "
                       "vocal to the beat's key, mix, and write a "
                       "finished track into a new folder.",
        "rap_selftest": "check the beat/pitch/timing engines against "
                        "audio built to a known tempo and key.",
    })
    section(body, "Rap production (used by the rap_* actions only)")
    lvs_beat = PathRow(body, "Instrumental", "", mode="open",
                       filetypes=(("Audio", "*.wav *.mp3 *.flac *.m4a"),))
    lvs_beat.pack(fill="x", pady=3)
    lvs_vocal = PathRow(body, "Vocal take", "", mode="open",
                        filetypes=(("Audio", "*.wav *.mp3 *.flac *.m4a"),))
    lvs_vocal.pack(fill="x", pady=3)
    note(body, "The vocal should be dry — no reverb or tuning already "
               "printed onto it, or this will be correcting a "
               "correction.")
    lvs_sub = LabeledCombo(body, "Snap syllables to",
                           ["1/4", "1/8", "1/8t", "1/16", "1/16t"], "1/8")
    lvs_sub.pack(fill="x", pady=3)
    lvs_align = LabeledEntry(body, "How hard to snap (0 = leave timing "
                                   "alone, 1 = dead on the grid)", "0.85")
    lvs_align.pack(fill="x", pady=3)
    lvs_tune = LabeledCombo(body, "Tuning style",
                            ["off", "natural", "tight", "hard", "robot"],
                            "tight")
    lvs_tune.pack(fill="x", pady=3)
    note(body, "'natural' quietly fixes missed notes; 'hard' is the "
               "obvious stepped tuned-vocal sound; 'off' leaves your "
               "pitch exactly as sung. The key is taken from the "
               "instrumental automatically.")
    lvs_out = PathRow(body, "Folder for finished tracks", "rap_output",
                      mode="dir")
    lvs_out.pack(fill="x", pady=3)
    note(body, "Every render creates a new, uniquely named subfolder in "
               "here holding the track, the separate stems, a click "
               "track for checking the grid by ear, and a receipt "
               "listing every setting used. Nothing is ever "
               "overwritten.")
    lvs_project = PathRow(body, "Project folder (optional)", "",
                          mode="dir",
                          placeholder="e.g. C:\\Users\\you\\MyVoice")
    lvs_project.pack(fill="x", pady=3)
    note(body, "Optional: open a specific existing project folder "
               "directly instead of choosing one from inside the "
               "studio after it opens.")

    def go_voice_studio():
        cfg = {"action": lvs_action.get()}
        if lvs_project.get():
            cfg["project"] = lvs_project.get()
        if cfg["action"].startswith("rap_"):
            if lvs_beat.get():
                cfg["beat"] = lvs_beat.get()
            if lvs_vocal.get():
                cfg["vocal"] = lvs_vocal.get()
            cfg["subdivision"] = lvs_sub.get()
            cfg["tune_preset"] = lvs_tune.get()
            cfg["out_dir"] = lvs_out.get() or "rap_output"
            try:
                cfg["align_strength"] = float(lvs_align.get())
            except ValueError:
                # A typo in a free-text number should say so, not end the
                # run with a stack trace two windows away.
                print(f"'How hard to snap' needs a number between 0 and 1, "
                      f"not {lvs_align.get()!r}. Using 0.85.")
                cfg["align_strength"] = 0.85
        run("local_voice_studio.py", "local_voice_studio", cfg,
            "Local Voice Studio")
    ttk.Separator(foot).pack(fill="x")
    launch_button(foot, "Launch Local Voice Studio", go_voice_studio)

    # ---- Dome Composer -------------------------------------------------

    t, body, foot = scrollable_tab("Dome Composer")
    intro(body,
         "Furnish a dome by hand. You hold one piece at a time — a "
         "sofa, a clothes rail, a fitting pod, or one of the eight "
         "characters — and two keys walk the categories, two more walk "
         "the pieces inside them, one turns it, and one drops it. The "
         "piece you are holding is drawn as a see-through ghost: green "
         "where it fits, red where it does not, with the reason "
         "written underneath. The reason is always about the building: "
         "a dome has no straight walls, so how tall a thing can be "
         "depends on how far out it stands, and the editor measures "
         "every piece against the real shell before it lets you put it "
         "down. Nothing here needs typing or code — press F1 once it "
         "opens for the full list of keys.")

    section(body, "The room")
    sc_set = LabeledCombo(body, "Which dome",
                          ["DOME_STORE", "DOME_HOME"], "DOME_STORE")
    sc_set.pack(fill="x", pady=3)
    action_help(body, sc_set, {
        "DOME_STORE": "sixteen metres across: rails, plinths, fitting "
                      "pods, a cash desk, and room to walk a runway "
                      "through the middle.",
        "DOME_HOME": "thirteen metres across: a bed, a kitchen along "
                     "the curve, a sofa, a stove whose flue wants the "
                     "crown of the dome.",
    })

    sc_start = LabeledCombo(body, "Start from",
                            ["furnished", "empty"], "furnished")
    sc_start.pack(fill="x", pady=3)
    action_help(body, sc_start, {
        "furnished": "opens with a full room already laid out, which "
                     "you can move, turn or delete piece by piece.",
        "empty": "opens on a bare floor, for building one from nothing.",
    })

    sc_file = PathRow(body, "Or open a saved scene", "", mode="open",
                      filetypes=(("Scene", "*.json"),),
                      placeholder="e.g. two_v_demo_output/scenes/mine.json")
    sc_file.pack(fill="x", pady=3)
    note(body, "Leave blank to use the choices above. Scenes you save "
               "with the S key land in two_v_demo_output/scenes.")

    section(body, "What to do")
    sc_action = LabeledCombo(body, "Action",
                             ["run", "shots", "report", "selftest"], "run")
    sc_action.pack(fill="x", pady=3)
    action_help(body, sc_action, {
        "run": "open the editor window and build. This is the normal "
               "choice.",
        "shots": "no window: render the room from four angles to PNG "
                 "files and quit, for checking a layout or putting it "
                 "in a document.",
        "report": "no window: print the room as a list of what is in "
                  "it, where, facing which way, and how much dome is "
                  "over each piece.",
        "selftest": "check the editor's rules without opening anything.",
    })

    sc_shots = PathRow(body, "Stills folder", "", mode="dir",
                       placeholder="e.g. two_v_demo_output/scenes")
    sc_shots.pack(fill="x", pady=3)
    note(body, "Only used by the 'shots' action.")

    sc_size = LabeledEntry(body, "Window size", "1600x950",
                           placeholder="e.g. 1600x950")
    sc_size.pack(fill="x", pady=3)
    note(body, "Width by height in pixels. The window can be resized "
               "afterwards; this is only what it opens at.")

    def go_composer():
        cfg = {"action": sc_action.get(), "set_id": sc_set.get(),
               "start": sc_start.get()}
        if sc_file.get():
            cfg["load"] = sc_file.get()
        if sc_shots.get():
            cfg["shots_dir"] = sc_shots.get()
        if sc_size.get():
            cfg["size"] = sc_size.get()
        run("dome_composer.py", "dome_composer", cfg,
            f"Dome Composer ({sc_set.get()})")
    ttk.Separator(foot).pack(fill="x")
    launch_button(foot, "Launch Dome Composer", go_composer)

    # ---- The Wedge Method (book) -----------------------------------------

    t, body, foot = scrollable_tab("Wedge Method Book")
    intro(body,
         "The book: The 40 Hour Cabin -- Complete Edition, by Donovan "
         "Zeanah: the frame, and every way to style it, priced (sold on the "
         "site; the Amazon paperback is the separate 2V Geodesic Dome Wedge Method book). Its own "
         "editor, outline and figures. The text lives as Markdown in books/the-40-hour-cabin/, every "
         "number in it is computed, and the figures are the raw-wedge solver "
         "run with the settings that make each idea visible. The KDP upload "
         "set -- print interior, light print figures, cover art and the "
         "wraparound cover -- is built from here too.")

    section(body, "What to do")
    wb_action = LabeledCombo(
        body, "Action",
        ["open_editor", "sync_from_tree", "sync_from_project",
         "render_figures", "paper_figures", "print_edition", "cover_art",
         "cover", "cold_open", "check_all", "status"], "open_editor")
    wb_action.pack(fill="x", pady=3)
    action_help(body, wb_action, {
        "open_editor": "open the Tkinter book editor. This is where you "
                       "write: pick a section, type into it, and use "
                       "Write Next Section to get a brief for a model.",
        "sync_from_tree": "you edited the Markdown files in books/the-40-hour-cabin/. "
                          "Pull that text back into the editor's project "
                          "file and the database. This is the safe "
                          "direction and the default.",
        "sync_from_project": "you edited in the app. Push the project "
                             "file back out over the Markdown folder. "
                             "This overwrites the .md files, so only do "
                             "it when the app is the newer copy.",
        "render_figures": "run the raw-wedge solver over the whole "
                          "figure list and write the PNGs into "
                          "books/the-40-hour-cabin/figures/. Needs a display; takes a "
                          "couple of minutes.",
        "paper_figures": "re-render every figure the book prints on a light "
                         "page, without the films' captions. Long: it "
                         "renders each film's frames again.",
        "print_edition": "build the KDP print interior: title and copyright "
                         "pages, contents with page numbers, folios, glossary "
                         "and index. Never overwrites; writes the next -vN.",
        "cover_art": "render the cover scene from the model (the solver's "
                     "own dome) and set the title lettering over it.",
        "cover": "build the wraparound cover (back, spine, front) sized for "
                 "the newest interior's page count.",
        "cold_open": "film the cover's world: from the log's end grain, "
                     "crane up to the dome at sunset, with the title. "
                     "Landscape and phone cuts plus a release folder; about "
                     "twenty minutes.",
        "check_all": "run every check the book has, including the print "
                     "interior and the cover's fit to it.",
        "status": "no window: print how many sections are written, how "
                  "many words, and which figures are still missing.",
    })

    note(body,
         "The Markdown folder is the writing surface and it wins by "
         "default. Sync never guesses which copy is newer -- you say.")

    ttk.Separator(foot).pack(fill="x")

    def go_wedge_book():
        run("wedge_book/launch.py", "wedge_book",
            {"action": wb_action.get()}, "Wedge Method Book")

    launch_button(foot, "Run", go_wedge_book)

    # ---- Raw Wedge Dome ---------------------------------------------------

    t, body, foot = scrollable_tab("Raw Wedge Dome")
    intro(body,
         "The dome built out of raw log wedges, and the jig that makes "
         "the joints repeatable. A trunk is split like a cake into "
         "eight 45-degree sectors and each sector is used as a "
         "structural stick exactly as it comes off the saw — no "
         "squaring, no edging, no planing. This tool is where you look "
         "at what that actually means: how the wedge can be turned "
         "four different ways in the wall, how three sticks pinwheel "
         "into a triangle so no end is ever mitred, what happens along "
         "a seam where two panels meet at an angle, and how one flat "
         "jig turns all of it into forty identical panels. Walk around "
         "the dome in first person, or step through building and using "
         "the jig one part at a time. Nothing here needs typing or "
         "code: press F1 once it opens for the full list of keys.")

    section(body, "Action")
    rw_action = LabeledCombo(
        body, "Action",
        ["run", "validate", "fabrication", "extract_resources"], "run")
    rw_action.pack(fill="x", pady=3)
    action_help(body, rw_action, {
        "run": "open the 3-D world. This is the normal choice. Walk "
               "the dome, cycle the four wedge orientations with U, "
               "and step through the jig with 9 and 0.",
        "validate": "no window: check the geometry in all four wedge "
                    "orientations, print the strut lengths, the seam "
                    "fold angles, the head-end offcut per dome and "
                    "every step of the jig walk-through, then quit.",
        "fabrication": "no window: write the full cut list, seam "
                       "schedule, jig cut sequence and per-panel jig "
                       "drawings into a fabrication_package folder, "
                       "then quit. This is the folder you take to the "
                       "saw.",
        "extract_resources": "no window: write the master build "
                             "specification and its reference images "
                             "out beside the tool as ordinary files, "
                             "then quit.",
    })

    section(body, "The wedge")
    rw_orientation = LabeledCombo(
        body, "Wedge orientation",
        ["point_dome_in", "point_panel_in", "point_dome_out",
         "point_panel_out"], "point_dome_in")
    rw_orientation.pack(fill="x", pady=3)
    action_help(body, rw_orientation, {
        "point_dome_in": "both points aimed at the centre of the "
                         "dome, curved bark face out at the weather. "
                         "The default, and the one that puts the flat "
                         "sawn faces where the seam key wants them.",
        "point_panel_in": "the two sticks either side of a seam point "
                          "APART, each into the middle of its own "
                          "triangle.",
        "point_dome_out": "both points aimed at the sky, bark face "
                          "inward. Turns the shell into a ridged "
                          "outside surface and swaps which sawn face "
                          "receives the next stick's end.",
        "point_panel_out": "the two sticks either side of a seam point "
                           "TOWARD each other across the seam. The "
                           "curved bark then faces the middle of the "
                           "panel, so the end-to-side joint bears on a "
                           "round surface rather than a flat one.",
    })
    note(body, "This is the rotation of the wedge about its own long "
               "axis. Same stick, four ways up. In the world you can "
               "cycle it live with U; the corner diagram shows what "
               "each one does to a PAIR of sticks meeting at a seam.")

    rw_trunk = LabeledEntry(body, "Trunk diameter (inches)", "8.0",
                            placeholder="e.g. 8.0")
    rw_trunk.pack(fill="x", pady=3)
    note(body, "Diameter of the log the sectors are split from. This "
               "sets how deep and how wide each stick is.")

    rw_splits = LabeledEntry(body, "Splits per log", "8",
                             placeholder="e.g. 8")
    rw_splits.pack(fill="x", pady=3)
    note(body, "How many sectors the round trunk is split into. Eight "
               "gives the 45-degree wedge: halve, halve, halve again.")

    rw_edge = LabeledEntry(body, "Long strut length (inches)", "72.0",
                           placeholder="e.g. 72.0")
    rw_edge.pack(fill="x", pady=3)
    note(body, "Nominal length of the longer of the two geodesic "
               "struts. Everything else in the dome scales from it.")

    section(body, "The seam between two panels")
    rw_join = LabeledCombo(body, "Seam construction",
                           ["raw_trapezoid", "shaved_flat"],
                           "raw_trapezoid")
    rw_join.pack(fill="x", pady=3)
    action_help(body, rw_join, {
        "raw_trapezoid": "leave both sawn seam faces exactly as split "
                         "and fill the leftover angle with a tapered "
                         "key. No wood is machined; the key absorbs "
                         "the difference, and the difference is not "
                         "the same at every seam.",
        "shaved_flat": "plane both seam faces parallel to each other "
                       "and drop a plain rectangular key between "
                       "them. One key section fits everywhere, at the "
                       "cost of a machining pass on each stick.",
    })

    rw_spacer = LabeledCombo(body, "Between panels",
                             ["rigid", "hose", "none"], "rigid")
    rw_spacer.pack(fill="x", pady=3)
    action_help(body, rw_spacer, {
        "rigid": "a solid timber key in the seam. Shown in gold.",
        "hose": "a compressible tube instead of a solid key, sized to "
                "the largest circle that fits in the gap.",
        "none": "nothing in the seam, so the raw gap angle at every "
                "seam can be seen directly.",
    })

    section(body, "The jig")
    rw_jig = CheckRow(body, "Show the fabrication jig", True)
    rw_jig.pack(fill="x", pady=3)
    note(body, "The flat fixture that every panel is built on, "
               "standing beside the dome.")

    rw_stage = LabeledCombo(
        body, "Start at jig step",
        ["1 bare bench", "2 triangle drawn", "3 axis rails",
         "4 red/green fences", "5 the two cut planes",
         "6 butt cut, off the jig", "7 first stick on",
         "8 second stick", "9 last stick slides in",
         "10 pulled up tight", "11 flush-cut the heads",
         "12 panel off the jig"],
        "12 panel off the jig")
    rw_stage.pack(fill="x", pady=3)
    note(body, "The jig can be looked at one component at a time "
               "instead of all at once. Pick where to start; 9 and 0 "
               "step backward and forward once the world is open, and "
               "L flies the camera to the jig and then to each corner "
               "joint in turn.")

    rw_head = LabeledEntry(body, "Head-end overfit (inches)", "6.0",
                           placeholder="e.g. 6.0")
    rw_head.pack(fill="x", pady=3)
    note(body, "The two ends of a stick are made in different ways. "
               "The BUTT end is cut before assembly, to the angle its "
               "neighbour presents. The HEAD end is deliberately left "
               "this much too long, so that once all three butts are "
               "pulled up tight it overshoots the triangle and can be "
               "sawn off in place against the jig's fence. Any error "
               "in stock length or butt angle leaves as offcut instead "
               "of building up around the triangle. Press 4 in the "
               "world to switch between the long head and the "
               "flush-cut one.")

    rw_tail = LabeledEntry(body, "Butt-end allowance (inches)", "8.0",
                           placeholder="e.g. 8.0")
    rw_tail.pack(fill="x", pady=3)
    note(body, "Spare stock left past the butt cut while that cut is "
               "being made. Shown in amber at jig step 6 only, because "
               "that cut happens away from the assembly bench.")

    section(body, "View")
    rw_explode = LabeledEntry(body, "Panel explosion (inches)", "0",
                              placeholder="e.g. 0")
    rw_explode.pack(fill="x", pady=3)
    note(body, "Pushes every triangle out along its own face so the "
               "seams open and the keys can be seen. Zero is the real "
               "assembled dome. This never changes anything exported.")

    rw_skin = CheckRow(body, "Show panel skins", False)
    rw_skin.pack(fill="x", pady=3)

    rw_size = LabeledEntry(body, "Window size", "1600x900",
                           placeholder="e.g. 1600x900")
    rw_size.pack(fill="x", pady=3)
    note(body, "Width by height in pixels. Only used by the 'run' "
               "action; the window can be resized afterwards.")

    section(body, "What it costs to build one")
    note(body, "The same window now has a price list in it. Press F3 once "
               "the dome opens, or click the buttons along the bottom left, "
               "and a calculator appears over the scene. It is pricing the "
               "dome you are standing in — the 2V frame on a six-foot "
               "longest member, the standard 'seed' — and nothing in it is "
               "typed in by hand: the member count, the panel areas, the "
               "shell area and the cavity volume are all measured off "
               "the same solved geometry the tool is drawing.\n\n"
               "The shell is costed out of the marine composites trade. "
               "Four named hull laminate systems — sheathed ply in epoxy, "
               "boatyard polyester, premium marine polyester and vinyl "
               "ester — with their real fabric weights and a supplier's "
               "published prices, worked out by weight of glass and resin "
               "the way a yard does it rather than by a rule of thumb. The "
               "'hull' button switches between them and every figure moves."
               "\n\n"
               "Note what is NOT in the dome's price: the deck, the "
               "moisture barrier, the service port, the tank and the "
               "under-floor storage. Those are the landowner's pad — built "
               "once, kept when the dome leaves — and the calculator shows "
               "them on their own line so the two bills never get added "
               "together.\n\n"
               "Four pages. QUOTE is every line of one dome with the total "
               "and the selling price. PRICES is every rate the model was "
               "given, with the reason for each one — click a row and type "
               "your own number, and every figure downstream moves. LEVERS "
               "shows what each single saving is worth off the price, "
               "ranked, which is the page to open if the question is how "
               "cheap this can get. SEEDS is the whole catalogue side by "
               "side.\n\n"
               "Your prices are saved to seed_prices.json when you press "
               "SAVE, and loaded again next time. EXPORT writes the quote "
               "out as a spreadsheet, to a new file every time.")

    rw_cost_open = CheckRow(body, "Open the calculator as soon as it starts",
                            False)
    rw_cost_open.pack(anchor="w", pady=3)
    rw_cost_page = LabeledCombo(body, "Open it on",
                                ["quote", "prices", "levers", "seeds"],
                                "quote")
    rw_cost_page.pack(fill="x", pady=3)
    action_help(body, rw_cost_page, {
        "quote": "every line of one dome: frame, floor, bladders and "
                 "panels, shell, utility column, machinery, labour — then "
                 "what it costs to build and what it sells for.",
        "prices": "the input table. Every price and rate the model was "
                  "given, its units, and why it holds that value. This is "
                  "where you put your own numbers in.",
        "levers": "one change at a time against the standard dome, ranked "
                  "by what it saves. The last row is every saving pulled at "
                  "once, which is the floor this product has.",
        "seeds": "the catalogue: stem cell, home, food, advertiser, "
                 "storage, bunker, treehouse, sauna and jacuzzi, cheapest "
                 "first.",
    })
    rw_cost_seed = LabeledCombo(
        body, "Price which seed",
        ["stem_cell", "home", "food", "advertiser", "storage", "bunker",
         "treehouse", "sauna", "jacuzzi"], "stem_cell")
    rw_cost_seed.pack(fill="x", pady=3)
    note(body, "Every seed is the same dome with a different set of "
               "snap-in modules. The stem cell is the bare standard "
               "article — the one that gets manufactured; the rest are "
               "that plus a module set, and you can switch between them "
               "inside the calculator too.")

    def go_raw_wedge():
        cfg = {"action": rw_action.get()}
        cfg["cost_console_open"] = bool(rw_cost_open.get())
        cfg["cost_console_page"] = rw_cost_page.get() or "quote"
        cfg["cost_seed"] = rw_cost_seed.get() or "stem_cell"
        if rw_orientation.get():
            cfg["wedge_orientation"] = rw_orientation.get()
        if rw_trunk.get():
            cfg["trunk_diameter_in"] = rw_trunk.get()
        if rw_splits.get():
            cfg["radial_splits"] = rw_splits.get()
        if rw_edge.get():
            cfg["long_edge_in"] = rw_edge.get()
        if rw_join.get():
            cfg["seam_join_mode"] = rw_join.get()
        if rw_spacer.get():
            cfg["spacer_mode"] = rw_spacer.get()
        cfg["jig_enabled"] = bool(rw_jig.get())
        # The dropdown reads "7 first stick on"; the tool wants the index.
        stage_label = rw_stage.get().strip()
        if stage_label:
            cfg["jig_stage"] = str(int(stage_label.split()[0]) - 1)
        if rw_head.get():
            cfg["head_overfit_in"] = rw_head.get()
        if rw_tail.get():
            cfg["jig_butt_hangoff_in"] = rw_tail.get()
        if rw_explode.get():
            cfg["panel_explode_in"] = rw_explode.get()
        cfg["skin_enabled"] = bool(rw_skin.get())
        if rw_size.get():
            width, height = lc.parse_size(rw_size.get())
            cfg["window_width"] = str(width)
            cfg["window_height"] = str(height)
        run("geodesic_raw_wedge_dome_dihedral.py", "raw_wedge_dome", cfg,
            f"Raw Wedge Dome ({rw_action.get()})")
    ttk.Separator(foot).pack(fill="x")
    launch_button(foot, "Launch Raw Wedge Dome", go_raw_wedge)

    # ---- sketch-gpt -------------------------------------------------------
    sketch_tab = tab("sketch-gpt")
    sketch_head = ttk.Frame(sketch_tab, padding=14)
    sketch_head.pack(fill="both", expand=True)
    intro(sketch_head, "sketch-gpt is the dome drawing studio: orbit the actual solver's "
          "pieces, inspect and edit members, compare material palettes, and explore a furnished "
          "cutaway. Export an illustrated PDF guide, every panel's reference drawing, the original "
          "fabrication schedules, editable OBJ models, landscape and portrait promotional stills.")
    note(sketch_head, "The studio shares world3d's solids and operation log, and keeps its own saved "
         "project. Each export creates a new numbered release in deliverables. Furniture and enclosure "
         "are design studies; connections, openings, services and approvals remain project-specific. "
         "Edited views are flagged separately from the baseline solver's fabrication schedules.")
    launch_button(sketch_head, "Open sketch-gpt drawing studio",
                  lambda: run_module("world3d.sketch_gpt", [], "sketch-gpt"))
    launch_button(sketch_head, "Open cinematic director / Nearly Level episode",
                  lambda: run_module("world3d.sketch_gpt", ["--director"], "sketch-gpt director"))
    launch_button(sketch_head, "Export sketch-gpt guide and showcase release",
                  lambda: run_module("world3d.sketch_gpt", ["--export"], "sketch-gpt release"))

    # ---- sketch-claude: Dome Sketch ---------------------------------------
    sc_tab = tab("sketch-claude")
    sc_head = ttk.Frame(sc_tab, padding=14)
    sc_head.pack(fill="both", expand=True)
    intro(sc_head, "Dome Sketch (sketch-claude) is a SketchUp-style modeller for the framed-panel "
          "dome. It opens in your web browser: orbit, pan and zoom the dome, click any stick to see "
          "its length and saw settings, measure with the tape, cut a section, explode it, step "
          "through the build, and switch between scenes (exterior, frame, panel map, floor plan, "
          "inside). Change the size, the geodesic, the skin, the door and the windows and the whole "
          "model is re-solved.")
    note(sc_head, "Make plan set draws the full construction set as a numbered PDF in deliverables: "
         "materials, every panel and stick, the cut list, each step of the jig method with drawings, "
         "the base layout, the door, the sheet layout, a floor plan and a showcase. Render showcase "
         "makes the promotional pictures in their own numbered folder. Every figure is computed from "
         "the model; the inputs it was told are listed on the last sheet.")
    sketch_claude_size = LabeledCombo(sc_head, "Dome to draw", list(_SKETCH_SIZES), "16 ft reference (4.88 m)")
    sketch_claude_size.pack(fill="x", pady=3)
    note(sc_head, "Only the plan-set and showcase buttons use this; inside the app you choose the dome yourself.")

    def _sc_spec() -> list[str]:
        import json as _json
        return ["--spec", _json.dumps(_SKETCH_SIZES.get(sketch_claude_size.var.get(), {}))]

    launch_button(sc_head, "Open Dome Sketch (in the browser)",
                  lambda: run_module("sketch_claude", ["serve"], "Dome Sketch"))
    launch_button(sc_head, "Make plan set (PDF)",
                  lambda: run_module("sketch_claude", ["plans", *_sc_spec()], "sketch-claude plan set"))
    launch_button(sc_head, "Render showcase pictures",
                  lambda: run_module("sketch_claude", ["showcase", *_sc_spec()], "sketch-claude showcase"))
    launch_button(sc_head, "Open the Episode Director (Level With Me)",
                  lambda: run_module("sketch_claude", ["serve", "--page", "director"], "Episode Director"))
    launch_button(sc_head, "Render episode S1E1 (MP4 release)",
                  lambda: run_module("sketch_claude", ["episode", "--episode", "s01e01"], "Level With Me S1E1 render"))
    launch_button(sc_head, "Self-test",
                  lambda: run_module("sketch_claude", ["selftest"], "sketch-claude self-test"))

    # ---- Beat Studio ------------------------------------------------------

    # ------------------------------------------------------------------
    # Triangle Infill: the 3-D cutting tool, in its own window.
    infill_tab = tab("Triangle Infill")
    infill_head = ttk.Frame(infill_tab)
    infill_head.pack(fill="x", padx=8, pady=8)
    ttk.Label(infill_head, wraplength=900, justify="left", text=(
        "Fill or cover one of the dome's triangles with wedges, slices, boards, sheets, metal, film or "
        "log rounds, and see every piece in 3-D.\n\n"
        "Every piece is numbered. Click one for its exact lengths, which face goes down on the mitre saw, "
        "which side goes against the fence, the mitre and bevel, and an animation of the cut and its offcut. "
        "Turn the triangle over to see how the pieces fit from underneath. It also saves the cutting "
        "instructions, a cut sheet, the whole dome's buying list and a sheet of every pattern.\n\n"
        "Switch 'Make' to Floor base for the platform the dome stands on: your five 20 ft half trunks as a "
        "pentagon, filled with a star, spokes, beams or rings in trunks, half and quarter trunks, 4x4, 6x6 or "
        "2x6-2x12 -- every piece numbered and cut, every span and pier checked, and the patterns compared.")).pack(
        anchor="w")
    launch_button(infill_head, "Open the 3-D cutting tool",
                  lambda: run_module("infill.app3d", [], "Triangle Infill 3-D"))

    # ------------------------------------------------------------------
    # Wedge Zome: a zome framed from the dome's own wedges, in 3-D.
    zome_tab = tab("Wedge Zome")
    zome_head = ttk.Frame(zome_tab)
    zome_head.pack(fill="x", padx=8, pady=8)
    ttk.Label(zome_head, wraplength=900, justify="left", text=(
        "A zome -- rows of diamond-shaped panels twisting up to a point, a garden-studio size -- framed from the same wedges "
        "that frame the dome, in a 3-D world you can walk round.\n\n"
        "Click any stick to measure it: its size, its three lengths in inches and feet, both end cuts and "
        "how many come from one wedge. A six-foot person stands in the scene for scale (press 6, then move "
        "it with the arrow keys or right-click to put it down); the ground has a grid in feet and the jig "
        "table has rulers. Switch between wedge sticks and square sticks with M, step through the seams "
        "with [ and ], pull the panels apart with X, and build a panel on the jig a stick at a time with "
        "9 and 0. F1 in the window lists every key.\n\n"
        "The cut package is the shop's copy: a how-to, the cut list, a full-size jig drawing for each row "
        "and, for square sticks, the templates for splitting the wedge blocks. It is saved in the "
        "library (the deliverables folder, under the date it was first made, as wedge-zome-wedge), "
        "a new numbered folder each time.")).pack(anchor="w")
    launch_button(zome_head, "Open the whole world: foundation, dome and zome, with their jigs (layers, cut, add, delete)",
                  lambda: run_module("world3d", [], "DomeSim world"))
    launch_button(zome_head, "Open the 3-D zome world",
                  lambda: run_module("wedge_zome.app", [], "Wedge Zome 3-D"))
    launch_button(zome_head, "Make the cut package",
                  lambda: run_module("wedge_zome.fabrication", [], "Wedge Zome cut package"))

    # ------------------------------------------------------------------
    # Library & Books: everything made, the book composer, and making a film.
    lib_tab = tab("Library & Books")
    lib_head = ttk.Frame(lib_tab)
    lib_head.pack(fill="x", padx=8, pady=8)
    ttk.Label(lib_head, wraplength=900, justify="left", text=(
        "Everything this project makes -- films, phone cuts, books, PDFs, kits, stills -- goes into one "
        "library: the deliverables folder, one folder per day, one folder per thing inside it, with every "
        "version of that thing kept together. Nothing is ever written over. The index lists it all, newest "
        "first, and you can filter it by name.\n\n"
        "The Book Composer opens in your browser (it runs on this computer only). It shows every book on "
        "the shelf, reads any PDF in the library with notes on each page, and makes new books -- layered "
        "books, children's picture books, coloring books, construction-kit manuals -- as threads (ideas or "
        "characters) woven through levels (story, theory, template, steps, family activity), each level "
        "unlocked by a gate. Pictures are placed on the page by dragging; the same book prints down each "
        "level, up each thread, or along any reading path.")).pack(anchor="w")

    def open_library() -> None:
        append_log("--- rebuilding and opening the library index")
        if smoketest:
            launched.append(("Library index", "browser", {"path": "deliverables/index.html"}))
            return
        import medialib
        import webbrowser
        md, page = medialib.write_index()
        webbrowser.open(page.resolve().as_uri())

    launch_button(lib_head, "Open the Book Composer",
                  lambda: run_module("books.composer", [], "Book Composer"))
    launch_button(lib_head, "Open the library index", open_library)
    launch_button(lib_head, "File new pictures into assets (named, catalogued)",
                  lambda: run_module("assetlib", ["adopt", "--go"], "Asset library"))
    film_row = ttk.Frame(lib_head)
    film_row.pack(fill="x", pady=(14, 0))
    ttk.Label(film_row, text="Make a film:").pack(side="left")
    from two_v_demo.deliverables import DELIVERABLES as _films
    film_lesson = ttk.Combobox(film_row, values=[d.lesson for d in _films], width=30, state="readonly")
    film_lesson.set(_films[-1].lesson)
    film_lesson.pack(side="left", padx=6)
    film_voice = ttk.Combobox(film_row, values=["house voice", "my voice"], width=12, state="readonly")
    film_voice.set("my voice")
    film_voice.pack(side="left", padx=6)
    ttk.Label(film_row, text="pace").pack(side="left")
    film_pace = ttk.Combobox(film_row, values=["1.0", "1.25", "1.5"], width=5, state="readonly")
    film_pace.set("1.5")
    film_pace.pack(side="left", padx=6)

    def make_film() -> None:
        args = ["make", film_lesson.get()]
        if film_voice.get() == "my voice":
            args += ["--voice", "mine", "--pace", film_pace.get()]
        run_module("film", args, f"Film: {film_lesson.get()}")

    launch_button(lib_head, "Make the film (landscape, phone cut, release, teaser -- about 90 minutes)",
                  make_film)

    t, body, foot = scrollable_tab("Beat Studio")
    intro(body,
         "A film in this project is not one big video any more: it is a "
         "stack of short ones called beats, each covering a single idea "
         "and carrying its own narration. This is the bench where you "
         "put them back together. The library fills itself from the "
         "beats folder the moment the window opens, so there is nothing "
         "to import — pick beats on the left, send them to the sequence "
         "on the right, drag the order around, and press Build. Joining "
         "copies the video streams rather than re-encoding them, so a "
         "twenty-minute cut takes a few seconds and looks exactly like "
         "what came out of the renderer. If you want to change one "
         "chapter, you re-render that one beat and rebuild; you never "
         "wait an hour and a half for the whole film again.")

    section(body, "Which library")
    bs_lesson = LabeledCombo(body, "Film", ["why", "wedge", "master"], "why")
    bs_lesson.pack(fill="x", pady=3)
    note(body, "Beats live in beats/<film>/. Only 'why' has a beat plan "
               "today; the others open an empty library until one is "
               "written for them.")

    bs_dir = PathRow(body, "Beats folder", "", mode="dir",
                     placeholder="leave blank for beats/")
    bs_dir.pack(fill="x", pady=3)
    note(body, "Blank uses the project's own beats/ folder. Point this "
               "somewhere else to work on a copy without touching the "
               "originals.")

    def go_beat_studio():
        cfg = {"lesson": bs_lesson.get()}
        if bs_dir.get():
            cfg["beats_dir"] = bs_dir.get()
        run("beat_studio.py", "beat_studio", cfg,
            f"Beat Studio ({bs_lesson.get()})")
    ttk.Separator(foot).pack(fill="x")
    launch_button(foot, "Launch Beat Studio", go_beat_studio)

    # ---- Flatten utility ----------------------------------------------

    t, body, foot = scrollable_tab("Flatten Utility")
    intro(body,
         "A convenience tool for developers, not something most "
         "non-coders will need. It combines every source file in this "
         "project into one plain-text file with a table of contents, "
         "so the whole codebase can be pasted into or uploaded to an "
         "AI assistant in one go, for questions or changes. Running it "
         "does not change or affect any of the tools above.")
    section(body, "Output")
    flatten_out = PathRow(body, "Output file", "dome_flat.md", mode="save",
                          filetypes=(("Markdown", "*.md"),
                                    ("Text", "*.txt")),
                          placeholder="e.g. dome_flat.md")
    flatten_out.pack(fill="x", pady=3)
    note(body, "Where to write the combined file. Markdown (.md) is "
               "the normal choice; .txt works identically.")

    def go_flatten():
        cfg = {}
        if flatten_out.get():
            cfg["output"] = flatten_out.get()
        run("flatten.py", "flatten", cfg, "Flatten Utility")
    ttk.Separator(foot).pack(fill="x")
    launch_button(foot, "Run Flatten", go_flatten)

    # ---- The book -------------------------------------------------------

    # ---- Dome Park --------------------------------------------------------

    t, body, foot = scrollable_tab("Dome Park")
    intro(body,
         "An RV park for domes. A landowner builds serviced pads — a deck, a "
         "power pedestal, a water and drain stub — and a dome owner brings "
         "the house and plugs in. Nobody rents a building from anybody: the "
         "host owns the ground and the hookups, the tenant owns the home "
         "standing on them.\n\n"
         "This tab shows a whole site: pads at every standard size, the "
         "domes parked on them, the trunk services running out to each one, "
         "and a shared bathhouse. Every price in the corner is computed — "
         "what the pad cost to build, what it leases for, what it nets after "
         "management and tax, and how long it takes to pay back. Select a "
         "pad and change its deck, its rotating base or its utility column, "
         "and watch those figures move.\n\n"
         "Pad sizes are not invented: each one is the next four-foot step up "
         "from a dome that has to fit on it, so the catalogue of pads always "
         "serves the catalogue of domes.")

    section(body, "What to open")
    park_action = LabeledCombo(body, "Action", ["run", "shots", "selftest"],
                               "run")
    park_action.pack(fill="x", pady=3)
    action_help(body, park_action, {
        "run": "open the site and look around it. Click a pad to select "
               "it, click it again — or press F — to lock the camera onto "
               "it, and press O to pull back out to the whole site. Drag "
               "to orbit around whatever is in focus, wheel to zoom, "
               "square brackets to step between pads, and the keys listed "
               "on screen to change the selected one.",
        "shots": "no window: save four still images of the site — the whole "
                 "park, the row, one pad close up, and an overhead — into "
                 "the folder below.",
        "selftest": "no window: check the arithmetic and the layout, print "
                    "what the park costs and returns, and quit. Run this if "
                    "a number looks wrong.",
    })

    section(body, "What is parked on it")
    park_mode = LabeledCombo(body, "Domes", ["domes", "seeds"], "domes")
    park_mode.pack(fill="x", pady=3)
    action_help(body, park_mode, {
        "domes": "other people's buildings — the Dome Creator's shipped "
                 "catalogue, each parked on the smallest standard pad that "
                 "takes it. This is the original park: the host owns the "
                 "ground, the tenant brings whatever dome they own.",
        "seeds": "your own product line. One pad per seed — stem cell, "
                 "home, food, advertiser, storage, bunker, treehouse, "
                 "sauna and jacuzzi — every one of them the same 2V wedge "
                 "frame on a six-foot member, drawn from the raw-wedge "
                 "solver itself. Select one and the panel on the right "
                 "shows what that dome costs to build and sells for. A "
                 "road runs past the site, because the advertiser dome is "
                 "only worth anything beside one, and a crane stands off "
                 "the row, because a removable shell needs something to "
                 "remove it with.",
    })
    park_highway = CheckRow(body, "A road past the site (seeds only)", True)
    park_highway.pack(anchor="w", pady=3)
    park_crane = CheckRow(body, "A yard crane (seeds only)", True)
    park_crane.pack(anchor="w", pady=3)

    section(body, "The site")
    park_pads = LabeledEntry(body, "How many pads", "6", placeholder="e.g. 6")
    park_pads.pack(fill="x", pady=3)
    note(body, "Pads are laid in a row, smallest first, each sized to the "
               "largest dome that fits it. Every third one is left vacant, "
               "because a park with no vacancy has nothing to lease.\n\n"
               "With Domes set to 'seeds', leave this blank or at nine and "
               "you get one pad per seed in the catalogue.")
    park_deck = LabeledCombo(body, "Deck", ["gravel", "concrete", "wood"],
                             "gravel")
    park_deck.pack(fill="x", pady=3)
    action_help(body, park_deck, {
        "gravel": "compacted gravel — what an RV park actually builds, and "
                  "the cheapest way to make a pad exist.",
        "concrete": "a poured slab: more than twice the price of gravel, and "
                    "the deck is already most of what a pad costs.",
        "wood": "a timber deck. It looks the best and costs the most — on a "
                "48 ft pad it is roughly three times the gravel build.",
    })
    park_rotating = CheckRow(body, "Rotating bases (solar tracking)", True)
    park_rotating.pack(anchor="w", pady=3)
    note(body, "A turning pad lets a dome carrying exterior panels follow "
               "the sun. It adds real cost — priced per foot of diameter — "
               "and the tracking gain comes off the tenant's utility bill.")

    section(body, "Stills (Action = shots)")
    park_size = LabeledEntry(body, "Image size", "1600x900",
                             placeholder="e.g. 1920x1080")
    park_size.pack(fill="x", pady=3)
    park_shotdir = PathRow(body, "Save stills to", "", mode="dir",
                           placeholder="leave blank for shots/dome_park/")
    park_shotdir.pack(fill="x", pady=3)

    section(body, "The film")
    note(body, "There is also a narrated film of this idea — the pitch cut, "
               "made for a crowdfunding page. It argues both sides: what a "
               "host risks against what an Airbnb host risks, and what a "
               "place to live costs four ways, including the stay lengths "
               "where this idea is the wrong answer. It is drawn from this "
               "same site and these same numbers.\n\n"
               "Open the Render tab and choose \"dome park -- bring your own "
               "home\" to export it, or \"dome park -- one still per "
               "chapter\" to look at every shot first without waiting on a "
               "render.")

    def go_dome_park() -> None:
        cfg = {"action": park_action.get(),
               "pads": park_pads.get() or "6",
               "deck": park_deck.get(),
               "rotating": park_rotating.get(),
               "mode": park_mode.get() or "domes",
               "highway": park_highway.get(),
               "crane": park_crane.get(),
               "size": park_size.get() or "1600x900"}
        if park_shotdir.get():
            cfg["shot_dir"] = park_shotdir.get()
        run("dome_park.py", "dome_park", cfg, "Dome Park")

    ttk.Separator(foot).pack(fill="x")
    launch_button(foot, "Launch Dome Park", go_dome_park)

    # ---- Project Agent ----------------------------------------------------

    # ---- Research & Keywords ---------------------------------------------

    GRAPH_URL = "https://claude.ai/artifact/Uo7mikiULfLudRHezZyC98"

    def run_module(module: str, args: list[str], name: str) -> None:
        append_log(f"--- running {name}: python -m {module} {' '.join(args)} " + "-" * 12)
        if smoketest:
            launched.append((name, module, {"args": args}))
            return
        try:
            lc.launch_module(module, args, on_line=append_log, cwd=ROOT,
                             on_exit=lambda code: append_log(f"--- {name} exited (code {code})"))
        except Exception as exc:  # noqa: BLE001 - surface to the log pane
            append_log(f"!!! failed to run {name}: {exc}")

    def open_graph() -> None:
        append_log(f"--- opening the knowledge graph: {GRAPH_URL}")
        if smoketest:
            launched.append(("Knowledge graph", "browser", {"url": GRAPH_URL}))
            return
        import webbrowser
        webbrowser.open(GRAPH_URL)

    t, body, foot = scrollable_tab("Research & Keywords")
    intro(body,
         "What to make next, and how to make it grab people. The knowledge "
         "graph holds every idea in this project as keywords you can cycle "
         "through, each with search phrases and one-click YouTube and "
         "Google searches; you can edit it in the browser. The research "
         "engine checks which of those phrases people actually search for "
         "(free) and which do well on YouTube (with a free API key), and "
         "writes a ranked report. Storycraft turns the best topics into "
         "episode plans that hook first and explain second. Everything it "
         "writes goes to the research/out folder.")
    section(body, "Topic research")
    rs_stage = LabeledCombo(body, "Stage", ["all", "demand", "performance", "report"], "all")
    rs_stage.pack(fill="x", pady=3)
    action_help(body, rs_stage, {
        "all": "search demand, then performance if a key is set, then the report.",
        "demand": "YouTube autocomplete for every phrase in the graph. Free, about "
                  "twenty minutes the first time, instant after (it is cached).",
        "performance": "views, age and channel size of the top videos per phrase. "
                       "Needs YOUTUBE_API_KEY set in your environment; see research/README.md.",
        "report": "rank the topics and list the searches the graph does not cover yet.",
    })
    section(body, "Episode plans")
    rs_top = LabeledEntry(body, "How many top topics to plan", "10")
    rs_top.pack(fill="x", pady=3)
    note(body, "Plans land in research/out/plans, one file per keyword.")
    ttk.Separator(foot).pack(fill="x")
    buttons = ttk.Frame(foot)
    buttons.pack(fill="x")
    for text, command in (
            ("Open knowledge graph", open_graph),
            ("Run topic research",
             lambda: run_module("research.engine", [rs_stage.get()], "Topic research")),
            ("Write episode plans",
             lambda: run_module("research.storycraft", ["--top", rs_top.get() or "10"],
                                "Episode plans")),
            ("Rebuild graph page",
             lambda: run_module("research.graph_page", [], "Graph page"))):
        ttk.Button(buttons, text=text, command=command).pack(side="left", padx=(0, 8), pady=(10, 4))
        smoke_callbacks.append((text, command))

    # ---- Re-render Queue --------------------------------------------------
    # Every film this project has rendered, as a checklist to re-make in the
    # Cabin World. The list reads rerender/catalogue.json and queue.json in
    # process (plain JSON, instant); prompts are generated by
    # ``py -m rerender`` in the background because they read the live scene.

    from rerender import catalogue as rr_catalogue
    from rerender import state as rr_state

    rr_tab = tab("Re-render Queue")
    intro(rr_tab,
          "A checklist of every video this project has rendered, to be re-made "
          "one at a time with the new Cabin World scene (the dome at sunset from "
          "the cold open) as the picture. The originals are never touched. Pick "
          "a film and press Copy prompt: it copies a complete set of "
          "instructions -- the rules, the files, the film's chapters and "
          "numbers, the commands -- that you can paste into Claude or any other "
          "AI to have it make that film. Whoever does the work marks progress "
          "here, so several sessions can work through the list without doing "
          "the same film twice.")

    rr_filter_row = ttk.Frame(rr_tab)
    rr_filter_row.pack(fill="x")
    ttk.Label(rr_filter_row, text="Show").pack(side="left")
    rr_filter = tk.StringVar(value="all")
    ttk.Combobox(rr_filter_row, textvariable=rr_filter, width=10, state="readonly",
                 values=("all",) + rr_state.STATUSES).pack(side="left", padx=(6, 16))
    rr_counts = ttk.Label(rr_filter_row, text="")
    rr_counts.pack(side="left")

    # The controls are packed from the bottom up first, so they always show;
    # the list and detail take whatever height is left between.
    rr_bottom = ttk.Frame(rr_tab)
    rr_bottom.pack(side="bottom", fill="x")
    rr_panes = ttk.PanedWindow(rr_tab, orient="horizontal")
    rr_panes.pack(fill="both", expand=True, pady=(8, 6))
    rr_left = ttk.Frame(rr_panes)
    rr_tree = ttk.Treeview(rr_left, columns=("status", "priority", "chapters", "film"),
                           show="headings", selectmode="browse", height=6)
    for column, heading, width, stretch in (
            ("status", "Status", 78, False), ("priority", "Priority", 64, False),
            ("chapters", "Ch.", 40, False), ("film", "Film", 300, True)):
        rr_tree.heading(column, text=heading)
        rr_tree.column(column, width=width, stretch=stretch,
                       anchor="w" if column == "film" else "center")
    rr_scroll = ttk.Scrollbar(rr_left, orient="vertical", command=rr_tree.yview)
    rr_tree.configure(yscrollcommand=rr_scroll.set)
    rr_tree.pack(side="left", fill="both", expand=True)
    rr_scroll.pack(side="left", fill="y")
    rr_panes.add(rr_left, weight=3)
    rr_detail = tk.Text(rr_panes, wrap="word", width=40, height=6, relief="flat",
                        font=("Segoe UI", 9), padx=10, pady=8, state="disabled")
    rr_panes.add(rr_detail, weight=2)
    for status, colour in (("done", "#2f7d4f"), ("review", "#1f6aa5"),
                           ("claimed", "#b06a12"), ("rendering", "#b06a12"),
                           ("skip", "#8a8a8a")):
        rr_tree.tag_configure(status, foreground=colour)

    rr_items: dict = {}

    def rr_selected():
        chosen = rr_tree.selection()
        return rr_items.get(chosen[0]) if chosen else None

    def rr_show_detail(*_a) -> None:
        item = rr_selected()
        rr_detail.configure(state="normal")
        rr_detail.delete("1.0", "end")
        if item is not None:
            e = rr_state.entry(rr_state.load(), item)
            lines = [item.title, "",
                     f"Key: {item.key}    Kind: {item.kind}",
                     f"Status: {e['status']}    Priority: {e['priority']}"
                     + (f"    Held by: {e['owner']}" if e["owner"] else ""),
                     f"Made by: {item.source}",
                     f"Originals on disk: {len(item.originals) or 'none found'}",
                     f"Will become: {item.target_file}"]
            if item.family:
                lines.append(f"Family: {item.family} ({item.family_note or item.kind})")
            if item.superseded_by:
                lines.append(f"Superseded by: {item.superseded_by} -- probably skip")
            if item.fit:
                lines += ["", item.fit]
            lines += ["", f"{len(item.chapters)} chapters:"]
            lines += [f"  {c.number}. {c.title}" for c in item.chapters[:40]]
            if len(item.chapters) > 40:
                lines.append(f"  ... and {len(item.chapters) - 40} more")
            if e["log"]:
                lines += ["", "Log:"]
                lines += [f"  {x['at'][:16]} {x['by'] or '?'}: {x['text']}" for x in e["log"][-8:]]
            rr_detail.insert("1.0", "\n".join(lines))
        rr_detail.configure(state="disabled")

    def rr_reload(keep: str | None = None) -> None:
        keep = keep or (rr_tree.selection()[0] if rr_tree.selection() else None)
        rr_tree.delete(*rr_tree.get_children())
        rr_items.clear()
        try:
            items = rr_catalogue.load() if rr_catalogue.CATALOGUE.is_file() else []
        except Exception as exc:  # noqa: BLE001 - a broken catalogue must not kill the launcher
            append_log(f"!!! re-render catalogue unreadable: {exc}")
            items = []
        data = rr_state.load()
        counts: dict = {}
        for item in items:
            e = rr_state.entry(data, item)
            counts[e["status"]] = counts.get(e["status"], 0) + 1
            if rr_filter.get() not in ("all", e["status"]):
                continue
            rr_items[item.key] = item
            rr_tree.insert("", "end", iid=item.key, tags=(e["status"],),
                           values=(e["status"], e["priority"], len(item.chapters), item.title))
        total = sum(counts.values())
        rr_counts.configure(text=(f"{total} films: " + ", ".join(
            f"{n} {s}" for s, n in sorted(counts.items()))) if total else
            "No catalogue yet -- press Refresh list.")
        if keep in rr_items:
            rr_tree.selection_set(keep)
            rr_tree.see(keep)
        elif rr_tree.get_children():
            rr_tree.selection_set(rr_tree.get_children()[0])
        rr_show_detail()

    rr_tree.bind("<<TreeviewSelect>>", rr_show_detail)
    rr_filter.trace_add("write", lambda *_a: rr_reload())

    def rr_copy(args: list[str], label: str) -> None:
        append_log(f"--- writing the {label} (reads the live scene; a few seconds)")
        if smoketest:
            launched.append((f"Copy {label}", "rerender", {"args": args}))
            return
        chunks: list[str] = []

        def done(code: int) -> None:
            def finish():
                text = "\n".join(line for line in chunks if not line.startswith("<!--"))
                if code != 0 or not text.strip():
                    append_log(f"!!! could not write the {label} (code {code})")
                    return
                root.clipboard_clear()
                root.clipboard_append(text)
                append_log(f"--- copied the {label}: {len(text.split()):,} words. Paste it "
                           "into Claude or any AI. Also saved in rerender/prompts/.")
            root.after(0, finish)
        lc.launch_module("rerender", args, on_line=chunks.append, on_exit=done, cwd=ROOT)

    def rr_copy_item() -> None:
        item = rr_selected()
        if item is None and not smoketest:
            append_log("--- pick a film in the list first")
            return
        key = item.key if item is not None else "why"
        rr_copy(["prompt", key], f"prompt for {key}")

    def rr_copy_queue() -> None:
        rr_copy(["prompt", "--queue"], "take-the-next-film prompt")

    rr_actions = ttk.Frame(rr_bottom)
    rr_actions.pack(fill="x")
    for text, command in (("Copy prompt", rr_copy_item),
                          ("Copy 'next in queue' prompt", rr_copy_queue)):
        ttk.Button(rr_actions, text=text, command=command).pack(side="left", padx=(0, 8), pady=4)
        smoke_callbacks.append((text, command))

    def rr_refresh() -> None:
        append_log("--- re-reading every film from the code (a minute or two)")
        if smoketest:
            return
        lc.launch_module("rerender", ["refresh"], on_line=append_log, cwd=ROOT,
                         on_exit=lambda code: root.after(0, rr_reload))

    ttk.Button(rr_actions, text="Refresh list", command=rr_refresh).pack(side="left", padx=(0, 8))
    ttk.Button(rr_actions, text="Open prompts folder",
               command=lambda: os.startfile(str(ROOT / "rerender" / "prompts"))
               if (ROOT / "rerender" / "prompts").is_dir() else
               append_log("--- no prompts written yet")).pack(side="left")

    rr_mark = ttk.Frame(rr_bottom)
    rr_mark.pack(fill="x", pady=(4, 0))
    ttk.Label(rr_mark, text="Your name").pack(side="left")
    rr_by = tk.StringVar(value=os.environ.get("USERNAME", "me"))
    ttk.Entry(rr_mark, textvariable=rr_by, width=12).pack(side="left", padx=(6, 14))
    rr_status = tk.StringVar(value="done")
    ttk.Combobox(rr_mark, textvariable=rr_status, width=10, state="readonly",
                 values=rr_state.STATUSES).pack(side="left")

    def rr_apply(kind: str) -> None:
        item = rr_selected()
        if item is None:
            append_log("--- pick a film in the list first")
            return
        try:
            if kind == "status":
                rr_state.set_status(item, rr_status.get(), rr_by.get().strip())
                append_log(f"--- {item.key}: {rr_status.get()}")
            elif kind == "priority":
                rr_state.set_priority(item, rr_priority.get())
                append_log(f"--- {item.key}: priority {rr_priority.get()}")
            elif kind == "note":
                text = rr_note.get().strip()
                if not text:
                    return
                rr_state.note(item, rr_by.get().strip(), text)
                rr_note.set("")
                append_log(f"--- {item.key}: noted")
        except Exception as exc:  # noqa: BLE001 - refusals are explained, not raised
            append_log(f"!!! {item.key}: {exc}")
        rr_reload(item.key)

    ttk.Button(rr_mark, text="Set status", command=lambda: rr_apply("status")).pack(
        side="left", padx=(6, 14))
    rr_priority = tk.StringVar(value="high")
    ttk.Combobox(rr_mark, textvariable=rr_priority, width=7, state="readonly",
                 values=rr_state.PRIORITIES).pack(side="left")
    ttk.Button(rr_mark, text="Set priority", command=lambda: rr_apply("priority")).pack(
        side="left", padx=(6, 14))
    rr_note_row = ttk.Frame(rr_bottom)
    rr_note_row.pack(fill="x", pady=(4, 0))
    rr_note = tk.StringVar()
    ttk.Entry(rr_note_row, textvariable=rr_note).pack(side="left", fill="x", expand=True)
    ttk.Button(rr_note_row, text="Add note", command=lambda: rr_apply("note")).pack(
        side="left", padx=(6, 0))
    note(rr_bottom, "Statuses: todo, claimed (someone is on it), rendering, review (made -- "
                 "watch it), done (you approved it), skip (not worth re-making). Only you "
                 "mark a film done. The same list works from a terminal: "
                 "py -3.12 -m rerender list.")
    rr_reload()

    # ---- My Voice -----------------------------------------------------------
    # Build a narration voice from the owner's own videos, strengthen it with
    # more, and choose it as the default narrator. The work runs in
    # .venv-voice (local_voice_studio.my_voice); this page only collects paths
    # and shows the result, reading my_voice/status.json directly.

    from tkinter import filedialog

    from local_voice_studio import my_voice as mv

    _mv_page, mv_tab, _mv_foot = scrollable_tab("My Voice")
    intro(mv_tab,
          "Make every film narrated in your own voice. Add videos or audio of you "
          "speaking (files or whole folders) and press Build. Everything else is "
          "automatic: the sound is pulled out and cleaned, cut into sentences, "
          "transcribed, and checked so only your voice is kept (other people and "
          "music are set aside). Your pitch, pace and tone are measured, and the "
          "voice is built and tested against you. Add more recordings any time and "
          "press Build again: they join the pool and the voice gets stronger. "
          "Nothing leaves this computer.")

    section(mv_tab, "1. Your recordings")
    note(mv_tab, "One path per line: a video, an audio file, or a folder of them. Files "
                 "already used are skipped, and repeated recordings are caught.")
    mv_box = tk.Text(mv_tab, height=6, wrap="none", font=("Consolas", 9))
    mv_box.pack(fill="x")
    if tour is None:
        try:
            mv_box.insert("1.0", (mv.HOME / "last-list.txt").read_text(encoding="utf-8"))
        except OSError:
            pass

    def mv_add(lines) -> None:
        current = mv_box.get("1.0", "end").strip()
        mv_box.insert("end", ("\n" if current else "") + "\n".join(lines))

    def mv_add_files() -> None:
        pattern = " ".join(f"*{e}" for e in sorted(mv.MEDIA))
        names = filedialog.askopenfilenames(
            title="Videos or audio of you speaking",
            filetypes=[("Video and audio", pattern), ("All files", "*.*")])
        if names:
            mv_add(names)

    def mv_add_folder() -> None:
        folder = filedialog.askdirectory(title="A folder of your videos")
        if folder:
            mv_add([folder])

    mv_row = ttk.Frame(mv_tab)
    mv_row.pack(fill="x", pady=(4, 0))
    ttk.Button(mv_row, text="Add videos…", command=mv_add_files).pack(side="left", padx=(0, 6))
    ttk.Button(mv_row, text="Add a folder…", command=mv_add_folder).pack(side="left", padx=(0, 6))
    ttk.Button(mv_row, text="Clear", command=lambda: mv_box.delete("1.0", "end")).pack(side="left")

    section(mv_tab, "2. Build, or strengthen with more")
    mv_name = LabeledEntry(mv_tab, "Your name", "" if tour else "Donovan Zeanah")
    mv_name.pack(fill="x", pady=2)
    mv_own = tk.BooleanVar(value=tour is None and (mv.PROJECT_DIR / "consent.json").is_file())
    ttk.Checkbutton(mv_tab, variable=mv_own,
                    text="These are recordings of my own voice, and I'm allowed to use them"
                    ).pack(anchor="w", pady=(2, 4))
    mv_status = ttk.Label(mv_tab, text="" if tour else mv.summary(), justify="left", wraplength=730,
                          style="Live.TLabel")

    def mv_refresh() -> None:
        mv_status.configure(text=mv.summary())
        mv_engine.set(mv.default_voice()["engine"])

    def mv_build() -> None:
        paths = [line.strip() for line in mv_box.get("1.0", "end").splitlines() if line.strip()]
        args = ["build", "--speaker", mv_name.get().strip() or "Me"]
        if mv_own.get():
            args.append("--i-own-this-voice")
        if smoketest:
            launched.append(("My Voice: build", "local_voice_studio.my_voice",
                             {"args": args, "paths": len(paths)}))
            return
        if not mv_own.get():
            append_log("--- tick the box confirming these are recordings of your own voice")
            return
        mv.HOME.mkdir(parents=True, exist_ok=True)
        listing = mv.HOME / "last-list.txt"
        listing.write_text("\n".join(paths) + "\n", encoding="utf-8")
        args += ["--list", str(listing)]
        append_log(f"--- building your voice from {len(paths)} paths "
                   "(the first build takes a while; later ones only add what is new)")
        lc.launch_module("local_voice_studio.my_voice", args, on_line=append_log, cwd=ROOT,
                         tool="local_voice_studio",
                         on_exit=lambda code: root.after(0, lambda: (
                             mv_refresh(), append_log(f"--- voice build finished (code {code})"))))

    def mv_play() -> None:
        status = mv._read(mv.STATUS, {})
        sample = mv.SAMPLES / status.get("sample", "")
        if status.get("sample") and sample.is_file():
            os.startfile(str(sample))
        else:
            append_log("--- no sample yet: build your voice first")

    mv_actions = ttk.Frame(mv_tab)
    mv_actions.pack(fill="x", pady=(2, 6))
    ttk.Button(mv_actions, text="Build / strengthen my voice", command=mv_build).pack(side="left", padx=(0, 8))
    smoke_callbacks.append(("Build / strengthen my voice", mv_build))
    ttk.Button(mv_actions, text="Play the sample", command=mv_play).pack(side="left", padx=(0, 8))
    ttk.Button(mv_actions, text="Open voice folder",
               command=lambda: os.startfile(str(mv.HOME)) if mv.HOME.is_dir()
               else append_log("--- nothing built yet")).pack(side="left")

    section(mv_tab, "3. Who narrates every film from now on")
    mv_engine = tk.StringVar(value=mv.default_voice()["engine"])

    def mv_choose() -> None:
        try:
            label = mv.set_default(mv_engine.get())["label"]
            append_log(f"--- default narrator: {label}")
        except Exception as exc:  # noqa: BLE001 - e.g. choosing "mine" before a build
            append_log(f"!!! {exc}")
        mv_refresh()

    ttk.Radiobutton(mv_tab, text="My voice (made on this computer from my recordings)",
                    variable=mv_engine, value="mine", command=mv_choose).pack(anchor="w")
    ttk.Radiobutton(mv_tab, text="Andrew (Microsoft's online neural voice, the old default)",
                    variable=mv_engine, value="andrew", command=mv_choose).pack(anchor="w")
    note(mv_tab, "Applies to every film render: the Masterclass page, the re-render "
                 "queue and the command line. A render that names a different online "
                 "voice keeps that voice.")

    section(mv_tab, "Try it")
    mv_say_row = ttk.Frame(mv_tab)
    mv_say_row.pack(fill="x")
    mv_say = tk.StringVar(value="This is my voice, narrating the wedge dome.")
    ttk.Entry(mv_say_row, textvariable=mv_say).pack(side="left", fill="x", expand=True)

    def mv_speak() -> None:
        text = mv_say.get().strip()
        if not text:
            return
        append_log(f"--- speaking in your voice: {text}")
        out = mv.SAMPLES / f"say-{int(__import__('time').time())}.wav"
        lc.launch_module("local_voice_studio.my_voice", ["say", text, "--out", str(out)],
                         on_line=append_log, cwd=ROOT, tool="local_voice_studio",
                         on_exit=lambda code: root.after(0, lambda: os.startfile(str(out))
                                                         if code == 0 and out.is_file() else None))

    ttk.Button(mv_say_row, text="Speak", command=mv_speak).pack(side="left", padx=(6, 0))
    section(mv_tab, "4. Shape the sound")
    note(mv_tab, "Pitch moves the note; Body makes the voice sound bigger (negative) or "
                 "smaller (positive) without changing the note; the cuts and shelves "
                 "shape the tone. Preview plays the sample sentence with these settings "
                 "and saves them -- every film from then on uses them.")
    mv_tw = mv.tweaks()
    mv_sliders: dict = {}
    mv_grid = ttk.Frame(mv_tab)
    mv_grid.pack(fill="x")
    mv_labels = {"pitch_semitones": "Pitch (semitones)", "body_semitones": "Body: deeper ↔ lighter",
                 "speed": "Speed", "low_cut_hz": "Low cut (Hz, 0 = off)",
                 "high_cut_hz": "High cut (Hz, 0 = off)", "bass_db": "Bass (dB)",
                 "treble_db": "Treble (dB)"}
    for index, (name, (lo, hi, _neutral, what)) in enumerate(mv.TWEAK_LIMITS.items()):
        cell = ttk.Frame(mv_grid)
        cell.grid(row=index // 2, column=index % 2, sticky="ew", padx=(0, 18), pady=1)
        var = tk.DoubleVar(value=mv_tw[name])
        shown = ttk.Label(cell, width=7, anchor="e")

        def show(*_a, v=var, label=shown, n=name):
            value = v.get()
            label.configure(text=f"{value:.0f}" if n.endswith("_hz") else f"{value:+.2f}"
                            if n != "speed" else f"x{value:.2f}")
        ttk.Label(cell, text=mv_labels[name], width=22).pack(side="left")
        scale = ttk.Scale(cell, from_=lo, to=hi, variable=var, length=170)
        scale.pack(side="left")
        shown.pack(side="left")
        add_tooltip(scale, what)
        var.trace_add("write", show)
        show()
        mv_sliders[name] = var
    mv_grid.columnconfigure(0, weight=1)
    mv_grid.columnconfigure(1, weight=1)

    def mv_load(values: dict) -> None:
        for name, var in mv_sliders.items():
            var.set(values[name])

    def mv_preset(name: str) -> None:
        mv_load(mv.set_tweaks(preset=name))
        append_log(f"--- sound preset: {name}")

    def mv_preview() -> None:
        values = {name: round(var.get(), 2) for name, var in mv_sliders.items()}
        if smoketest:
            launched.append(("My Voice: preview", "local_voice_studio.my_voice",
                             {"args": ["preview"], "tweaks": values}))
            return
        mv.set_tweaks(values)
        out = mv.SAMPLES / f"preview-{int(__import__('time').time())}.wav"
        append_log("--- previewing: " + ", ".join(f"{k}={v:g}" for k, v in values.items()))
        lc.launch_module("local_voice_studio.my_voice", ["preview", "--out", str(out)],
                         on_line=append_log, cwd=ROOT, tool="local_voice_studio",
                         on_exit=lambda code: root.after(0, lambda: os.startfile(str(out))
                                                         if code == 0 and out.is_file() else
                                                         append_log("!!! preview failed")))

    mv_presets = ttk.Frame(mv_tab)
    mv_presets.pack(fill="x", pady=(4, 0))
    ttk.Label(mv_presets, text="Presets").pack(side="left", padx=(0, 6))
    for preset in mv.TWEAK_PRESETS:
        ttk.Button(mv_presets, text=preset.title(),
                   command=lambda p=preset: mv_preset(p)).pack(side="left", padx=(0, 4))
    ttk.Button(mv_presets, text="Preview", command=mv_preview).pack(side="left", padx=(12, 0))
    smoke_callbacks.append(("My Voice: preview", mv_preview))

    mv_status.pack(anchor="w", fill="x", pady=(10, 0))

    agent_tab = tab("Project Agent")
    agent_tabs = ttk.Notebook(agent_tab)
    agent_tabs.pack(fill="both", expand=True)
    from project_agent.authoring.gui import ManualAuthoringPanel
    manual_authoring = ManualAuthoringPanel(agent_tabs)
    agent_tabs.add(manual_authoring, text="Manual video authoring")
    t, body, foot = scrollable_tab("Agent tools", agent_tabs)
    manual_reference_panels.append(lambda: notebook.select() == str(agent_tab)
                                   and agent_tabs.select() == str(manual_authoring))
    agent_tabs.bind("<<NotebookTabChanged>>", voice_tab_layout, add="+")
    intro(body,
         "Tell the project what you want in plain words and let it operate "
         "the other tools for you. This is a small assistant that knows only "
         "this project: it holds a map of every lesson, preset, figure and "
         "number the repository can produce, it runs the real tools to make "
         "stills, films and books, and — the important part — it never "
         "invents a number. Anything it cannot compute becomes a written "
         "question in a ledger you answer once, and the answer is then "
         "carried through with its source attached.\n\n"
         "It works with no account and no internet: the built-in command "
         "parser handles everything below. Setting PROJECT_AGENT_API_KEY "
         "additionally lets you type free-form requests and have a language "
         "model choose the steps, including a local one (Ollama, LM Studio) "
         "via PROJECT_AGENT_API_BASE.\n\n"
         "Start with Self-test: it proves the agent can still reach every "
         "tool it depends on and takes a few seconds.")

    section(body, "What to do")
    agent_action = LabeledCombo(
        body, "Action",
        ["chat", "selftest", "sync", "produce", "facts", "ledger", "ask",
         "demo"],
        "chat")
    agent_action.pack(fill="x", pady=3)
    action_help(body, agent_action, {
        "chat": "open the agent's chat window and talk to it. Opens a "
                "separate console window, because this log pane has "
                "nowhere to type. Say 'help' in there for the commands.",
        "selftest": "no window: check that the agent's own machinery is "
                    "sound — the tool list, the number map, the ledger, "
                    "and the three engine files it registers new films "
                    "into. Run this first if anything behaves oddly.",
        "sync": "no window: rebuild the agent's map of the project by "
                "reading the repository itself. Do this after adding a "
                "lesson, preset or deliverable so the agent knows about it.",
        "produce": "no window: run one complete production recipe end to "
                   "end, with its safety gates. Pick the recipe and fill "
                   "in the fields below.",
        "facts": "no window: compute one figure from the project's own "
                 "validated code and print it, e.g. what one tree yields. "
                 "Put the figure's name in 'Figure id' below.",
        "ledger": "no window: print the resolution ledger — every unknown "
                  "the agent has filed, what is still open, and what was "
                  "answered with which source.",
        "ask": "no window: run a single instruction and stop, instead of "
               "opening the chat window. Put the instruction in 'One "
               "instruction' below.",
        "demo": "no window: the guided end-to-end demonstration — map the "
                "project, derive two figures, render stills, find gaps in "
                "a sample script, close one, and write a constants file. "
                "Takes a few minutes and needs working 3-D drivers.",
    })

    section(body, "Recipe (Action = produce)")
    agent_recipe = LabeledCombo(
        body, "Recipe", ["", "claims", "stills", "book", "presenter", "film"],
        "")
    agent_recipe.pack(fill="x", pady=3)
    action_help(body, agent_recipe, {
        "": "pick one — only used when the Action above is 'produce'.",
        "claims": "read a piece of writing and file every number in it as "
                  "a question to answer: computed, sourced, estimated, or "
                  "to be cut. The honesty pass.",
        "stills": "render still pictures from any of the 3-D worlds and "
                  "open the folder so you can look at them.",
        "book": "take the book through its gates: check everything, draw "
                "the figures, and build it as a readable page or PDF.",
        "presenter": "turn a written brief into a staged explainer with "
                     "moving objects, render stills, optionally export it.",
        "film": "the full teaching-film loop: find the gaps in your "
                "script, create the lesson files, fill in the narration, "
                "register the film, prove it, render one still per "
                "chapter, and only then export.",
    })

    section(body, "Film / presenter details")
    agent_key = LabeledEntry(body, "Film key", "",
                             placeholder="e.g. pine_value")
    agent_key.pack(fill="x", pady=3)
    note(body, "Short lowercase name for the film, used for its files. "
               "Letters, digits and underscores only.")
    agent_title = LabeledEntry(body, "Title", "",
                               placeholder="e.g. The Twenty Dollar Pine")
    agent_title.pack(fill="x", pady=3)
    agent_source = PathRow(body, "Script / text file", "", mode="open",
                           filetypes=(("Text", "*.txt *.md"),
                                      ("All files", "*.*")),
                           placeholder="the writing to work from")
    agent_source.pack(fill="x", pady=3)
    note(body, "Plain text. Its sentences fill the chapters, and every "
               "number in it is filed as a question before anything is "
               "rendered.")
    agent_prompt = LabeledEntry(body, "Brief (presenter)", "",
                                placeholder="three scenes about airflow…")
    agent_prompt.pack(fill="x", pady=3)
    agent_export = PathRow(body, "Export video to", "", mode="save",
                           filetypes=(("MP4 video", "*.mp4"),),
                           placeholder="leave blank to stop before export")
    agent_export.pack(fill="x", pady=3)
    note(body, "Leave this blank the first time. The agent renders stills "
               "and opens them for you to check; fill it in and run again "
               "when the film is worth the hours an export costs.")

    section(body, "Stills and figures")
    agent_backend = LabeledCombo(
        body, "World (stills recipe)",
        ["", "masterclass", "presenter", "dome_forge", "assembly_line"], "")
    agent_backend.pack(fill="x", pady=3)
    agent_times = LabeledEntry(body, "Times (seconds)", "",
                               placeholder="e.g. 30,90")
    agent_times.pack(fill="x", pady=3)
    agent_lesson = LabeledEntry(body, "Lesson key", "",
                                placeholder="e.g. 2v")
    agent_lesson.pack(fill="x", pady=3)
    agent_fact = LabeledEntry(body, "Figure id (facts)", "",
                              placeholder="e.g. wedge.tree_yield")
    agent_fact.pack(fill="x", pady=3)
    agent_text = LabeledEntry(body, "One instruction (ask)", "",
                              placeholder="e.g. list lessons")
    agent_text.pack(fill="x", pady=3)

    section(body, "Anything else")
    agent_extra = LabeledEntry(body, "Extra settings", "",
                               placeholder='e.g. size=1920x1080 pdf')
    agent_extra.pack(fill="x", pady=3)
    note(body, "Passed straight through to the recipe as name=value pairs. "
               "Only needed for the less common options.")

    section(body, "Teach an Ollama model to author video")
    note(body,
         "Open the Manual video authoring tab above for the complete guide, "
         "Compact / Full copyable prompts, a runnable starter, and commands "
         "for saving and exporting just your new element. The controls below "
         "retain the original catalogue-prompt file writer. Inspect stills "
         "before a full export; render time depends on the scene and settings.")
    agent_prompt_out = LabeledEntry(
        body, "Write the prompt to", "project_agent/authoring/PROMPT.md",
        placeholder="a .md file you will open and copy from")
    agent_prompt_out.pack(fill="x", pady=3)
    agent_prompt_brief = LabeledEntry(
        body, "Your request (optional)", "",
        placeholder="e.g. a chapter showing a pad turning to face the sun")
    agent_prompt_brief.pack(fill="x", pady=3)
    note(body, "Left blank, the prompt ends with a placeholder you fill in "
               "yourself after pasting.")

    def go_authoring_prompt() -> None:
        cfg = {"action": "authoring_prompt",
               "out": agent_prompt_out.get()
                      or "project_agent/authoring/PROMPT.md"}
        if agent_prompt_brief.get():
            cfg["brief"] = agent_prompt_brief.get()
        run("project_agent_cli.py", "project_agent", cfg,
            "Project Agent: authoring prompt")

    def go_agent() -> None:
        cfg = {"action": agent_action.get()}
        for name, field in (("recipe", agent_recipe), ("key", agent_key),
                            ("title", agent_title), ("source", agent_source),
                            ("prompt", agent_prompt), ("export", agent_export),
                            ("backend", agent_backend), ("times", agent_times),
                            ("lesson", agent_lesson), ("fact", agent_fact),
                            ("text", agent_text),
                            ("extra_params", agent_extra)):
            value = field.get()
            if value:
                cfg[name] = value
        run("project_agent_cli.py", "project_agent", cfg, "Project Agent")

    ttk.Separator(foot).pack(fill="x")
    launch_button(foot, "Write the Ollama authoring prompt",
                  go_authoring_prompt)
    launch_button(foot, "Run Project Agent", go_agent)

    # ---- Book: 40 Hour Cabin ----------------------------------------------

    t, body, foot = scrollable_tab("Book: 40 Hour Cabin")
    intro(body,
         "The Amazon paperback — \"The 40 Hour Cabin\", subtitled "
         "\"2V Geodesic Dome Wedge Method\": Part One, the whole build, "
         "day by day, and Part Two, the four shell chapters. "
         "One small chainsaw, three trees, forty hours "
         "or less of hands-on work, a hundred and twenty wedge struts and "
         "a geodesic cabin winched up between the trees, told "
         "three ways at once: the story of how the method was found, the "
         "manual for doing it yourself, and the explanation of why it "
         "works at all. This tab opens Book Studio, which is the desk the "
         "book is written at: the outline of every part and chapter, an "
         "editor with each chapter's page plan beside it, the list of "
         "every figure and a button to draw them, and the export that "
         "turns the manuscript into one document.\n\n"
         "The important idea: you never type a number into the book. The "
         "Numbers tab lists every figure the project can compute — the "
         "dome's diameter, the recovery percentage, the struts one tree "
         "gives — and you drop one into a sentence as a token. Every time "
         "the book is exported it fills those in from the same code the "
         "3-D tools use, so the book and the tools can never end up "
         "disagreeing with each other.")

    section(body, "What to open")
    book_action = LabeledCombo(
        body, "Action",
        ["studio", "read_html", "read_pdf", "outline", "audit", "progress",
         "scaffold", "render_figures", "export", "selftest"],
        "studio")
    book_action.pack(fill="x", pady=3)
    action_help(body, book_action, {
        "studio": "open Book Studio. This is the normal choice: the "
                  "outline, the editor, the live numbers, the figures, a "
                  "Read tab that shows the book the way a reader sees it, "
                  "and the buttons that build it, all in one window.",
        "read_html": "no window: build the whole book as one self-contained "
                     "web page with every picture inside it, and open it. "
                     "This is the easiest way to read it — and in the "
                     "browser, Ctrl+P then 'Save as PDF' gives you the "
                     "best-looking printed version there is.",
        "read_pdf": "no window: build the whole book as a PDF directly and "
                    "open it. Uses Chrome if this machine has one (which "
                    "looks best) and falls back to a built-in typesetter if "
                    "not; the log says which it used.",
        "outline": "no window: print the whole outline — every part, "
                   "chapter and page with its word target — into the log "
                   "below, then quit.",
        "audit": "no window: print every number the book states and the "
                 "calculation behind it, including the ones that do not "
                 "flatter the argument. This is the page-proof for the "
                 "arithmetic.",
        "progress": "no window: print how many words of each chapter are "
                    "written against how many were planned, and list any "
                    "broken number tokens.",
        "scaffold": "no window: create a starting file for every chapter "
                    "that does not have one yet, each carrying its own "
                    "page plan. Never touches a chapter you have already "
                    "written in.",
        "render_figures": "no window: draw every illustration in the book "
                          "from the project's own geometry and write them "
                          "into deliverables/book/figures. Takes a few "
                          "minutes; the 3-D ones are the slow part.",
        "export": "no window: write the book out as Markdown source, for "
                  "editing somewhere else. For reading, use read_html or "
                  "read_pdf instead. Never overwrites an earlier export.",
        "selftest": "no window: check everything — the arithmetic, the "
                    "outline, every number token, every figure and the "
                    "manuscript machinery — and say what passed. Run this "
                    "before you send the book anywhere.",
    })

    section(body, "Where the writing lives")
    book_manuscript_dir = PathRow(
        body, "Manuscript folder", "", mode="dir",
        placeholder="leave blank for books/two-trees/manuscript/")
    book_manuscript_dir.pack(fill="x", pady=3)
    note(body, "One plain Markdown file per chapter. Blank uses the "
               "project's own books/two-trees/manuscript/ folder. Point this "
               "somewhere else to work on a copy without touching the "
               "real manuscript. These are ordinary files: you can open "
               "them in any editor, and they outlive this program.")

    book_export_dir = PathRow(
        body, "Export folder", "", mode="dir",
        placeholder="leave blank for deliverables/book/")
    book_export_dir.pack(fill="x", pady=3)
    note(body, "Where finished exports and rendered figures are written. "
               "Nothing here is ever overwritten: exporting twice gives "
               "you a second file, not a replaced one.")

    section(body, "Starting point")
    book_chapter = LabeledEntry(body, "Open at chapter", "1",
                                placeholder="e.g. 18")
    book_chapter.pack(fill="x", pady=3)
    note(body, "Which chapter Book Studio opens on. Only used by the "
               "'studio' action; you can change chapters freely once it "
               "is open.")

    book_strict = CheckRow(
        body, "Refuse to export if a number token is misspelt", True)
    book_strict.pack(fill="x", pady=3)
    note(body, "On, an export stops and tells you which token is wrong. "
               "Off, it exports anyway and prints [?name] where the "
               "number should have been, which is useful for reading a "
               "rough draft and wrong for anything you send anybody.")

    def go_book():
        action = book_action.get()
        cfg = {"action": action}
        if book_manuscript_dir.get():
            cfg["manuscript_dir"] = book_manuscript_dir.get()
        if book_export_dir.get():
            cfg["export_dir"] = book_export_dir.get()
        if book_chapter.get():
            cfg["chapter"] = book_chapter.get()
        cfg["strict"] = bool(book_strict.get())
        run("book_studio.py", "book_studio", cfg,
            f"Book: 40 Hour Cabin ({action})")
    ttk.Separator(foot).pack(fill="x")
    launch_button(foot, "Open the book", go_book)

    if smoketest:
        # Build everything, click every launch button (with real process
        # spawning intercepted above), then tear down. Used by the
        # automated verification pass; never set by normal launches.
        root.update()
        expected = 24
        # One tab per tool, but not one button per tab: the Project Agent tab
        # has a second button that writes the Ollama authoring prompt.
        expected_buttons = 42
        notebook_tabs = notebook.tabs()
        assert len(notebook_tabs) == expected, notebook_tabs
        assert len(smoke_callbacks) == expected_buttons, smoke_callbacks

        from infill import app3d as infill_3d
        infill_3d.validate_meshes()
        print("SMOKETEST OK: Triangle Infill 3-D pieces and recipes build")

        from wedge_zome import geometry as wedge_zome_geometry
        wedge_zome_geometry.validate()
        print("SMOKETEST OK: Wedge Zome geometry solves and its seams close")

        from world3d import pieces as world_pieces
        world_pieces.validate_pieces()
        print("SMOKETEST OK: the world's pieces cut, measure and snap")

        import medialib
        medialib.selftest()
        from books.composer import loom as composer_loom
        composer_loom.selftest()
        print("SMOKETEST OK: the library files and finds by date; the composer weaves and prints")

        notebook.select(voice_tab)
        root.update()
        assert presentation_voice.tree.winfo_ismapped(), "Saved takes list is hidden"
        for control in (presentation_voice.generate_button, presentation_voice.folder_button,
                        presentation_voice.record_button, presentation_voice.play_button):
            assert control.winfo_ismapped(), control
            assert control.winfo_rooty() + control.winfo_height() <= (
                presentation_voice.winfo_rooty() + presentation_voice.winfo_height()), control
        assert presentation_voice.text.winfo_height() >= 40, "Transcript editor is too short"
        print("SMOKETEST OK: presentation voice list, editor, and controls fit the tab")

        notebook.select(agent_tab)
        root.update()
        assert manual_authoring.brief.winfo_ismapped()
        assert manual_authoring.pages.winfo_height() >= 120, "Authoring guide is too short"
        assert "lesson_my_element.py" in manual_authoring.location.get()
        print("SMOKETEST OK: manual authoring guide, file path, and copy controls fit the tab")

        # Every video preset must actually reach the fields and produce
        # the ticket it promises. This is the whole "no setup" claim, so
        # it is checked rather than asserted in a docstring.
        render_presets.validate_render_presets()
        for preset in render_presets.PRESETS:
            if preset.key == "custom":
                continue
            mc_preset.var.set(preset.label)
            root.update()
            wanted = preset.applied()
            assert mc_lesson.get() == wanted["lesson"], preset.key
            assert mc_action.get() == wanted["action"], preset.key
            assert mc_voice.get() == wanted["voice"], preset.key
            assert mc_rate.get() == wanted["voice_rate"], preset.key
            if wanted["action"] == "export_video":
                assert mc_export.get() == wanted["export_video"], preset.key
            if wanted["action"] == "shots":
                assert mc_shots.get() == wanted["shots"], preset.key
            # Switching presets must not leave the previous one's
            # output paths behind, or a still job quietly carries an
            # MP4 path that belongs to a different film.
            assert mc_voice_preview.get() == wanted["voice_preview"], \
                preset.key
            before = len(launched)
            go_masterclass()
            assert len(launched) == before + 1, preset.key
            ticket = launched[-1][2]
            assert ticket["lesson"] == wanted["lesson"], preset.key
            assert ticket["action"] == wanted["action"], preset.key
        print(f"SMOKETEST OK: {len(render_presets.PRESETS) - 1} video "
              "presets each filled the fields and produced a ticket")
        launched.clear()
        mc_preset.var.set(render_presets.PRESET_LABELS[0])
        root.update()

        notebook.select(rr_tab)
        root.update()
        assert len(rr_tree.get_children()) == len(rr_catalogue.load()), "queue list is short"
        assert rr_detail.get("1.0", "end").strip(), "picking a film shows no detail"
        print(f"SMOKETEST OK: re-render queue lists {len(rr_tree.get_children())} films "
              "and shows the selected one")

        for label, callback in smoke_callbacks:
            callback()
        assert len(launched) == expected_buttons, launched
        for name, script, cfg in launched:
            print(f"SMOKETEST OK: {name:26} -> {script:28} {cfg}")
        root.update()
        close_launcher()
        print(f"SMOKETEST: {len(launched)}/{expected_buttons} launch buttons produced "
              f"a config ticket")
        return 0

    # Open on a named tab when asked. LAUNCHER_TAB is matched case-insensitively
    # against the tab labels, so "book" finds "Wedge Method Book" without
    # anybody having to spell it exactly.
    wanted = (os.environ.get("LAUNCHER_TAB") or "").strip().lower()
    if wanted:
        for tab_id in notebook.tabs():
            if wanted in notebook.tab(tab_id, "text").lower():
                notebook.select(tab_id)
                break
        else:
            append_log(f"no tab matching {wanted!r}; opening on the first")

    if tour:
        voice_tab_layout()
        tour.attach(root, notebook, close_launcher, {
            "wedge": rw_action, "size": sketch_claude_size,
            "lesson": mc_lesson, "demo": demo, "stage": rs_stage, "book": wb_action,
            "park": park_mode,
        })
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
