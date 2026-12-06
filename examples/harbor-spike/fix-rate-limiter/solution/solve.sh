#!/bin/bash
set -e
cd /app
python3 - <<'PY'
from pathlib import Path
p = Path("ratelimit/limiter.py")
s = p.read_text()
s = s.replace("hits[0] < now - self.window", "hits[0] <= now - self.window")
s = s.replace("len(hits) > self.limit", "len(hits) >= self.limit")
p.write_text(s)
PY
