"""One-click video render setups for the launcher.

Every video this project publishes was produced by a specific
combination of lesson, action, resolution, frame rate, voice and
segment choices.  Remembering that combination is exactly the kind of
undocumented knowledge that makes a repository impossible for anybody
else to reproduce -- so it lives here instead, as data.

Pick a preset in the launcher's **Video preset** dropdown and every
field on the tab fills in with the exact setup that produced that file.
Press the launch button and you get the same video.  Nothing to
configure, nothing to remember, nothing to get wrong.

Each preset is a plain dict of launcher field values, so a preset can
never drift away from what the launcher actually sends: the same keys
are read straight into the tab's widgets.

The voice settings deserve a note.  Chapter durations are measured off
synthesized speech, so **voice, rate, pitch and volume are part of the
render, not decoration** -- change one and every chapter boundary after
it moves.  That is why each preset states all four explicitly rather
than leaving them at whatever the tab happened to be showing.
"""

from __future__ import annotations

from render_preset_model import HOUSE_VOICE, RenderPreset, _video
from two_v_demo.cinema_preset import EPISODE_PRESET


def chapter_shots(lesson_key: str) -> str:
    """A shot list with one still in the middle of every chapter.

    A stills pass exists to answer one question -- *is any chapter pointing
    the camera at the wrong thing* -- and a fixed range of seconds cannot
    answer it: add a chapter and the marks slide, and the last chapters fall
    off the end entirely. So the marks are read off the lesson's own written
    durations. Imported lazily because the launcher imports this module long
    before it imports any lesson.
    """
    from two_v_demo.lesson_registry import get_lesson

    marks, clock = [], 0.0
    for chapter in get_lesson(lesson_key).chapters:
        marks.append(int(clock + chapter.duration * 0.5))
        clock += chapter.duration
    return ",".join(str(mark) for mark in marks)


PRESETS: tuple[RenderPreset, ...] = (
    RenderPreset(
        key="custom",
        label="(no preset -- use the fields below)",
        summary="Nothing is filled in for you; set the fields yourself. "
                "Pick any other preset to reproduce a published video "
                "exactly.",
        # Deliberately the harmless action: selecting the placeholder
        # must never arm an export nobody asked for.
        fields={"action": "run"},
    ),

    EPISODE_PRESET,
    _video("domesim_tour", "domesim_tour", "domesim-guided-tour.mp4",
           "Captioned MacroAutomate tour. Use film make domesim_tour.",
           size="1536x864", fps="10", no_narration=True, compose_segments=False),

    # -- the two big ones ---------------------------------------------
    _video("master", "master", "domesim-master-presentation.mp4",
           "THE BIG ONE. Every tool, the whole construction masterclass, "
           "the frankendome, the priced starter home and the factory "
           "case, with 13 math screens deriving every figure on camera. "
           "About 45 minutes; allow a few hours to render."),
    _video("world", "world", "every-dome-in-the-world.mp4",
           "All twelve Dome Creator presets, each rebuilt live from the "
           "simulator's own modules and shown at true relative scale, "
           "with math screens for frequency, framing, price and "
           "efficiency."),
    _video("world_chatgpt", "world_chatgpt",
           "ten-dome-builds-master-20260829-135242-chatgpt.mp4",
           "The accountable master cut: ten real Dome Creator presets "
           "with Dome Forge and Assembly Line context, a per-build "
           "material breakdown, a construction-event labor breakdown, "
           "and a modeled direct-sale price for each."),

    _video("series", "series", "the-vance-network-mini-series.mp4",
           "All six episodes of the dome micro-drama, back to back: six "
           "cold hooks, six cliffhangers, one arc, and a finale that "
           "leaves a thread open. Rendered 1080x1920.",
           size="1080x1920"),

    _video("drama", "drama", "ep-dome-001-high-council.mp4",
           "EP_DOME_001: a 60-second vertical micro-drama in the dome. "
           "Four beats, five archetypes, and a camera the script "
           "directs. Rendered 1080x1920, because the framing is "
           "computed for 9:16.",
           size="1080x1920"),

    _video("wedge", "wedge", "eight-cuts-to-a-house.mp4",
           "Building the dome straight from the tree: raw 45-degree log "
           "sectors as members, bark out and pith in, forty pinwheel "
           "frames with every end square, and gasketed seams instead of "
           "shared struts. Ten math screens derive the tree's board "
           "feet, the honest 2x4 packing, the kerf, the joint and the "
           "22-foot dome two trees size."),

    # -- the explainer -------------------------------------------------
    _video("scratch", "scratch", "dome-from-scratch-geometry-to-pixels.mp4",
           "From nothing to a lit pixel: the twelve points phi places, "
           "the divide that makes the shape geodesic, the two strut "
           "lengths that fall out, and then the whole rendering chain -- "
           "tubes, normals, the vertex buffer, the camera matrices, the "
           "divide by w, the depth buffer, culling and the lighting sum. "
           "18 math screens derive every figure on camera."),

    # -- the teaching lessons -----------------------------------------
    _video("build", "build", "dome-construction-masterclass.mp4",
           "The 46-chapter construction lesson: geometry, cut lists, "
           "jigs, raising, skinning, and the mistakes that stop domes "
           "going up."),
    _video("cuts", "cuts", "hubless-compound-cut.mp4",
           "The single hardest operation in a hubless dome: the compound "
           "cut, on both machines, with the jig between them."),
    _video("hex", "hex", "hex-dome-masterclass.mp4",
           "Hexagonal domes: one strut length, twelve pentagons, and "
           "what raising the frequency costs."),
    _video("zome", "zome", "zome-construction-masterclass.mp4",
           "Zomes: flat parallelogram panels, one strut length, and a "
           "true point on top."),
    _video("line", "line", "assembly-line-energy-masterclass.mp4",
           "What building one dome costs the two people who build it, "
           "limb by limb."),
    _video("franken", "franken", "frankendome-build-v2.mp4",
           "The mixed-stock dome: folded brackets, slack, settling, and "
           "what it actually cost.",
           compose_segments=True),

    _video("look", "look", "dome-house-lookbook.mp4",
           "Two furnished domes, a cast of eight, hair built as strands, "
           "a wardrobe lofted from the body, and the composer refusing "
           "a fitting pod the shell has come down on."),

    # -- the montages and campaign films -------------------------------
    _video("hype6", "hype6", "frankendome-montage-v6.mp4",
           "The Frankendome montage, version six: themed shells, the "
           "four product lines, a faster cadence and a beat under it.",
           voice_rate="+18%", compose_segments=True,
           segments_include="party"),
    _video("kick2", "kick2", "dome-kickstarter-v2.mp4",
           "The campaign film: the brim, the pony wall, running cost, "
           "radiative cooling paint and the ten points.",
           voice_rate="+6%", compose_segments=True,
           segments_include="whoami"),

    # -- quick jobs that are not full exports --------------------------
    RenderPreset(
        key="look_stills",
        label="dome house lookbook -- contact-sheet stills",
        summary="One still from each of the lookbook's eleven chapters, "
                "with no narration and no video encode. The fast way to "
                "check the cast, the wardrobe and the composer shots "
                "before rendering the film.",
        fields={
            "lesson": "look",
            "action": "shots",
            "shots": "8,24,40,57,74,92,106,122,139,156,172",
            "no_narration": True,
        },
    ),

    RenderPreset(
        key="master_stills",
        label="master presentation -- contact-sheet stills",
        summary="Renders one still every two minutes through the master "
                "presentation, with no narration and no video encode. "
                "The fastest way to see what the film looks like "
                "without waiting hours for it.",
        fields={
            "lesson": "master",
            "action": "shots",
            "shots": ",".join(str(second) for second in
                              range(60, 2640, 120)),
        },
    ),
    RenderPreset(
        key="scratch_stills",
        label="from scratch -- one still per chapter",
        summary="A still from roughly each chapter of the from-scratch "
                "explainer, with no narration and no video encode. The "
                "quick way to check every diagram in the film without "
                "waiting for a full render.",
        fields={
            "lesson": "scratch",
            "action": "shots",
            "shots": ",".join(str(second) for second in
                              range(12, 1740, 38)),
        },
    ),
    RenderPreset(
        key="world_stills",
        label="every dome in the world -- stills",
        summary="A still from each chapter of the twelve-design film. "
                "Quick, and it shows every preset dome without a full "
                "render.",
        fields={
            "lesson": "world",
            "action": "shots",
            "shots": ",".join(str(second) for second in
                              range(20, 620, 20)),
        },
    ),
    _video("why", "why", "why-wedges-no-sawmill.mp4",
           "The combined wedge film: the frankendome and V brackets it "
           "grew out of, the mechanism chapters borrowed whole from "
           "`wedge`, and then the case -- two timed cutting sessions "
           "cross-checked against a geometric prediction, a wedge "
           "valued two independent ways, the store-bought overheads "
           "nobody counts, and a structural claim given as a crossover "
           "diameter rather than a verdict. 39 chapters, 16 math "
           "screens, about 21 minutes."),

    RenderPreset(
        key="voice_audition",
        label="audition the house narration voice",
        summary="Generates a short MP3 in the house voice so you can "
                "hear it before committing to a multi-hour render.",
        fields={
            "lesson": "2v",
            "action": "voice_preview",
            "voice_preview": "deliverables/voice-audition.mp3",
        },
    ),
    RenderPreset(
        key="render_all",
        label="rebuild every published video",
        summary="Renders every deliverable in this repository, one at "
                "a time, skipping any that already exist. This is a very "
                "long job -- many hours -- and it is the one that "
                "reproduces the whole published set from a fresh clone.",
        fields={"lesson": "master", "action": "render_all"},
    ),
    _video("harvest", "harvest", "two-trees-all-at-once.mp4",
           "Registered by the project agent repair step: the harvest lesson was in the registry without a deliverable entry."),
    _video("pine_value", "pine_value", "the-20-dollar-pine.mp4",
           "Registered by the project agent repair step: the pine_value lesson was in the registry without a deliverable entry."),
    _video("why_build", "why_build", "why-build-this-way.mp4",
           "Registered by the project agent repair step: the why_build lesson was in the registry without a deliverable entry."),
    _video("pvtwo", "pvtwo", "pvtwo-masterclass.mp4",
           "Generated by the project agent film recipe: The Twenty Dollar Pine, Part Two."),
    _video("all_domes", "all_domes", "all-domes-every-permutation.mp4",
           "ALL DOMES. Every Dome Creator preset drawn by the Creator's own "
           "renderer -- wood grain, glass, mirror tiles, real foundations and "
           "the equipment inside -- one dome assembled step by step in the "
           "tool's own construction order, then a sweep of every menu the "
           "customizer has, eight domes drawn at random, and the arithmetic of "
           "how many buildings that adds up to.",
           compose_segments=True),

    RenderPreset(
        key="all_domes_stills",
        label="all domes -- one still per chapter",
        summary="A still from each chapter of the Dome Creator showcase, with "
                "no narration and no video encode. The quick way to check "
                "every dome, sweep and cut-away before committing to the full "
                "render.",
        fields={
            "lesson": "all_domes",
            "action": "shots",
            "shots": ",".join(str(second) for second in range(8, 600, 14)),
        },
    ),
    _video("seed_pitch", "seed_pitch", "stem-cell-dome-campaign.mp4",
           "THE STEM CELL DOME. The campaign cut: a tiny house you can take "
           "apart. The standard article wears a shower cap -- a soft shell "
           "that stacks quilted hats over a $50 blanket layer -- the hull "
           "is the upgrade, the frame comes out of the buyer's own trees, "
           "the services live in a core that moves to the next dome, a mast "
           "through the column carries a floor bought later, and the whole "
           "thing can hang between two trees. Every dome on screen is the "
           "raw-wedge solver's own building and every figure comes from the "
           "seed model -- including the chapters that argue against the "
           "pitch.",
           compose_segments=True),

    _video("pitch_hero", "pitch_hero", "stem-cell-hero-cut.mp4",
           "THE HERO CUT. A hundred seconds for the top of the Kickstarter "
           "page: your own trees, one waterproof layer over as many warm "
           "ones as you like, twelve thousand dollars with the invoice "
           "shown, and the three kinds of people it needs. Every scene is "
           "the campaign film's own, so the short cut and the long one "
           "cannot show different buildings.",
           compose_segments=False),

    _video("module_build", "module_build",
           "stem-cell-utility-core-build.mp4",
           "BUILD ONE UTILITY CORE. The shop-floor cut: fourteen steps, five "
           "stages, and the two places you do not get a second chance. Every "
           "step, tool, checkpoint and part on screen comes out of "
           "column_build.py's process sheet, so the film cannot show a step "
           "the sheet does not have.",
           compose_segments=False),

    _video("cabin_linseed_oil", "cabin_linseed_oil", "linseed-oil-for-a-dome.mp4",
           "LINSEED OIL FOR A DOME. Interior wood, tools, seam compatibility, "
           "glazing limits, rag safety and computed material/labour allowances."),
    RenderPreset(
        key="cabin_linseed_oil_stills",
        label="linseed oil for a dome -- one still per chapter",
        summary="Inspect every workshop chapter before rendering the linseed-oil film.",
        fields={"lesson": "cabin_linseed_oil", "action": "shots",
                "shots": chapter_shots("cabin_linseed_oil")},
    ),
    _video("cabin_irori", "cabin_irori", "the-irori-under-the-dome.mp4",
           "THE IRORI UNDER THE DOME. A Japanese sunken hearth in the solver's dome: "
           "pothook from the apex, seats, wood moisture, and the carbon-monoxide case "
           "for a hood and flue.",
           compose_segments=True),
    RenderPreset(
        key="cabin_irori_stills",
        label="the irori under the dome -- one still per chapter",
        summary="Inspect every irori chapter before rendering the film.",
        fields={"lesson": "cabin_irori", "action": "shots",
                "shots": chapter_shots("cabin_irori")},
    ),
    _video("cabin_ten_thousand_days", "cabin_ten_thousand_days", "a-thousand-ways-ten-thousand-days.mp4",
           "A THOUSAND WAYS, TEN THOUSAND DAYS. The project's problem statement and its answer: a frame "
           "from two trees, layers added in any order, lifted so the foundation comes last; whether a skinny "
           "first frame is the weak link (it is the joints); and the whole bill against the house.",
           compose_segments=True),
    RenderPreset(
        key="cabin_ten_thousand_days_stills",
        label="a thousand ways, ten thousand days -- one still per chapter",
        summary="Inspect every chapter before rendering the film.",
        fields={"lesson": "cabin_ten_thousand_days", "action": "shots",
                "shots": chapter_shots("cabin_ten_thousand_days")},
    ),
    _video("cabin_wedge_explained", "cabin_wedge_explained", "the-wedge-dome-explained.mp4",
           "THE WEDGE DOME, EXPLAINED. The whole method in the Cabin World, and the "
           "channel in every seam: what fits in it (water, wire), what does not (a "
           "round duct), the key as a spacer and what that costs, printed half-keys, "
           "and where the channels meet. Every figure from channel_facts."),

    _video("seam", "seam", "the-seam-does-four-jobs.mp4",
           "THE SEAM DOES FOUR JOBS. What one wedge seam does at once: holds the panels "
           "true, carries the load, keeps the weather out and leaves a channel for services."),

    _video("cabin_seam_climate", "cabin_seam_climate", "which-way-the-seam-breathes.mp4",
           "WHICH WAY THE SEAM BREATHES. The seam channel as the dome's climate "
           "system, in the Cabin World: dew points, a Peltier on each skin, seven "
           "modes and the controller that picks one, the rings that drain and the "
           "one that cannot, and where the desiccant belongs. Every figure from "
           "seam_climate."),

    RenderPreset(
        key="cabin_seam_climate_stills",
        label="which way the seam breathes -- one still per chapter",
        summary="A still from each chapter of the seam climate film, with no "
                "narration and no video encode.",
        fields={
            "lesson": "cabin_seam_climate",
            "action": "shots",
            "shots": chapter_shots("cabin_seam_climate"),
        },
    ),

    _video("cabin_cell_wall", "cabin_cell_wall", "the-cell-wall.mp4",
           "THE CELL WALL. The dome's skin as layers, each one piece with its "
           "channels built in, cut away with every layer running at once: ported "
           "hose-gaskets that jumper into a network of locals, the global channel "
           "in the seams, rings, one bus addressing every cell, a T-shirt quilt of "
           "forty cells, a wildfire worked through, and the uses counted -- with "
           "the numbers that argue back. Every figure from cell_wall."),

    RenderPreset(
        key="cabin_cell_wall_stills",
        label="the cell wall -- one still per chapter",
        summary="A still from each chapter of the cell wall film, with no "
                "narration and no video encode.",
        fields={
            "lesson": "cabin_cell_wall",
            "action": "shots",
            "shots": chapter_shots("cabin_cell_wall"),
        },
    ),

    _video("cabin_sky_web", "cabin_sky_web", "the-sky-web.mp4",
           "THE SKY WEB. The dome built in the air, with the trees: an X of wire "
           "rope, a spiral, a 12 V winch, a harness that hangs each triangle flat, "
           "three pigtails, forty triangles floating, lashed, gathered to the apex "
           "for one central lift, a silicone-cotton skin, guys to the next trees "
           "-- with the owner's weighed struts and the numbers that argue back. "
           "Every figure from sky_web."),

    _video("cabin_every_piece", "cabin_every_piece", "every-piece-numbered.mp4",
           "EVERY PIECE, NUMBERED. The Triangle Infill calculator's work: one "
           "triangle filled with seventeen wedges, every piece numbered and cut "
           "on the mitre saw with its offcut, ten ways to fill it, then the "
           "floor under the dome from five 20 ft half trunks -- a star, "
           "joists, every span and pier checked, seven patterns and five "
           "materials compared. Includes the core stock ledger, conditional "
           "pair-coverage range, raw-trunk reserve and pentagon stock identities. "
           "Every figure from infill.facts and infill.methodology."),

    _video("cabin_styles", "cabin_styles", "the-40-hour-cabin-styled.mp4",
           "THE 40 HOUR CABIN, STYLED TWELVE WAYS. The book's own dome built in "
           "the Dome Creator at its own size, bare and then dressed in the "
           "finishes of each of the Creator's twelve designs, each priced, "
           "weighed and timed by the Creator's model. Every figure from "
           "cabin_styles."),

    RenderPreset(
        key="cabin_styles_stills",
        label="the cabin styled -- one still per chapter",
        summary="A still from each chapter of the styled-cabin film, with no "
                "narration and no video encode.",
        fields={
            "lesson": "cabin_styles",
            "action": "shots",
            "shots": chapter_shots("cabin_styles"),
        },
    ),

    _video("cabin_wedge_beyond", "cabin_wedge_beyond", "beyond-the-dome-building-with-wedges.mp4",
           "BEYOND THE DOME: BUILDING WITH WEDGES. Square on demand from two "
           "wedges, quarters for posts, finer splits for boards, shims, the skew "
           "as a roof pitch, the octagon, joints, the seam channel, the mill "
           "comparison -- and a zome framed from the dome's own wedges, one bevel "
           "for every cut. Every figure from square_book and wedge_zome.",
           compose_segments=True),

    _video("cabin_wedge_grammar", "cabin_wedge_grammar", "the-wedge-as-a-structural-member.mp4",
           "THE WEDGE AS A STRUCTURAL MEMBER. The film of Part 16: why a two-frequency "
           "dome is the wedge's natural home, then the split sector as a general member "
           "-- the equal-area blade (strong-axis I up, weak-axis down), the connection "
           "law (loose vs glued, n-squared), the reversed-taper dyad, the separated-chord "
           "beam, hollow column and box, which split suits which job, and the honest "
           "closer: a second moment is not a load. Every figure from two_v_demo.wedge_grammar.",
           compose_segments=True),

    _video("cabin_triangle_fill", "cabin_triangle_fill", "closing-the-triangle.mp4",
           "CLOSING THE TRIANGLE. Pairs of wedges, points in, nested to bowtie, filling a "
           "true-size dome triangle course by course; every pair laid, not estimated.",
           compose_segments=True),

    RenderPreset(
        key="cabin_triangle_fill_stills",
        label="closing-the-triangle stills",
        summary="One still per chapter of Closing the Triangle, to look at before the render.",
        fields={"lesson": "cabin_triangle_fill", "action": "shots",
                "shots": chapter_shots("cabin_triangle_fill"), "no_narration": True},
    ),

    _video("cabin_promo", "cabin_promo", "the-house-that-was-a-tree.mp4",
           "THE HOUSE THAT WAS A TREE. The promo: the whole case in ninety seconds, phone first. "
           "Every figure computed; carries its own close, so no spliced outro."),

    RenderPreset(
        key="cabin_promo_stills",
        label="the-house-that-was-a-tree stills",
        summary="One still per chapter of the promo, to look at before the render.",
        fields={"lesson": "cabin_promo", "action": "shots", "shots": chapter_shots("cabin_promo"),
                "no_narration": True},
    ),

    _video("cabin_staple", "cabin_staple", "the-staple-house.mp4",
           "THE STAPLE HOUSE. The dome as housing's staple -- cheap, fast, known, "
           "the same every time -- and the papercuts it leaves out, counted on both "
           "bills, with the caveat kept. Every figure from staple_facts.",
           compose_segments=True),

    RenderPreset(
        key="cabin_staple_stills",
        label="the-staple-house stills",
        summary="One still per chapter of The Staple House, to look at before the render.",
        fields={
            "lesson": "cabin_staple",
            "action": "shots",
            "shots": chapter_shots("cabin_staple"),
            "no_narration": True,
        },
    ),

    RenderPreset(
        key="cabin_wedge_beyond_stills",
        label="beyond the dome -- one still per chapter",
        summary="A still from each chapter of the wedge-building film, with no "
                "narration and no video encode.",
        fields={
            "lesson": "cabin_wedge_beyond",
            "action": "shots",
            "shots": chapter_shots("cabin_wedge_beyond"),
        },
    ),

    RenderPreset(
        key="cabin_wedge_grammar_stills",
        label="the wedge as a structural member -- one still per chapter",
        summary="A still from each chapter of the Part 16 film, with no "
                "narration and no video encode.",
        fields={
            "lesson": "cabin_wedge_grammar",
            "action": "shots",
            "shots": chapter_shots("cabin_wedge_grammar"),
            "no_narration": True,
        },
    ),

    RenderPreset(
        key="cabin_every_piece_stills",
        label="every piece, numbered -- one still per chapter",
        summary="A still from each chapter of the triangle-infill and floor-base "
                "film, with no narration and no video encode.",
        fields={
            "lesson": "cabin_every_piece",
            "action": "shots",
            "shots": chapter_shots("cabin_every_piece"),
        },
    ),

    RenderPreset(
        key="cabin_sky_web_stills",
        label="the sky web -- one still per chapter",
        summary="A still from each chapter of the sky web film, with no "
                "narration and no video encode.",
        fields={
            "lesson": "cabin_sky_web",
            "action": "shots",
            "shots": chapter_shots("cabin_sky_web"),
        },
    ),

    RenderPreset(
        key="cabin_wedge_explained_stills",
        label="wedge dome explained -- one still per chapter",
        summary="A still from each chapter of the Cabin World explanation, with no "
                "narration and no video encode.",
        fields={
            "lesson": "cabin_wedge_explained",
            "action": "shots",
            "shots": chapter_shots("cabin_wedge_explained"),
        },
    ),

    RenderPreset(
        key="module_build_stills",
        label="utility core build -- one still per chapter",
        summary="A still from each chapter of the core build, with no "
                "narration and no video encode.",
        fields={
            "lesson": "module_build",
            "action": "shots",
            "shots": chapter_shots("module_build"),
        },
    ),

    RenderPreset(
        key="seed_pitch_stills",
        label="stem cell dome -- one still per chapter",
        summary="A still from each chapter of the campaign cut, with no "
                "narration and no video encode. The quick way to look at "
                "every dome, core, pad and worksheet before committing to "
                "the full render.",
        fields={
            "lesson": "seed_pitch",
            "action": "shots",
            "shots": chapter_shots("seed_pitch"),
        },
    ),

    _video("smart_dome", "smart_dome", "the-programmable-dome.mp4",
           "The Programmable Dome. A CAN bus for the panels, a map of the floor "
           "and a workshop vision experiment. Web engine, film make smart_dome.",
           compose_segments=True),

    _video("dome_park", "dome_park", "dome-park-bring-your-own-home.mp4",
           "DOME PARK. The Kickstarter cut: an RV park for houses. A host "
           "builds a serviced pad, a dome owner brings the home and plugs in. "
           "Every pad and dome is drawn by the Dome Creator's own renderer, "
           "every figure comes from the park model -- including the ones that "
           "argue against the idea, which are on camera with the rest.",
           compose_segments=True),

    RenderPreset(
        key="dome_park_stills",
        label="dome park -- one still per chapter",
        summary="A still from each chapter of the dome park pitch, with no "
                "narration and no video encode. The quick way to check every "
                "pad, landing, sweep and worksheet before committing to the "
                "full render.",
        fields={
            "lesson": "dome_park",
            "action": "shots",
            "shots": ",".join(str(second) for second in range(8, 580, 22)),
        },
    ),

    # Bring Your Own Dome has its own staged renderer as well
    # (render_bring_your_own_dome.py: audio, render and mux as separate,
    # resumable steps, with recorded takes allowed). This preset is the
    # one-click path through the launcher. Segments stay off: the lesson
    # carries its own contact outro, and splicing the shared one as well
    # would end the film twice.
    _video("byod", "byod", "bring-your-own-dome.mp4",
           "BRING YOUR OWN DOME. The revised pitch: the animated iris pad, "
           "central services, movable partitions, wedge channels, staged "
           "growth and a starter-first budget, with the personal story and "
           "the proposed rewards. Ends on its own contact outro.",
           compose_segments=False),

    _video("byod_deepseek", "byod_deepseek", "attempt-v1-deepseek.mp4",
           "BRING YOUR OWN DOME cut to the author's marked-up transcript: the "
           "assumptions lecture, the foundation-share section and the R-value "
           "payback figure are out, a pad built step by step and the pad "
           "catalogue are in, and the iris was redrawn as a mechanism rather "
           "than a disc. Carries its own contact outro.",
           compose_segments=False),

    _video("byod_snarky", "byod_snarky", "attempt-v1-byod_snarky.mp4",
           "BRING YOUR OWN DOME in the social register: handheld camera that "
           "leans in when the character speaks, a little faster, vignetted, "
           "and the pink cyber jelly on thirteen cues wearing the tone of each "
           "passage. Same script and same numbers as the deepseek cut.",
           compose_segments=False),

    _video("byod_polished", "byod_polished", "attempt-v1-byod_polished.mp4",
           "BRING YOUR OWN DOME as a considered presentation: the camera "
           "drifts in slowly, the pace is generous, nothing is laid over the "
           "frame and no character appears. The control for the snarky cut.",
           compose_segments=False),

    RenderPreset(
        key="byod_stills",
        label="bring your own dome -- one still per chapter",
        summary="A still from each chapter of Bring Your Own Dome, with no "
                "narration and no video encode. The quick way to look at "
                "every iris, room layout and title card before committing to "
                "the full render.",
        fields={
            "lesson": "byod",
            "action": "shots",
            "shots": ",".join(str(second) for second in range(8, 587, 15)),
        },
    ),
)


def _cabin_presets() -> tuple[RenderPreset, ...]:
    """One narrated export per Cabin World re-render, from the deliverables list."""
    from two_v_demo.deliverables import DELIVERABLES

    covered = {preset.fields.get("lesson") for preset in PRESETS}
    return tuple(
        _video(item.lesson, item.lesson, item.filename,
               f"CABIN WORLD RE-RENDER. {item.note}")
        for item in DELIVERABLES
        if item.lesson.startswith(("cabin_", "concept_")) and item.lesson not in covered)


PRESETS = PRESETS + _cabin_presets()


PRESET_BY_KEY = {preset.key: preset for preset in PRESETS}
PRESET_LABELS = [preset.label for preset in PRESETS]
PRESET_BY_LABEL = {preset.label: preset for preset in PRESETS}


def preset_menu() -> str:
    """A plain-text listing, for the log pane and the docs."""
    lines = [f"{len(PRESETS)} video render presets:"]
    for preset in PRESETS:
        lines.append(f"  {preset.key:<16} {preset.label}")
        lines.append(f"                   {preset.summary}")
    return "\n".join(lines)


def validate_render_presets() -> None:
    """Every preset must name a real lesson and a real action."""
    from two_v_demo.lesson_registry import LESSONS

    actions = {
        "run", "selftest", "report", "shots", "export_video",
        "voice_preview", "list_voices", "narration_only", "script",
        "build_packet", "list_lessons", "list_deliverables",
        "list_segments", "soundboard", "render_all",
    }

    keys = [preset.key for preset in PRESETS]
    assert len(set(keys)) == len(keys), "a preset key is repeated"
    labels = [preset.label for preset in PRESETS]
    assert len(set(labels)) == len(labels), "a preset label is repeated"

    for preset in PRESETS:
        applied = preset.applied()
        assert applied["lesson"] in LESSONS, (preset.key, applied["lesson"])
        assert applied["action"] in actions, (preset.key, applied["action"])
        assert preset.summary and len(preset.summary) > 30, preset.key
        # An export must say where the file goes, or it silently lands
        # somewhere nobody looks.
        if applied["action"] == "export_video":
            assert applied["export_video"], preset.key
        if applied["action"] == "shots":
            assert applied["shots"], preset.key

    # Every deliverable this repository publishes should be reachable as
    # a one-click preset, or the promise of "no setup" is only partly
    # true. The archival montages that predate segments are exempt.
    from two_v_demo.deliverables import DELIVERABLES

    covered = {preset.applied()["lesson"] for preset in PRESETS}
    archival = {"hype", "hype2", "hype3", "hype4", "hype5", "kick"}
    # A web-engine film (Lesson.engine == "web") is made by `py -3.12 -m film make <key>`,
    # not by a launcher preset, so it needs none.
    web = {key for key, lesson in LESSONS.items() if getattr(lesson, "engine", "any") == "web"}
    missing = {item.lesson for item in DELIVERABLES} - covered - archival - web
    assert not missing, f"deliverables with no render preset: {sorted(missing)}"
