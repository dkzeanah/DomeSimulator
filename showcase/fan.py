"""Run a private MacroAutomate workflow. Fan owns sequencing, the tour owns UI.

Use the same production functions and extraction helper as Fan's isolated
workflow engine tests. This avoids starting its desktop shell, recording input
or modifying a user's workflow library. No bridge or model service is needed.
"""
from __future__ import annotations

from contextlib import suppress
import os
from pathlib import Path
import re
import runpy
import subprocess
import tempfile


def _controller(home: Path) -> str:
    extract = runpy.run_path(str(home / "tests/test_workflow_ocr.py"))["function_source"]
    modules = {
        "Tabs/Tab_01_Workflow.ahk": ("ReadMawWorkflowFile", "MawDecode"),
        "Tabs/Tab_02_Patterns.ahk": ("ParseLoopOptions", "LoopOptStr"),
        "Actions/_Engine.ahk": (
            "ExecuteSequenceVerified", "WorkflowExecution_Event", "WorkflowExecution_Wait",
            "WorkflowLoopIncrement", "AbortSequenceHandler", "StepThroughAdvance",
        ),
    }
    parts = [Path(__file__).with_name("fan_host.ahk").read_text(encoding="utf-8")]
    for path, names in modules.items():
        source = (home / path).read_text(encoding="utf-8-sig")
        for name in names:
            # As in Fan's test_workflow_engine.py, never register global keys.
            parts.append(extract(source, name).replace("Hotkey(", "SkipHotkey("))
    return "\n".join(parts)


class Fan:
    """Read CUE lines from process.stdout. Acknowledge each completed step."""

    def __init__(self, steps: list[str]):
        if not steps or any(not re.fullmatch(r"[\w-]+", s, re.ASCII) for s in steps):
            raise ValueError("Expected nonempty ASCII cue IDs (letters, digits, _ or -)")
        if len(steps) != len(set(steps)):
            raise ValueError("Cue IDs must be unique")
        sibling = Path(__file__).resolve().parents[2] / "aAutomateMacro" / "fan"
        home = Path(os.environ.get("FAN_HOME", sibling))
        exe = Path(os.environ.get("AUTOHOTKEY_EXE", r"C:\Program Files\AutoHotkey\v2\AutoHotkey64.exe"))
        if not exe.is_file():
            raise FileNotFoundError(f"Set AUTOHOTKEY_EXE to AutoHotkey v2. Missing {exe}")
        if not (home / "MacroAutomator.ahk").is_file():
            raise FileNotFoundError(f"Set FAN_HOME to MacroAutomate's fan directory. Missing {home}")

        source = _controller(home)
        self._temp = tempfile.TemporaryDirectory(prefix="domesim-fan-")
        try:
            script = Path(self._temp.name) / "showcase.ahk"
            script.write_text(source, encoding="utf-8-sig")
            workflow = script.with_suffix(".maw")
            rows = [f"{i}|Show Notification||DomeSim,{cue},0|1|||"
                    for i, cue in enumerate(steps, 1)]
            workflow.write_text("\n".join(["[WORKFLOW]", "format=2", "name=DomeSim",
                                          "speed=1", "[STEPS]", *rows, "[END]", ""]),
                                encoding="utf-8-sig", newline="\r\n")
            self.process = subprocess.Popen(
                [exe, "/ErrorStdOut", script, workflow], stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                encoding="utf-8", errors="replace", bufsize=1,
            )
        except BaseException:
            self._temp.cleanup()
            raise

    def ack(self) -> None:
        self.process.stdin.write("OK\n")
        self.process.stdin.flush()

    def close(self) -> None:
        """EOF cancels Fan, including if the presenter exits during a cue."""
        process = self.process
        try:
            # A failed ack can leave a buffered write to a dead pipe. Windows
            # may report EINVAL on the subsequent flush during close.
            with suppress(OSError):
                process.stdin.close()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        finally:
            process.stdout.close()
            self._temp.cleanup()
