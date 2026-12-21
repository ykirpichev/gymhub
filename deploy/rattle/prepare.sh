#!/bin/sh
# Run only inside the pinned rattle-tools full image. Use a new workspace
# with a known-good program. No learner code or course files enter Bazel.
set -eu
# Keep Bazel's output tree, the demo executable and its proof out of the
# resulting image. Only export.py writes into the runtime toolchain.
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export HOME="$tmp/home"
mkdir "$HOME" "$tmp/workspace"
cp -R "$(dirname "$0")/lab" "$(dirname "$0")/export.py" "$tmp/workspace/"
cd "$tmp/workspace"
grep -qw avx2 /proc/cpuinfo
echo 'f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0  /opt/rattle/rattle/build/rattle' | sha256sum -c -
printf 'module(name = "rattle_cli_workspace")\nbazel_dep(name = "rattle")\n' > MODULE.bazel
cp /opt/rattle/cache/MODULE.bazel.lock .
sed -i 's|"//|"@rattle//|g' lab/BUILD.bazel
bazel --batch build --jobs=2 --spawn_strategy=local //lab:dock
test "$(bazel-bin/lab/dock)" = 255
bazel --batch aquery --output=jsonproto 'mnemonic("Rattle(Theorem|Verdict)", //lab:dock)' > "$tmp/dock.json"
mkdir -p /opt/gym/rattle
python3 export.py "$(bazel --batch info execution_root)" /opt/gym/rattle < "$tmp/dock.json"
test -x /opt/gym/rattle/rattle && test -s /opt/gym/rattle/actions.json
