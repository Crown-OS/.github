"""Plan native jobs and inspect the artifacts again on the publishing runner."""

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tarfile


MACHINES = {"x86_64": 62, "aarch64": 183}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def matrix(arm_image):
    targets = [("x86_64", "ubuntu-latest", "archlinux:latest")]
    if arm_image:
        require(
            re.fullmatch(r"[a-z0-9][a-z0-9._:/-]*@sha256:[a-f0-9]{64}", arm_image)
            and not arm_image.endswith("0" * 64),
            "CROWNOS_ARM64_BUILD_IMAGE must be a container reference pinned by SHA-256",
        )
        targets.append(("aarch64", "ubuntu-24.04-arm", arm_image))
    return {"include": [
        {"arch": arch, "runner": runner, "image": image, "target": f"{arch}-unknown-linux-gnu"}
        for arch, runner, image in targets
    ]}


def check_elf(header, arch, name):
    require(
        len(header) == 20 and header[:6] == b"\x7fELF\x02\x01"
        and int.from_bytes(header[18:20], "little") == MACHINES[arch],
        f"{name} is not a native {arch} ELF64 file",
    )


def inspect_package(path, arch):
    fields = {}
    binaries = 0
    with subprocess.Popen(["zstd", "-qdc", "--", path], stdout=subprocess.PIPE) as proc:
        with tarfile.open(fileobj=proc.stdout, mode="r|") as package:
            for member in package:
                if not member.isfile():
                    continue
                stream = package.extractfile(member)
                if PurePosixPath(member.name) == PurePosixPath(".PKGINFO"):
                    require(not fields and member.size <= 1024 * 1024, "Invalid .PKGINFO")
                    for line in stream.read().decode().splitlines():
                        field, _, value = line.partition(" = ")
                        if field in ("pkgname", "pkgver", "arch"):
                            require(field not in fields, f"Duplicate {field} in .PKGINFO")
                            fields[field] = value
                else:
                    header = stream.read(20)
                    if header.startswith(b"\x7fELF"):
                        check_elf(header, arch, member.name)
                        binaries += 1
        while proc.stdout.read(65536):
            pass
        require(proc.wait() == 0, f"Cannot decompress {path.name}")
    name = fields.get("pkgname", "")
    version = fields.get("pkgver", "")
    require(re.fullmatch(r"[a-z0-9][a-z0-9@._+-]*", name), "Invalid package name")
    require(re.fullmatch(r"[a-zA-Z0-9+._]+-[0-9.]+", version), "Invalid package version")
    require(fields.get("arch") == arch and binaries, f"Missing or incompatible {arch} package")
    require(path.name == f"{name}-{version}-{arch}.pkg.tar.zst", "Filename disagrees with .PKGINFO")
    return name, version


def inspect_binary(path, arch):
    binary = os.environ["BINARY"]
    tag = os.environ["GITHUB_REF_NAME"].replace("/", "-")
    base = f"{binary}-{tag}-{arch}-unknown-linux-gnu"
    require(path.name == f"{base}.tar.gz", "Unexpected binary tarball name")
    found = False
    with tarfile.open(path, mode="r|gz") as archive:
        for member in archive:
            if member.isdir() and member.name == base:
                continue
            require(member.isfile() and member.name in {
                f"{base}/{binary}", f"{base}/README.md", f"{base}/LICENSE"
            }, "Unexpected tarball member")
            if member.name == f"{base}/{binary}":
                require(not found and member.mode & 0o111, "Expected one executable")
                check_elf(archive.extractfile(member).read(20), arch, binary)
                found = True
    require(found, "Missing binary in tarball")
    return binary, tag


def verify(directory, kind, arch, receiving):
    require(arch in MACHINES and kind in ("arch", "binary"), "Unknown artifact format")
    require(directory.is_dir() and not directory.is_symlink(), "Missing artifact directory")
    require(all(p.is_file() and not p.is_symlink() for p in directory.iterdir()), "Invalid artifact type")
    remaining = set(directory.iterdir())
    lock = b""
    if kind == "arch":
        lockfile = directory / "siblings.lock"
        lock = lockfile.read_bytes()
        remaining.remove(lockfile)
        for line in lock.decode().splitlines():
            require(re.fullmatch(r"[\w.-]+ Crown-OS/[\w.-]+ [0-9a-f]{40}", line), "Bad siblings.lock")
        names = (os.getenv("PACKAGE_NAMES") or os.environ["REPOSITORY"]).split()
        upstream = set(os.getenv("UPSTREAM_NAMES", "").split())
        require(upstream < set(names) and os.environ["REPOSITORY"] not in upstream,
                "Upstream names must be declared extras, separate from the component")
        inspect = inspect_package
        suffix = ".pkg.tar.zst"
    else:
        names = [os.environ["BINARY"]]
        inspect = inspect_binary
        suffix = ".tar.gz"
    versions = {}
    for asset in sorted(directory.glob("*" + suffix)):
        name, version = inspect(asset, arch)
        require(name not in versions, f"More than one {arch} package for {name}")
        if kind == "arch" and name not in upstream and os.environ["GITHUB_REF_TYPE"] == "tag":
            tag = os.environ["GITHUB_REF_NAME"].removeprefix("v").replace("-", "_")
            require(version.rsplit("-", 1)[0] == tag, "Package version does not match the tag")
        versions[name] = version
        with asset.open("rb") as contents:
            digest = hashlib.file_digest(contents, "sha256").hexdigest()
        checksum = f"{digest}  {asset.name}\n"
        sidecar = directory / (asset.name + ".sha256")
        if receiving:
            require(sidecar.read_text() == checksum, f"Checksum mismatch for {asset.name}")
            remaining.remove(sidecar)
        else:
            with sidecar.open("x") as output:
                output.write(checksum)
        remaining.remove(asset)
    require(not remaining and versions and sorted(versions) == sorted(names),
            f"Expected exactly {names} on {arch}, got {sorted(versions)}")
    return versions, lock


def collect(kind, selection, incoming, output):
    entries = selection["include"]
    image = entries[1]["image"] if len(entries) == 2 else ""
    require(selection == matrix(image), "Invalid native release matrix")
    directories = {
        incoming / f"native-{kind}-{entry['arch']}": entry["arch"] for entry in entries
    }
    require(set(incoming.iterdir()) == set(directories), "Missing or unexpected native artifacts")
    identities = [verify(path, kind, arch, True) for path, arch in directories.items()]
    require(all(identity == identities[0] for identity in identities),
            "Native builds disagree on package versions or sibling commits")
    output.mkdir()
    for directory in directories:
        for asset in directory.iterdir():
            if asset.name != "siblings.lock":
                shutil.copyfile(asset, output / asset.name)
    if identities[0][1]:
        (output / "siblings.lock").write_bytes(identities[0][1])


def main(phase):
    if phase == "plan":
        targets = matrix(os.getenv("ARM_IMAGE", ""))
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            print("matrix=" + json.dumps(targets, separators=(",", ":")), file=output)
    elif phase.startswith("verify-"):
        verify(Path("out"), phase.removeprefix("verify-"), os.environ["TARGET_ARCH"], False)
    elif phase.startswith("collect-"):
        collect(phase.removeprefix("collect-"), json.loads(os.environ["RELEASE_MATRIX"]),
                Path("artifacts"), Path("dist"))
    else:
        raise ValueError("Unknown release phase")


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except (OSError, ValueError, KeyError, tarfile.TarError) as error:
        sys.exit(f"::error::{error}")
