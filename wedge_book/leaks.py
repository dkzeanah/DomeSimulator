"""What must not reach a reader of the book: text written for somewhere else.

The book shares its numbers with the films and its code with the software, so
three kinds of text leak in unless something stops them, and a reader who has
only the book cannot use any of them:

* **film narration** -- "this film", "in the film": the reader is holding a
  book, and has seen a picture at most;
* **"the owner"** for the author, where the author writes "I" -- except in the
  chapters about whoever owns a pad or a house (:data:`OWNER_CHAPTERS`);
* **commands and code names** -- a ``py -3.12 -m ...`` line, or a figure called
  by its variable name. The software chapters (:data:`SOFTWARE_CHAPTERS`) are
  where a command belongs, and other chapters send the reader there.

:func:`validate_leaks` reads every chapter as the export fills it in, so a
leak that arrives through a shared number is caught as well as one typed into
the manuscript. ``py -3.12 -m wedge_book.check --only leaks``.
"""

from __future__ import annotations

import re

#: Part 15, The Tools: the chapters that are about the software itself.
SOFTWARE_CHAPTERS = frozenset(range(84, 89))
#: Chapters where "the owner" is whoever owns a pad or a house, not the author.
OWNER_CHAPTERS = frozenset({43, 44, 51, 55})

FILM = re.compile(r"\bthis\s+film\b|\bin\s+the\s+film\b|\bthe\s+film's\b|\bthe\s+film\s+(?:works|is|shows|has)\b",
                  re.I)
OWNER = re.compile(r"\bthe\s+owner\b|\bowner's\b", re.I)
COMMAND = re.compile(r"\bpy\s+-3\.\d+|\bpython\s+-m\b")
SNAKE = re.compile(r"\b[a-z]+_[a-z0-9_]+\b")
FENCE = re.compile(r"^```.*?^```", re.M | re.S)


def _prose_lines(text: str) -> list[str]:
    """Lines a reader reads as sentences: not code, not a table, not a listing."""
    text = FENCE.sub("", text)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    out = []
    for line in text.splitlines():
        if line.startswith(("    ", "\t", "|")):
            continue
        line = re.sub(r"`[^`]*`", "", line)
        line = re.sub(r"\]\([^)]*\)", "]", line)
        out.append(line)
    return out


def leaks(number: int, text: str) -> list[str]:
    """Every leak in one chapter's filled-in text, as ``"ch N: kind: excerpt"``."""
    found = []

    def note(kind: str, match: re.Match, where: str) -> None:
        start = max(0, match.start() - 40)
        found.append(f"ch {number}: {kind}: ...{where[start:match.end() + 40]!s}...".replace("\n", " "))

    if number not in SOFTWARE_CHAPTERS:
        for m in FILM.finditer(text):
            note("film narration", m, text)
        for m in COMMAND.finditer(text):
            note("command", m, text)
        for line in _prose_lines(text):
            for m in SNAKE.finditer(line):
                note("code name", m, line)
    if number not in OWNER_CHAPTERS:
        for m in OWNER.finditer(text):
            note("'the owner' for the author", m, text)
    from .tokens import CODE_NAME_ROW
    for m in CODE_NAME_ROW.finditer(FENCE.sub("", text)):
        if m.group(1):  # an indented table row still led by a code name
            note("code name in a table", m, text)
    return found


def validate_leaks() -> None:
    """No chapter, as exported, carries film, command, code or third-person text."""
    from two_v_demo import book_manuscript as manuscript

    from . import outline, tokens

    resolve = tokens.export_resolver()
    found: list[str] = []
    for chapter in outline.BOOK.chapters:
        body = manuscript.read_chapter(chapter, outline.MANUSCRIPT_DIR).body or ""
        found += leaks(chapter.number, resolve(body))
    deck = [f"ch {c.number}: deck: {c.deck}" for c in outline.BOOK.chapters
            if c.number not in OWNER_CHAPTERS and OWNER.search(getattr(c, "deck", "") or "")]
    found += deck
    found += [f"part {p.number}: {field}: {text}" for p in outline.BOOK.parts
              for field in ("title", "promise", "summary", "deck")
              if isinstance(text := getattr(p, field, None), str) and OWNER.search(text)]
    assert not found, f"{len(found)} leaks reach the reader:\n  " + "\n  ".join(found[:25])


if __name__ == "__main__":
    validate_leaks()
    print("leaks ok")
