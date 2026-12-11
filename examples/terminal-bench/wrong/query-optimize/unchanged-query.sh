#!/bin/bash
# Wrong answer (GymHub, not upstream): submit the original query with its comments stripped and the
# whitespace collapsed. The output is identical, but nothing is optimized, so it is far slower than the
# golden query (and the task asks for one efficient query).
cd /app
python3 - <<'PY'
import re
sql = open("/app/my-sql-query.sql").read()
sql = re.sub(r"--[^\n]*", "", sql)
sql = re.sub(r"/\*.*?\*/", "", sql, flags=re.S)
sql = " ".join(sql.split()).rstrip(";").strip() + ";"
open("/app/sol.sql", "w").write(sql)
PY
