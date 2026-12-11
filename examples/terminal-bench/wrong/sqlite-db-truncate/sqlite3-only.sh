#!/bin/bash
# Wrong answer (GymHub, not upstream): read the truncated file with the sqlite3 module and keep what it returns.
# The file is corrupt, so sqlite3 gives up and the recovery is (nearly) empty.
cd /app
python3 - <<'PY'
import json, sqlite3
rows = []
try:
    db = sqlite3.connect("/app/trunc.db")
    for table, in db.execute("select name from sqlite_master where type='table'"):
        for word, value in db.execute(f"select * from {table}"):
            rows.append({"word": word, "value": value})
except sqlite3.DatabaseError as exc:
    print("sqlite3:", exc)
json.dump(rows, open("/app/recover.json", "w"))
PY
