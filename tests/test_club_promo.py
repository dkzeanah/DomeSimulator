"""A full web cut, from spoken lines to release marks, with no network or rendering."""
from dataclasses import replace
import json

import pytest

from sketch_claude import lesson_web, voice_fill
from two_v_demo import lesson_loader, release, segments
from two_v_demo.lessons import TWO_V_LESSON


def test_web_tour_scope():
    base = replace(TWO_V_LESSON, key="new_dome", engine="web")
    for excluded in (TWO_V_LESSON, replace(base, key="teaser_new_dome"),
                     replace(base, key="dome_park"), replace(base, club_promo=False)):
        assert segments.compose_web(excluded) is excluded
    cut = segments.compose_web(base)
    cut.validate()
    assert segments.compose_web(cut) is cut
    assert cut.chapters[:-1] == base.chapters
    assert cut.chapters[-1].slug == segments.CLUB.slug


@pytest.mark.parametrize("style", ["teaching", "hype"])
def test_web_tour_timing_and_release(monkeypatch, tmp_path, style):
    base = replace(TWO_V_LESSON, key="promo_" + style, engine="web", style=style,
                   chapters=TWO_V_LESSON.chapters[:1])
    monkeypatch.setattr(lesson_loader, "get_lesson", lambda key: base)
    monkeypatch.setitem(lesson_web.WEB_STAGES, base.key, (lambda: {"module": "custom"}, lambda: {}))
    lesson_web.spec.cache_clear()
    spec = lesson_web.spec(base.key, quick=True)
    lesson_web.spec.cache_clear()
    assert spec["stage"]["module"] == "custom"
    first, tour = spec["chapters"]
    assert "club" not in first
    assert tour["club"]["url"] == segments.CLUB_URL
    assert tour["club"]["stage"]["hemiFaces"]
    assert tour["stage"] == "assembly"
    assert tour["motion"]["camera"] == "orbit"
    assert len(voice_fill._lines(base.key)) == len(spec["chapters"]) == 2
    assert "dot com slash club" in voice_fill._lines(base.key)[-1][1]
    captions = [line for start, _, line in spec["captions"] if start >= tour["start"]]
    assert all(line in captions for _, line in segments.CLUB_HIGHLIGHTS)

    video = tmp_path / "test.mp4"
    plan = video.with_name("test-narration-plan.json")
    assert segments.CLUB_URL not in release.description_document(base, video)
    plan.write_text(json.dumps({"chapter_durations": [120, 24], "club_promo": True}))
    marks = release.chapter_marks(base, video)
    assert len(marks) == 2 and marks[-1][:2] == (120, tour["title"])
    assert release.description_document(base, video).count("https://" + segments.CLUB_URL) == 3
