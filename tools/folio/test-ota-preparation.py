"""Buildroot layout -> offline signing -> device verifier, with disposable inputs only."""
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tarfile
import tempfile

from package import digest

here = Path(__file__).resolve().parent
repo = here.parents[1]
with tempfile.TemporaryDirectory(prefix="folio-release-test-") as tmp:
    work = Path(tmp)
    # Run the unmodified CLI against a synthetic checkout with its own trust anchor.
    tools = work/"tools/folio"
    tools.mkdir(parents=True)
    for name in ("prepare-ota.py", "package.py", "unpack.c"):
        shutil.copy(here/name, tools)
    version = (repo/"VERSION").read_text().strip()
    stem = f"banana-rgds-plus-{version}.update"
    source = work/(stem+".tar")
    (work/"VERSION").write_text(version+"\n")
    system = work/"system/rootfs"
    scripts = system/"usr/libexec/banana"
    meta = system/"etc/banana"
    scripts.mkdir(parents=True)
    meta.mkdir(parents=True)
    for name in ("update", "boot-guard"):
        shutil.copy(repo/"system/rootfs/usr/libexec/banana"/name, scripts)
    sp.run(["cc", tools/"unpack.c", "-lcrypto", "-o", scripts/"folio-unpack"], check=True)
    key = work/"temporary.pem"
    other = work/"other.pem"
    for file in (key, other):
        sp.run(["openssl", "genpkey", "-algorithm", "ED25519", "-out", file], check=True)
    sp.run(["openssl", "pkey", "-in", key, "-pubout", "-out", meta/"folio.pub"], check=True)
    (meta/"board").write_text("rgds-plus\n")
    shutil.copy(work/"VERSION", meta/"version")
    raw = work/stem
    raw.mkdir()
    shutil.copy(work/"VERSION", raw)
    shutil.copy(meta/"board", raw)
    (raw/"boot-confirm").write_text("1\n")
    (raw/"Image").write_bytes(b"test kernel")
    dtb = "rk3568-anbernic-rg-ds-plus.dtb"
    (raw/dtb).write_bytes(b"fixture")
    sp.run(["mksquashfs", system, raw/"rootfs.squashfs", "-processors", "1", "-noappend", "-quiet"], check=True)
    (raw/"sha256sums").write_bytes(sp.check_output(
        ["sha256sum", "Image", dtb, "rootfs.squashfs", "boot-confirm"], cwd=raw))
    sp.run(["tar", "-cf", source, stem], cwd=work, check=True)
    output = work/"release"

    def run(signing=key, expected=None, failure=None):
        result = sp.run([sys.executable, tools/"prepare-ota.py", source, expected or digest(source).hexdigest(),
                         signing, output], capture_output=True, text=True)
        if failure:
            assert result.returncode and failure in result.stderr and not output.exists(), result.stderr
        else:
            assert result.returncode == 0, result.stderr

    run(expected="0"*64, failure="CI job digest")
    run(signing=other, failure="Signing key does not match")
    (raw/"Image").write_bytes(b"incorrect kernel")
    sp.run(["tar", "-cf", source, stem], cwd=work, check=True)
    run(failure="Payload checksum mismatch")
    (raw/"Image").write_bytes(b"test kernel")
    sp.run(["tar", "-cf", source, stem], cwd=work, check=True)
    with tarfile.open(source, "a") as archive:
        archive.add(raw/"board", arcname=stem+"/board")
    run(failure="repeated Buildroot")
    sp.run(["tar", "-cf", source, stem], cwd=work, check=True)
    run()
    package = output/source.name
    assert sorted(p.name for p in output.iterdir()) == ["SHA256SUMS-rgds-plus.txt", package.name]
    assert (output/"SHA256SUMS-rgds-plus.txt").read_text() == digest(package).hexdigest()+"  "+package.name+"\n"
    restored = work/"staged"
    restored.mkdir()
    sp.check_output([scripts/"folio-unpack", meta/"folio.pub", package, restored])
    for name in ("Image", dtb, "board", "VERSION", "boot-confirm", "rootfs.squashfs"):
        assert (restored/name).read_bytes() == (raw/name).read_bytes()
    print("PASS reviewed CI input, digest, duplicate detection, signing key and byte-for-byte OTA payload")
