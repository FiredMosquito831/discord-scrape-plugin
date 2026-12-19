import json, pathlib, collections
from datetime import datetime, timezone, date, timedelta
root = pathlib.Path(r"<BUNDLE_ROOT>")
dl = pathlib.Path(r"<DOWNLOAD_DIR>")
d = json.loads((root / "chat_dump_4months.json").read_text(encoding="utf-8"))
store = {m["id"]: m for m in d["messages"]}
before = len(store)
added = 0
for i in range(1, 9):
    p = dl / f"jump-harvest{i}.json"
    if not p.exists():
        print("missing", p); continue
    arr = json.loads(p.read_text(encoding="utf-8"))
    n0 = len(store)
    for m in arr:
        store[str(m["id"])] = m
    print(f"jump{i}: {len(arr)} msgs, +{len(store)-n0} new")
    added += len(store) - n0
msgs = sorted(store.values(), key=lambda m: ((m.get("timestamp") or ""), int(m["id"]) if str(m["id"]).isdigit() else 0))
cutoff = datetime.fromisoformat(d["cutoffISO"].replace("Z", "+00:00"))
in_range = [m for m in msgs if m.get("timestamp") and datetime.fromisoformat(m["timestamp"].replace("Z", "+00:00")) >= cutoff]
out = {
    "channel": d.get("channel"), "cutoffISO": d.get("cutoffISO"),
    "exportedAt": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    "count": len(in_range), "totalCollected": len(msgs), "messages": in_range,
}
(root / "chat_dump_4months.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("before:", before, "after merge:", len(store), "added:", added, "in-window:", len(in_range))
per = collections.Counter((m.get("timestamp") or "")[:10] for m in in_range)
start = date.fromisoformat(in_range[0]["timestamp"][:10]); end = date.fromisoformat(in_range[-1]["timestamp"][:10])
gaps = []
dd = start
while dd <= end:
    if per.get(dd.isoformat(), 0) == 0: gaps.append(dd.isoformat())
    dd += timedelta(days=1)
print("zero days:", gaps)
print("range:", in_range[0]["timestamp"], "->", in_range[-1]["timestamp"])
for rid in ["1577389141853864088","1577393098051559576","1577366935346352159","1577359387016691733","1542571041170264128","1542563706033012857","1538087813210177597","1537907825894891611"]:
    print(rid, "in merged set:", rid in store)
