# Formats, counting rules, integrity and limitations

## Dump schema (primary record)
```json
{"channel": "<CHANNEL_ID>", "server": "<GUILD_ID>",
 "name": "#chat", "window": "4 months requested (122 days)",
 "cutoffISO": "2026-08-15T10:21:22.577807Z", "exportedAt": "2026-12-15T11:27:57.090628Z",
 "count": 22681, "oldest": "...", "newest": "...",
 "zero_days": [], "zero_day_note": "...", "method": "...",
 "messages": [{"id": "<snowflake>", "timestamp": "<UTC ISO from time[datetime]>",
               "text": "<innerText>", "html": "<li outerHTML>", "link": "<canonical URL>"}]}
```
`html` is the fidelity field - every later format is derived from it, so never strip it from the primary dump.

## Export formats

### 1. Plain txt (`chat_text_<window>.txt`)
One line per message, sorted by snowflake:
```
[2026-12-01T19:29:03.448Z] id=1577406194035720225 <content, newlines collapsed>
```
Grep-friendly; lossy vs dump HTML (no reply context, no attachments).

### 2. JSONL (`chat_text_<window>.jsonl`)
One object per message: `{"id", "timestamp", "author", "replyTo", "replyText", "text", "link"}`. Author resolved with grouped inheritance; `replyTo` is the referenced message id (null when none or deleted).

### 3. Block txt - official-style transcript (`chat_user_reply_message_timeid.txt`)
The user's requested format, one block per message:
```
user: moderator Z
replied to: other member (1234567890123456789) "quoted text of the replied message"
message: example message body (multi-line messages are indented)
time: 2026-12-05T21:06:43.232Z
message id: 1234567890123456789
https://discord.com/channels/<GUILD_ID>/<CHANNEL_ID>/1234567890123456789
────────────────────────────────────────
```
Rules: `replied to` shows the target author + id + quoted preview when the reference is in the dump; when the target is not in the dump (deleted or outside window) it shows `(not in dump - id <id>)` or `(original message was deleted)`; when there is no reply, `replied to: -`. `time` is UTC ISO verbatim. Multi-line messages are indented under `message:`. Built by `scripts/build_txt_formats.py`.

### 4. HTML viewer
Interactive Discord-look recreation (server rail, channel sidebar, grouped messages, date dividers, search, author filter, copy-link, jump-and-flash, Jump-to-Present). It is a labelled derivative built from the dump - not Discord's own assets, not an official export. Rebuild with `scripts/build_discord_html.py` (edit ROOT/DUMP/OUT/CHANNELS at the top).

### 5. Cleaned HTML fragments
Per-message content HTML with classes/styles stripped, for markup review.

### 6. Screenshots
Sampled viewport captures at jump targets (weekly anchors + incidents + present). They are visual corroboration samples, explicitly not an exhaustive capture of every message.

## Counting rules - always state the method
- **Header-attributed:** count only messages whose own `<h3>` carries a username. Under-counts grouped consecutive messages.
- **Grouped-inherited (viewer):** grouped messages inherit the previous author. Over-counts nothing but attributes grouped rows to the previous author.
- Real example: member X = 287 header-attributed vs 599-603 grouped-inherited in the same dump; member Y after 14 Dec 14:41Z = 89 header vs 97 grouped. Both numbers are reproducible; a number without its method is wrong.

## Integrity
- `BUNDLE_INDEX.json`: SHA-256 + bytes for every bundle file and screenshot.
- Write the bundle README with window, counts, zero days + proof, method, limitations.
- Everything in the bundle is a derived scrape; the original Discord records remain the platform's.

## Limitations (state them, do not hide them)
- Deleted messages are absent by definition. The sweep: (1) byte-search local browser profile caches for known deleted phrases (exclude auth files); (2) exact-phrase web search; (3) check for a visible mod-log/logger channel; (4) note that audit logs hold metadata only (~45 days, `VIEW_AUDIT_LOG`, self/bot deletions may be unlogged) and that Discord's retention article describes removal with internal policy retention (public posts 180 d-2 y), backup deletion (30-45 d) and legal-preservation exceptions. Recovery routes = investigator/legal preservation or witness-held captures. Never attempt token extraction.
- Private sanctions (DMs, timeouts, warnings) do not appear in public channel text.
- Attachments are URLs only; media files are not downloaded by a DOM harvest.
- Screenshots are sampled, not exhaustive.
- Timestamps are Discord-rendered `datetime` values; the client's displayed local time is not normalized.
- Keyword screening counts are leads, not violations.
- Presence of a message is proven; authorship identity linkage across accounts is not - never infer that two handles are one person from the scrape alone.
