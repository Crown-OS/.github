#!/usr/bin/env bash
# Run in an isolated Actions workspace. Only package tests need container root.
set -euo pipefail
export LC_ALL=C
scripts=$(cd -- "$(dirname -- "$0")" && pwd)
export CROWNOS_PACKAGE_DIR="$GITHUB_WORKSPACE/out"
export TARGET_ARCH
mkdir "$CROWNOS_PACKAGE_DIR"
[[ $TARGET_ARCH == x86_64 || $TARGET_ARCH == aarch64 ]]
[[ $(uname -m) == "$TARGET_ARCH" ]] || { echo "::error::Wrong native runner for $TARGET_ARCH"; exit 1; }

if [[ $1 == arch ]]; then
    # Compare the exact sibling revisions across the native builders before release.
    for git_dir in */.git; do
        sibling=${git_dir%/.git}
        [[ $sibling == "$REPOSITORY" ]] && continue
        origin=$(git -C "$sibling" remote get-url origin)
        sibling_repo=$(basename "$origin" .git)
        commit=$(git -C "$sibling" rev-parse HEAD)
        printf '%s Crown-OS/%s %s\n' "$sibling" "$sibling_repo" "$commit"
    done > "$CROWNOS_PACKAGE_DIR/siblings.lock"

    chown -R builder "$GITHUB_WORKSPACE"
    runuser -u builder -- bash "$scripts/package.sh" arch
else
    bash "$scripts/package.sh" binary
fi

python3 -B "$scripts/release.py" "verify-$1"
if [[ -n $TEST_SCRIPT ]]; then
    cd "$REPOSITORY"
    test_path=$(realpath -e -- "$TEST_SCRIPT")
    [[ $test_path == "$PWD/"* && -f $test_path ]]
    bash "$test_path"
fi
