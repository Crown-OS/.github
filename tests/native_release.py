"""Synthetic package, tarball, planning and collection tests. No release or network access."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
ACTION = ROOT / ".github/actions/native-release"
sys.path.insert(0, str(ACTION))
import release

IMAGE = "ghcr.io/test/arch-arm@sha256:" + "a" * 64
LOCK = b"sample Crown-OS/sample " + b"c" * 40 + b"\n"


def elf(arch):
    return b"\x7fELF\x02\x01" + b"\x00" * 12 + release.MACHINES[arch].to_bytes(2, "little")


def add_file(archive, name, data):
    member = tarfile.TarInfo(name)
    member.size, member.mode = len(data), 0o755
    archive.addfile(member, io.BytesIO(data))


def package(directory, arch, name="component", version="1.2-1", machine=None, metadata=None):
    path = directory / f"{name}-{version}-{arch}.pkg.tar.zst"
    info = f"pkgname = {name}\npkgver = {version}\narch = {metadata or arch}\n"
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w") as archive:
        add_file(archive, ".PKGINFO", info.encode())
        add_file(archive, "usr/bin/program", elf(arch))
        add_file(archive, "usr/lib/library.so", elf(machine or arch))
    path.write_bytes(subprocess.check_output(["zstd", "-qc"], input=data.getvalue()))
    return path


class NativeRelease(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.output = self.root / "dist"
        self.incoming = self.root / "artifacts"
        self.incoming.mkdir()
        env = patch.dict(os.environ, REPOSITORY="component", PACKAGE_NAMES="", BINARY="program",
                         GITHUB_REF_NAME="v1.2", GITHUB_REF_TYPE="tag", GITHUB_WORKSPACE=tmp.name)
        env.start()
        self.addCleanup(env.stop)

    def directory(self, arch, kind="arch"):
        path = self.incoming / f"native-{kind}-{arch}"
        path.mkdir()
        if kind == "arch":
            (path / "siblings.lock").write_bytes(LOCK)
        return path

    def test_matrix_opt_in(self):
        self.assertEqual(len(release.matrix("")["include"]), 1)
        x86, arm = release.matrix(IMAGE)["include"]
        self.assertEqual(x86["target"], "x86_64-unknown-linux-gnu")
        self.assertEqual(arm["target"], "aarch64-unknown-linux-gnu")
        self.assertEqual(arm["runner"], "ubuntu-24.04-arm")
        self.assertEqual(arm["image"], IMAGE)
        for invalid in ["arch:latest", "arch@sha256:abc", IMAGE + "\nextra", IMAGE.replace("a" * 64, "0" * 64)]:
            with self.assertRaises(ValueError):
                release.matrix(invalid)

    def test_legacy_x86_without_siblings(self):
        directory = self.directory("x86_64")
        (directory / "siblings.lock").write_bytes(b"")
        pkg = package(directory, "x86_64")
        release.verify(directory, "arch", "x86_64", False)
        release.collect("arch", release.matrix(""), self.incoming, self.output)
        self.assertEqual(sorted(p.name for p in self.output.iterdir()), [pkg.name, pkg.name + ".sha256"])

    def test_two_packages_two_architectures_and_one_lock(self):
        os.environ["PACKAGE_NAMES"] = "component snapd"
        os.environ["UPSTREAM_NAMES"] = "snapd"
        for arch in release.MACHINES:
            directory = self.directory(arch)
            package(directory, arch)
            package(directory, arch, "snapd", "2.78-1")
            release.verify(directory, "arch", arch, False)
        release.collect("arch", release.matrix(IMAGE), self.incoming, self.output)
        self.assertEqual(len(list(self.output.glob("*.pkg.tar.zst"))), 4)
        self.assertEqual(len(list(self.output.glob("*.sha256"))), 4)
        self.assertEqual((self.output / "siblings.lock").read_bytes(), LOCK)
        checksums = sorted(p.name for p in self.output.glob("*.sha256"))
        subprocess.run(["sha256sum", "--quiet", "-c", *checksums], cwd=self.output, check=True)

    def test_split_packages_must_match_the_tag(self):
        os.environ["PACKAGE_NAMES"] = "component setup"
        directory = self.directory("x86_64")
        package(directory, "x86_64")
        package(directory, "x86_64", "setup", "1.3-1")
        with self.assertRaisesRegex(ValueError, "does not match the tag"):
            release.verify(directory, "arch", "x86_64", False)
        for invalid in ["component", "missing", "setup component"]:
            os.environ["UPSTREAM_NAMES"] = invalid
            with self.assertRaisesRegex(ValueError, "Upstream names"):
                release.verify(directory, "arch", "x86_64", False)

    def test_mixed_elf_and_mislabeled_packages_fail(self):
        directory = self.directory("aarch64")
        for data in [dict(machine="x86_64"), dict(metadata="x86_64")]:
            pkg = package(directory, "aarch64", **data)
            with self.assertRaises(ValueError):
                release.inspect_package(pkg, "aarch64")
        pkg = package(directory, "aarch64")
        renamed = pkg.rename(directory / "other.pkg.tar.zst")
        with self.assertRaises(ValueError):
            release.inspect_package(renamed, "aarch64")

    def test_partial_matrix_and_changed_siblings_or_digest_stop_publication(self):
        x86 = self.directory("x86_64")
        package(x86, "x86_64")
        release.verify(x86, "arch", "x86_64", False)
        with self.assertRaises(ValueError):
            release.collect("arch", release.matrix(IMAGE), self.incoming, self.output)
        arm = self.directory("aarch64")
        pkg = package(arm, "aarch64")
        release.verify(arm, "arch", "aarch64", False)
        (arm / "siblings.lock").write_bytes(b"")
        with self.assertRaises(ValueError):
            release.collect("arch", release.matrix(IMAGE), self.incoming, self.output)
        (arm / "siblings.lock").write_bytes(LOCK)
        (arm / (pkg.name + ".sha256")).write_text("changed")
        with self.assertRaises(ValueError):
            release.collect("arch", release.matrix(IMAGE), self.incoming, self.output)
        self.assertFalse(self.output.exists())

    def test_mismatched_versions_stop_publication(self):
        for arch, version in zip(release.MACHINES, ["1.2-1", "1.2-2"]):
            directory = self.directory(arch)
            package(directory, arch, version=version)
            release.verify(directory, "arch", arch, False)
        with self.assertRaises(ValueError):
            release.collect("arch", release.matrix(IMAGE), self.incoming, self.output)
        self.assertFalse(self.output.exists())

    def test_native_binary_draft_has_two_tarballs(self):
        for arch in release.MACHINES:
            path = self.directory(arch, "binary")
            name = f"program-v1.2-{arch}-unknown-linux-gnu"
            with tarfile.open(path / (name + ".tar.gz"), "w:gz") as archive:
                add_file(archive, name + "/program", elf(arch))
            release.verify(path, "binary", arch, False)
        release.collect("binary", release.matrix(IMAGE), self.incoming, self.output)
        self.assertEqual(len(list(self.output.glob("*.tar.gz"))), 2)
        self.assertEqual(len(list(self.output.glob("*.sha256"))), 2)

    def test_generated_and_extra_recipes(self):
        caller = self.root / "component"
        extra = caller / "packaging/snapd"
        extra.mkdir(parents=True)
        (extra / "PKGBUILD").write_text("pkgver=2.78\n")
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        out = self.root / "out"
        out.mkdir()
        metadata = json.dumps({"target_directory": "/build/target", "packages": [
            {"name": "component", "targets": [{"kind": ["bin"], "name": "app"}]}
        ]})
        for name, operation in {
            "rustc": 'echo "host: $TARGET_ARCH-unknown-linux-gnu"',
            "cargo": f"""if [[ $1 == metadata ]]; then echo '{metadata}'; fi""",
            "ldd": "echo 'libc.so.6 => /usr/lib/libc.so.6'",
            "pacman": "echo glibc",
            "makepkg": 'cp PKGBUILD "$PKGDEST/$(basename "$PWD")"',
        }.items():
            command = bin_dir / name
            command.write_text("#!/bin/bash\n" + operation + "\n")
            command.chmod(0o755)
        env = dict(os.environ, CROWNOS_PACKAGE_DIR=str(out), TARGET_ARCH="aarch64",
                   PATH=str(bin_dir) + ":" + os.environ["PATH"], EXTRA_DEPENDS="polkit",
                   CUSTOM_PKGBUILD="", EXTRA_PKGBUILD="packaging/snapd")
        subprocess.run(["bash", ACTION / "package.sh", "arch"], env=env, check=True)
        recipe = (out / "pkgbuild").read_text()
        self.assertIn("arch=(aarch64)", recipe)
        self.assertIn("pkgver=1.2", recipe)
        self.assertIn("glibc polkit", recipe)
        self.assertIn("/build/target/release/app", recipe)
        self.assertEqual((out / "snapd").read_text(), "pkgver=2.78\n\noptions+=(!debug)\n")
        (caller / "PKGBUILD").write_text("pkgver=0\noptions=(!strip)\n")
        env.update(CUSTOM_PKGBUILD=".", EXTRA_PKGBUILD="")
        subprocess.run(["bash", ACTION / "package.sh", "arch"], env=env, check=True)
        self.assertEqual((out / "component").read_text(),
                         "pkgver=1.2\noptions=(!strip)\n\noptions+=(!debug)\n")
        env.update(CUSTOM_PKGBUILD="packaging/snapd", EXTRA_PKGBUILD="")
        subprocess.run(["bash", ACTION / "package.sh", "arch"], env=env, check=True)
        self.assertTrue((out / "snapd").read_text().startswith("pkgver=1.2\n"))
        (caller / "target/release").mkdir(parents=True)
        (caller / "target/release/program").write_bytes(elf("aarch64"))
        env.update(GITHUB_REF_TYPE="branch", GITHUB_REF_NAME="fix/short-description")
        subprocess.run(["bash", ACTION / "package.sh", "binary"], env=env, check=True)
        with patch.dict(os.environ, env):
            release.inspect_binary(out / "program-fix-short-description-aarch64-unknown-linux-gnu.tar.gz", "aarch64")

    def test_upload_and_dispatch_once_and_reject_stale_tag(self):
        workflow = yaml.safe_load((ROOT / ".github/workflows/arch-package.yml").read_text())
        publish = workflow["jobs"]["publish"]["steps"][-1]["run"]
        notify = workflow["jobs"]["notify-iso"]["steps"][0]["run"]
        self.output.mkdir()
        for arch in release.MACHINES:
            (self.output / f"component-1.2-1-{arch}.pkg.tar.zst").touch()
        fake = self.root / "gh"
        fake.write_text("""#!/bin/bash
if [[ "$1 $2" == 'release view' ]]; then
    [[ -n $EXISTING ]] || exit 1
    echo "$EXISTING"
else
    echo "$*" >> calls
fi
""")
        fake.chmod(0o755)
        env = dict(os.environ, PATH=str(self.root) + ":" + os.environ["PATH"],
                   GITHUB_REPOSITORY="test/component", GH_TOKEN="synthetic", EXISTING="")
        for step in [publish, notify]:
            subprocess.run(["bash", "-e", "-c", step], check=True, cwd=self.root, env=env)
        calls = (self.root / "calls").read_text().splitlines()
        self.assertEqual(len(calls), 2)
        self.assertTrue(calls[0].startswith("release create v1.2"))
        self.assertIn("-x86_64.pkg.tar.zst", calls[0])
        self.assertIn("-aarch64.pkg.tar.zst", calls[0])
        self.assertIn("event_type=component-updated", calls[1])
        env["EXISTING"] = "old-1-1-aarch64.pkg.tar.zst"
        result = subprocess.run(["bash", "-e", "-c", publish], cwd=self.root, env=env, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.root / "calls").read_text().splitlines(), calls)

    def test_workflow_publishes_only_after_every_native_worker(self):
        for filename, build, publish in [("arch-package", "package", "publish"), ("release", "build", "release")]:
            text = (ROOT / f".github/workflows/{filename}.yml").read_text()
            jobs = yaml.safe_load(text)["jobs"]
            self.assertEqual(jobs[build]["runs-on"], "${{ matrix.runner }}")
            self.assertEqual(jobs[publish]["needs"], ["plan", build])
            self.assertEqual(jobs[publish]["if"], "github.ref_type == 'tag'")
            self.assertEqual(jobs[publish]["permissions"]["contents"], "write")
            self.assertIn("vars.CROWNOS_ARM64_BUILD_IMAGE", text)
            if filename == "arch-package":
                self.assertEqual(jobs["notify-iso"]["needs"], "publish")
                self.assertEqual(text.count("event_type=component-updated"), 1)


if __name__ == "__main__":
    unittest.main()
