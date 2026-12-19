import json, pathlib, hashlib, collections
root = pathlib.Path(r"<BUNDLE_ROOT>")
targets = json.loads((root / "screenshot_targets.json").read_text(encoding="utf-8"))
shots = sorted((root / "screenshots").glob("*.png"))
meta4 = json.loads((root / "export_meta_4months.json").read_text(encoding="utf-8"))
dump4 = json.loads((root / "chat_dump_4months.json").read_text(encoding="utf-8"))
authors = collections.Counter()
# authors are in viewer only; recompute quickly from dump html username spans is heavy — use stored meta counts if present
index = {
    "channel": "<CHANNEL_ID>", "server": "<GUILD_ID>", "name": "#chat",
    "window": meta4.get("window"), "cutoffISO": meta4.get("cutoffISO"),
    "count": meta4.get("count"), "oldest": meta4.get("oldest"), "newest": meta4.get("newest"),
    "zero_days_note": meta4.get("zero_day_note"),
    "screenshots": [{"file": s.name, "bytes": s.stat().st_size} for s in shots],
    "targets": targets,
    "files": {},
}
for name in ["chat_dump_4months.json", "chat_dump_12weeks.json", "chat_dump.json", "chat_dump_gap.json",
             "chat_text_4months.txt", "chat_text_4months.jsonl", "chat_text_12weeks.txt",
             "discord_chat.html", "messages_clean.html", "segments.json"]:
    p = root / name
    if p.exists():
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        index["files"][name] = {"bytes": p.stat().st_size, "sha256": h}
(root / "BUNDLE_INDEX.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
html_copy = root / "html" / "discord_chat_4months.html"
viewer = (root / "discord_chat.html").read_bytes()
html_copy.write_bytes(viewer)
print("screenshots:", len(shots))
print("viewer bytes:", len(viewer), "->", html_copy)
print("index written")

