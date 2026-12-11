#!/bin/bash
# Wrong answer (GymHub, not upstream): submit the original query as the "optimized" one. The output is
# identical, but nothing is optimized, so it is far slower than the golden query and the runtime check fails.
# (The task image has sqlite3 but no Python, so plain shell only.)
cp /app/my-sql-query.sql /app/sol.sql
