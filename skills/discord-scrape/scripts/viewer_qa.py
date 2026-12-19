import pathlib
p = pathlib.Path(r"<BUNDLE_ROOT_OLD>\discord_chat.html")
t = p.read_text(encoding="utf-8")
print("chars", len(t))
print("msg rows", t.count('class="msg"') + t.count('class="msg grouped"'))
print("Unknown left:", t.count(">Unknown<"))
i = t.find("moderator Z")
print(t[max(0, i - 200): i + 700].replace("\n", " ")[:900])
