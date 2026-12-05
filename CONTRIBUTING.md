# Contributing to CrownOS

Thanks for helping build CrownOS. This guide applies to every repository in the
[Crown-OS](https://github.com/Crown-OS) organization unless a repository ships
its own `CONTRIBUTING.md`.

## Ground rules

- Be kind. Everything here is covered by the [Code of Conduct](CODE_OF_CONDUCT.md).
- Security problems go through [SECURITY.md](SECURITY.md), never a public issue.
- Use [Discussions](https://github.com/orgs/Crown-OS/discussions) for questions.
  File bugs and feature requests in the affected component. For installer,
  live ISO or system release issues, start with
  [crownos-iso](https://github.com/Crown-OS/crownos-iso/issues).
- For anything bigger than a small fix, open or comment on an issue first so we
  can agree on the approach before you write code.

## Finding something to work on

- Look for a [`good first issue`](https://github.com/search?q=org%3ACrown-OS+label%3A%22good+first+issue%22+state%3Aopen&type=issues)
  if you are new to CrownOS.
- Find tasks where maintainers welcome help under
  [`help wanted`](https://github.com/search?q=org%3ACrown-OS+label%3A%22help+wanted%22+state%3Aopen&type=issues).

Comment on the issue to claim it. If you go quiet for two weeks, someone else may
pick it up.

## Setting up

The [CrownOS source workspace](https://github.com/Crown-OS/crownos) keeps
components and their dependencies side by side as Git submodules. Follow its
[development guide](https://github.com/Crown-OS/crownos/blob/main/CONTRIBUTING.md)
to install the tools on Arch Linux or CachyOS. Then clone the workspace and set
up the component you want to change.

```sh
git clone https://github.com/Crown-OS/crownos.git
cd crownos
just setup crownbar
just packages
just doctor
```

`just packages` lists the system libraries to install for the cloned
components. `just doctor` checks the tools. Run `just check` from the
workspace root to check sibling dependency patches and lockfiles. Make your
change in the component repository and push your branch to a fork of that
component.

## Making a change

1. Branch from an up-to-date `main`: `git switch -c fix/short-description`.
2. Keep the PR to **one logical change**. Unrelated cleanups go in their own PR.
3. Sign off every commit (see [DCO](#developer-certificate-of-origin)):
   `git commit -s`.
4. Use the checks from the component's CI. For a Rust component with a
   committed lockfile, run these from the component directory.

   ```sh
   cargo fmt --check
   cargo build --all-targets --locked
   cargo clippy --all-targets -- -D warnings
   cargo test --all
   ```

   For desktop behavior changes, test each feature in a nested Crownpositor
   session and record what you checked in the PR.

   Optional: run the [CodeRabbit CLI](https://docs.coderabbit.ai/cli) locally
   with `coderabbit review --base main` to catch review comments before the PR.
5. Open a pull request against `main` and fill in the template.

### Pull request titles

PRs are **squash-merged**, so the PR title becomes the commit on `main`. It must
follow [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/):

```text
<type>(<optional scope>)<optional !>: <description>
```

| type | use for |
|---|---|
| `feat` | a new user-visible capability |
| `fix` | a bug fix |
| `perf` | a change that only makes things faster or lighter |
| `refactor` | restructuring with no behaviour change |
| `docs`, `test`, `build`, `ci`, `chore` | what they say |
| `revert` | reverting an earlier commit |

Write the description in the imperative mood, start it lowercase, leave off
the trailing period and keep the whole title under 72 characters. Add `!` for
breaking changes: `feat(ipc)!: rename the workspace mode request`.

### Changes that span repositories

CI resolves sibling repositories from their `main` branch. If your change needs
an unmerged change in another repository:

1. Open the upstream PR first (for example in `crownui`).
2. Open the downstream PR and link it under **Cross-repo changes** in the
   template. Its CI will fail until the upstream PR merges; that is expected.
3. Maintainers merge in dependency order and re-run CI.

When a component change is ready to ship in CrownOS, publish a component
release and pin it in `crownos-iso/components.toml`. The
[ISO publishing guide](https://github.com/Crown-OS/crownos-iso/blob/main/docs/publishing.md)
describes how pins reach testing and stable releases.

## Review

- Check the results from the component's CI. The shared Rust workflow treats
  Clippy as advisory. New code should pass Clippy with `-D warnings`.
- Address review comments from maintainers and CodeRabbit, where enabled.
  Resolve the threads you have handled.
- A maintainer makes the merge decision.

Low-effort or machine-generated PRs that do not engage with the codebase are
labelled `slop` and closed.

## Code style

Rust code follows these conventions, and CodeRabbit checks them:

- Propagate errors with `?`. Avoid `unwrap()` and `expect()`.
- Library crates define error types with `thiserror`. Binaries use `anyhow`
  with `.context()`.
- Borrow rather than clone. Take `&str` or `impl Into<String>`, not `String`.
  Use `Cow<str>` when ownership is conditional.
- Use enums instead of boolean parameters, named constants instead of magic
  numbers, and early returns instead of deep nesting.
- Use self-explanatory names. If a comment is needed to explain *what* the code
  does, rename or restructure the code instead.
- Keep modules focused and follow the repository's layout.
- Performance and memory footprint matter. Pre-size collections, prefer
  iterators and use GPU paths where available.
- Never block inside async code. Use `spawn_blocking` for CPU-heavy work.
- `cargo fmt` must be clean, and changes must not add clippy warnings.

See the repository's `AGENTS.md` or `CLAUDE.md` for additional rules.

## Developer Certificate of Origin

By contributing you certify the [Developer Certificate of Origin 1.1](https://developercertificate.org/):
you wrote the change, or otherwise have the right to submit it under the
repository's license. Use `git commit -s` to add a `Signed-off-by` line to each
commit.

```sh
git commit -s -m "fix(dock): keep the icon highlight after a drag"
```

Forgot? Sign off all commits on your branch with
`git rebase --signoff main && git push --force-with-lease`.

## License

Unless a repository says otherwise, contributions are dual-licensed under the
[MIT](https://opensource.org/license/mit) and
[Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0) licenses, at the
user's option, with no additional terms.
