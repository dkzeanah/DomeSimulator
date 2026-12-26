"""Build the audience's offline reference from the same cues as the live tour."""
from base64 import b64encode
from html import escape
from itertools import groupby
from pathlib import Path

from .plan import itinerary


def page():
    photo = Path(__file__).resolve().parents[1] / "assets/images/readme/raw-wedge-dome.jpg"
    sections = []
    for key, group in groupby(itinerary(), lambda cue: cue.chapter):
        first = next(group)
        steps = "".join(
            f"<li><strong>{escape(c.title)}</strong> {escape(c.hint)}</li>" for c in group)
        details = f"<ol>{steps}</ol>" if steps else ""
        sections.append(
            f'<details id="{key}"><summary><span>{escape(first.action)}</span>'
            f'{escape(first.title)}</summary><p>{escape(first.hint)}</p>{details}</details>')
    return (Path(__file__).with_name("guide.html").read_text(encoding="utf-8")
            .replace("{{photo}}", b64encode(photo.read_bytes()).decode("ascii"))
            .replace("{{chapters}}", "\n".join(sections)))


def publish():
    import medialib
    html = page()
    folder, version = medialib.new_output("domesim-field-guide")
    path = folder / medialib.versioned("domesim-field-guide.html", version)
    with path.open("x", encoding="utf-8") as output:
        output.write(html)
    medialib.write_index()
    print(path.resolve())
