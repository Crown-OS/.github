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
| [`arch-package.yml`](.github/workflows/arch-package.yml) | Build Rust binaries, publish an Arch package on a component tag, and optionally ask the ISO repository to open a pinning PR. Components that need extra assets or install steps can provide their own packaging workflow. |
| [`shell.yml`](.github/workflows/shell.yml) | Run ShellCheck on shell scripts. Used by the ISO and icon theme repositories. |
| [`web.yml`](.github/workflows/web.yml) | Install dependencies with Bun, check with Biome and build the CrownOS website with Next.js. |
| [`android.yml`](.github/workflows/android.yml) | Assemble a debug APK and run Gradle unit tests. CrownLink for Android uses its own JVM 21 workflow. |
| [`release.yml`](.github/workflows/release.yml) | Build a Linux binary on Ubuntu and attach its tarball and checksum to a draft GitHub release. |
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

## Maintainer scripts

[`scripts/add-dual-license.sh`](scripts/add-dual-license.sh) adds MIT and
Apache-2.0 license files to repositories that lack them.
[`scripts/enforce-contribution-rules.sh`](scripts/enforce-contribution-rules.sh)
sets repository labels, merge rules and private vulnerability reporting. Both
scripts show the planned changes by default. Use `--apply` to make the changes.
