#!/bin/zsh
# Finder launcher for a personal GymHub board after setup.
set -eu
cd "${0:A:h}"
url='http://localhost:8080/#/plans'
board_ready() {
  curl --noproxy '*' -fsS --max-time 2 http://127.0.0.1:8080/static/plans.js -o /dev/null 2>/dev/null
}
if board_ready; then
  open "$url"
  exit 0
fi
if [[ ! -x .venv/bin/python ]]; then
  echo 'Run ./setup.sh in the GymHub folder first.'
  exit 1
fi
(
  for attempt in {1..60}; do
    if board_ready; then
      open "$url"
      exit 0
    fi
    sleep 1
  done
) &
echo "Keep this window open while studying. Open $url if your browser doesn't start."
exec .venv/bin/python -m gymhub.local
