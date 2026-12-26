"""Present one MacroAutomate cue at a time without sending desktop input."""
from __future__ import annotations

from collections import deque
from contextlib import suppress
import ctypes
from ctypes.wintypes import RECT
import os
from pathlib import Path
from queue import Empty, SimpleQueue
import subprocess
import sys
from threading import Thread
from time import monotonic
import tkinter as tk
from tkinter import ttk

from .fan import Fan
from .plan import PAGES


def read_lines(process):
    """Keep draining logs even while the presenter has paused the tour."""
    messages = SimpleQueue()

    def read():
        for line in process.stdout:
            messages.put(line.rstrip())
        messages.put(None)

    Thread(target=read, daemon=True).start()
    return messages


def _area(root):
    rect = RECT()
    if os.name == "nt" and ctypes.windll.user32.SystemParametersInfoW(48, 0, ctypes.byref(rect), 0):
        return rect.right, rect.bottom
    return root.winfo_screenwidth(), root.winfo_screenheight()


class Strip:
    """A reserved area under the live app, including while a new world loads."""
    BG = "#102b29"

    def __init__(self, parent, pause, advance, stop, chapters, jump):
        panel = self.window = tk.Toplevel(parent, bg=self.BG)
        panel.title("DomeSim Guided Tour")
        panel.overrideredirect(True)
        panel.attributes("-topmost", True)
        width, height = _area(parent)
        bar = tk.Frame(panel, bg="#385652", height=4)
        bar.pack(fill="x")
        self.progress = tk.Frame(bar, bg="#ffc16b")
        self.progress.place(relheight=1)
        right = tk.Frame(panel, bg=self.BG)
        right.pack(side="right", padx=18, pady=10)
        self.chapters = ttk.Combobox(
            right, values=chapters, state="disabled", height=12, width=30,
            font=("Segoe UI", -15))
        self.chapters.set("Jump to chapter")
        self.chapters.pack(fill="x", padx=3, pady=(0, 8))
        self.chapters.bind("<<ComboboxSelected>>", lambda _: jump(self.chapters.current()))
        controls = tk.Frame(right, bg=self.BG)
        controls.pack(fill="x")

        def button(label, command, primary=False):
            b = tk.Button(controls, text=label, command=command, relief="flat",
                          bd=0, cursor="hand2", font=("Segoe UI", -16, "bold"),
                          padx=14, pady=9, bg="#ffc16b" if primary else "#274844",
                          fg=self.BG if primary else "white", activebackground="#e4eee9",
                          activeforeground=self.BG)
            b.pack(side="left", padx=3)
            return b

        self.pause = button("Pause", pause)
        self.advance = button("Next", advance, True)
        button("Stop", stop)
        text = tk.Frame(panel, bg=self.BG)
        text.pack(side="left", fill="both", expand=True, padx=(24, 0), pady=10)

        def label(size, colour, bold=False):
            widget = tk.Label(text, bg=self.BG, fg=colour, anchor="w", justify="left",
                              font=("Segoe UI", -size, "bold" if bold else "normal"),
                              wraplength=width - 345, bd=0)
            widget.pack(fill="x")
            return widget

        self.meta = label(13, "#a0d9c6", True)
        self.title = label(23, "white", True)
        self.hint = label(17, "#ebf3ee")
        self.hint.configure(height=3 if width < 1150 else 2, anchor="nw")
        panel.update_idletasks()
        reserved = panel.winfo_reqheight()
        self.size = width, height - reserved
        panel.geometry(f"{width}x{reserved}+0+{height-reserved}")


class Player:
    def __init__(self, cues, scratch: Path, seconds=None, manual=False):
        self.cues, self.scratch, self.seconds = cues, scratch, seconds
        self.paused = manual
        self.index = -1
        self.ids = [f"{i:03}_{c.chapter}_{'page' if c.app == 'launcher' else c.action}"
                    for i, c in enumerate(cues, 1)]
        self.starts = [i for i, cue in enumerate(cues)
                       if i == 0 or cue.chapter != cues[i-1].chapter]
        self.child = self.fan = None
        self.stopping = self.ready = False
        self.result = 0
        self.failures = []
        self.skipping = None

    def attach(self, root, nav, close, fields):
        self.root, self.nav, self.close, self.fields = root, nav, close, fields
        self.pages = {nav.tab(pid): pid for pid in nav.tabs()}
        for cue in self.cues:
            if cue.app == "launcher" and cue.action not in self.pages:
                raise ValueError(f"Unknown launcher page {cue.action}")
            if cue.field and cue.choice not in fields[cue.field].values:
                raise ValueError(f"Unknown launcher choice {cue.choice}")
        labels = [f"{n}. {self.cues[i].title}" for n, i in enumerate(self.starts, 1)]
        self.bar = Strip(root, self.pause, self.advance, self.stop, labels, self.jump)
        self.bar.chapters.configure(postcommand=self.hold)
        self.bar.pause.configure(text="Resume" if self.paused else "Pause")
        width, height = self.bar.size
        root.title("DomeSim Guided Tour")
        root.minsize(1, 1)
        root.overrideredirect(True)
        root.geometry(f"{width}x{height}+0+0")
        # Keep the dedicated launcher read-only, even if a spectator clicks
        # an export, recording, or queue control during a demonstration.
        root.attributes("-disabled", True)
        root.protocol("WM_DELETE_WINDOW", self.stop)
        root.bind_all("<Escape>", lambda _event: self.stop())
        root.report_callback_exception = self._error
        self.bar.window.lift()
        self.bar.title.configure(text="Starting MacroAutomate…")
        self.bar.advance.configure(state="disabled")
        self.start_at(0)

    def start_at(self, index):
        self.fan = Fan(self.ids[index:])
        self.feed = read_lines(self.fan.process)
        self.index = index - 1
        self.request(first=True)

    def request(self, first=False):
        if not first:
            self.fan.ack()
        self.index += 1
        self.deadline = monotonic() + 12
        self.root.after(10, self.receive)

    def receive(self):
        if self.stopping:
            return
        try:
            line = self.feed.get_nowait()
        except Empty:
            if monotonic() > self.deadline:
                raise RuntimeError("MacroAutomate stopped responding")
            self.root.after(25, self.receive)
            return
        if self.index == len(self.cues) and line is None and self.fan.process.wait() == 0:
            print(f"Tour finished. {self.index} cues, {len(self.failures)} failed visits.", flush=True)
            self.result = int(bool(self.failures))
            self.stop()
            return
        if self.index >= len(self.cues) or line != f"CUE {self.ids[self.index]}":
            raise RuntimeError(f"Unexpected MacroAutomate reply at step {self.index+1}: {line}")
        self.cue = cue = self.cues[self.index]
        if self.skipping == cue.app:
            self.request()
            return
        self.skipping = None
        if self.index in self.starts:
            self.bar.chapters.current(self.starts.index(self.index))
        self.bar.meta.configure(text=f"DOMESIM     /     {PAGES[cue.chapter][0].upper()}     "
                                     f"•     {self.index+1} OF {len(self.cues)}")
        self.bar.progress.place_configure(relwidth=(self.index+1) / len(self.cues))
        self.bar.title.configure(text=cue.title)
        self.bar.hint.configure(text=cue.hint)
        if cue.app == "launcher":
            self.select_page(cue)
            self.present()
        elif self.child is None:
            self.start_child(cue)
        else:
            self.send_action()

    def select_page(self, cue):
        nav = self.nav
        self.root.lift()
        self.bar.window.lift()
        pid = self.pages[cue.action]
        button = nav._buttons[pid]
        button.invoke()
        self.root.update_idletasks()
        if nav.select() != pid or not nav.nametowidget(pid).winfo_ismapped():
            raise RuntimeError(f"Launcher could not display {cue.action}")
        # Bring the actual sidebar button into the visible region on short displays.
        side = nav.side_canvas
        top = button.winfo_rooty() - nav.side.winfo_rooty()
        side.yview_moveto(max(0, top - side.winfo_height() / 2) / max(1, nav.side.winfo_height()))
        if cue.field:
            row = self.fields[cue.field]
            row.widget.current(row.values.index(cue.choice))
            row.widget.event_generate("<<ComboboxSelected>>")
            if row.get() != cue.choice:
                raise RuntimeError(f"Could not select {cue.choice}")
            canvas = row.master.master
            if isinstance(canvas, tk.Canvas):
                canvas.yview_moveto(max(0, row.winfo_y() - 110) / max(1, row.master.winfo_height()))
            row.widget.focus_set()

    def start_child(self, cue):
        module = "apps" if cue.app in ("sketch", "drawing", "director") else "worlds"
        self.bar.title.configure(text=f"Opening {cue.title}…")
        self.child = subprocess.Popen(
            [sys.executable, "-u", "-m", f"showcase.{module}", cue.app, *map(str, self.bar.size)],
            cwd=Path(__file__).resolve().parents[1], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
            errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.messages = read_lines(self.child)
        self.tail = deque(maxlen=15)
        self.expect("READY", self.send_action)

    def send_action(self):
        self.bar.hint.configure(text=self.cue.hint)
        try:
            self.child.stdin.write(self.cue.action + "\n")
            self.child.stdin.flush()
        except OSError:
            self.failed("The demonstration window closed.")
            return
        self.expect("DONE", self.present)

    def expect(self, kind, done):
        deadline = monotonic() + 90

        def check():
            if self.stopping:
                return
            while True:
                try:
                    line = self.messages.get_nowait()
                except Empty:
                    break
                if line is None:
                    self.failed("The demonstration window closed.")
                    return
                if line == f"SHOWCASE {kind}":
                    done()
                    return
                self.tail.append(line)
            if monotonic() > deadline:
                self.failed(f"Timed out waiting for {kind}.")
                return
            self.root.after(35, check)

        check()

    def failed(self, reason):
        self.skipping = self.cue.app
        self.failures.append(self.cue.app)
        print(f"FAILED {self.ids[self.index]}: {reason}", *self.tail, sep="\n", flush=True)
        self.bar.title.configure(text=f"Could not finish {self.cue.title}")
        self.bar.hint.configure(text=f"{reason} Moving to the next workspace.")
        self.close_child()
        self.present(False)

    def present(self, success=True):
        if success:
            self.bar.title.configure(text=self.cue.title)
            print(f"OK {self.ids[self.index]}  {self.cue.title}", flush=True)
        self.ready = True
        self.bar.chapters.configure(state="readonly")
        self.bar.advance.configure(state="normal")
        self.remaining = self.seconds if self.seconds is not None else max(5, len(self.cue.hint.split()) / 3)
        self.last = monotonic()
        self.timer = self.root.after(80, self.tick)

    def tick(self):
        if self.stopping:
            return
        now = monotonic()
        if not self.paused:
            self.remaining -= now - self.last
            if self.remaining <= 0:
                self.advance()
                return
        self.last = now
        self.timer = self.root.after(80, self.tick)

    def pause(self):
        self.paused = not self.paused
        self.bar.pause.configure(text="Resume" if self.paused else "Pause")

    def hold(self):
        if not self.paused:
            self.pause()

    def jump(self, chapter):
        if chapter >= 0:
            self.advance(self.starts[chapter])

    def advance(self, jump_to=None):
        if not self.ready or self.stopping:
            return
        self.root.after_cancel(self.timer)
        self.ready = False
        self.bar.chapters.configure(state="disabled")
        self.bar.advance.configure(state="disabled")
        if jump_to is not None:
            self.close_child()
            self.fan.close()
            self.skipping = None
            self.start_at(jump_to)
            return
        if self.child and (self.index+1 == len(self.cues) or self.cues[self.index+1].app != self.cue.app):
            self.close_child()
        self.request()

    def close_child(self):
        p, self.child = self.child, None
        if p is None:
            return
        with suppress(OSError):
            p.stdin.write("quit\n")
            p.stdin.close()
        try:
            p.wait(timeout=4)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
        p.stdout.close()

    def _error(self, kind, exc, tb):
        import traceback
        traceback.print_exception(kind, exc, tb)
        self.result = 1
        self.failures.append(str(exc))
        self.stop()

    def stop(self):
        if self.stopping:
            return
        self.stopping = True
        self.bar.title.configure(text="Closing tour…")
        self.bar.window.update_idletasks()
        try:
            self.close_child()
        finally:
            if self.fan:
                self.fan.close()
            self.close()
