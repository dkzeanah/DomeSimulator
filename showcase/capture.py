"""Collect application-only source plates for the software walkthrough."""
import os
from pathlib import Path
from PIL import Image


def save(image, slug, action, sample=0):
    folder = Path(os.environ["DOMESIM_PLATES"])
    if image.convert("L").getextrema()[1] < 35:
        raise RuntimeError(f"Empty frame in {slug} {action}")
    image.convert("RGB").save(folder / f"{slug}-{action}-{sample}.jpg", quality=96, subsampling=0)


def tk_plate(root, slug, action):
    import ctypes
    from PIL import ImageGrab
    root.update_idletasks()
    hwnd = ctypes.windll.user32.GetAncestor(root.winfo_id(), 2)
    save(ImageGrab.grab(window=hwnd), slug, action)


def gl_plate(slug, action, size, sample):
    import ctypes
    width, height = size
    buf = ctypes.create_string_buffer(width * height * 4)
    ctypes.windll.opengl32.glReadPixels(0, 0, width, height, 0x1908, 0x1401, buf)
    image = Image.frombytes("RGBA", size, buf.raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    save(image, slug, action, sample)


def collect(folder, chapters=()):
    import launcher
    import tempfile
    from .player import Player
    from .plan import itinerary
    folder.mkdir(parents=True, exist_ok=True)
    os.environ["DOMESIM_PLATES"] = str(folder.resolve())

    class Recorder(Player):
        def present(self, success=True):
            if success and self.cue.app == "launcher":
                name = "fabrication" if self.cue.choice == "fabrication" else "launcher"
                def settled():
                    tk_plate(self.root, self.cue.chapter, name)
                    super(Recorder, self).present()
                self.root.after(400, settled)
                return
            super().present(success)

    with tempfile.TemporaryDirectory() as scratch:
        cues = itinerary(chapters)
        if chapters == ["launcher"]:
            cues = [c for c in itinerary() if c.app == "launcher"]
        player = Recorder(cues, Path(scratch), 0)
        launcher.main(tour=player)
        if player.result or player.index != len(player.cues):
            raise RuntimeError(f"Incomplete tour: {player.failures}")


if __name__ == "__main__":
    import sys
    collect(Path(sys.argv[1]), sys.argv[2:])
