# DomeSim guided tour

Open **Guided tour** in the launcher or double-click **03 DomeSim Guided Tour.bat**.
Pause on any instruction and use Next to work at your own pace. For a short
demonstration, follow a panel from Sketch to the bench and saw.

```powershell
py -3.12 -m showcase --chapter sketch --chapter forge --chapter infill --manual
```

Use `--list` to see all the stops. Use `--guide` to save a searchable HTML
reference in the media library. The live tour uses a temporary workspace.
The publishing, recording and project management stops show the launcher
settings without starting jobs or posting anything.

## MacroAutomate

Use the normal Windows DomeSim environment with AutoHotkey v2, Playwright
and Chromium installed. The tour loads the workflow reader and sequence
engine from the sibling checkout `..\aAutomateMacro\fan`. Set `FAN_HOME`
and `AUTOHOTKEY_EXE` if your installation is elsewhere. Run
`py -3.12 -m showcase --maw` and open the resulting file in MacroAutomate
to launch the tour there. Regenerate it after moving the project.

## Make a new video

The screen tour uses application captures, sampled views of animated scenes,
and written instructions. Landscape and portrait use the same subtitle timings.
Install OpenCV for Python and make FFmpeg available on PATH. In PowerShell,
use a fresh capture directory for each recording session.

```powershell
$env:DOMESIM_SOURCE = "tmp/showcase/take-$(Get-Date -Format yyyyMMdd-HHmmss)"
py -3.12 -m film show domesim_tour
py -3.12 -m film stills domesim_tour
```

The stills command runs the tour when the capture directory is absent.
Inspect `tmp/showcase/landscape.jpg` and `tmp/showcase/portrait.jpg`.
In the same shell run `py -3.12 -m film make domesim_tour` to reuse those
captures and file both formats, the teaser and release materials under
`deliverables`. With no environment override, the cache is
`tmp/showcase/sources`.
