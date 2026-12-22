#!/usr/bin/env bash
# deploy.yml: prints paths=<courses> when the push <before>..<after> changed nothing but existing course text
# (gymhub/curricula/<id>.gym.md, added or modified, beside tests and docs), else paths= (a full deploy). Reads GitHub's compare API.
set -euo pipefail
before="${1:-}" after="${2:-}"
if [[ ! "$before" =~ ^[0-9a-f]{40}$ || "$before" =~ ^0+$ || ! "$after" =~ ^[0-9a-f]{40}$ ]]; then
  echo "paths="
  exit 0
fi
files="$(gh api "repos/$GITHUB_REPOSITORY/compare/$before...$after" \
  --jq 'if (.files | length) >= 300 or .status != "ahead" then "-" else .files[] | "\(.status) \(.filename)" end')" \
  || { echo "paths="; exit 0; }
paths=""
while read -r status name; do
  if [[ "$status" =~ ^(added|modified)$ && "$name" =~ ^gymhub/curricula/[a-z0-9][a-z0-9_-]*\.gym\.md$ ]]; then
    paths="${paths:+$paths }$name"
  elif [[ "$name" =~ ^tests/ || "$name" =~ ^docs/.*\.md$ || "$name" =~ ^(CHANGELOG|README|CONTRIBUTING)\.md$ ]]; then
    :  # not in the board image: a course with its tests and changelog line is still course text
  else
    echo "Not only course text ($status $name): a full deploy" >&2
    echo "paths="
    exit 0
  fi
done <<< "$files"
[[ -n "$paths" ]] && echo "Only course text changed: $paths" >&2
echo "paths=$paths"
