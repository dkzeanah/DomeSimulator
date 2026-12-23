# Contributing to DomeSim

Thanks for helping. DomeSim's value is that its numbers can be trusted, so the rules below are
mostly about keeping them that way.

## Setting up

```bash
git clone https://github.com/dkzeanah/DomeSimulator.git
cd DomeSimulator
py -3.12 -m pip install -r requirements.txt
py -3.12 -m pytest -m "not slow"      # about a minute; drop -m "not slow" for everything
```

For website work: `cd website && npm install && npm run dev`.

## The rules

1. **Numbers are computed, never typed.** A figure on screen, in a book or on the website
   comes from a function. If something cannot be derived (a price, a labour rate), put it in
   a constants table with its value, unit, whether it is measured or an estimate, and why.
2. **One source per fact.** If your change shows a number another module already computes,
   import that function. Do not restate the value.
3. **Reuse before you write.** The geometry lives in the solvers
   (`geodesic_raw_wedge_dome_dihedral.py`, `two_v_demo/geometry.py`, `sketch_claude/kinds.py`).
   The drawable pieces for films are listed in `brushset/BRUSHES.md`. A second implementation
   of something that exists is a bug.
4. **Nothing is overwritten.** Outputs go through `medialib` / `next_version_path` into a new
   numbered folder in `deliverables/`. Never replace an existing file there.
5. **Say the unflattering number.** If a result does not help the argument, show it anyway.
6. **Validators travel with the code.** A new module gets a `validate_*()` that asserts what
   must stay true, and a line in `tests/test_validators.py`.

## Films

Films have extra rules, kept in `film_charter.json` and checked automatically:

```bash
py -3.12 -m film show <film>            # what a make would do
py -3.12 -m film_charter check <film>   # the rules, against this film
py -3.12 -m film stills <film>          # look at every chapter before rendering
py -3.12 -m film make <film>            # the whole release
```

Registering a film touches `two_v_demo/lesson_registry.py`, `two_v_demo/deliverables.py` and,
for launcher (moderngl) films, `render_presets.py`. The validators refuse inconsistencies.

## Pull requests

- Keep one change per pull request, and describe how you checked it.
- `py -3.12 -m pytest` must pass. CI runs the fast checks on every pull request.
- Don't commit rendered videos, PDFs, voice recordings or anything under `website/private/`.

## License

By contributing, you agree that your contribution is licensed under the project's
[PolyForm Noncommercial License 1.0.0](LICENSE).
