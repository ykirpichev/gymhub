#!/bin/sh
# Rebuild with Go 1.27.5. Keep the JS adapter paired with its compiler.
set -eu
cd "$(dirname "$0")"
out=../../gymhub/board/static/go-lab
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
go mod download
GOOS=js GOARCH=wasm go build -mod=readonly -trimpath -buildvcs=false -ldflags="-s -w" -o "$tmp/runner.wasm" .
gzip -9nc "$tmp/runner.wasm" > "$out/runner.wasm.gz"
cp "$(go env GOROOT)/lib/wasm/wasm_exec.js" "$out/wasm_exec.js"
{
  printf 'Go runtime and wasm_exec.js\n\n'
  cat "$(go env GOROOT)/LICENSE"
  printf '\nYaegi interpreter (github.com/traefik/yaegi)\n\n'
  cat "$(go list -m -f '{{.Dir}}' github.com/traefik/yaegi)/LICENSE"
} > "$out/NOTICES.txt"
