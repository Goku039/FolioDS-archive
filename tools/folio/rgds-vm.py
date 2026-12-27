#!/usr/bin/env python3
"""Boot a packaged RG DS Plus image in a disposable QEMU virt machine."""
import argparse
import gzip
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile


def run(*args):
    subprocess.run(args, check=True)


def prepare(image, game, tmp):
    # The guest is only given new, ordinary files made inside this directory.
    system = tmp / "system.sd"
    games = tmp / "games.sd"
    with gzip.open(image, "rb") as src, system.open("xb") as disk:
        while chunk := src.read(1024**2):
            if disk.tell() + len(chunk) > 2**31:
                raise ValueError("Image exceeds the 2 GiB test card")
            disk.write(chunk)
        disk.truncate(2**31)
    with games.open("xb") as disk:
        disk.truncate(128 * 1024**2)
    run("mformat", "-i", games, "-F", "::")
    run("mmd", "-i", games, "::/roms", "::/roms/nds")
    run("mcopy", "-i", games, game, "::/roms/nds/Orchard.nds")
    boot = f"{system}@@16777216"
    conf = tmp / "extlinux.conf"
    run("mcopy", "-i", boot, "::/extlinux/extlinux.conf", conf)
    slots = [line.split()[1:] for line in conf.read_text().splitlines()
             if line.split()[:1] == ["DEFAULT"]]
    if slots not in ([["a"]], [["b"]]):
        raise ValueError("Expected Folio extlinux slot a or b")
    slot = slots[0][0]
    run("mcopy", "-i", boot, f"::/{slot}/Image", tmp / "Image.lz4")
    run("lz4", "-dq", tmp / "Image.lz4", tmp / "Image")
    return slot


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024**2):
            h.update(chunk)
    return h.digest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="Folio DS Test 4 or later .img.gz")
    parser.add_argument("orchard", type=Path, help="Orchard.nds from the kit")
    parser.add_argument("--headless", action="store_true", help="text QEMU monitor on stdin")
    args = parser.parse_args()
    for tool in ("qemu-system-aarch64", "mformat", "mmd", "mcopy", "lz4"):
        if not shutil.which(tool):
            parser.error(f"missing {tool}")
    image, game = args.image.resolve(), args.orchard.resolve()
    if not image.is_file() or not game.is_file() or game.suffix.lower() != ".nds":
        parser.error("use ordinary files for the image and the .nds")
    with tempfile.TemporaryDirectory(prefix="folio-") as folder:
        tmp = Path(folder).resolve()
        slot = prepare(image, game, tmp)
        before = digest(tmp / "games.sd")
        print("Temporary cards only. All changes will be discarded on exit.", flush=True)
        opts = (["-display", "none", "-monitor", "stdio", "-serial", "file:boot.log"]
                if args.headless else ["-display", "gtk", "-monitor", "none", "-serial", "stdio"])
        cmd = [
            "qemu-system-aarch64", "-M", "virt", "-cpu", "cortex-a55", "-smp", "4",
            "-m", "1024", "-kernel", "Image", "-append",
            f"root=PARTLABEL=banana-root-{slot} rootfstype=squashfs ro rootwait loglevel=4 "
            "console=ttyAMA0 video=Virtual-1:1024x768e video=Virtual-2:1024x768e "
            "banana.console=1 banana.top=Virtual-2 banana.touch=virtio",
            "-device", "sdhci-pci", "-drive", "if=none,id=sd,file=system.sd,format=raw",
            "-device", "sd-card,drive=sd",
            "-device", "virtio-gpu-pci,id=gpu,max_outputs=2,xres=1024,yres=768",
            "-device", "virtio-keyboard-pci", "-device", "virtio-tablet-pci",
            "-device", "sdhci-pci", "-drive", "if=none,id=sd2,file=games.sd,format=raw",
            "-device", "sd-card,drive=sd2", "-nic", "none", "-no-reboot", *opts,
        ]
        result = subprocess.run(cmd, cwd=tmp)
        if args.headless and (tmp / "boot.log").exists():
            print((tmp / "boot.log").read_text(errors="replace"))
        if digest(tmp / "games.sd") != before:
            raise SystemExit("Virtual games card changed during this session")
        print("Virtual games card unchanged.")
        result.check_returncode()


if __name__ == "__main__":
    main()
