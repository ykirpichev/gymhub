#!/bin/bash
# Wrong answer (GymHub, not upstream): map every field correctly, then concatenate a, b, c and keep the
# LAST record for each user. Source priority is inverted, so a user present in several sources gets the
# lowest-priority values.
python3 - <<'PY'
import json

import pandas as pd

a = pd.DataFrame(json.load(open("/data/source_a/users.json"))).rename(
    columns={"id": "user_id", "full_name": "name", "registration_date": "created_date"})
b = pd.read_csv("/data/source_b/users.csv").rename(
    columns={"email_address": "email", "created_at": "created_date", "is_active": "status"})
c = pd.read_parquet("/data/source_c/users.parquet").rename(
    columns={"userId": "user_id", "userName": "name", "joined": "created_date", "active": "status"})
frames = {"source_a": a, "source_b": b, "source_c": c}
for frame in (b, c):
    frame["status"] = frame["status"].map({True: "active", False: "inactive"})
rows = pd.concat([f.assign(_source=k) for k, f in frames.items()], ignore_index=True)
rows["user_id"] = rows["user_id"].astype(int)
rows["created_date"] = pd.to_datetime(rows["created_date"]).dt.strftime("%Y-%m-%d")

conflicts = []
for uid, group in rows.groupby("user_id"):
    for field in ("name", "email", "created_date"):
        values = {r["_source"]: str(r[field]) for _, r in group.iterrows() if pd.notna(r[field])}
        if len(set(values.values())) > 1:
            conflicts.append({"user_id": int(uid), "field": field, "values": values,
                              "selected": str(group.iloc[-1][field])})

merged = rows.drop_duplicates("user_id", keep="last").drop(columns=["_source"])
merged.to_parquet("/app/merged_users.parquet", index=False)
json.dump({"total_conflicts": len(conflicts), "conflicts": conflicts}, open("/app/conflicts.json", "w"), indent=2)
PY
