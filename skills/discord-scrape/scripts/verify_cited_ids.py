import json, pathlib
root = pathlib.Path(r"<BUNDLE_ROOT>")
d = json.loads((root / "chat_dump_4months.json").read_text(encoding="utf-8"))
by_id = {m["id"]: m for m in d["messages"]}
want = {
    "example cited message 1": "1234567890123456789",
    "example cited message 2": "1234567890123456790",
}  # paste the ids you want to verify
for label, mid in want.items():
    m = by_id.get(mid)
    if m is None:
        print(f"MISSING {label} {mid}")
    else:
        txt = (m.get("text") or "").replace("\n", " ")[:150]
        print(f"OK {label} | {m.get('timestamp')} | {txt}")

# member Y after 2026-12-14T14:41:00Z — need authors; parse from html username span
import re
def author_of(m):
    h = m.get("html") or ""
    mm = re.search(r'id="message-username-' + re.escape(m["id"]) + r'"[^>]*>(.*?)</span>', h, re.S)
    if mm:
        t = re.sub(r"<[^>]+>", "", mm.group(1))
        return " ".join(t.split())
    return "?"
lis = [m for m in d["messages"] if author_of(m).lower().startswith("member Y")]
after = [m for m in lis if (m.get("timestamp") or "") >= "2026-12-14T14:41:00Z"]
print("\nmember Y total:", len(lis), "| after 14Dec 14:41Z:", len(after))
if after:
    print(" first after:", after[0].get("timestamp"), after[0]["id"])
# member X stats
pep = [m for m in d["messages"] if author_of(m).lower().startswith("peperonni")]
print("member X total:", len(pep))
if pep:
    print(" pep first:", pep[0].get("timestamp"), "last:", pep[-1].get("timestamp"))
