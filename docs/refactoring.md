# Refactoring list: fixing the project as it is

The same twelve problems as §21 of `docs/project-overview-spec.md`, rewritten as work on
**this** codebase. Nothing here changes a shipped film, a published number or a
deliverable. Every step keeps the current tests and validators passing. Work the items
in order of priority. Each item is its own branch and pull request.

Status: `open` | `in progress` | `done`. Created 2026-12-22.

---

## R1. Put the working folder under git, connected to GitHub (priority: urgent)

**Status:** in progress. Steps 1–3 were done on 2026-12-22. The folder is on `main`,
tracking `origin/main`, and the 7,766 missing files are restored. No existing file was
changed: all 261 local files were checked against the backup at
`Desktop\DomeSim-local-backup-2026-12-22`. The local work went up in PR
[dkzeanah/DomeSimulator#14](https://github.com/dkzeanah/DomeSimulator/pull/14). The 21
local outputs whose numbers clashed with main's (0611, 0612, 0613–0631) were renumbered to
0640–0660 in their original order. The moves are recorded in
`deliverables/_moves/2026-12-22-renumbered.tsv`, so step 8 is done. Still open: retire the
clone (step 7).

**Problem.** `C:\Users\Don\Desktop\DomeSim` has no `.git`. The real repository is the
clone at `C:\Users\Don\Desktop\DomeSimulator` (origin
`https://github.com/dkzeanah/DomeSimulator`). Work happens in both places, so the two
copies drift apart.

**Measured 2026-12-22** (this folder against `origin/main` at `e5adc0f`, read-only):
- **7,766 tracked files missing** here: deliverables 4,791, two_trees_codex 796, books
  656, exports 572, website 441, tmp 165, domology 137, voice1 127, assets 45, other 32.
- **51 files differ.**
  - About 40 are **newer here** (Dec 9–20). These are uncommitted work: the website's
    owner apps, mail, routes and layout; world3d cover and edits; the book layout; the
    regenerated index and RENDER_COMMANDS.
  - About 10 are **older here** than main: the book chapters, `meta.ts`, `Episodes.tsx`,
    `styles.css`, `Book.tsx`, `Portal.tsx`, `session.tsx` and `export_facts.py`. Main has
    the newer versions.
- **210 untracked files** here, about 60 of them real work: `cloud_studio/`,
  `website/cloud-studio/`, the new `functions/_lib/*` route modules, migrations 0017 and
  0018, the new admin pages, `world3d/cover*.py`, `dome_cover/cap_cover.py`, these docs.
  `.mcp.json` and `Start-Atlas-Control.cmd` hold machine paths and stay uncommitted.
  `website/inbox/private/` must be checked and gitignored before anything is added.
- The clone has its own uncommitted changes: `website/youtube.json`,
  `wedge_method_book_app/the_wedge_method.wedgebook.json` and
  `deliverables/0629-.../`.

**Fix.**
1. `git init` in this folder, add `origin`, fetch.
2. `git reset --mixed origin/main`. This points the index at main and leaves every file
   on disk exactly as it is.
3. Restore only the files that are **missing** (`git ls-files -d`), from main. This only
   creates files and overwrites nothing.
4. For the ~10 files that are older here, take main's version, after a diff shows the
   local copy has nothing main lacks.
5. For files changed in both places, merge by hand.
6. Commit the remaining local work on a branch (`sync/domesim-folder`) in reviewable
   commits (website owner apps; world3d cover; books; docs), with private folders and
   machine-path files gitignored first. Push and open a PR.
7. Commit or move the clone's own uncommitted changes. Then retire the clone, or keep it
   as a read-only mirror, and update `CLAUDE.md`, the charter's `clone` rule,
   RENDER_COMMANDS' header and the environment memory so renders happen here.
8. Resolve the deliverables numbering clash (`0611`) before the first render here.

**Done when:** `git status` here is clean on `main`, matches GitHub, and the clone is no
longer needed for renders or commits.

---

## R2. Move rendered media out of git (priority: high)

**Problem.** The index is built from what is on disk. A clone without the videos rebuilds
`deliverables/INDEX.md` with wrong totals, which `medialib.write_index()` now works around
by keeping recorded rows.

**Fix.** Add `deliverables/manifest.json` (path, sha256, bytes, created, the command that
made it). `film make` and every exporter append to it. `medialib` numbers and indexes from
the manifest. Upload the binaries to R2 by hash. Keep small files (release copy,
captions) in git.

**Done when:** a fresh clone with no media rebuilds the exact committed index.

---

## R3. One geodesic core (priority: high)

**Problem.** At least five generators: `two_v_demo/geometry.py`,
`geodesic_raw_wedge_dome_dihedral.build_2v_hemisphere`, `seed_model.seed_geometry`, the
panel dome in `sketch_claude/model.py`, and `sketch_claude/metal.truncation`.

**Fix.** Create `geodesic/` (class-I subdivision at any frequency, truncation, edge/face
classes, dihedrals). First write tests asserting that each existing generator's output
(vertices, class counts, factors) equals the new core's. Then switch each one to call the
core, one per PR.

**Done when:** a grep finds one icosahedron constructor, and every validator still passes
with identical numbers.

---

## R4. Split the 6,100-line solver (priority: high)

**Problem.** `geodesic_raw_wedge_dome_dihedral.py` mixes the solver, fabrication exports,
HUDs and a pygame app. `raw_wedge_bridge.py` loads it by file path.

**Fix.** Move it into `wedge/` (config, topology, physical model, validation),
`fabrication/` (exports, jigs, meshes) and `apps/raw_wedge_viewer/` (GL app, HUDs). Leave
the old file as a thin shim that re-exports, so launch tickets and the bridge keep
working. Then point the bridge at the package.

**Done when:** `--validate` and `--fabrication` give byte-identical output, and the bridge
uses a normal import.

---

## R5. One unit system inside (priority: medium)

**Problem.** The solver works in inches, Dome Sketch in metres, and other modules in feet.

**Fix.** Make new code SI-only. Move existing modules over as they are touched, with
converters at the boundary. Extend `kinds` unit tokens to the books and films, so no
module formats a unit by hand.

---

## R6. Retire the moderngl film engine (priority: medium)

**Problem.** Two engines must stay in step: about 650 GL scene painters and the web
stages.

**Fix.** The charter already sends new films to the web engine. Use the re-render queue
to port the remaining films. Once a film's web version is approved, mark its GL painters
deprecated. Remove the GL film path when the queue is empty. Keep the interactive
viewers.

---

## R7. Register a film in one place (priority: medium)

**Problem.** A film is entered in `lesson_registry.py`, `deliverables.py`,
`render_presets.py`, `release.HASHTAG_BANK` and `teasers.SPECS`.

**Fix.** Add a `@film(...)` declaration in each lesson module and derive the five tables
from it. Keep the old tables as generated views until nothing reads them. Make
`Chapter`/`Lesson` `kw_only=True` after converting the three lessons that construct
`Chapter` positionally.

---

## R8. pytest, CI and golden stills (priority: medium)

**Fix.** Wrap every `validate_*`/`selftest` in pytest (one file per module, calling the
existing functions). Add a GitHub Actions workflow that runs pytest, `film_charter check`
for every web film, `render_commands --check`, `npm run facts:check`, typecheck and build.
Add golden stills for a few chapters of each web film.

---

## R9. Typed HTTP interfaces (priority: low)

**Problem.** `sketch_claude/server.py` routes with `if u.path == ...` chains, and the site's
TS types are written by hand.

**Fix.** Move the server to Starlette with pydantic models, export JSON Schema, and
generate TS types for `website/` and `sketch_claude/static/`.

---

## R10. CLI first, launcher second (priority: low)

**Fix.** Give every launcher tool an argparse CLI that builds the same ticket. The
launcher keeps working unchanged, and tools become scriptable and testable.

---

## R11. A dependable voice (priority: medium)

**Problem.** Edge TTS refuses in long bursts. `voice_fill.prefill` waits it out.

**Fix.** Put TTS behind a provider interface with the current cache keys. Add a stable
primary (a paid API or a local model) and keep Edge as a fallback. Leave the house voice
unchanged unless the owner picks another.

---

## R12. Trim the website (priority: low, owner's decision)

**Problem.** About 60 tables in one Pages app: shop, mail system, analytics, game, book
studio, agents and owner apps.

**Fix.** Split the game, book studio and owner apps into their own deployables. Consider
an external service for mail and analytics. This changes what runs in production, so
each split needs the owner's sign-off.

---

## R13. Clean the repository root (priority: low)

**Fix.** Move scratch files (`_p2.txt`, `_p3.txt`, `_p4.txt`, `_park.txt`,
`_park_dump.py`, `_partials.txt`, `_band_table_run.txt`, `_ledger_round4.py`,
`pack_debug.png`) and duplicates (`geodesic_raw_wedge_dome_single (1).py`,
`geodesic_2v_multiview (1).py`, `download.svg`, `download (1).svg`) to a gitignored
`scratch/`, after checking nothing imports them. Add a `pyproject.toml`.

---

## R14. Rules become checks (priority: low)

**Fix.** For each charter rule marked `manual`, either write a check or record why it can
only be judged by eye. Shorten `CLAUDE.md` so it points at the checks instead of
restating them.

---

# Polish: professional open-source standard

Work that makes the repository easy to trust, install and use for someone arriving from
GitHub. Items P1–P9, P11–P13 and P16 were done in the first polish pull request (2026-12-22).

| # | Item | Status |
|---|---|---|
| P1 | **License.** `LICENSE` is PolyForm Noncommercial 1.0.0: free for personal, research, teaching and nonprofit use; commercial use needs a separate license | done |
| P2 | **README.** Rewritten to ~150 lines: what it is, images from the real 3-D world, quick start, common tasks, layout, principles, docs. The previous 1,800-line README is now `docs/user-guide.md` with its links fixed | done |
| P3 | **Docs index.** `docs/README.md` lists every guide by task | done |
| P4 | **Dependencies.** `requirements.txt` (with versions known to work), `.python-version`; `SETUP.md` updated to use them | done |
| P5 | **Tests and CI.** `tests/test_validators.py` runs every module's own validator under pytest (19 checks); `.github/workflows/checks.yml` runs the fast ones on every push and PR. Found and fixed a real failure: `render_presets` refused the `seam` and `rings` films (seam had no preset; web-engine films need none) | done |
| P6 | **Contributor files.** `CONTRIBUTING.md`, `SECURITY.md`, issue forms, PR template, `.editorconfig` | done |
| P7 | **Root tidy.** Personal launch and AutoHotkey scripts moved to `tools/personal/` (paths fixed); scratch files, a stale backup and stray downloads untracked into a gitignored `scratch/`; `geodesic_2v_multiview (1).py` renamed (its launcher updated); the second single-file solver variant moved to `archive/` | done |
| P8 | **Private data.** The owner's voice recordings (`my-voice/`, `voice1/`, 135 files) are no longer tracked and are gitignored. They remain on disk, and in old commits until a history purge | done |
| P9 | **GitHub page.** Description, website link and twelve topics set on 2026-12-22. The social preview is `assets/images/readme/every-dome-style-social-preview.jpg`, all twelve Dome Creator designs (one of every style) from the All Domes film, rendered by `py -3.12 tools/social_preview.py`; GitHub only accepts it through Settings → General → Social preview | done |
| P10 | **Purge voice data from history** with `git filter-repo`, then force-push. Rewrites every commit hash; coordinate with open PRs and other clones | open: owner's decision |
| P11 | **Untrack `tmp/`.** 165 files (59 MB) of render logs, review stills and draft PDFs left git; `tmp/` is ignored. The code only writes there | done |
| P12 | **Source texts at the root** moved to `docs/sources/` with an index: the five notes, the presentation and both concept inventories. `two_v_band_table.md` stays, because its script writes it beside itself | done |
| P13 | **Per-tool READMEs** for `sketch_claude/`, `world3d/`, `infill/`, `wedge_zome/`, `wedge_builder/` and `website/` (`two_v_demo/`, `local_voice_studio/` and `project_agent/` already had one) | done |
| P14 | **Cross-platform.** CI runs on Ubuntu and Windows; the book builder runs the solver with `sys.executable`. Still open: the launcher `.bat` files and docs say `py -3.12`, which is Windows-only; a macOS run has not been tried | partly done |
| P15 | **A small public API.** `import domesim` with `geodesic`, `wedge`, `costing`, `export` entry points, so others can use the solvers as a library (see R3, R4) | open |
| P16 | **Gallery.** `docs/gallery.md`: renders from the 3-D world, the zome world and the All Domes film, each with the command that makes it | done |
