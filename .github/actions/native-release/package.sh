#!/usr/bin/env bash
set -euo pipefail

cd -P "$GITHUB_WORKSPACE/$REPOSITORY"
target="$TARGET_ARCH-unknown-linux-gnu"
[[ $(rustc -vV | sed -n 's/^host: //p') == "$target" ]] ||
    { echo "::error::The Rust host must be $target"; exit 1; }

version="0.r${GITHUB_RUN_NUMBER:-0}"
if [[ $GITHUB_REF_TYPE == tag ]]; then
    [[ $GITHUB_REF_NAME =~ ^v[0-9][a-zA-Z0-9.+_-]*$ ]] ||
        { echo "::error::Expected a v* release tag"; exit 1; }
    version=${GITHUB_REF_NAME#v}
    version=${version//-/_}
fi

locked=()
if [[ -f Cargo.lock ]]; then locked=(--locked); fi

if [[ $1 == binary ]]; then
    ref=${GITHUB_REF_NAME//\//-}
    [[ $BINARY =~ ^[a-zA-Z0-9][a-zA-Z0-9_.-]*$ && $ref =~ ^[a-zA-Z0-9][a-zA-Z0-9.+_-]*$ ]]
    cargo build --release --bin "$BINARY" "${locked[@]}"
    name="$BINARY-$ref-$target"
    directory=$(mktemp -d)
    install -Dm755 "target/release/$BINARY" "$directory/$name/$BINARY"
    for file in README.md LICENSE; do
        if [[ -f $file ]]; then cp "$file" "$directory/$name/"; fi
    done
    tar -C "$directory" -czf "$CROWNOS_PACKAGE_DIR/$name.tar.gz" "$name"
    exit 0
fi

export PKGDEST="$CROWNOS_PACKAGE_DIR"
export PKGEXT=.pkg.tar.zst

generated_package() {
    local metadata target_dir features description license libraries owners
    local -a binaries depends
    metadata=$(cargo metadata --no-deps --format-version 1)
    target_dir=$(jq -er .target_directory <<< "$metadata")
    features=$(jq -r '
        .packages[] | .name as $package | .targets[] | select(.kind | index("bin"))
        | (.["required-features"] // [])[] | "\($package)/\(.)"' <<< "$metadata" | sort -u | paste -sd, -)
    cargo build --release --workspace --bins ${features:+--features "$features"} "${locked[@]}"
    mapfile -t binaries < <(jq -r --arg dir "$target_dir/release" \
        '.packages[].targets[] | select(.kind | index("bin")) | "\($dir)/\(.name)"' <<< "$metadata" | sort -u)
    ((${#binaries[@]})) || { echo "::error::No binary targets to package"; exit 1; }
    description=$(jq -r '[.packages[].description | select(.)][0] // ""' <<< "$metadata")
    license=$(jq -r '[.packages[].license | select(.)][0] // "custom"' <<< "$metadata")
    libraries=$(ldd "${binaries[@]}")
    [[ $libraries != *' => not found'* ]] || { echo "::error::Unresolved library dependency"; exit 1; }
    owners=$(awk '$2 == "=>" && $3 ~ /^\// { print $3 }' <<< "$libraries" | sort -u | xargs -r pacman -Qqo)
    mapfile -t depends < <(printf '%s\n%s\n' "$owners" "$EXTRA_DEPENDS" | tr ' ' '\n' | awk NF | sort -u)
    mkdir ../pkgbuild
    {
        printf 'pkgname=%q\npkgver=%q\npkgrel=1\npkgdesc=%q\n' "$REPOSITORY" "$version" "$description"
        printf 'arch=(%q)\nlicense=(%q)\n' "$TARGET_ARCH" "$license"
        printf 'depends=('
        if ((${#depends[@]})); then printf '%q ' "${depends[@]}"; fi
        printf ')\noptions=(!debug)\npackage() {\n'
        # shellcheck disable=SC2016 # makepkg sets pkgdir when package() runs.
        printf '  install -Dm755 -t "$pkgdir/usr/bin"'
        printf ' %q' "${binaries[@]}"
        printf '\n}\n'
    } > ../pkgbuild/PKGBUILD
    (cd ../pkgbuild && makepkg --nodeps --noconfirm)
}

build_directory() {
    local directory
    directory=$(realpath -e -- "$1")
    [[ ( $directory == "$PWD" || $directory == "$PWD/"* ) && -f $directory/PKGBUILD && ! -L $directory/PKGBUILD ]] ||
        { echo "::error::Expected a PKGBUILD inside the caller checkout"; exit 1; }
    (
        cd "$directory"
        if [[ $2 == component && $GITHUB_REF_TYPE == tag ]]; then
            grep -q '^pkgver=' PKGBUILD
            sed -i "s/^pkgver=.*/pkgver=$version/" PKGBUILD
        elif [[ $2 == upstream ]]; then
            export GOFLAGS=-buildvcs=false
        fi
        # Keep makepkg from adding a debug package to the declared release set.
        printf '\noptions+=(!debug)\n' >> PKGBUILD
        makepkg --nodeps --noconfirm
    )
}

read -ra components <<< "${CUSTOM_PKGBUILD//$'\n'/ }"
read -ra upstream <<< "${EXTRA_PKGBUILD//$'\n'/ }"
if ((${#components[@]})); then
    for directory in "${components[@]}"; do build_directory "$directory" component; done
else
    generated_package
fi
for directory in "${upstream[@]}"; do build_directory "$directory" upstream; done
