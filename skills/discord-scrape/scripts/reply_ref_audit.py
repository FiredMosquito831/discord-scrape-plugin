import json, pathlib, re, collections
root = pathlib.Path(r"<BUNDLE_ROOT>")
d = json.loads((root / "chat_dump_4months.json").read_text(encoding="utf-8"))
msgs = d["messages"]
known_ids = {m["id"] for m in msgs}

# 1) reply previews referencing messages NOT in the harvested set (deleted or outside window)
reply_refs = collections.Counter()
reply_examples = {}
for m in msgs:
    h = m.get("html") or ""
    for mm in re.finditer(r'id="message-content-(\d+)"', h):
        rid = mm.group(1)
        # skip the message's own content id
        if rid == m["id"]:
            continue
        reply_refs[rid] += 1
        if rid not in reply_examples:
            snippet = re.sub(r"<[^>]+>", " ", h[max(0, mm.start()-200): mm.start()+600])
            snippet = re.sub(r"\s+", " ", snippet).strip()[:300]
            reply_examples[rid] = (m["id"], m.get("timestamp"), snippet)

missing_refs = {rid: c for rid, c in reply_refs.items() if rid not in known_ids}
print("reply-preview refs to messages NOT in harvest:", len(missing_refs))
for rid, c in sorted(missing_refs.items(), key=lambda x: -x[1])[:20]:
    ex = reply_examples.get(rid, ("?", "?", ""))
    print(f"  ref {rid} x{c} | in msg {ex[0]} @{ex[1]} | {ex[2][:180]}")

# 2) snowflake-time gaps: consecutive harvested messages >6h apart (potential deletion clusters or quiet periods)
def t_of(m):
    return m.get("timestamp") or ""
srt = sorted(msgs, key=lambda m: (t_of(m), int(m["id"])))
from datetime import datetime
def parse(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None
gaps = []
for a, b in zip(srt, srt[1:]):
    ta, tb = parse(t_of(a)), parse(t_of(b))
    if ta and tb:
        hrs = (tb - ta).total_seconds() / 3600
        if hrs > 6:
            gaps.append((round(hrs, 1), t_of(a), t_of(b), a["id"], b["id"]))
print("\ngaps >6h:", len(gaps))
for g in gaps:
    print(" ", g)

# 3) any tombstone-ish text in harvest? (system messages, deleted placeholders)
pats = ["deleted", "message deleted", "this message was deleted"]
for p in pats:
    n = sum(1 for m in msgs if p in (m.get("text") or "").lower())
    print(f"text contains '{p}': {n}")
