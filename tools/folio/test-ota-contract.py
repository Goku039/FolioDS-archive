"""Build a disposable signed Plus package and run the production OTA contract."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
from package import pack

here = Path(__file__).resolve().parent
repo = here.parents[1]
with TemporaryDirectory(prefix="folio-ota-") as tmp:
    work = Path(tmp)
    version = (repo / "VERSION").read_text().strip()
    meta = work / "meta"
    boot = work / "boot"
    payload = work / "payload"
    for d in (meta, payload, boot/"a", boot/"b", boot/"extlinux"):
        d.mkdir(parents=True)
    dt = "rk3568-anbernic-rg-ds-plus"
    template = (repo/"buildroot/board/rgds/extlinux.conf.in").read_text()
    (boot/"extlinux/extlinux.conf").write_text(template.replace("@DTB@", dt))
    for d in (boot/"a", boot/"b", payload):
        (d/"boot-confirm").write_text("1\n")
        (d/"Image").write_bytes(b"previous kernel" if d != payload else b"new kernel")
        (d/(dt+".dtb")).write_bytes(b"device tree")
    (meta/"version").write_text(version+"\n")
    (payload/"VERSION").write_text(version+"\n")
    (payload/"board").write_text("rgds-plus\n")
    with (payload/"rootfs.squashfs").open("wb") as f:
        for i in range(7):
            f.write(bytes([i+1]) * (16*1024**2))
    key = work/"test.pem"
    subprocess.run(["openssl","genpkey","-algorithm","ED25519","-out",key],check=True)
    subprocess.run(["openssl","pkey","-in",key,"-pubout","-out",meta/"folio.pub"],check=True)
    package = pack(payload,key,work)
    key.unlink()
    subprocess.run([sys.executable,here/"test-update.py",work,package,"--interruptions","--fixture"],check=True)
