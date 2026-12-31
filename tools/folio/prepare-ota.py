"""Turn one reviewed Buildroot Plus archive into two signed GitHub release assets, offline."""
import argparse
import re
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

from cryptography.hazmat.primitives import serialization as keys
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from package import digest, pack

here = Path(__file__).resolve().parent
repo = here.parents[1]
system = repo / "system/rootfs"
board = "rgds-plus"
dtb = "rk3568-anbernic-rg-ds-plus.dtb"
limits = {"VERSION": 64, "board": 64, "boot-confirm": 16, "Image": 32 << 20,
          dtb: 1 << 20, "rootfs.squashfs": 256 << 20, "sha256sums": 2048}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unpack(source, folder, stem):
    # Read only Buildroot's known regular members. Never unpack paths chosen by the tar.
    seen = set()
    with tarfile.open(source, "r:") as archive:
        for item in archive:
            if item.isdir() and item.name == stem:
                continue
            name = item.name.removeprefix(stem + "/")
            require(item.name == stem + "/" + name and name in limits and name not in seen
                    and item.isreg() and not item.issparse() and 0 < item.size <= limits[name],
                    "Unexpected or repeated Buildroot archive member")
            seen.add(name)
            with archive.extractfile(item) as src, (folder/name).open("xb") as out:
                shutil.copyfileobj(src, out)
    require(seen == set(limits), "Incomplete Buildroot archive")
    expected = sorted(digest(folder/n).hexdigest() + "  " + n
                      for n in ("Image", dtb, "rootfs.squashfs", "boot-confirm"))
    require(sorted((folder/"sha256sums").read_text().splitlines()) == expected, "Payload checksum mismatch")


def prepare(source, expected, key, output):
    version = (repo/"VERSION").read_text().strip()
    require(re.fullmatch(r"0\.9\.0-folio\.[1-9][0-9]{0,6}", version), "Unsupported Folio version")
    stem = f"banana-{board}-{version}.update"
    require(source.is_file() and not source.is_symlink() and source.name == stem + ".tar"
            and source.stat().st_size <= 290 << 20, "Expected the corresponding Plus CI archive")
    require(not output.exists() and not output.is_symlink(), "Use a new output directory")
    with tempfile.TemporaryDirectory(prefix="folio-sign-") as tmp:
        work = Path(tmp)
        snapshot = work/"input.tar"
        shutil.copyfile(source, snapshot)
        require(digest(snapshot).hexdigest() == expected, "Does not match the CI job digest")
        payload = work/"payload"
        payload.mkdir()
        unpack(snapshot, payload, stem)
        root = payload/"rootfs.squashfs"

        def read(path):
            return subprocess.check_output(["unsquashfs", "-processors", "1", "-cat", root, path])

        for name, value in (("VERSION", version), ("board", board), ("boot-confirm", "1")):
            require((payload/name).read_bytes() == (value+"\n").encode(), f"Invalid {name}")
        for name, member in (("version", "VERSION"), ("board", "board")):
            require(read("etc/banana/" + name) == (payload/member).read_bytes(),
                    f"System and package disagree on {name}")
        public = system/"etc/banana/folio.pub"
        for path in ("etc/banana/folio.pub", "usr/libexec/banana/update", "usr/libexec/banana/boot-guard"):
            require(read(path) == (system/path).read_bytes(), f"Unexpected {path} in the new slot")
        require(read("usr/libexec/banana/folio-unpack").startswith(b"\x7fELF"), "Missing device verifier")
        signer = keys.load_pem_private_key(key.read_bytes(), password=None)
        require(isinstance(signer, Ed25519PrivateKey) and signer.public_key().public_bytes(
            keys.Encoding.PEM, keys.PublicFormat.SubjectPublicKeyInfo) == public.read_bytes(),
            "Signing key does not match the installed Folio public key")
        assets = work/"assets"
        assets.mkdir()
        package = pack(payload, key, assets)
        verifier = work/"verify"
        subprocess.run(["cc", "-O2", here/"unpack.c", "-lcrypto", "-o", verifier], check=True)
        manifest = subprocess.check_output([verifier, public, package]).decode().splitlines()
        require(manifest == [digest(payload/n).hexdigest() + "  " + n for n in
                ("board", "VERSION", "boot-confirm", dtb, "Image", "rootfs.squashfs")], "Signed manifest mismatch")
        output.mkdir()
        for path in sorted(assets.iterdir()):
            target = output/path.name
            with path.open("rb") as src, target.open("xb") as dst:
                shutil.copyfileobj(src, dst)
            require(digest(path).digest() == digest(target).digest(), "Output copy failed")
    print(f"Verified assets for v{version} in {output}. Nothing was uploaded.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("expected", help="SHA-256 of the unsigned archive from the reviewed image job log")
    cli.add_argument("key", type=Path, help="Publisher's offline signing key")
    cli.add_argument("output", type=Path)
    prepare(**vars(cli.parse_args()))
