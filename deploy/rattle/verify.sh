#!/bin/sh
# Image acceptance test. A behaviorally correct program with an false
# intermediate proof must fail before any examples execute.
set -eu
python3 -m gymhub.cli gym validate gymhub/curricula/rattle.gym.md
python3 -m gymhub.cli gym build gymhub/curricula/rattle.gym.md -o /tmp/dock-course
sed '/^    capacity - used$/i\    prove! { used < capacity };' \
    /tmp/dock-course/problems/space_left/solution/solution.rt > /tmp/bad.rt
grep -q 'prove!' /tmp/bad.rt
if python3 -m gymkit /tmp/dock-course test space_left --lang rattle --file /tmp/bad.rt > /tmp/rejected.log 2>&1; then
    echo 'The worker accepted a false proof' >&2
    exit 1
fi
cat /tmp/rejected.log
grep -q 'Rattle theorem failed' /tmp/rejected.log
