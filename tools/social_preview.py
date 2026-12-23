"""Render the repository's GitHub social preview (1280x640).

The picture is the opening of the All Domes film (``two_v_demo/lesson_all_domes.py``): all
twelve designs the Dome Creator ships, one of every style -- timber, glass, split log, whole
trunk, grow dome, hex cell, steel arc, rebar, concrete, both mirror domes and the treehouse --
at true relative size, drawn with the Dome Creator's own meshes and shader. It is drawn bare
(no captions) from a camera a little higher and closer than the film's, at twice the size, then
scaled down.

    py -3.12 tools/social_preview.py [out.jpg]

Upload the result on GitHub: Settings -> General -> Social preview.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

CHAPTER = "All domes"            # the lineup of every shipped design
AT = 15.0 / 16.0                 # of the way through it: every design fully built
CAMERA = (90.0, 30.0, 73.0)      # yaw, pitch (degrees), distance: all twelve, edge to edge
SIZE = (1280, 640)
SCALE = 2


def chapter_time(lesson, title: str, at: float) -> float:
    start = 0.0
    for chapter in lesson.chapters:
        if chapter.title == title:
            return start + chapter.duration * at
        start += chapter.duration
    raise KeyError(title)


def render(out: Path) -> Path:
    from PIL import Image
    from two_v_demo import app as film
    from two_v_demo.deliverables import next_version_path
    from two_v_demo.lesson_all_domes import ALL_DOMES_LESSON

    # The film frames the lineup for a talking chapter with room for captions; a preview has
    # none, so this run (and only this process) uses a tighter camera.
    def reset_camera(self) -> None:
        self.camera_yaw, self.camera_pitch, self.camera_distance = CAMERA
        self.camera_override = False
    film.MasterclassApp.reset_camera = reset_camera

    w, h = SIZE
    with tempfile.TemporaryDirectory() as tmp:
        status = film.main(config={
            "lesson": "all_domes", "action": "shots", "orientation": "off",
            "shots": f"{chapter_time(ALL_DOMES_LESSON, CHAPTER, AT):.2f}",
            "size": f"{w * SCALE}x{h * SCALE}", "plate": True, "bare": True,
            "shots_output_dir": tmp,
        })
        if status:
            raise SystemExit(status)
        frame = Image.open(next(Path(tmp).glob("*.png"))).convert("RGB")
    picture = frame.resize(SIZE, Image.LANCZOS)
    out = next_version_path(out) if out.exists() else out
    out.parent.mkdir(parents=True, exist_ok=True)
    picture.save(out, quality=92)
    return out


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "assets/images/readme/every-dome-style-social-preview.jpg"
    print(render(target))
