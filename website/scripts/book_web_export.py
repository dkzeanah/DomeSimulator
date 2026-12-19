"""The book on the website: every written chapter of *The 40 Hour Cabin* as its own page.

    py -3.12 website/scripts/book_web_export.py            # write src/generated/book/ and public/book/fig/
    py -3.12 website/scripts/book_web_export.py --check    # fail if what is written is not what the book says

Each chapter is filled in exactly as the printed edition fills it in -- the same manuscript, the
same token resolver (``wedge_book.tokens.export_resolver``: figures in words, from the code that
derives them) and the same leak check (``wedge_book.leaks``): a chapter that would carry film
narration, a command or a code name to a reader stops the export.

Every chapter page carries its whole text, so search engines can read the book. A visitor reads
the opening of each chapter and the four sample chapters whole (``wedge_book.teaser.SAMPLE``, the
same four the free sample PDF holds); the rest of a chapter opens for someone who bought the book.
The page marks the locked part as paywalled content (schema.org ``isAccessibleForFree`` with a
``cssSelector``), which is how Google tells a paywall from cloaking.

Figures are the book's own renders (``book_export.latest_figure``), resized to WebP for the web and
named by their figure key.
"""

from __future__ import annotations

import argparse
import html as html_escape
import json
import re
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
ROOT = SITE.parent
sys.path.insert(0, str(ROOT))

from two_v_demo import book_export as bx  # noqa: E402
from two_v_demo import book_manuscript as manuscript  # noqa: E402
from wedge_book import leaks, outline, teaser, tokens  # noqa: E402

OUT = SITE / "src" / "generated" / "book"
FIG = SITE / "public" / "book" / "fig"
FIG_URL = "/book/fig"
FIG_WIDTH = 1100
#: The free opening of a locked chapter: whole blocks until at least this many words are shown.
LEAD_WORDS = 220
BLOCK = re.compile(r"\n(?=<(?:p|h[1-6]|ul|ol|table|figure|blockquote|pre|aside|div|hr)\b)")


def slugify(title: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", title.lower().replace("'", "").replace("’", ""))
    return s.strip("-")[:70].rstrip("-")


def words(html: str) -> int:
    return len(re.sub(r"<[^>]+>", " ", html).split())


class Figures:
    """The book's figures, resized for the web once each."""

    def __init__(self, write: bool):
        self.write, self.index, self.used = write, bx.figure_index(outline.BOOK), set()

    def __call__(self, match: re.Match) -> str:
        alt, key = match.group("alt"), bx.figure_key_from_src(match.group("src"))
        path = bx.latest_figure(key, outline.FIGURE_DIR)
        spec = self.index.get(key)
        if path is None or (spec is not None and spec.source == "photo_slot"):
            return ""                         # the printed book leaves it out too
        name, size = self.web_copy(key, path)
        self.used.add(name)
        cap = html_escape.escape(alt)
        dims = f' width="{size[0]}" height="{size[1]}"' if size else ""
        return (f'<figure><img src="{FIG_URL}/{name}" alt="{cap}"{dims} loading="lazy" decoding="async">'
                f"<figcaption>{cap}</figcaption></figure>")

    def web_copy(self, key: str, path: Path) -> tuple[str, tuple[int, int] | None]:
        safe = re.sub(r"[^a-z0-9-]+", "-", key.lower()).strip("-")
        if path.suffix.lower() == ".svg":
            name = f"{safe}.svg"
            if self.write:
                FIG.mkdir(parents=True, exist_ok=True)
                (FIG / name).write_bytes(path.read_bytes())
            return name, None
        from PIL import Image
        name = f"{safe}.webp"
        with Image.open(path) as im:
            w, h = im.size
            if w > FIG_WIDTH:
                w, h = FIG_WIDTH, round(h * FIG_WIDTH / w)
            target = FIG / name
            if self.write and (not target.is_file() or target.stat().st_mtime < path.stat().st_mtime):
                FIG.mkdir(parents=True, exist_ok=True)
                im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB").resize((w, h), Image.LANCZOS).save(
                    target, "WEBP", quality=74, method=6)
        return name, (w, h)


def link_chapters(html: str, by_number: dict[int, str]) -> str:
    """'Chapter 12' becomes a link to chapter 12's page (text only, never inside a tag)."""
    def text(m: re.Match) -> str:
        n = int(m.group(2))
        return f'<a href="/book/read/{by_number[n]}">{m.group(0)}</a>' if n in by_number else m.group(0)
    parts = re.split(r"(<[^>]+>)", html)
    inside_a = False
    for i, p in enumerate(parts):
        if p.startswith("<"):
            inside_a = (p.startswith("<a ") or p == "<a>") or (inside_a and not p.startswith("</a"))
            continue
        if not inside_a and not re.search(r"\bof the Complete Edition", p):
            parts[i] = re.sub(r"\b([Cc]hapters?)\s+(\d{1,3})\b(?!\s+of the Complete)", text, p)
    return "".join(parts)


def split(html: str, free: bool) -> tuple[str, str]:
    """(the free opening, the locked rest). A sample chapter is free whole."""
    if free:
        return html, ""
    blocks = [b for b in BLOCK.split(html) if b.strip()]
    shown, n = [], 0
    for b in blocks:
        if n >= LEAD_WORDS and sum(x.startswith("<p") for x in shown) >= 2:
            break
        shown.append(b)
        n += words(b)
    rest = blocks[len(shown):]
    if not rest:                              # a short chapter: keep at least its last block locked
        shown, rest = blocks[:-1] or blocks, blocks[-1:] if len(blocks) > 1 else []
    return "\n".join(shown), "\n".join(rest)


def export(write: bool) -> dict[str, str]:
    book, root = outline.BOOK, outline.MANUSCRIPT_DIR
    resolve = tokens.export_resolver()
    figures = Figures(write)
    sample = {c.number for c in teaser.SAMPLE}
    written = [(part, ch) for part in book.parts for ch in part.chapters if manuscript.read_chapter(ch, root).is_started]
    slugs: dict[int, str] = {}
    for _, ch in written:
        s = slugify(ch.title)
        slugs[ch.number] = s if s not in slugs.values() else f"{s}-{ch.number}"

    found: list[str] = []
    files: dict[str, str] = {}
    index = []
    for i, (part, ch) in enumerate(written):
        body = bx._strip_leading_heading(manuscript.read_chapter(ch, root).body, ch.title)
        text = resolve(manuscript.HTML_COMMENT.sub("", body))
        found += leaks.leaks(ch.number, text, ch.key)
        html = bx._markdown_to_html(bx._boxes(bx.IMAGE_LINK.sub(figures, text)))
        html = link_chapters(html, slugs)
        lead, rest = split(html, ch.number in sample)
        meta = {"number": ch.number, "slug": slugs[ch.number], "title": ch.title, "deck": ch.deck, "strand": ch.strand,
                "part": part.number, "partTitle": part.title, "volume": part.volume or "",
                "free": ch.number in sample, "words": words(html), "lockedWords": words(rest)}
        index.append(meta)
        files[f"ch/{meta['slug']}.json"] = json.dumps({**meta, "lead": lead, "rest": rest,
            "prev": slugs[written[i - 1][1].number] if i else None,
            "next": slugs[written[i + 1][1].number] if i + 1 < len(written) else None}, ensure_ascii=False)
    if found:
        sys.exit(f"{len(found)} leaks would reach a reader:\n  " + "\n  ".join(found[:25]))

    parts = [{"number": p.number, "title": p.title, "volume": p.volume or "", "promise": p.promise}
             for p in book.parts if any(c["part"] == p.number for c in index)]
    files["index.json"] = json.dumps({
        "_about": "Written by website/scripts/book_web_export.py from the manuscript; do not edit.",
        "title": book.title, "subtitle": book.subtitle or "", "author": "Donovan Zeanah",
        "words": sum(c["words"] for c in index), "parts": parts, "chapters": index}, ensure_ascii=False, indent=1)
    if write:
        stale = {p.name for p in FIG.glob("*")} - figures.used if FIG.is_dir() else set()
        for name in stale:
            (FIG / name).unlink()
    return files


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="compare with what is written; write nothing")
    a = ap.parse_args()
    files = export(write=not a.check)
    if a.check:
        bad = [k for k, v in files.items() if not (OUT / k).is_file() or (OUT / k).read_text(encoding="utf-8") != v]
        extra = {str(p.relative_to(OUT)).replace("\\", "/") for p in OUT.rglob("*.json")} - set(files)
        if bad or extra:
            print(f"BOOK-STALE: {len(bad)} changed, {len(extra)} extra; run py -3.12 website/scripts/book_web_export.py")
            return 1
        print("BOOK-CURRENT")
        return 0
    for old in OUT.rglob("*.json"):
        if str(old.relative_to(OUT)).replace("\\", "/") not in files:
            old.unlink()
    for k, v in files.items():
        (OUT / k).parent.mkdir(parents=True, exist_ok=True)
        (OUT / k).write_text(v, encoding="utf-8")
    idx = json.loads(files["index.json"])
    print(f"wrote {len(idx['chapters'])} chapters ({idx['words']:,} words) to {OUT.relative_to(ROOT)}, "
          f"{len(list(FIG.glob('*')))} figures to {FIG.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    raise SystemExit(main())
