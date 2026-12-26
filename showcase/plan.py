"""One ordered script for live playback, rehearsals and the chapter list."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Cue:
    chapter: str
    app: str
    action: str
    title: str
    hint: str
    # Only launcher actions use these. Widget names refer to launcher.main's fields.
    field: str = ""
    choice: str = ""


# Select real launcher pages before entering the corresponding apps. Keep
# previews of expensive or persistent actions on the configuration screen.
PAGES = {
    "welcome": ("Dome Creator", "Start in the launcher",
                "Pick a tool on the left. Its settings appear here, with the launch button below."),
    "sketch": ("sketch-claude", "Open Dome Sketch",
               "Choose Open Dome Sketch to design in the browser. The size on this page is for plans and pictures.", "size", "6 m"),
    "drawing": ("sketch-gpt", "Open the drawing studio",
                "Choose the drawing studio to inspect individual pieces and try edits on a working model."),
    "creator": ("Dome Creator", "Design a whole home",
                "Launch Dome Creator for the building layers, room layout, equipment and site controls."),
    "forge": ("Dome Forge", "Design a panel",
              "Launch Dome Forge to work on the frame, panel groups, covering patterns and jigs."),
    "infill": ("Triangle Infill", "Fill one triangle",
               "Open the cutting tool to choose a fill pattern and inspect the pieces that fit inside one frame."),
    "raw": ("Raw Wedge Dome", "Open the wedge simulator",
            "Choose run for the interactive model. The wedge settings below control how each member faces.", "wedge", "run"),
    "jig": ("Raw Wedge Dome", "From a panel to a fixture",
            "Use Jig Focus World in the launchers folder for a close view of how the pieces register on the jig.", "wedge", "run"),
    "world": ("Wedge Zome", "Open the whole world",
              "Use the first button to see the dome, foundation and zome on the same site."),
    "zome": ("Wedge Zome", "Study the diamond panels",
             "Use Open the 3-D zome world to focus on the individual rows and the jig."),
    "views": ("Raw Wedge Dome", "Compare projections",
              "Open 2V Multiview Viewer from the launchers folder to inspect the same shape from several angles."),
    "gallery": ("Raw Wedge Dome", "Browse the view gallery",
                "Run geodesic_2v_114_views.py to compare viewpoints on the geodesic frame."),
    "legacy": ("Raw Wedge Dome", "Visit the earlier simulator",
               "Choose the older single-file Raw Wedge Simulator in the launchers folder to see the earlier tools.", "wedge", "run"),
    "composer": ("Dome Composer", "Furnish a room",
                 "Choose which dome to furnish, then start with a furnished room or an empty floor."),
    "park": ("Dome Park", "Zoom out to the site",
             "Choose domes for a park of different buildings. Select a pad in the park to explore its costs.", "park", "domes"),
    "seeds": ("Dome Park", "Compare uses for a single frame",
              "Switch Domes to seeds to compare different uses of the wedge frame.", "park", "seeds"),
    "simple": ("Assembly Line (Simple)", "Follow production",
               "Use the simple line to follow the build from station to station."),
    "factory": ("Assembly Line", "Connect production to cost",
                "Choose the full line for a bill of materials, throughput and financial estimates alongside the build."),
    "masterclass": ("Masterclass", "Watch a geometry lesson",
                    "Choose a Lesson and leave Action on run to explore the live teaching world.", "lesson", "2v"),
    "cabin": ("Masterclass", "Explore the teaching scene",
              "The Cabin World pilot uses a builder, timber and a solved dome to explain the work in context."),
    "director": ("sketch-gpt", "Plan a camera move",
                 "Open the cinematic director to inspect how camera position and dialogue change along the timeline."),
    "scout": ("sketch-gpt", "Scout the scene",
              "In the cinematic director, choose Open live GPU scout to explore camera positions."),
    "presenter": ("Presenter Studio", "Start with an example",
                  "Pick airflow under Built-in demo to start with a working scene. Leave the other sources empty.", "demo", "airflow"),
    "voice": ("Local Voice Studio", "Prepare a line of narration",
              "Enter a transcript in Presentation Voice. Use the preview controls to check a take before using it."),
    "narrator": ("My Voice", "Set up a personal narrator",
                 "Add your own recordings here. Confirm permission before building a local voice profile."),
    "beats": ("Beat Studio", "Arrange chapters",
              "Choose the film library, then launch Beat Studio to place beats in order and build the cut."),
    "review": ("Video Review", "Leave notes on a cut",
               "Open a video and press N at the moment you want to change. Generate handoff collects the notes."),
    "queue": ("Re-render Queue", "Track a revision",
              "Select a film to read its status and details. The queue keeps the revision separate from the original."),
    "wedge-book": ("Wedge Method Book", "Check the manuscript",
                   "Select check_all to see what the book checks cover before making the print edition.", "book", "check_all"),
    "book": ("Book: 40 Hour Cabin", "Work on a chapter",
             "Select studio to open the editor. Use the chapter field below to choose a starting point."),
    "research": ("Research & Keywords", "Plan the next topic",
                 "Select report to rank the topics already researched. The next field sets how many to plan.", "stage", "report"),
    "agent": ("Project Agent", "Follow the authoring guide",
              "Use the manual guide to find the script, scene and registration files for a lesson."),
    "source": ("Flatten Utility", "Find the source code",
               "Choose an output file here to collect the project source with a table of contents."),
    "library": ("Library & Books", "Find the finished work",
                "Open the library and filter by name to find plans, books and both orientations of a film."),
}

DRAWING = (
    ("living", "Look inside the shell", "Drag to orbit the cutaway. Use Construction layer to see how the same room goes together."),
    ("foundation", "Read the platform", "Select foundation to see the supporting timbers before the deck hides them."),
    ("dome_jig", "Inspect the fixture", "Choose dome_jig to see the layout used to position panel members."),
    ("frame", "See the assembled frame", "Switch to frame to see how the panels meet above the deck."),
    ("pick", "Identify a member", "Click a timber in the drawing to see its piece ID and principal extents on the left."),
    ("cut", "Try a reversible edit", "Cut selected at midpoint splits this member in the working model. The baseline shop sheets stay unchanged."),
    ("undo", "Restore the member", "Choose Undo to reverse the cut and return to the original frame."),
    ("shell", "Try a finish", "Choose shell and change Material study to compare the enclosure against the frame."),
    ("plan", "Check the furniture layout", "Return to living and press Plan to see how the furniture fits the curved perimeter."),
)

DIRECTOR = (
    ("timeline", "Read a shot", "Select a shot to see its lens, movement and dialogue in the inspector beside the preview."),
    ("play", "Preview the move", "Press Play to follow the camera. The green and orange curves show speed and turning rate."),
    ("phone", "Check the phone framing", "Pause and switch the format to portrait to inspect what fits in the narrower frame."),
)


def itinerary(chapters=()):
    from .sketch import STEPS
    from .worlds import WORLDS

    apps = {"sketch": STEPS, "drawing": DRAWING, "director": DIRECTOR, **WORLDS}
    missing = set(apps) - PAGES.keys()
    if missing:
        raise ValueError(f"Missing launcher instructions for {sorted(missing)}")
    selected = list(chapters) or list(PAGES)
    if selected == ["launcher"]:
        return [Cue(k, "launcher", *v) for k, v in PAGES.items()]
    cues = []
    for chapter in selected:
        cues.append(Cue(chapter, "launcher", *PAGES[chapter]))
        cues.extend(Cue(chapter, chapter, *step) for step in apps.get(chapter, ()))
        if chapter == "raw":
            cues.append(Cue(chapter, "launcher", "Raw Wedge Dome", "Locate the fabrication package",
                            "Switch Action to fabrication for the cuts, seam schedule and panel drawings. Here we only preview the choice.",
                            "wedge", "fabrication"))
    return cues
