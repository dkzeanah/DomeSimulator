"""Original music for the Cabin World films, made from arithmetic.

Like ``make_beat.py``, nothing here is sampled or downloaded: every sound is
sines, shaped noise and envelopes, so the result belongs to whoever renders
it and no platform can match it to anybody else's recording.

One cue, shaped to a film's structure rather than looped under it:

* a low **drone** from the first frame, the ground the film stands on;
* a sparse **pluck** motif that grows denser through a *build*;
* a warm **pad** that swells across the build;
* a noise **riser** into each *hit*;
* at each hit, a **bloom** -- a sub drop and a bell chord -- the reveal;
* a woody **knock** wherever the picture shows wood being struck or cut.

    track = compose(11.0, build=(1.6, 8.0), hits=(8.0,), knocks=(0.05,))
    write_wav(track, Path("cue.wav"))

For a narrated film, pass ``bed=True``: the same palette without the loud
moments, meant to sit at soundboard gain under a voice.

For a scan reel -- many short shots cut on a fixed grid -- :func:`pop_bed` is a fast, bright cue
locked to that grid: one beat per shot, a hat on every cut, a kick and clap backbeat, a I-V-vi-IV
bass, a pentatonic hook, a crash and a riser at every change of section, and a resolve at the end.

    track = pop_bed(250.0, beat=1 / 3, sections=(0.0, 12.0, 15.6), end_at=250.0, tail=14.0)
"""

from __future__ import annotations

import math
import wave
from pathlib import Path

import numpy as np

SAMPLE_RATE = 44100


def _t(seconds: float) -> np.ndarray:
    return np.arange(int(seconds * SAMPLE_RATE), dtype=np.float64) / SAMPLE_RATE


def _hz(midi: float) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


# D major, the key of the sunset: root, and the chord the reveal lands on.
ROOT = 38                                  # D2
CHORD = (50, 57, 64, 66, 73)               # D3 A3 E4 F#4 C#5 -- Dmaj9
MOTIF = (62, 64, 66, 69, 71, 74, 76, 78)   # D major pentatonic, D4 up


def _place(track: np.ndarray, sound: np.ndarray, at: float, pan: float = 0.0) -> None:
    start = int(at * SAMPLE_RATE)
    if start >= len(track):
        return
    end = min(len(track), start + len(sound))
    left, right = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
    track[start:end, 0] += sound[:end - start] * left * math.sqrt(2)
    track[start:end, 1] += sound[:end - start] * right * math.sqrt(2)


def drone(seconds: float) -> np.ndarray:
    t = _t(seconds)
    out = np.zeros((len(t), 2))
    for midi, gain in ((ROOT, 0.28), (ROOT + 7, 0.14), (ROOT + 12, 0.08)):
        f = _hz(midi)
        for ch, detune in ((0, -0.18), (1, 0.18)):
            wobble = 1 + 0.12 * np.sin(math.tau * 0.07 * t + ch)
            out[:, ch] += gain * wobble * np.sin(math.tau * (f + detune) * t)
    fade = np.clip(t / 1.4, 0, 1)
    return out * fade[:, None]


def pad(seconds: float, level) -> np.ndarray:
    """The chord, soft-sawtooth voices detuned across the stereo field."""
    t = _t(seconds)
    out = np.zeros((len(t), 2))
    for i, midi in enumerate(CHORD):
        f = _hz(midi)
        for ch, detune in ((0, -0.9 - i * 0.1), (1, 0.9 + i * 0.1)):
            voice = sum(np.sin(math.tau * (f + detune) * n * t) / n ** 1.6 for n in range(1, 7))
            out[:, ch] += voice * 0.07
    return out * np.asarray(level)[:, None]


def pluck(midi: float, seconds: float = 1.6) -> np.ndarray:
    t = _t(seconds)
    f = _hz(midi)
    tone = (np.sin(math.tau * f * t) + 0.35 * np.sin(math.tau * 2 * f * t) * np.exp(-t * 6)
            + 0.12 * np.sin(math.tau * 3 * f * t) * np.exp(-t * 9))
    return tone * np.exp(-t * 3.2) * np.clip(t / 0.004, 0, 1) * 0.16


def knock(seconds: float = 0.5, seed: int = 3) -> np.ndarray:
    """A woody tock: a pitched body and a click."""
    t = _t(seconds)
    rng = np.random.default_rng(seed)
    body = np.sin(math.tau * (190 - 60 * t) * t) * np.exp(-t * 22)
    click = rng.standard_normal(len(t)) * np.exp(-t * 180) * 0.35
    return (body + click) * 0.55


def riser(seconds: float, seed: int = 5) -> np.ndarray:
    """Noise brightening and swelling into a hit, cut dead at the end."""
    from scipy.signal import lfilter

    n = int(seconds * SAMPLE_RATE)
    rng = np.random.default_rng(seed)
    noise = rng.standard_normal(n)
    out = np.zeros(n)
    block = 1024
    state = np.zeros(1)
    for start in range(0, n, block):
        k = start / max(1, n)
        cutoff = 300 * (1 - k) + 6000 * k ** 2
        a = math.exp(-math.tau * cutoff / SAMPLE_RATE)
        seg, state = lfilter([1 - a], [1, -a], noise[start:start + block], zi=state)
        out[start:start + block] = seg
    env = np.linspace(0, 1, n) ** 2.2
    return out * env * 0.45


def bloom(seconds: float = 4.0) -> np.ndarray:
    """The reveal: a sub drop under a bell chord."""
    t = _t(seconds)
    sub = np.sin(math.tau * np.cumsum(62 - 24 * np.clip(t / 0.9, 0, 1)) / SAMPLE_RATE) * np.exp(-t * 1.6) * 0.8
    bell = sum(np.sin(math.tau * _hz(m + 12) * t) * g for m, g in ((62, 0.20), (69, 0.14), (66, 0.12), (74, 0.08)))
    bell = bell * np.exp(-t * 0.9) * np.clip(t / 0.01, 0, 1)
    return sub + bell


def reverb(track: np.ndarray, seconds: float = 2.2, wet: float = 0.28, seed: int = 11) -> np.ndarray:
    from scipy.signal import fftconvolve

    t = _t(seconds)
    rng = np.random.default_rng(seed)
    out = track.copy()
    for ch in range(2):
        impulse = rng.standard_normal(len(t)) * np.exp(-t * 3.0 / seconds * 2.3)
        impulse /= np.sqrt(np.sum(impulse ** 2))
        out[:, ch] = track[:, ch] * (1 - wet) + fftconvolve(track[:, ch], impulse)[:len(track)] * wet * 1.6
    return out


def compose(seconds: float, build=None, hits=(), knocks=(), bed: bool = False,
            seed: int = 7) -> np.ndarray:
    """A cue ``seconds`` long, shaped to the picture's timings. Stereo float."""
    n = int(seconds * SAMPLE_RATE)
    track = np.zeros((n, 2))
    t = _t(seconds)
    track += drone(seconds) * (0.7 if bed else 1.0)

    # The pad: low from the start, swelling across the build, held after.
    b0, b1 = build if build else (0.0, seconds)
    swell = np.clip((t - b0) / max(1e-6, b1 - b0), 0, 1) ** 1.5
    level = 0.25 + 0.75 * swell if not bed else 0.35 + 0.25 * swell
    for hit in hits:
        level = level + 0.25 * np.clip((t - hit) / 0.3, 0, 1) * np.exp(-np.clip(t - hit, 0, None) / 3.0)
    track += pad(seconds, level)

    # Plucks: eighth notes at 96 bpm, more of them as the build climbs.
    rng = np.random.default_rng(seed)
    step = 60 / 96 / 2
    at = 0.4
    while at < seconds - 0.5:
        k = np.clip((at - b0) / max(1e-6, b1 - b0), 0, 1)
        chance = (0.18 + 0.62 * k) if not bed else 0.22
        if any(0 <= at - h < 1.2 for h in hits):
            chance = 0.0       # let the bloom ring alone
        if rng.random() < chance:
            idx = int(min(len(MOTIF) - 1, rng.integers(0, 4) + k * 4))
            _place(track, pluck(MOTIF[idx]), at, pan=rng.uniform(-0.6, 0.6))
        at += step

    if not bed:
        for hit in hits:
            lead = min(3.5, hit - b0) if build else min(3.5, hit)
            if lead > 0.3:
                _place(track, riser(lead, seed + int(hit * 10)), hit - lead)
            _place(track, bloom(min(4.5, seconds - hit + 0.5)), hit)
    for k in knocks:
        _place(track, knock(seed=seed + int(k * 100)), k, pan=-0.2)

    track = reverb(track)
    fade = np.clip((seconds - t) / 0.9, 0, 1)
    track *= fade[:, None]
    track = np.tanh(track * 1.1)
    peak = float(np.max(np.abs(track))) or 1.0
    return track / peak * 0.89     # about -1 dBFS


def loop_bed(seconds: float = 150.0, xfade: float = 8.0, seed: int = 7) -> np.ndarray:
    """A bed that tiles without a seam, for a narrated film longer than it.

    The soundboard loops a bed under the whole narration, so the end has to
    flow into the start: compose a little extra and cross-fade that tail
    over the head, equal-power.
    """
    n, x = int(seconds * SAMPLE_RATE), int(xfade * SAMPLE_RATE)
    track = compose(seconds + xfade + 1.0, bed=True, seed=seed)
    body = track[:n].copy()
    k = np.linspace(0.0, 1.0, x)[:, None]
    body[:x] = track[n:n + x] * np.cos(k * np.pi / 2) + track[:x] * np.sin(k * np.pi / 2)
    peak = float(np.max(np.abs(body))) or 1.0
    return body / peak * 0.89


# ----------------------------------------------------------------------
# The pop bed: a fast cue locked to a cut grid
# ----------------------------------------------------------------------

#: I-V-vi-IV in D, one chord a bar: root (bass), and the chord tones the arpeggio walks.
PROGRESSION = ((38, (62, 66, 69, 74)), (45, (61, 64, 69, 73)), (47, (62, 66, 71, 74)), (43, (62, 67, 71, 74)))
#: The hook: two four-bar phrases of eighth notes (None rests), over the progression.
HOOK = (
    (78, None, 81, None, 78, 76, 74, None), (76, None, 73, None, 69, 71, 73, 76),
    (74, None, 78, None, 74, 73, 71, None), (69, None, 71, 74, None, 71, 69, None),
    (81, None, 83, 81, 78, None, 76, 74), (76, None, 78, 76, 73, None, 69, None),
    (78, None, 74, None, 71, None, 74, 76), (74, None, None, None, 69, 71, 74, None),
)


def kick(seconds: float = 0.45) -> np.ndarray:
    t = _t(seconds)
    sweep = np.cumsum(46 + 84 * np.exp(-t * 28)) / SAMPLE_RATE
    return (np.sin(math.tau * sweep) * np.exp(-t * 7.5) + 0.25 * np.exp(-t * 300)) * 0.95


def clap(seconds: float = 0.35, seed: int = 21) -> np.ndarray:
    t = _t(seconds)
    rng = np.random.default_rng(seed)
    noise = np.diff(rng.standard_normal(len(t) + 1))           # brighter than white
    env = sum(np.exp(-np.clip(t - d, 0, None) * 60) * (t >= d) for d in (0.0, 0.011, 0.023)) + 0.6 * np.exp(-t * 14)
    body = np.sin(math.tau * 196 * t) * np.exp(-t * 30) * 0.4
    return (noise * env * 0.22 + body) * 0.8


def hat(seconds: float = 0.06, open_: bool = False, seed: int = 31) -> np.ndarray:
    t = _t(0.22 if open_ else seconds)
    rng = np.random.default_rng(seed)
    noise = np.diff(np.diff(rng.standard_normal(len(t) + 2)))  # high-passed twice: a tick, not a hiss
    return noise * np.exp(-t * (16 if open_ else 70)) * 0.11


def crash(seconds: float = 1.8, seed: int = 41) -> np.ndarray:
    t = _t(seconds)
    rng = np.random.default_rng(seed)
    noise = np.diff(rng.standard_normal(len(t) + 1))
    return noise * np.exp(-t * 2.6) * np.clip(t / 0.004, 0, 1) * 0.16


def bass_note(midi: float, seconds: float) -> np.ndarray:
    t = _t(seconds)
    f = _hz(midi)
    tone = sum(np.sin(math.tau * f * n * t) / n ** 1.35 for n in range(1, 6))
    return tone * np.exp(-t * 5.5) * np.clip(t / 0.003, 0, 1) * np.clip((seconds - t) / 0.01, 0, 1) * 0.2


def _hook_voice(midi: float) -> np.ndarray:
    """The hook's note: a pluck with a quieter octave above it, loud enough to carry over the drums."""
    base = pluck(midi, 0.9)
    octave = np.zeros_like(base)
    up = pluck(midi + 12, 0.6)
    octave[:len(up)] = up
    return (base + 0.35 * octave) * 2.2


def pop_bed(seconds: float, beat: float, sections=(0.0,), end_at: float | None = None,
            tail: float = 0.0, seed: int = 13) -> np.ndarray:
    """A fast bed on a grid of ``beat`` seconds (one beat per shot), ``seconds`` of groove then
    ``tail`` seconds of a held, resolving chord (for an outro's voice to sit on). ``sections`` are
    the times a new section starts: each gets a crash, the one after it a riser into it, and the
    hook restarts there. Stereo float, peak about -1 dBFS."""
    end_at = seconds if end_at is None else end_at
    total = end_at + tail
    track = np.zeros((int(total * SAMPLE_RATE), 2))
    rng = np.random.default_rng(seed)
    sounds = {"kick": kick() * 0.75, "clap": clap(), "hat": hat() * 1.8, "ohat": hat(open_=True) * 1.5, "crash": crash()}
    plucks = {}
    starts = sorted(set(round(x / beat) for x in sections if 0 <= x < end_at))
    b, nbeats = 0, int(round(end_at / beat))
    while b < nbeats:
        at = b * beat
        sec_i = max([i for i, s0 in enumerate(starts) if s0 <= b] or [0])
        sb = b - (starts[sec_i] if starts else 0)            # beats into this section
        bar, pos = divmod(sb, 4)
        root, tones = PROGRESSION[bar % 4]
        # drums: kick on 1 and 3, clap on 2 and 4, a hat on every cut and between, an open hat to lift bar 4
        if pos in (0, 2) or (pos == 3 and bar % 2 == 1 and rng.random() < 0.5):
            _place(track, sounds["kick"], at)
        if pos in (1, 3):
            _place(track, sounds["clap"], at, pan=0.05)
        _place(track, sounds["hat"] * (1.25 if pos % 2 == 0 else 1.0), at, pan=0.35)
        _place(track, sounds["ohat"] if (pos == 3 and bar % 4 == 3) else sounds["hat"] * 0.7, at + beat / 2, pan=0.35)
        # bass: root on the beat, its octave on the off-beat
        _place(track, bass_note(root, beat * 0.9), at)
        _place(track, bass_note(root + 12, beat * 0.45) * 0.6, at + beat / 2)
        # the hook for eight bars, then four of arpeggio, again and again
        phrase = bar % 12
        for half in (0, 1):
            step = pos * 2 + half
            if phrase < 8:
                m = HOOK[phrase][step]
            else:
                m = tones[(step + phrase) % 4] + (12 if step % 4 == 3 else 0)
            if m is not None:
                if m not in plucks:          # the hook carries the tune: a pluck and a quieter octave above it
                    plucks[m] = _hook_voice(m)
                _place(track, plucks[m] * (1.0 if phrase < 8 else 0.7), at + half * beat / 2,
                       pan=(-0.25 if phrase < 8 else 0.3 * math.sin(step)))
        b += 1
    for s0 in starts:
        at = s0 * beat
        _place(track, sounds["crash"], at, pan=-0.2)
        if at > 1.5:
            _place(track, riser(1.3, seed + s0) * 0.6, at - 1.3)
    # the pad under it all, a little lower in the dense middle; the end: one bloom, the chord held
    t = _t(total)
    level = np.where(t < end_at, 0.22, 0.5 * np.exp(-np.clip(t - end_at, 0, None) / max(1.0, tail / 2)))
    track += pad(total, level)
    _place(track, bloom(min(6.0, tail + 0.5)) * 0.8, end_at)
    _place(track, sounds["crash"], end_at, pan=0.2)
    track = reverb(track, seconds=1.6, wet=0.18)
    fade = np.clip((total - t) / 1.2, 0, 1)
    track *= fade[:, None]
    track = np.tanh(track * 1.15)
    peak = float(np.max(np.abs(track))) or 1.0
    return track / peak * 0.89


def write_wav(track: np.ndarray, path: Path) -> Path:
    """Stereo 16-bit PCM."""
    data = np.clip(track * 32767.0, -32768, 32767).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(2)
        handle.setsampwidth(2)
        handle.setframerate(SAMPLE_RATE)
        handle.writeframes(data.tobytes())
    return path


def validate_score() -> None:
    track = compose(6.0, build=(1.0, 4.0), hits=(4.0,), knocks=(0.1,))
    assert track.shape == (6 * SAMPLE_RATE, 2)
    assert np.all(np.isfinite(track)) and 0.8 < np.max(np.abs(track)) <= 0.9
    # The hit is the loudest moment; the tail fades to silence.
    rms = lambda a, b: float(np.sqrt(np.mean(track[int(a * SAMPLE_RATE):int(b * SAMPLE_RATE)] ** 2)))
    assert rms(4.0, 4.6) > rms(1.0, 1.6), "the reveal lands louder than the build begins"
    assert rms(5.95, 6.0) < 0.02
    bed = compose(6.0, bed=True)
    assert np.all(np.isfinite(bed))
    pop = pop_bed(8.0, beat=1 / 3, sections=(0.0, 4.0), end_at=8.0, tail=3.0)
    assert pop.shape == (11 * SAMPLE_RATE, 2) and np.all(np.isfinite(pop)) and np.max(np.abs(pop)) <= 0.9
    rmsp = lambda a, b: float(np.sqrt(np.mean(pop[int(a * SAMPLE_RATE):int(b * SAMPLE_RATE)] ** 2)))
    assert rmsp(1.0, 3.0) > 0.05, "the groove is busy"
    assert rmsp(10.9, 11.0) < 0.02, "it resolves and fades"
    # every beat starts with a hit: the energy just after each grid line beats the energy just before it
    hits = [rmsp(k / 3, k / 3 + 0.03) > rmsp(k / 3 - 0.05, k / 3 - 0.02) for k in range(3, 20)]
    assert sum(hits) >= 0.8 * len(hits), "locked to the grid"
