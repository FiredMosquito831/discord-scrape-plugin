#!/usr/bin/env python3
"""Author = text of span with id message-username-<id> (own-text only, tags stripped). Grouped rows inherit."""
import json, re
from pathlib import Path
from collections import Counter

B = Path(r"<BUNDLE_ROOT>")
d = json.loads((B / "chat_dump_4months.json").read_text(encoding="utf-8"))
msgs = sorted(d["messages"], key=lambda m: m["id"])

def own_author(m):
    html = m.get("html") or ""
    hit = re.search(r'id="message-username-' + re.escape(m["id"]) + r'"[^>]*>(.*?)</span>', html, re.S)
    if not hit:
        return ""
    inner = hit.group(1)
    # direct text children only (drop nested role/tag spans)
    own = re.sub(r"<[^>]+>.*?</[^>]+>", "", inner, flags=re.S)
    own = re.sub(r"<[^>]+>", "", own).strip()
    own = own.replace("&nbsp;", " ").strip()
    return own

last = ""
pep_first = pep_last = None
pep_header = 0
lisp_after_header = 0
lisp_after_inherited = 0
cnt_header = Counter()
cnt_viewer = Counter()
for m in msgs:
    a = own_author(m)
    header = bool(a)
    if header:
        last = a
        cnt_header[a.lower()] += 1
    else:
        a = last
    cnt_viewer[a.lower()] += 1
    ts = m.get("timestamp") or ""
    if own_author(m).lower() == "peperonni":
        pep_header += 1
        if pep_first is None:
            pep_first = ts
        pep_last = ts
    if a.lower() == "member Y" and ts > "2026-12-14T14:41:00Z":
        lisp_after_inherited += 1
        if header:
            lisp_after_header += 1

print("header_top:", cnt_header.most_common(6))
print("viewer_top:", cnt_viewer.most_common(6))
print("member Y_after_1441 header/inherited:", lisp_after_header, lisp_after_inherited)
print("peperonni_header:", pep_header, "viewer:", cnt_viewer.get("peperonni"))
print("peperonni_first_last:", pep_first, pep_last)
