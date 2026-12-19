# Harvesting protocol - step by step (browser automation, logged-in session)

All snippets run with `browser_evaluate` (Playwright MCP) or equivalent. `CHAN` = channel id. Keep a JSON dump in a page-level variable **and** write it to disk after every segment.

## 0. Setup
```js
// find the scroller once
const scroller = [...document.querySelectorAll('*')].find(e =>
  e.getAttribute('role') === 'group' && e.scrollHeight > e.clientHeight + 100 && e.clientHeight > 200);
window.__scroller = window.__scroller || scroller;
window.__chatDump = window.__chatDump || {};   // id -> record
```
Open the channel URL first (`https://discord.com/channels/<guild>/<channel>`), wait for messages to render.

## 1. Harvest function (run after EVERY step)
```js
(function harvest() {
  const CHAN = "<CHANNEL_ID>"; // <- your channel id
  const out = window.__chatDump || (window.__chatDump = {});
  document.querySelectorAll(`[id^="chat-messages-${CHAN}-"]`).forEach(li => {
    const id = li.id.split("-").pop();
    const contentEl = li.querySelector(`#message-content-${id}`);
    const timeEl = li.querySelector(`#message-timestamp-${id}`) || li.querySelector("time[datetime]");
    const userEl = li.querySelector(`#message-username-${id}`);
    const replyEl = li.querySelector(`#message-reply-context-${id}`);
    let replyTo = null;
    if (replyEl) {
      const prev = replyEl.querySelector('[id^="message-content-"]');
      replyTo = prev ? prev.id.replace("message-content-", "") : null;
    }
    out[id] = {
      id,
      timestamp: timeEl ? timeEl.getAttribute("datetime") : null,
      text: contentEl ? contentEl.innerText : "",
      html: li.outerHTML,
      link: `https://discord.com/channels/<GUILD>/${CHAN}/${id}`,
      replyTo,
      headerAuthor: userEl ? (userEl.innerText.split("\n")[0] || "") : ""
    };
  });
  return Object.keys(out).length;
})()
```
Replace `<GUILD>`. The `html` field is what later exporters parse (author inheritance, reply text, attachments, reactions); keep it raw.

## 2. Scroll upward in small overlapping steps
```js
(async () => {
  const s = window.__scroller;
  for (let i = 0; i < 8; i++) {
    s.dispatchEvent(new WheelEvent("wheel", {deltaY: -700, bubbles: true}));
    await new Promise(r => setTimeout(r, 320));
    s.scrollTop = s.scrollTop - Math.floor(s.clientHeight * 0.16);
    await new Promise(r => setTimeout(r, 320));
    // call the harvest function here (step 1) or inline it
  }
  return s.scrollTop;
})()
```
- Use **15-20% of viewport** per step; never more than half a viewport. Each step must overlap the previous render.
- Long loops hit the 120 s evaluate timeout: keep each call to ~8-10 steps, persist, then run the next call.
- Stop when `scrollTop` reaches 0 or the oldest visible timestamp passes the cutoff.

## 3. Persist after every segment
```js
// blob download of the current dump
const data = JSON.stringify(Object.values(window.__chatDump));
const a = document.createElement("a");
a.href = URL.createObjectURL(new Blob([data], {type: "application/json"}));
a.download = "chat-dump-part-" + Date.now() + ".json";
a.click();
```
Then move the file from the browser artifacts folder into the bundle. Alternatively read the JSON back out with `browser_evaluate` in chunks and write it with the shell. Never rely on `window.__chatDump` surviving navigation.

## 4. Density audit (per day)
```js
(() => {
  const msgs = Object.values(window.__chatDump);
  const byDay = {};
  msgs.forEach(m => { const d = (m.timestamp || "").slice(0, 10); byDay[d] = (byDay[d] || 0) + 1; });
  return byDay;
})()
```
Zero or implausibly low days = suspect skip. Cross-check against neighbouring days and the 26-message batch size.

## 5. Gap repair (anchor a message link inside the gap)
Take a canonical link from a message just after the gap boundary, navigate to it (`https://discord.com/channels/<guild>/<channel>/<id>`), and harvest with the small-step method around it. Merge into the same dump by ID.

## 6. Continuity audit (gaps > 12 h)
```js
(() => {
  const msgs = Object.values(window.__chatDump).sort((a, b) => a.id.localeCompare(b.id, "en", {numeric: true}));
  const out = [];
  for (let i = 1; i < msgs.length; i++) {
    const dt = (new Date(msgs[i].timestamp)) - (new Date(msgs[i - 1].timestamp));
    if (dt > 12 * 3600 * 1000) out.push([msgs[i - 1].id, msgs[i - 1].timestamp, msgs[i].id, msgs[i].timestamp, (dt / 3600000).toFixed(1) + "h"]);
  }
  return out;
})()
```
Overnight/weekend lulls are normal. A suspicious gap (including a zero day) must be proven by a direct message-link jump: open the message after the gap, scroll up one step, confirm the previous id is the message before the gap.

## 7. Reply-reference audit
```js
(() => {
  const msgs = Object.values(window.__chatDump);
  const have = new Set(msgs.map(m => m.id));
  const missing = [];
  msgs.forEach(m => { if (m.replyTo && !have.has(m.replyTo)) missing.push([m.id, m.replyTo]); });
  return missing;
})()
```
Each missing referenced id gets a jump harvest (navigate to its link, capture surrounding messages). This finds edges the scroll missed.

## 8. Merge and finalize
```python
# merge all partial dumps by id (never delete collected messages)
import json, glob
merged = {}
for f in glob.glob("chat-dump*.json") + glob.glob("jump-harvest*.json"):
    for m in json.load(open(f, encoding="utf-8")):
        merged[m["id"]] = m
msgs = sorted(merged.values(), key=lambda m: int(m["id"]))
json.dump({"channel": "<chan>", "cutoffISO": "<cutoff>", "exportedAt": "<now>",
           "count": len(msgs), "messages": msgs},
          open("chat_dump_final.json", "w", encoding="utf-8"), ensure_ascii=False)
```
Re-run density + continuity on the merged file, then export formats (see `formats-and-exporters.md`).

## 9. What goes in the README / manifest
Window requested, cutoff ISO, exportedAt, count, oldest/newest, unique-ID count, zero-day list with proof, gap-repair notes, gap/continuity audit results, reply-ref repairs, method sentence ("logged-in DOM harvest, small overlapping steps, no token extraction"), known limitations, SHA-256 of every file.

## Failure modes seen in real runs (avoid them)
- Fast scrolling skipped 13 days (18-30 Nov) entirely: caught only by the density audit.
- In-page dump lost on navigation: recovered from on-disk parts.
- Renamed bundle folder broke hard-coded script paths.
- PowerPoint-style quoting errors from inline Python under PowerShell: write scripts to files.
- Accidentally clicking a page link mid-scrape navigated away: restart anchored on a message link.
- Submitting before the page's own widgets finish mounting: wait for stable DOM before interacting.
