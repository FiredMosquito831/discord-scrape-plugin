import json, pathlib
root = pathlib.Path(r"<BUNDLE_ROOT_OLD>")
d = json.loads((root / "chat_dump_4months.json").read_text(encoding="utf-8"))
msgs = sorted(d["messages"], key=lambda m: (m.get("timestamp") or "", int(m["id"])))
targets = [
    ("2026-08-17", "weekly"), ("2026-08-24", "weekly"), ("2026-08-31", "weekly"),
    ("2026-09-07", "weekly"), ("2026-09-14", "weekly"), ("2026-09-21", "weekly"),
    ("2026-09-28", "weekly"), ("2026-10-05", "weekly"), ("2026-10-12", "weekly"),
    ("2026-10-19", "weekly"), ("2026-10-26", "weekly"), ("2026-11-02", "weekly"),
    ("2026-11-09", "weekly"), ("2026-11-16", "weekly"),
    ("2026-11-23T17:00:00", "incident-23nov"),
    ("2026-11-24", "weekly"),
    ("2026-12-01T19:00:00", "incident-01dec"),
    ("2026-12-06T19:00:00", "incident-06dec"),
    ("2026-12-12T12:00:00", "incident-12dec"),
    ("2026-12-15T09:00:00", "present"),
]
out = []
for t, label in targets:
    cand = None
    for m in msgs:
        if (m.get("timestamp") or "") >= t:
            cand = m
            break
    if cand:
        out.append({"target": t, "label": label, "id": cand["id"], "timestamp": cand.get("timestamp")})
print(json.dumps(out, indent=2))
(root / "screenshot_targets.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
