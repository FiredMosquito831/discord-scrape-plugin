import json, pathlib
from datetime import datetime
root = pathlib.Path(r"<BUNDLE_ROOT>")
d = json.loads((root / "chat_dump_4months.json").read_text(encoding="utf-8"))
msgs = sorted(d["messages"], key=lambda m: (m.get("timestamp") or "", int(m["id"])))
def ts(m):
    return datetime.fromisoformat((m.get("timestamp") or "").replace("Z", "+00:00"))
big = []
for a, b in zip(msgs, msgs[1:]):
    try:
        gap_h = (ts(b) - ts(a)).total_seconds() / 3600
    except Exception:
        continue
    if gap_h > 12:
        big.append((round(gap_h, 1), a.get("timestamp"), b.get("timestamp"), a["id"], b["id"]))
print("messages:", len(msgs))
print("range:", msgs[0].get("timestamp"), "->", msgs[-1].get("timestamp"))
print("consecutive gaps >12h:", len(big))
for g in big:
    print(f"  {g[0]}h  {g[1]} -> {g[2]}  ({g[3]} -> {g[4]})")
# specifically the previously-missed window boundaries
# boundary days you want checked explicitly (edit)
for probe in ["2026-11-17", "2026-11-18", "2026-11-23", "2026-11-30", "2026-12-01"]:
    day = [m for m in msgs if (m.get("timestamp") or "").startswith(probe)]
    print(probe, len(day), (day[0].get("timestamp") if day else "-"), "->", (day[-1].get("timestamp") if day else "-"))
