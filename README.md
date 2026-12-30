# Crown-OS/.github

This repository holds the [CrownOS GitHub profile](profile/README.md), reusable
GitHub Actions workflows and default community files. GitHub uses the default
files when a repository has no file of its own.

- [Contribution guide](CONTRIBUTING.md)
- [Code of Conduct](CODE_OF_CONDUCT.md)
- [Security policy](SECURITY.md)

## Source and releases

The [CrownOS source workspace](https://github.com/Crown-OS/crownos) lists the
component repositories as Git submodules. Follow its
[development guide](https://github.com/Crown-OS/crownos/blob/main/CONTRIBUTING.md)
to clone a component and its dependencies with `just setup`.

Rust components manage their dependencies in their own Cargo manifests.
Sibling path dependencies point to local checkouts. If a Crown-OS dependency
uses a Git URL, the component's top-level Cargo manifest must also patch that
URL to its local checkout. Run `just check` from the source workspace to check
the patches and lockfiles.

The ISO build takes its package versions from
[`crownos-iso/components.toml`](https://github.com/Crown-OS/crownos-iso/blob/main/components.toml).
A component tag publishes its package. A change to the ISO manifest pins that
package for testing. A CrownOS ISO tag delivers the tested package set to the
stable update channel. See the
[ISO publishing guide](https://github.com/Crown-OS/crownos-iso/blob/main/docs/publishing.md)
and the [latest ISO release](https://github.com/Crown-OS/crownos-iso/releases/latest).

## Reusable workflows

| Workflow | Use |
| --- | --- |
| [`rust.yml`](.github/workflows/rust.yml) | Check formatting, build, run advisory Clippy with `-D warnings`, and run tests in an Arch Linux container. |
| [`arch-package.yml`](.github/workflows/arch-package.yml) | Build Rust binaries, publish an Arch package on a component tag, and optionally ask the ISO repository to open a pinning PR. Components can supply one or more PKGBUILDs for extra files and install steps. |
| [`shell.yml`](.github/workflows/shell.yml) | Run ShellCheck on shell scripts. Used by the ISO and icon theme repositories. |
| [`web.yml`](.github/workflows/web.yml) | Install dependencies with Bun, check with Biome and build the CrownOS website with Next.js. |
| [`android.yml`](.github/workflows/android.yml) | Assemble a debug APK and run Gradle unit tests. CrownLink for Android uses its own JVM 21 workflow. |
| [`release.yml`](.github/workflows/release.yml) | Build native Linux binaries on Ubuntu and attach the tarballs and checksums to one draft GitHub release. |
| [`publish.yml`](.github/workflows/publish.yml) | Check a crate's version against its tag, dry-run publication and publish to crates.io. Workspace callers pass their crate names in publish order. |
| [`self-check.yml`](.github/workflows/self-check.yml) | Validate the YAML and lint the workflows in this repository. |

A component can call the shared Rust workflow from its own
`.github/workflows/ci.yml`.

```yaml
name: CI
on:
  push:
    branches: [main]
  pull_request:

jobs:
  ci:
    uses: Crown-OS/.github/.github/workflows/rust.yml@main
```

The Rust and Arch packaging workflows use
[`prepare-workspace`](.github/actions/prepare-workspace/action.yml). The action
installs the native build packages and Rust 1.100.0 by default. It checks out the
caller and clones missing sibling path dependencies next to it, including
dependencies of those siblings. A repository can select a toolchain with
`rust-toolchain.toml`. The `packages` input adds pacman packages. The
`aliases` input of the action and Arch packaging workflow maps a local
directory to its GitHub repository, for example `llts-protocol=lls-protocol`.

Set `dbus: true` for tests that need a D-Bus session, as in `crownotify`. Set
`test: false` when the caller runs tests in a separate job. Clippy findings
appear in the job summary and remain advisory in the shared Rust workflow.
Check the component's own workflow for any stricter checks.

## Native component releases

Both `arch-package.yml` and `release.yml` build x86-64 by default. To add ARM64, set the caller's repository or organization Actions variable `CROWNOS_ARM64_BUILD_IMAGE` to a trusted Arch Linux ARM container reference with its complete `sha256` digest. The format is `registry/owner/image@sha256:<64 lowercase hex digits>`. Leave the variable unset for x86-64 only. A tag-only container reference or an invalid digest stops the plan before a build can start.

The ARM runner is `ubuntu-24.04-arm`. The Arch container must run natively on AArch64, supply Bash and working signed pacman repositories, and configure `makepkg` for `aarch64` and `.pkg.tar.zst` output. It must be readable by the runner at job start. The x86-64 package job still uses `archlinux:latest`. The standalone tarball workflow uses the same architecture selection and native Ubuntu runners. It does not use the Arch container.

Use an unprivileged build job for each architecture. The workflow checks the kernel architecture and Rust host triple, then inspects the packages and every ELF header. It compares each filename with `.PKGINFO`. The publication job checks each digest again, requires the same package names, versions and sibling commits on both architectures, and refuses incomplete groups. The two halves of a release must use the same tag. If a sibling branch changes between checkouts, rerun all jobs for the tag.

### Build a component

Call the reusable workflow from the component repository. The default recipe uses the workspace binary targets and their required Cargo features. The `depends` input adds runtime packages that `ldd` cannot detect. Put extra pacman build dependencies in `packages`. A custom recipe must declare both architectures explicitly and include at least one native ELF executable or library per package.

```yaml
name: Package
on:
  push:
    tags: ['v*']
  workflow_dispatch:
permissions:
  contents: write
jobs:
  package:
    uses: Crown-OS/.github/.github/workflows/arch-package.yml@main
    with:
      custom-pkgbuild: packaging/crownos-installer packaging/crownos-setup
      package-names: crownos-installer crownos-setup
      test-script: packaging/test-native.sh
      toolchain: 1.97.1
    secrets: inherit
```

| Input | Effect |
| --- | --- |
| `custom-pkgbuild` | Supply a space-separated list of directories relative to the checkout. Each must contain a `PKGBUILD`. These recipes replace the generated recipe. A tag build sets `pkgver` from the tag, removes the leading `v` and converts hyphens to underscores. |
| `extra-pkgbuild` | Build additional recipes such as `packaging/snapd` at their upstream versions. Include the extra build dependencies in `packages`. |
| `package-names` | Supply the complete set of output package names, including any split packages. The default is the caller's repository name. |
| `upstream-names` | List the names built by `extra-pkgbuild` that keep their upstream version, for example `snapd`. Include them in `package-names` too. Every other package must match the release tag. |
| `test-script` | Optionally run a checked-in Bash script as root in the disposable build container after package verification. It starts in the caller checkout. `TARGET_ARCH` contains `x86_64` or `aarch64`. `CROWNOS_PACKAGE_DIR` is the absolute output path. |

A manual branch run builds artifacts for inspection. Only tags can publish. The Arch workflow uploads all verified `.pkg.tar.zst` files, one `.sha256` file per package and a single `siblings.lock` if siblings were cloned. The lock records directory, repository and exact commit. A tag with obsolete packages or an obsolete sibling lock requires a fresh tag.

The optional `CROWNOS_ISO_DISPATCH_TOKEN` allows one `component-updated` dispatch to `Crown-OS/crownos-iso` after publication. The dispatch names the repository and tag. The pinning workflow downloads the full set, checks package identities and records each architecture's SHA-256 in `components.toml`. Without that token, run `scripts/pin.sh Crown-OS/REPOSITORY TAG` in the ISO repository and review the manifest change. A successful package workflow alone does not update an ISO pin.

### Test the workflows locally

Run the checks from this repository with Bash, Python 3.11 or newer, PyYAML, jq, zstd, ShellCheck and actionlint installed.

```sh
python3 -B tests/native_release.py -v
shellcheck .github/actions/native-release/*.sh
actionlint .github/workflows/*.yml
```

The tests use synthetic packages and a local substitute for the GitHub CLI. They do not publish a release or dispatch an event. Before issuing tags, run the component workflow from a branch on both native runners and inspect the uploaded artifacts.

## Maintainer scripts

[`scripts/add-dual-license.sh`](scripts/add-dual-license.sh) adds MIT and
Apache-2.0 license files to repositories that lack them.
[`scripts/enforce-contribution-rules.sh`](scripts/enforce-contribution-rules.sh)
sets repository labels, merge rules and private vulnerability reporting. Both
scripts show the planned changes by default. Use `--apply` to make the changes.
