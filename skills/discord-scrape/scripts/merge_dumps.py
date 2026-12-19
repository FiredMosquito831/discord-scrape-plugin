import json, pathlib, collections, sys
from datetime import date, timedelta, datetime, timezone

ROOT = pathlib.Path(r"<BUNDLE_ROOT_OLD>")
OUT = ROOT / "chat_dump_4months.json"

def load(name):
    p = ROOT / name
    if not p.exists():
        print("missing", name); return {}
    d = json.loads(p.read_text(encoding="utf-8"))
    return {m["id"]: m for m in d.get("messages", [])}

store = {}
for name in ["chat_dump.json", "chat_dump_12weeks.json", "chat_dump_gap.json"]:
    part = load(name)
    print(name, len(part))
    store.update(part)

def norm(m):
    return {
        "id": str(m.get("id")),
        "timestamp": m.get("timestamp") or "",
        "text": m.get("text") or "",
        "html": m.get("html") or "",
        "link": m.get("link") or "",
    }

msgs = [norm(m) for m in store.values()]
msgs.sort(key=lambda x: (x["timestamp"], int(x["id"]) if x["id"].isdigit() else 0))
cutoff = datetime.now(timezone.utc).timestamp() - 122 * 24 * 3600
in_range = [m for m in msgs if m["timestamp"] and datetime.fromisoformat(m["timestamp"].replace("Z", "+00:00")).timestamp() >= cutoff] if msgs else []
dump = {
    "channel": "<CHANNEL_ID>",
    "cutoffISO": datetime.fromtimestamp(cutoff, timezone.utc).isoformat().replace("+00:00", "Z"),
    "exportedAt": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    "count": len(in_range),
    "totalCollected": len(msgs),
    "messages": in_range,
}
OUT.write_text(json.dumps(dump, ensure_ascii=False, indent=2), encoding="utf-8")
print("merged total:", len(msgs), "in 4-month window:", len(in_range))
if in_range:
    print("range:", in_range[0]["timestamp"], "->", in_range[-1]["timestamp"])

# per-day density + zero days
per = collections.Counter((m["timestamp"] or "")[:10] for m in in_range)
if in_range:
    start = date.fromisoformat(in_range[0]["timestamp"][:10])
    end = date.fromisoformat(in_range[-1]["timestamp"][:10])
    gaps = []
    d = start
    while d <= end:
        s = d.isoformat()
        if per.get(s, 0) == 0:
            gaps.append(s)
        d += timedelta(days=1)
    print("zero-message days in range:", gaps if gaps else "NONE")

# snowflake continuity: report largest ID gaps between consecutive messages
ids = sorted(int(m["id"]) for m in in_range if m["id"].isdigit())
if ids:
    gaps = []
    for a, b in zip(ids, ids[1:]):
        if b - a > 5_000_000_000:  # ~ >3.3 hours of snowflake space at 1.42M/ms? (2^22 per ms ~ 4.19M/ms) -> large jumps only
            gaps.append((a, b, b - a))
    print("largest snowflake gaps (>5e9):", len(gaps))
    for a, b, g in gaps[:15]:
        print(" gap", a, "->", b, g)
print("wrote", OUT)
