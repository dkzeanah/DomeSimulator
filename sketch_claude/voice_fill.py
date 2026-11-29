"""Voice a web lesson's lines before anything asks for them, waiting out the speech service.

``lesson_web.spec`` voices every chapter (through ``episode_server.raw_voice``) before the page can
draw a frame, and ``raw_voice`` gives up after six quick tries. Edge TTS refuses in long bursts --
minutes, sometimes most of an hour -- so a render started in one of them dies on its first line.
:func:`prefill` makes exactly the files ``raw_voice`` would (same cache, same key) one line at a time,
and when the service refuses it waits and tries again, so a render can be started and forgotten.
``lesson_web.headless`` calls it first, for every stills run, render and teaser.

    py -3.12 -m sketch_claude.voice_fill cabin_ten_thousand_days     # by hand, if wanted
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import sys
import time
from pathlib import Path


def _lines(key: str) -> list[tuple[str, str, str, str, str]]:
    """(chapter number, text, voice, rate, pitch) for every line the web render will voice."""
    from two_v_demo import audio as A
    from two_v_demo.lesson_registry import get_lesson
    lesson = get_lesson(key)
    speak_promise = getattr(lesson, "style", "teaching") != "hype"
    rate = lesson.voice_rate or A.DEFAULT_RATE
    return [(ch.number, A.spoken_chapter_text(i, lesson.chapters, speak_promise), A.DEFAULT_VOICE, rate, A.DEFAULT_PITCH)
            for i, ch in enumerate(lesson.chapters)]


def cache_path(text: str, voice: str, rate: str, pitch: str) -> Path:
    """The file ``episode_server.raw_voice`` reads for this line."""
    from . import episode_server as E
    key = hashlib.sha1(json.dumps([text, voice, rate, pitch]).encode("utf-8")).hexdigest()[:20]
    return E.VOICE_CACHE / f"{key}.mp3"


def missing(key: str) -> list[str]:
    return [n for n, text, v, r, p in _lines(key) if not (cache_path(text, v, r, p).exists()
                                                         and cache_path(text, v, r, p).stat().st_size > 0)]


def line(text: str, voice: str | None = None, rate: str | None = None, pitch: str | None = None,
         rounds: int = 40, wait_s: float = 90.0, log=print, name: str = "line") -> Path | None:
    """Voice one line into the cache ``raw_voice`` reads, waiting out the service's refusals.
    Defaults are the house voice. Returns the file, or None after ``rounds`` refused tries."""
    import edge_tts
    from two_v_demo import audio as A
    from . import episode_server as E
    voice, rate, pitch = voice or A.DEFAULT_VOICE, rate or A.DEFAULT_RATE, pitch or A.DEFAULT_PITCH
    out = cache_path(text, voice, rate, pitch)
    if out.exists() and out.stat().st_size > 0:
        return out
    E.VOICE_CACHE.mkdir(parents=True, exist_ok=True)
    part = out.with_suffix(".prefill.part")
    for k in range(1, rounds + 1):
        try:
            asyncio.run(asyncio.wait_for(edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(str(part)),
                                         timeout=max(60.0, 0.8 * len(text.split()))))
            if part.exists() and part.stat().st_size > 1000:
                part.replace(out)
                log(f"  {name}: voiced ({out.stat().st_size:,} bytes)")
                return out
        except Exception as exc:              # the service's refusals: wait them out
            log(f"  {name}: refused ({type(exc).__name__}), try {k} of {rounds}; waiting {wait_s:.0f} s")
        time.sleep(wait_s)
    log(f"  {name}: gave up after {rounds} tries")
    return None


def prefill(key: str, rounds: int = 40, wait_s: float = 90.0, gap_s: float = 8.0, log=print) -> bool:
    """Voice every line of ``key`` not yet cached. Returns True when all are cached.
    ``rounds`` tries per line, ``wait_s`` between refused tries (40 x 90 s: an hour per line at worst)."""
    lines = _lines(key)
    todo = [(n, t, v, r, p) for n, t, v, r, p in lines if n in set(missing(key))]
    log(f"voices for {key}: {len(lines) - len(todo)} of {len(lines)} cached; {len(todo)} to make")
    for n, text, voice, rate, pitch in todo:
        if line(text, voice, rate, pitch, rounds=rounds, wait_s=wait_s, log=log, name=n) is None:
            return False
        time.sleep(gap_s)
    return not missing(key)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    ok = all(prefill(k) for k in (sys.argv[1:] or ["cabin_ten_thousand_days"]))
    sys.exit(0 if ok else 1)
