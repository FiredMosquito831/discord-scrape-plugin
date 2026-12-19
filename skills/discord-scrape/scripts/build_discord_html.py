#!/usr/bin/env python3
"""Build a standalone Discord-look HTML viewer from a scrape dump.

Proven builder from the #chat scrape (22,681 messages, 0 Unknown authors
after grouped-message inheritance). Edit CONFIG below, then run by path.

CONFIG:
  ROOT  - folder holding the dump
  DUMP  - dump filename (chat_dump_<window>.json)
  OUT   - viewer output filename
  OUT_ALT - optional second copy path ('' to disable)
  CHANNELS - sidebar entries: (display name, channel id) or (category, 'heads')
  GUILD, CHANNEL - ids used for canonical links and the active channel
"""
import json, re, html, pathlib, collections
from html.parser import HTMLParser

# ----------------------------- CONFIG -----------------------------
ROOT = pathlib.Path(r"<BUNDLE_ROOT>")
DUMP = ROOT / "chat_dump_4months.json"
OUT = ROOT / "discord_chat.html"
OUT_ALT = ROOT / "html" / "discord_chat_4months.html"
GUILD = "<GUILD_ID>"
CHANNEL = "<CHANNEL_ID>"
CHANNELS = [
    ("📚 Info", "heads"),
    ("announcements", "123456789012345678"),
    ("💬 Community", "heads"),
    ("chat", CHANNEL),
    ("general", "123456789012345679"),
]  # (display name, channel id) or (category, "heads")
# -------------------------------------------------------------------

VOID = {"img", "br", "hr", "input", "meta", "link", "source"}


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

    def find_all(self, pred):
        r = []
        for c in self.children:
            if isinstance(c, Node):
                if pred(c):
                    r.append(c)
                r.extend(c.find_all(pred))
        return r

    def find(self, pred):
        for c in self.children:
            if isinstance(c, Node):
                if pred(c):
                    return c
                f = c.find(pred)
                if f is not None:
                    return f
        return None


class P(HTMLParser):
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
    p = P()
    p.feed(h or "")
    return p.root


def cls_has(n, name):
    return name in (n.attrs.get("class") or "")


def render_content(node, depth=0):
    if isinstance(node, str):
        return html.escape(node)
    t = node.tag
    inner = "".join(render_content(c, depth + 1) for c in node.children)
    if t == "br":
        return "<br>"
    if t == "a":
        href = node.attrs.get("href", "") or ""
        if href.startswith("http"):
            return f'<a href="{html.escape(href, quote=True)}" target="_blank" rel="noreferrer">{inner}</a>'
        return inner
    if t in ("strong", "b"):
        return f"<strong>{inner}</strong>"
    if t in ("em", "i"):
        return f"<em>{inner}</em>"
    if t == "code":
        return f"<code>{inner}</code>"
    if t == "pre":
        return f"<pre>{inner}</pre>"
    if t == "span" and cls_has(node, "mention"):
        return f'<span class="mention">{inner}</span>'
    if t == "img":
        alt = node.attrs.get("alt", "") or "🖼"
        src = node.attrs.get("src", "") or ""
        if src.startswith("http"):
            return f'<img class="emote" alt="{html.escape(alt, quote=True)}" src="{html.escape(src, quote=True)}" loading="lazy">'
        return html.escape(alt or "🖼")
    if t in ("div", "p"):
        return inner + ("" if depth == 0 else "<br>")
    if t == "ul":
        return f"<ul>{inner}</ul>"
    if t == "ol":
        return f"<ol>{inner}</ol>"
    if t == "li":
        return f"<li>{inner}</li>"
    if t == "blockquote":
        return f"<blockquote>{inner}</blockquote>"
    if t == "s":
        return f"<s>{inner}</s>"
    if t == "u":
        return f"<u>{inner}</u>"
    return inner


def extract(m):
    h = m.get("html") or ""
    root = parse(h)
    mid = str(m.get("id") or "")
    author = "Unknown"
    ts_title = ""
    avatar = ""
    h3 = root.find(lambda n: n.tag == "h3")
    if h3 is not None:
        uname = h3.find(lambda n: n.attrs.get("id", "").startswith("message-username-"))
        if uname is not None:
            own = "".join(c for c in uname.children if isinstance(c, str)).strip()
            if not own:
                inner = uname.find(lambda n: n.tag == "span")
                own = (inner.text().strip() if inner is not None else uname.text().strip())
            own = " ".join(own.split())[:120]
            if own:
                author = own
        tm = h3.find(lambda n: n.tag == "time")
        if tm is not None:
            ts_title = tm.attrs.get("title", "") or ""
        if h3.find(lambda n: "BOT" in (n.text() or "")):
            author += " [BOT]"
    av = root.find(lambda n: n.tag == "img" and "avatar_2i8Bfm" in (n.attrs.get("class") or ""))
    if av is not None:
        avatar = av.attrs.get("src", "") or ""
    content_node = root.find(lambda n: n.attrs.get("id") == f"message-content-{mid}")
    content_html = ""
    if content_node is not None:
        content_html = "".join(render_content(c) for c in content_node.children).strip()
    if not content_html:
        content_html = html.escape(m.get("text") or "").replace("\n", "<br>")
    reply = None
    rc = root.find(lambda n: n.attrs.get("id") == f"message-reply-context-{mid}")
    if rc is not None and "replying to" in (rc.attrs.get("aria-label") or ""):
        label = rc.attrs.get("aria-label") or ""
        prev = rc.find(lambda n: n.attrs.get("id", "").startswith("message-content-") and n.attrs.get("id") != f"message-content-{mid}")
        reply = {"label": label, "text": (prev.text().strip()[:200] if prev is not None else "")}
    atts = []
    for im in root.find_all(lambda n: n.tag == "img"):
        src = im.attrs.get("src", "") or ""
        if "/attachments/" in src and src not in atts:
            atts.append(src)
    links = []
    acc = root.find(lambda n: n.attrs.get("id") == f"message-accessories-{mid}")
    scope = acc if acc is not None else root
    for ael in scope.find_all(lambda n: n.tag == "a"):
        href = ael.attrs.get("href", "") or ""
        if href.startswith("http") and href not in links:
            links.append(href)
    reacts = []
    for b in root.find_all(lambda n: n.tag == "button" and "reaction" in (n.attrs.get("aria-label") or "").lower()):
        lab = (b.attrs.get("aria-label") or "").strip()
        txt = " ".join(b.text().split())
        reacts.append((lab + " " + txt).strip()[:80])
    edited = "(edited)" in (m.get("text") or "") or "edited" in h.lower()
    return {"id": mid, "ts": m.get("timestamp") or "", "author": author, "avatar": avatar,
            "ts_title": ts_title, "content_html": content_html, "text": m.get("text") or "",
            "reply": reply, "atts": atts, "links": links, "reacts": reacts[:8], "edited": bool(edited)}


def pretty_time(iso):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})", iso or "")
    if not m:
        return iso or ""
    y, mo, d, hh, mm = m.groups()
    hh = int(hh)
    ampm = "AM" if hh < 12 else "PM"
    h12 = hh % 12 or 12
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    return f"{months[int(mo)-1]} {int(d)}, {y} {h12}:{mm} {ampm}"


def day_label(iso):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", iso or "")
    if not m:
        return iso or ""
    y, mo, d = m.groups()
    months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
    return f"{months[int(mo)-1]} {int(d)}, {y}"


def main():
    d = json.loads(DUMP.read_text(encoding="utf-8"))
    msgs = d["messages"]
    recs = [extract(m) for m in msgs]
    recs.sort(key=lambda r: (r["ts"], int(r["id"]) if r["id"].isdigit() else 0))
    last_author = "Unknown"
    last_avatar = ""
    for r in recs:
        if r["author"] == "Unknown":
            r["author"] = last_author
            r["avatar"] = r["avatar"] or last_avatar
        else:
            last_author = r["author"]
            if r["avatar"]:
                last_avatar = r["avatar"]
    authors = collections.Counter(r["author"] for r in recs)

    def grouped(i):
        if i == 0:
            return False
        a, b = recs[i - 1], recs[i]
        if a["author"] != b["author"]:
            return False
        if (a["ts"] or "")[:10] != (b["ts"] or "")[:10]:
            return False
        try:
            from datetime import datetime
            ta = datetime.fromisoformat(a["ts"].replace("Z", "+00:00"))
            tb = datetime.fromisoformat(b["ts"].replace("Z", "+00:00"))
            return (tb - ta).total_seconds() <= 300
        except Exception:
            return False

    rows = []
    cur_day = None
    for i, r in enumerate(recs):
        day = (r["ts"] or "")[:10]
        if day and day != cur_day:
            cur_day = day
            rows.append(f'<div class="date-divider"><span>{html.escape(day_label(r["ts"]))}</span></div>')
        g = grouped(i)
        av = (f'<img class="avatar" loading="lazy" src="{html.escape(r["avatar"], quote=True)}" alt="">'
              if r["avatar"] else f'<div class="avatar fallback">{html.escape((r["author"][:1] or "?").upper())}</div>')
        canon = f"https://discord.com/channels/{GUILD}/{CHANNEL}/{r['id']}"
        reply_html = ""
        if r["reply"]:
            reply_html = f'<div class="replyline" title="{html.escape(r["reply"]["label"], quote=True)}">↩ {html.escape(r["reply"]["label"])} <span class="replytext">{html.escape(r["reply"]["text"])}</span></div>'
        atts = ""
        if r["atts"]:
            imgs = "".join(f'<a href="{html.escape(u, quote=True)}" target="_blank" rel="noreferrer"><img class="attach" loading="lazy" src="{html.escape(u, quote=True)}" alt="attachment"></a>' for u in r["atts"][:4])
            atts = f'<div class="attachments">{imgs}</div>'
        reacts = ""
        if r["reacts"]:
            reacts = '<div class="reactions">' + "".join(f'<span class="reaction" title="{html.escape(x, quote=True)}">{html.escape(x)}</span>' for x in r["reacts"]) + "</div>"
        ed = ' <span class="edited">(edited)</span>' if r["edited"] else ""
        if g:
            rows.append(f'''<div class="msg grouped" id="m-{r["id"]}" data-author="{html.escape(r["author"], quote=True)}" data-search="{html.escape((r["author"] + " " + r["text"]).lower()[:4000], quote=True)}">
              <div class="gutter"><span class="mini-time">{html.escape(pretty_time(r["ts"]).split(" ")[-2] + " " + pretty_time(r["ts"]).split(" ")[-1]) if r["ts"] else ""}</span></div>
              <div class="body">{reply_html}<div class="content">{r["content_html"]}{ed}</div>{atts}{reacts}<div class="msgtools"><button data-copy="{canon}" title="Copy message link">🔗</button><button data-jump="{r["id"]}" title="Jump to this message">#</button></div></div></div>''')
        else:
            rows.append(f'''<div class="msg" id="m-{r["id"]}" data-author="{html.escape(r["author"], quote=True)}" data-search="{html.escape((r["author"] + " " + r["text"]).lower()[:4000], quote=True)}">
              <div class="avatarwrap">{av}</div>
              <div class="body">{reply_html}
                <div class="head"><span class="username" data-authorfilter="{html.escape(r["author"], quote=True)}" title="Filter by this author">{html.escape(r["author"])}</span><span class="timestamp" title="{html.escape(r["ts_title"] or r["ts"], quote=True)}">{html.escape(pretty_time(r["ts"]))} UTC</span></div>
                <div class="content">{r["content_html"]}{ed}</div>{atts}{reacts}
                <div class="msgtools"><button data-copy="{canon}" title="Copy message link">🔗</button><button data-jump="{r["id"]}" title="Jump to this message">#</button></div>
              </div></div>''')
    chan_html = ""
    for name, cid in CHANNELS:
        if cid == "heads":
            chan_html += f'<div class="cat">{html.escape(name)}</div>'
        else:
            active = " active" if cid == CHANNEL else ""
            chan_html += f'<div class="chan{active}" data-chan="{html.escape(name)}" data-id="{cid}"><span class="hash">#</span> {html.escape(name)}</div>'
    top_authors = ", ".join([f"{a} ({n})" for a, n in authors.most_common(12)])
    meta_bits = f"{len(recs)} messages · {recs[0]['ts'] if recs else ''} → {recs[-1]['ts'] if recs else ''} · window cutoff {d.get('cutoffISO', '')} · exported {d.get('exportedAt', '')}"
    page = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>#chat | Discord scrape viewer</title>
<style>
:root{{--bg:#313338;--bg2:#2b2d31;--side:#2b2d31;--rail:#1e1f22;--head:#313338;--text:#dbdee1;--muted:#949ba4;--link:#00a8fc;--hover:#2e3035;--accent:#5865f2}}
*{{box-sizing:border-box}} html,body{{height:100%}}
body{{margin:0;font:16px/1.375 "gg sans",Whitney,"Helvetica Neue",Helvetica,Arial,sans-serif;background:var(--bg);color:var(--text);overflow:hidden}}
.app{{display:flex;height:100vh}}
.rail{{width:72px;background:var(--rail);display:flex;flex-direction:column;align-items:center;padding:12px 0;gap:8px;flex:0 0 72px}}
.rail .ric{{width:48px;height:48px;border-radius:50%;background:#313338;display:flex;align-items:center;justify-content:center;color:#fff;font-weight:700;cursor:pointer;position:relative}}
.rail .ric.server{{background:#5865f2;border-radius:16px}}
.rail .ric.server:before{{content:"";position:absolute;left:-16px;top:8px;width:4px;height:32px;border-radius:0 4px 4px 0;background:#fff}}
.rail .sep{{width:32px;height:2px;background:#35363c;border-radius:1px}}
.side{{width:240px;background:var(--side);display:flex;flex-direction:column;flex:0 0 240px;min-width:0}}
.serverhead{{height:48px;flex:0 0 48px;border-bottom:1px solid #1f2124;display:flex;align-items:center;gap:6px;padding:0 16px;font-weight:700;font-size:15px;color:#f2f3f5;box-shadow:0 1px 0 rgba(0,0,0,.2)}}
.chans{{overflow-y:auto;padding:12px 8px;flex:1}}
.cat{{color:var(--muted);font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.02em;margin:14px 4px 4px}}
.chan{{padding:6px 8px;border-radius:4px;color:#949ba4;cursor:pointer;font-size:16px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.chan:hover{{background:#35373c;color:#dbdee1}} .chan.active{{background:#404249;color:#fff}}
.chan .hash{{color:#80848e;margin-right:4px}}
.me{{flex:0 0 auto;background:#232428;padding:8px;display:flex;align-items:center;gap:8px;font-size:14px}}
.me .avatar{{width:32px;height:32px}}
.main{{flex:1;display:flex;flex-direction:column;min-width:0;background:var(--bg)}}
.topbar{{height:48px;flex:0 0 48px;border-bottom:1px solid #232428;display:flex;align-items:center;gap:8px;padding:0 16px}}
.topbar .hash{{color:#80848e;font-size:24px}} .topbar .channame{{font-weight:700;color:#f2f3f5;font-size:16px}}
.topbar .topic{{color:var(--muted);font-size:14px;border-left:1px solid #4e5058;padding-left:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.topbar .sp{{flex:1}} .topbar input{{background:#1e1f22;border:0;color:var(--text);border-radius:4px;padding:6px 8px;width:230px;outline:none;font-size:14px}}
.iconbtn{{background:none;border:0;color:var(--muted);font-size:18px;cursor:pointer;padding:4px}} .iconbtn:hover{{color:#dbdee1}}
.notice{{background:#1e1f22;color:#b5bac1;font-size:13px;padding:6px 16px;border-bottom:1px solid #232428}}
#msgs{{flex:1;overflow-y:auto;padding:16px 0 24px;scroll-behavior:smooth}}
.date-divider{{display:flex;align-items:center;gap:8px;margin:24px 16px 8px;color:var(--muted);font-size:12px;font-weight:700}}
.date-divider:before,.date-divider:after{{content:"";height:1px;background:#3f4147;flex:1}}
.msg{{display:flex;padding:2px 16px 2px 0;position:relative;border-left:2px solid transparent}}
.msg:hover{{background:var(--hover)}} .msg.flash{{background:#3d3f45;border-left-color:var(--accent)}}
.msg .avatarwrap{{flex:0 0 72px;display:flex;justify-content:center;padding-top:2px}}
.avatar{{width:40px;height:40px;border-radius:50%;object-fit:cover;background:#5865f2}}
.avatar.fallback{{display:flex;align-items:center;justify-content:center;color:#fff;font-weight:700}}
.msg .gutter{{flex:0 0 72px;text-align:right;padding-right:8px}} .mini-time{{color:#949ba4;font-size:10px;opacity:0}}
.msg:hover .mini-time{{opacity:1}}
.body{{min-width:0;flex:1}}
.head{{display:flex;align-items:baseline;gap:8px;margin-top:2px}}
.username{{font-weight:600;color:#f2f3f5;cursor:pointer}} .username:hover{{text-decoration:underline}}
.timestamp{{color:var(--muted);font-size:12px;font-weight:500}}
.content{{white-space:pre-wrap;word-wrap:break-word;font-size:16px;color:#dbdee1}}
.content a{{color:var(--link);text-decoration:none}} .content a:hover{{text-decoration:underline}}
.content code{{background:#1e1f22;border-radius:3px;padding:2px 4px;font-family:Consolas,monospace;font-size:14px}}
.content pre{{background:#2b2d31;border:1px solid #1e1f22;border-radius:4px;padding:8px;overflow-x:auto}}
.content .mention{{background:rgba(88,101,242,.3);color:#c9cdfb;border-radius:3px;padding:0 2px}}
.content img.emote{{height:22px;vertical-align:-4px}}
.edited{{color:var(--muted);font-size:11px}}
.replyline{{color:var(--muted);font-size:14px;margin-bottom:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.replyline .replytext{{color:#949ba4}}
.attachments{{display:flex;gap:8px;flex-wrap:wrap;margin-top:6px}}
.attachments img.attach{{max-width:400px;max-height:300px;border-radius:8px;display:block}}
.reactions{{display:flex;gap:6px;flex-wrap:wrap;margin-top:6px}}
.reaction{{background:#2b2d31;border:1px solid #3f4147;border-radius:8px;padding:2px 8px;font-size:14px;color:#dbdee1}}
.msgtools{{position:absolute;right:16px;top:-14px;background:#313338;border:1px solid #232428;border-radius:4px;display:none;box-shadow:0 2px 6px rgba(0,0,0,.4)}}
.msg:hover .msgtools{{display:flex}} .msgtools button{{background:none;border:0;color:#b5bac1;padding:4px 8px;cursor:pointer}} .msgtools button:hover{{color:#fff}}
.jumpbar{{position:absolute;right:24px;bottom:96px;background:#2b2d31;border:1px solid #1e1f22;color:#fff;border-radius:16px;padding:6px 12px;cursor:pointer;display:none;z-index:5}}
.inputwrap{{flex:0 0 auto;padding:0 16px 24px;position:relative}}
.inputbox{{background:#383a40;border-radius:8px;display:flex;align-items:center;gap:10px;padding:0 12px}}
.inputbox .plus{{color:#b5bac1;font-size:22px}} .inputbox input{{flex:1;background:transparent;border:0;color:var(--text);font-size:16px;padding:13px 0;outline:none}}
.inputbox input::placeholder{{color:#6d6f78}}
.toast{{position:fixed;left:50%;bottom:110px;transform:translateX(-50%);background:#111214;color:#fff;padding:8px 16px;border-radius:8px;display:none;z-index:9}}
.hidden{{display:none!important}} mark{{background:#f0b232;color:#111;border-radius:2px;padding:0 1px}}
::-webkit-scrollbar{{width:8px}} ::-webkit-scrollbar-thumb{{background:#1a1b1e;border-radius:4px}}
@media(max-width:900px){{.side{{display:none}} .rail{{display:none}}}}
</style></head><body>
<div class="app">
  <div class="rail"><div class="ric" title="Direct Messages">💬</div><div class="sep"></div><div class="ric server" title="Server">S</div><div class="ric" title="Scrape viewer">+</div></div>
  <div class="side">
    <div class="serverhead">Server <span style="color:var(--muted)">▾</span></div>
    <div class="chans" id="chans">{chan_html}</div>
    <div class="me"><div class="avatar fallback">P</div><div style="min-width:0"><div style="color:#f2f3f5;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">member X (scrape session)</div><div style="color:var(--muted);font-size:12px">viewer — read only</div></div></div>
  </div>
  <div class="main">
    <div class="topbar"><span class="hash">#</span><span class="channame">chat</span><span class="topic">Example channel topic (edit in the viewer script)</span><span class="sp"></span>
      <input id="q" type="search" placeholder="Search (filters messages) — / to focus">
      <button class="iconbtn" id="topBtn" title="Jump to present">#</button><button class="iconbtn" id="helpBtn" title="About this scrape">?</button></div>
    <div class="notice">Scrape viewer · {html.escape(meta_bits)} · top authors: {html.escape(top_authors)} · click a username to filter by author, 🔗 copies message link, # jumps to &amp; flashes the message.</div>
    <div id="msgs">{''.join(rows)}</div>
    <button class="jumpbar" id="jumpPresent">Jump to Present</button>
    <div class="inputwrap"><div class="inputbox"><span class="plus">⊕</span><input id="quick" type="text" placeholder="Message #chat — viewer filter: type to highlight matches in view"><span style="color:#b5bac1">🎁 🎉</span></div></div>
  </div>
</div><div class="toast" id="toast"></div>
<script>
const msgsEl=document.getElementById('msgs');const q=document.getElementById('q');const quick=document.getElementById('quick');const toast=document.getElementById('toast');
function showToast(t){{toast.textContent=t;toast.style.display='block';setTimeout(()=>toast.style.display='none',2200);}}
function applyFilter(term){{term=(term||'').trim().toLowerCase();let n=0;document.querySelectorAll('.msg').forEach(el=>{{const hit=!term||(el.dataset.search||'').includes(term)||(el.dataset.author||'').toLowerCase().includes(term);el.classList.toggle('hidden',!hit);if(hit)n++;}});document.querySelectorAll('.date-divider').forEach(d=>d.classList.toggle('hidden',!!term));msgsEl.scrollTop=0;if(term)showToast(n+' matching messages');}}
q.addEventListener('input',()=>applyFilter(q.value));
quick.addEventListener('input',()=>{{const t=quick.value.trim().toLowerCase();document.querySelectorAll('.msg .content').forEach(c=>{{const raw=c.dataset.raw||c.innerHTML;c.dataset.raw=raw;if(!t){{c.innerHTML=raw;return;}}const plain=c.textContent;if(!plain.toLowerCase().includes(t)){{c.innerHTML=raw;return;}}c.innerHTML=raw.replace(new RegExp('('+t.replace(/[.*+?^${{}}()|[\\]\\\\]/g,'\\\\$&')+')','gi'),'<mark>$1</mark>');}});}});
quick.addEventListener('keydown',e=>{{if(e.key==='Enter')applyFilter(quick.value);}});
document.addEventListener('keydown',e=>{{if(e.key==='/'&&document.activeElement!==q&&document.activeElement!==quick){{e.preventDefault();q.focus();}}}});
document.addEventListener('click',e=>{{
 const au=e.target.closest('[data-authorfilter]'); if(au){{q.value=au.dataset.authorfilter;applyFilter(q.value);return;}}
 const cp=e.target.closest('[data-copy]'); if(cp){{navigator.clipboard&&navigator.clipboard.writeText(cp.dataset.copy);showToast('Message link copied');return;}}
 const jm=e.target.closest('[data-jump]'); if(jm){{const el=document.getElementById('m-'+jm.dataset.jump); if(el){{el.scrollIntoView({{block:'center'}});el.classList.add('flash');setTimeout(()=>el.classList.remove('flash'),1800);}}return;}}
 const ch=e.target.closest('.chan'); if(ch){{if(ch.dataset.id==='{CHANNEL}'){{document.querySelectorAll('.chan').forEach(x=>x.classList.toggle('active',x===ch));msgsEl.scrollTop=msgsEl.scrollHeight;}}else showToast('This scrape only contains #chat — open the live server for other channels.');}}
}});
document.getElementById('jumpPresent').addEventListener('click',()=>msgsEl.scrollTop=msgsEl.scrollHeight);
document.getElementById('topBtn').addEventListener('click',()=>msgsEl.scrollTop=msgsEl.scrollHeight);
document.getElementById('helpBtn').addEventListener('click',()=>showToast('Static scrape viewer — read-only. Use Search to filter; click usernames to filter by author.'));
msgsEl.addEventListener('scroll',()=>{{document.getElementById('jumpPresent').style.display=(msgsEl.scrollHeight-msgsEl.scrollTop-msgsEl.clientHeight>600)?'block':'none';}});
msgsEl.scrollTop=msgsEl.scrollHeight;
</script></body></html>'''
    OUT.write_text(page, encoding="utf-8")
    if OUT_ALT:
        OUT_ALT.parent.mkdir(parents=True, exist_ok=True)
        OUT_ALT.write_text(page, encoding="utf-8")
    print("wrote", OUT, len(page))
    print("authors top:", authors.most_common(5))
    print("range:", recs[0]["ts"] if recs else None, "->", recs[-1]["ts"] if recs else None, "n=", len(recs))


if __name__ == "__main__":
    main()
