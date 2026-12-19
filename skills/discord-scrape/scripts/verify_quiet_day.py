import json, pathlib, collections
root = pathlib.Path(r"<BUNDLE_ROOT_OLD>")
d = json.loads((root / "chat_dump_4months.json").read_text(encoding="utf-8"))
per = collections.Counter((m.get("timestamp") or "")[:10] for m in d["messages"])
# edit the probe days around the zero day
for day in ["2026-09-08","2026-09-09","2026-09-10","2026-09-11","2026-09-12","2026-09-13","2026-09-14","2026-09-15","2026-09-16"]:
    print(day, per.get(day, 0))
near = [m for m in d["messages"] if (m.get("timestamp") or "")[:10] in ("2026-09-11","2026-09-13")]
near.sort(key=lambda m: m.get("timestamp") or "")
print("last before gap:", near[0]["timestamp"] if near else None)
sep11 = [m for m in d["messages"] if (m.get("timestamp") or "").startswith("2026-09-11")]
sep13 = [m for m in d["messages"] if (m.get("timestamp") or "").startswith("2026-09-13")]
if sep11: print("Sep11 last:", max(m["timestamp"] for m in sep11), "id", max(sep11, key=lambda m: m["timestamp"])["id"])
if sep13: print("Sep13 first:", min(m["timestamp"] for m in sep13), "id", min(sep13, key=lambda m: m["timestamp"])["id"])
