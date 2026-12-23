"""Every module's own validator, run as a test.

Each module in this repository carries the checks that matter for it (``validate_*()`` or
``selftest()``): counts, factors, cross-checks between solvers, the rules of the media
library. This file only collects them so ``py -3.12 -m pytest`` runs them all; the
assertions themselves live beside the code they check.

Checks marked ``slow`` walk the whole film library; CI skips them (``-m "not slow"``).
"""
import importlib

import pytest

FAST = [
    # geometry and the raw-wedge solver
    ("two_v_demo.geometry", "validate_geometry"),
    ("two_v_demo.hubless_geometry", "validate_hubless"),
    ("geodesic_raw_wedge_dome_dihedral", "run_geometry_validation"),
    ("wedge_zome.geometry", "validate"),
    # timber, stock and cost
    ("infill.methodology", "validate_methodology"),
    ("infill.solids", "validate_solids"),
    ("two_v_demo.dome_costing", "validate_costing"),
    ("seed_model", "validate_seed_model"),
    # Dome Sketch: every kind and preset builds, with its tables and exports
    ("sketch_claude.kinds", "validate_kinds"),
    # the media library and how every video comes back
    ("medialib", "selftest"),
    ("render_commands", "check"),
    # the film engine's parts
    ("render_presets", "validate_render_presets"),
    ("two_v_demo.score", "validate_score"),
    ("two_v_demo.segments", "validate_segments"),
    ("two_v_demo.callouts", "validate_callouts"),
    ("two_v_demo.teasers", "validate_teasers"),
    ("two_v_demo.cabin_world", "validate_cabin_world"),
    ("two_v_demo.mascot", "validate_mascot"),
]

SLOW = [
    ("two_v_demo.deliverables", "validate_deliverables"),
]


def _run(module: str, function: str) -> None:
    result = getattr(importlib.import_module(module), function)()
    # A validator raises on failure. render_commands.check returns its problems instead.
    if module == "render_commands":
        assert not result, "\n".join(result)


@pytest.mark.parametrize("module,function", FAST, ids=[f"{m}.{f}" for m, f in FAST])
def test_validator(module, function):
    _run(module, function)


@pytest.mark.slow
@pytest.mark.parametrize("module,function", SLOW, ids=[f"{m}.{f}" for m, f in SLOW])
def test_slow_validator(module, function):
    _run(module, function)


def test_wedge_builder():
    """A buyer's cut list at the size limits, every orientation and seam join, PDF included."""
    pytest.importorskip("reportlab")
    from wedge_builder import selftest

    assert selftest.main() == 0
