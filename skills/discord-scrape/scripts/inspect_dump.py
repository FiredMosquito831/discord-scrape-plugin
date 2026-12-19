import json, re, pathlib, collections
p = pathlib.Path(r"<BUNDLE_ROOT_OLD>\chat_dump.json")
d = json.loads(p.read_text(encoding="utf-8"))
msgs = d["messages"]
print("count", len(msgs), "keys", list(d.keys()))
for m in msgs[:3]:
    print("\n---", m["id"], m["timestamp"], "link=", m.get("link"))
    print("TEXT:", (m.get("text") or "")[:200].replace("\n", " | "))
    print("HTML[:1800]:", (m.get("html") or "")[:1800])
# stats
stats = collections.Counter()
authors = collections.Counter()
for m in msgs:
    h = m.get("html") or ""
    stats["total_chars"] += len(h)
    if "/attachments/" in h: stats["with_attachment_url"] += 1
    if "messageAttachment" in h or "attachment" in h.lower(): stats["attachment_word"] += 1
    if 'role="button"' in h and ("emoji" in h or "reaction" in h.lower()): stats["reactionish"] += 1
    if "<img" in h: stats["with_img"] += 1
    if "embed" in h.lower(): stats["embed_word"] += 1
    mt = re.search(r'<time[^>]*datetime="([^"]+)"[^>]*>(.*?)</time>', h, re.S)
    if mt: stats["with_time"] += 1
print("\nSTATS", dict(stats))
# find a message with img (attachment) and one with lots of html
longest = max(msgs, key=lambda m: len(m.get("html") or ""))
print("\nLONGEST", longest["id"], len(longest.get("html") or ""), (longest.get("text") or "")[:160].replace("\n"," | "))
print((longest.get("html") or "")[:2500])
