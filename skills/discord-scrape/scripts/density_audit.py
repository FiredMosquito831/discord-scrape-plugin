import json, pathlib, collections
from datetime import date, timedelta
root = pathlib.Path(r"<BUNDLE_ROOT_OLD>")
d = json.loads((root / "chat_dump_12weeks.json").read_text(encoding="utf-8"))
per = collections.Counter((m.get("timestamp") or "")[:10] for m in d["messages"])
start = date(2026, 9, 22)  # <- window start (edit)
for i in range(85):  # <- number of days (edit)
    day = start + timedelta(days=i)
    s = day.isoformat()
    n = per.get(s, 0)
    flag = "  <-- GAP" if n == 0 else ""
    print(s, n, flag)
