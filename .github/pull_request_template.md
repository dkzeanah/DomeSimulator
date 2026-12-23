## What this changes

## How it was checked
- [ ] `py -3.12 -m pytest` passes
- [ ] Any new figure is computed by code, or declared in a constants table with its unit and reason
- [ ] No existing output in `deliverables/` was overwritten (re-renders are `-v2`, `-v3`...)
- [ ] For a film change: `py -3.12 -m film_charter check <film>` passes and the stills were looked at
