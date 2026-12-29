"""Collect independent labels in a disposable host emulator test."""
from contextlib import contextmanager
from pathlib import Path
import subprocess


class Session:
    def __init__(self, process, directory):
        self.process = process
        self.env = {"BANANA_COMPANION": str(directory / "mem"),
                    "BANANA_COMPANION_OVERLAY": str(directory / "picture")}
        self.rows = []
        self.name = directory.name

    def sample(self, read_screen):
        """Use a stable visual label. None is an explicit negative control."""
        label = read_screen()
        self.process.stdin.write("sample\n")
        self.process.stdin.flush()
        name = self.process.stdout.readline().strip()
        if not name.endswith(".ram"):
            raise RuntimeError("capture failed")
        if label != read_screen():
            raise RuntimeError("screen changed during capture, discard this sample")
        self.rows.append([label, self.name + "/" + name])


@contextmanager
def capture(binary, directory):
    """Start before the emulator. Put the manifest in directory.parent."""
    directory = Path(directory).absolute()
    with subprocess.Popen([binary, directory], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, text=True) as process:
        try:
            if process.stdout.readline() != "ready\n":
                raise RuntimeError("capture could not start")
            yield Session(process, directory)
        finally:
            process.stdin.close()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
