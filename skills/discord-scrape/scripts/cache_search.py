import pathlib, json, re

BASE = pathlib.Path(r"<CAMOUFOX_PROFILE>")
NEEDLES = [
    b"<phrase you are hunting for 1>",
    b"<phrase you are hunting for 2>",
]  # put the exact phrases here
SKIP_NAMES = {"key4.db", "logins.json", "cookies.sqlite", "webappsstore.sqlite"}
results = []

def scan_file(p):
    try:
        if p.stat().st_size > 200_000_000:
            return
    except OSError:
        return
    try:
        data = p.read_bytes()
    except OSError:
        return
    low = data.lower()
    for nd in NEEDLES:
        idx = 0
        hits = 0
        while hits < 3:
            i = low.find(nd, idx)
            if i < 0:
                break
            ctx = data[max(0, i - 160): i + len(nd) + 220]
            txt = ctx.decode("utf-8", "ignore")
            txt = txt.replace("\x00", " ")
            txt = re.sub(r"\s+", " ", txt).strip()
            # safety: never emit auth-looking material
            txt = re.sub(r"(?i)(authorization|token|password)[^\s\"']{0,40}", "[redacted]", txt)
            results.append({"file": str(p), "needle": nd.decode(), "offset": i, "context": txt[:420]})
            hits += 1
            idx = i + len(nd)

roots = []
if BASE.exists():
    roots = [BASE]
print("roots:", len(roots))
for r in roots:
    for p in r.rglob("*"):
        if p.is_file() and p.name.lower() not in SKIP_NAMES and not p.name.lower().startswith("token"):
            scan_file(p)

out = pathlib.Path(r"<SCRATCH_DIR>\cache_search.json")
out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
print("hits:", len(results))
for r in results[:30]:
    print("-", r["needle"], "@", r["file"].split("\\")[-1], "::", r["context"][:240])
