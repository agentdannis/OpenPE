#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
cue vet -c maintenance/operations.cue
cue export maintenance/operations.cue -e issues | node -e '
const fs = require("node:fs");
const issues = JSON.parse(fs.readFileSync(0,"utf8"));
for (const [id,i] of Object.entries(issues)) {
  fs.accessSync(i.evidence);
  if(i.state==="verified") fs.accessSync(i.regression);
  console.log(id, i.state, i.next);
}' >&2
if [ "$#" -eq 0 ]; then exit 0; fi
src=$(realpath "$1")
test -f "$src"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
base=$(basename "$src")
cp -R "$(dirname "$src")" "$tmp/ref"
kicad-cli pcb drc --refill-zones --save-board -o "$tmp/drc.txt" "${tmp}/ref/${base%.kicad_pro}.kicad_pcb" >&2
node --import tsx maintenance/probe.mjs "$src" "$tmp/ref/$base"
