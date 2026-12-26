"""Isolated hosts for Dome Sketch and the two Tk studios.

Like the pygame hosts, each takes commands on stdin and reports completion
after applying them. The only events sent are to widgets in this process.
"""
from __future__ import annotations

import queue
import os
import sys
import threading
from contextlib import closing


def drawing(studio, action):
    if action == "pick":
        from world3d.sketch_gpt import polygons, scene
        canvas = studio.canvas
        size = max(600, canvas.winfo_width()), max(500, canvas.winfo_height())
        faces = polygons(scene(studio.doc, "frame"), size, studio.yaw, studio.elevation)
        # Aim at a visible timber, then use the studio's own ray picker.
        for _, points, _, _, layer in reversed(faces):
            if layer == "dome":
                x, y = (round(sum(axis) / len(points)) for axis in zip(*points))
                canvas.event_generate("<ButtonPress-1>", x=x, y=y)
                canvas.event_generate("<ButtonRelease-1>", x=x, y=y)
                if studio.selected and studio.selected.startswith("D"):
                    return
        raise RuntimeError("No frame member picked")
    elif action == "cut":
        studio.cut()
        if not studio.doc.ops or studio.doc.ops[-1]["op"] != "cut":
            raise RuntimeError("Studio did not split the member")
    elif action == "undo":
        studio.undo()
        if studio.doc.ops:
            raise RuntimeError("Studio did not restore the original")
    elif action == "plan":
        studio.stage.set("living")
        studio.view(-90, 90)
    else:
        studio.stage.set(action)
        if action == "shell":
            studio.palette.set("Charcoal / oak")
        studio.redraw()


def director(studio, action):
    if action == "timeline":
        studio.select(0)
        studio.seek(0)
    elif action == "play":
        studio.play()
    elif action == "phone":
        studio.playing = False
        studio.format.set("540x960")
        studio.redraw()
    else:
        raise ValueError(action)
    if studio.status.get().startswith("Preview error"):
        raise RuntimeError(studio.status.get())


def run_tk(app, width, height):
    import tkinter as tk

    root = tk.Tk()
    root.withdraw()
    if app == "drawing":
        from world3d.sketch_gpt import Studio
        studio = Studio(root, load=False)
        step, close = drawing, root.destroy
    else:
        from world3d.cinema import default_episode
        from world3d.cinema_app import Director
        studio = Director(root, episode=default_episode())
        step, close = director, studio.close
    root.overrideredirect(True)
    root.geometry(f"{width}x{height}+0+0")
    root.deiconify()
    # A demonstration should never save a project or start an export.
    root.attributes("-disabled", True)
    commands = queue.Queue()

    def read():
        for line in sys.stdin:
            commands.put(line.strip())
        commands.put("quit")

    def execute():
        try:
            action = commands.get_nowait()
        except queue.Empty:
            root.after(35, execute)
            return
        if action == "quit":
            close()
            return
        step(studio, action)
        root.update_idletasks()
        if os.getenv("DOMESIM_PLATES"):
            from .capture import tk_plate
            tk_plate(root, app, action)
        print("SHOWCASE DONE", flush=True)
        root.after(35, execute)

    def failed(exc, value, tb):
        import traceback
        traceback.print_exception(exc, value, tb)
        close()

    root.report_callback_exception = failed
    threading.Thread(target=read, daemon=True).start()
    root.after(200, execute)
    root.after_idle(lambda: print("SHOWCASE READY", flush=True))
    root.mainloop()


def main(app, width, height):
    if app != "sketch":
        run_tk(app, width, height)
        return
    from .sketch import Sketch
    with closing(Sketch(width, height)) as browser:
        print("SHOWCASE READY", flush=True)
        for line in sys.stdin:
            if line.strip() == "quit":
                break
            browser.step(line.strip())
            if os.getenv("DOMESIM_PLATES"):
                import io
                from PIL import Image
                from .capture import save
                browser.page.wait_for_timeout(850)
                save(Image.open(io.BytesIO(browser.page.screenshot())), "sketch", line.strip())
            print("SHOWCASE DONE", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
