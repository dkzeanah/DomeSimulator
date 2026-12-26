"""Play the complete guided tour, or select one or more chapters."""
from __future__ import annotations

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from .plan import PAGES, itinerary

ROOT = Path(__file__).resolve().parents[1]


def write_workflow():
    """A portable Fan UI entry point. The inner cue workflow is built at run time."""
    from two_v_demo.deliverables import next_version_path

    bat = ROOT / "launchers" / "03 DomeSim Guided Tour.bat"
    command = str(bat).replace("%", "%25").replace("=", "%3D")
    rows = [
        "[WORKFLOW]", "format=2", "name=DomeSim Guided Tour", "speed=1.0", "hotkey=", "hotstring=",
        "", "[STEPS]", f'1|Run Program||"{command}"|1|||',
        "2|Wait for Window||title%3DDomeSim Guided Tour ahk_exe python.exe; timeout%3D90000|1|||",
        "3|Wait Window Closed||title%3DDomeSim Guided Tour ahk_exe python.exe; timeout%3D3600000|1|||",
        "", "[END]", "",
    ]
    folder = ROOT / "tmp" / "showcase"
    folder.mkdir(parents=True, exist_ok=True)
    path = next_version_path(folder / "DomeSim Guided Tour.maw")
    with path.open("x", encoding="utf-8-sig", newline="\r\n") as f:
        f.write("\n".join(rows))
    print(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chapter", choices=["launcher", *PAGES], action="append",
                        help="Repeat to combine chapters. Use launcher on its own for the sidebar tour.")
    parser.add_argument("--manual", action="store_true", help="Wait for Next after each cue.")
    parser.add_argument("--seconds", type=float, help="Override the reading time per cue (0 for rehearsal).")
    parser.add_argument("--list", action="store_true", help="List chapters without opening a window.")
    parser.add_argument("--maw", action="store_true", help="Create a Fan workflow for this checkout.")
    parser.add_argument("--guide", action="store_true", help="File a new offline guide in the library.")
    args = parser.parse_args()
    if args.maw:
        write_workflow()
        return 0
    if args.guide:
        from .guide import publish
        publish()
        return 0
    if args.seconds is not None and not 0 <= args.seconds <= 3600:
        parser.error("seconds must be between 0 and 3600")
    if args.chapter and "launcher" in args.chapter and len(args.chapter) > 1:
        parser.error("launcher is a standalone tour")
    cues = itinerary(args.chapter or ())
    if args.list:
        for chapter in dict.fromkeys(c.chapter for c in cues):
            count = sum(c.chapter == chapter for c in cues)
            print(f"{chapter:14} {count:3}   {PAGES[chapter][1]}")
        print(f"{len(cues)} cues")
        return 0

    import launcher
    from .player import Player
    with TemporaryDirectory(prefix="domesim-demo-") as directory:
        player = Player(cues, Path(directory), args.seconds, args.manual)
        launcher.main(tour=player)
        return player.result


if __name__ == "__main__":
    raise SystemExit(main())
