#!/usr/bin/env python3
"""Build plain txt, JSONL and the official-style block transcript

    user / replied to / message / time / message id

from a Discord scrape dump (chat_dump_*.json produced by the harvest protocol).

Self-contained (stdlib only). Usage:
    python build_txt_formats.py --dump chat_dump_4months.json --outdir exports --prefix chat
Outputs:
    <outdir>/<prefix>_text.txt
    <outdir>/<prefix>_text.jsonl
    <outdir>/<prefix>_user_reply_message_timeid.txt
"""
import argparse
import json
import re
from pathlib import Path

VOID = {"img", "br", "hr", "input", "meta", "link", "source"}
SEP = "-" * 40


class Node:
    __slots__ = ("tag", "attrs", "children")

    def __init__(self, tag, attrs):
        self.tag = tag
        self.attrs = dict(attrs)
        self.children = []

    def text(self):
        out = []
        for c in self.children:
            out.append(c if isinstance(c, str) else c.text())
        return "".join(out)

    def find(self, pred):
        for c in self.children:
            if isinstance(c, Node):
                if pred(c):
                    return c
                f = c.find(pred)
                if f is not None:
                    return f
        return None


class Parser(__import__("html.parser", fromlist=["HTMLParser"]).HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("root", [])
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs)
        self.stack[-1].children.append(n)
        if tag not in VOID:
            self.stack.append(n)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1].children.append(Node(tag, attrs))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if data:
            self.stack[-1].children.append(data)


def parse(h):
    p = Parser()
    p.feed(h or "")
    return p.root


def extract_meta(m):
    """Author (header only), timestamp, reply target + preview from one dump record."""
    mid = str(m.get("id") or "")
    root = parse(m.get("html") or "")
    author = ""
    h3 = root.find(lambda n: n.tag == "h3")
    if h3 is not None:
        u = h3.find(lambda n: n.attrs.get("id", "") == f"message-username-{mid}")
        if u is not None:
            own = "".join(c for c in u.children if isinstance(c, str)).strip()
            if not own:
                inner = u.find(lambda n: n.tag == "span")
                own = (inner.text().strip() if inner is not None else u.text().strip())
            author = " ".join(own.split())[:120]
    ts = m.get("timestamp") or ""
    tm = root.find(lambda n: n.tag == "time")
    if tm is not None and tm.attrs.get("datetime"):
        ts = tm.attrs["datetime"]
    reply_to = reply_author = reply_text = None
    rc = root.find(lambda n: n.attrs.get("id", "") == f"message-reply-context-{mid}")
    if rc is not None:
        lab = rc.attrs.get("aria-label") or ""
        mo = re.match(r"(.+?) replying to (.+)$", lab)
        if mo:
            reply_author = mo.group(2).strip()
        un = rc.find(lambda n: n.tag == "span" and "username_" in (n.attrs.get("class") or ""))
        if un is not None:
            reply_author = (un.attrs.get("data-text") or un.text().strip().lstrip("@") or reply_author)
        prev = rc.find(lambda n: n.attrs.get("id", "").startswith("message-content-") and n.attrs.get("id") != f"message-content-{mid}")
        if prev is not None:
            reply_to = prev.attrs["id"].replace("message-content-", "")
            reply_text = " ".join(prev.text().split())[:160]
        else:
            ph = rc.find(lambda n: "repliedTextPlaceholder" in (n.attrs.get("class") or ""))
            if ph is not None:
                reply_text = "(original message was deleted)"
    return {"author": author, "timestamp": ts, "replyTo": reply_to,
            "replyAuthor": reply_author, "replyText": reply_text}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dump", type=Path, required=True)
    ap.add_argument("--outdir", type=Path, default=Path("exports"))
    ap.add_argument("--prefix", default="chat")
    a = ap.parse_args()

    d = json.loads(a.dump.read_text(encoding="utf-8"))
    msgs = sorted(d.get("messages", []), key=lambda m: int(m["id"]) if str(m["id"]).isdigit() else 0)
    a.outdir.mkdir(parents=True, exist_ok=True)

    last_author = ""
    rows = []
    for m in msgs:
        meta = extract_meta(m)
        if meta["author"]:
            last_author = meta["author"]
        else:
            meta["author"] = last_author
        rows.append({**meta, "id": str(m["id"]), "text": m.get("text") or "",
                     "link": m.get("link") or ""})

    txt = a.outdir / f"{a.prefix}_text.txt"
    with txt.open("w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(f"[{r['timestamp']}] id={r['id']} {' '.join(r['text'].split())}\n")

    jsonl = a.outdir / f"{a.prefix}_text.jsonl"
    with jsonl.open("w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps({"id": r["id"], "timestamp": r["timestamp"], "author": r["author"],
                                "replyTo": r["replyTo"], "replyAuthor": r["replyAuthor"],
                                "replyText": r["replyText"], "text": r["text"], "link": r["link"]},
                               ensure_ascii=False) + "\n")

    blocks = a.outdir / f"{a.prefix}_user_reply_message_timeid.txt"
    known = {r["id"] for r in rows}
    with blocks.open("w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            if r["replyTo"]:
                target = next((x for x in rows if x["id"] == r["replyTo"]), None)
                if target is not None:
                    rt = f'{target["author"]} ({target["id"]}) "{target["replyText"] or target["text"][:120]}"'
                elif r["replyText"] == "(original message was deleted)":
                    rt = f'(original message was deleted - id {r["replyTo"]})'
                else:
                    rt = f'{r["replyAuthor"] or "unknown"} ({r["replyTo"]}) - not in dump'
            elif r["replyText"]:
                rt = r["replyText"]
            else:
                rt = "-"
            msg = r["text"].rstrip("\n")
            msg = msg.replace("\n", "\n    ")
            f.write(f"user: {r['author']}\n")
            f.write(f"replied to: {rt}\n")
            f.write(f"message: {msg}\n")
            f.write(f"time: {r['timestamp']}\n")
            f.write(f"message id: {r['id']}\n")
            if r["link"]:
                f.write(f"{r['link']}\n")
            f.write(SEP + "\n")

    print(f"messages: {len(rows)} (unique ids: {len(known)})")
    print("wrote:", txt, "|", jsonl, "|", blocks)


if __name__ == "__main__":
    main()
