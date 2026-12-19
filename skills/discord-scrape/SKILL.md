---
name: discord-scrape
description: Scrape Discord channels through an already logged-in browser into a complete, audited proof bundle - HTML viewer, txt, jsonl and a user / replied-to / message / time / message-id transcript - with gap repair, density/continuity audits and a deleted-message sweep. Use when asked to scrape, export, archive or verify a Discord channel or server, to repair gaps in an existing scrape, to convert a scrape dump into other formats, or to audit scrape completeness.
---

# discord-scrape

Scrape a Discord channel through the logged-in web client (Camoufox / Playwright MCP or any browser automation), keep every fidelity detail, prove completeness with audits, and export the bundle in several formats.

## Non-negotiables

1. **Never extract, print, store or use the Discord token.** The web client injects its own authorization headers; a raw `fetch` without them returns 401. Harvest the rendered DOM instead. Do not read process command lines or auth files.
2. **Work in the user's already logged-in browser profile.** One driver at a time; never touch tabs the user did not ask about.
3. **Deduplicate by message ID (snowflake).** Every harvest merges into a dict keyed by ID; never delete collected messages.
4. **Persist to disk incrementally.** In-page stores (`window.__chatDump`) die on navigation or reload. Harvest -> blob-download -> merge, after every segment.
5. **Prove completeness, don't assume it.** Fast scrolling silently skips messages (virtualized list + 26-message client fetches). Small overlapping steps, harvest every step, then per-day density + continuity + reply-reference audits.
6. Scripts as files run by path; no `-c` one-liners or heredocs into interpreters (PowerShell mangles `$`, quotes, braces).

## Formats the bundle carries

| Format | File | Role |
|---|---|---|
| Canonical JSON dump | `chat_dump_<window>.json` | Primary record: `{channel, cutoffISO, exportedAt, count, messages:[{id, timestamp, text, html, link}]}` |
| Plain txt | `chat_text_<window>.txt` | One line per message: `[timestamp] id=<snowflake> <content>` |
| JSONL | `chat_text_<window>.jsonl` | One JSON object per message with author + reply target resolved |
| **Block txt** | `chat_user_reply_message_timeid.txt` | Official-style transcript: `user / replied to / message / time / message id` per message block |
| HTML viewer | `discord_chat.html` | Discord-look interactive recreation (labelled derivative, not Discord assets) |
| Cleaned HTML | `messages_clean.html` | Per-message fragments with classes/styles stripped |
| Screenshots | `screenshots/seg-*.png` | Sampled viewport captures via message-link jumps (not exhaustive) |
| Integrity | `BUNDLE_INDEX.json`, `export_meta*.json`, `README.md` | SHA-256 per file, window/counts/method, bundle guide |

## End-to-end workflow

1. **Open the channel** in the logged-in browser: `https://discord.com/channels/<guild>/<channel>`.
2. **Find the scroller** (see `references/discord-dom.md`) and record the baseline: newest message ID + time.
3. **Harvest upward in small overlapping steps** - wheel/scrollTop by ~15-20% of the viewport, sleep ~300 ms, harvest rendered `[id^="chat-messages-<channel>-"]` nodes after every step (see `references/harvesting-protocol.md`).
4. **Persist after every segment** (blob download of the JSON), then continue. Never hold the only copy in page memory.
5. **Stop at the cutoff** (window start). Record oldest/newest, count, unique-ID count.
6. **Audit density per day.** Any zero/implausible day = suspect skip. **Repair by anchoring a message link inside the gap and harvesting carefully.**
7. **Audit continuity** (gaps > 12 h are usually overnight/weekend; prove any suspicious one by a direct jump).
8. **Audit reply references**: any referenced-but-absent message ID gets a jump harvest.
9. **Merge all partial dumps** by ID, write the final `chat_dump_<window>.json`.
10. **Export formats** with `scripts/build_txt_formats.py` and (optionally) rebuild the HTML viewer with `scripts/build_discord_html.py`.
11. **Write the manifest**: `BUNDLE_INDEX.json` with SHA-256 + sizes; a README stating window, counts, zero days, method, known limits.
12. **Deleted-message sweep** if relevant (see `references/formats-and-exporters.md` limits and sweep).

## References

- `references/discord-dom.md` - selectors, message node structure, author extraction, grouping, reply context, timestamps, pitfalls.
- `references/harvesting-protocol.md` - the exact step-by-step browser procedure with copy-ready JS, audits, gap repair, merge.
- `references/camoufox-workflow.md` - how the scrape was actually driven through Camoufox/Playwright MCP: tool-by-tool roles, the proven step pattern, bounded waits, failure modes and the security discipline of the browser session.
- `references/lessons-learned.md` - every hard-won lesson with its evidence: skipped windows, density/reply audits, attribution counts, time zones, tooling traps, deleted-message limits, evidence discipline.
- `references/formats-and-exporters.md` - dump schema, every export format incl. the block format, counting rules (header vs inherited), integrity and limitations.

## Scripts

All scripts are the ones used on a real 22,681-message scrape. They are templates: each carries a hard-coded `ROOT` path at the top from the original run - change it (and any window/date constants) before running. Scripts as files, run by path.

- **Export:** `build_txt_formats.py` - dump -> plain txt + jsonl + block txt (`--dump`, `--outdir`, `--prefix`); `build_discord_html.py` - the verified Discord-look viewer builder (edit ROOT/DUMP/OUT/CHANNELS at top).
- **Audit/repair:** `continuity_audit.py` (gaps > 12 h + boundary-day probes), `density_audit.py` (per-day counts, flags zero days), `reply_ref_audit` (`reply_ref_audit.py`: reply references absent from harvest + >6 h gaps + tombstone text), `verify_quiet_day.py` (prove a zero day via neighbours), `count_authors.py` (header vs grouped-inherited counts - always report both), `verify_cited_ids.py` (check cited message IDs exist with timestamp/text), `inspect_dump.py` (structure/stats of a dump), `viewer_qa.py` (row count, Unknown authors, sample markup).
- **Merge/manifest:** `merge_dumps.py` (merge partial dumps by ID -> final dump + zero-day list), `merge_jump_harvests.py` (fold jump-repair downloads into the final dump + verify target IDs), `bundle_manifest.py` (SHA-256 index `BUNDLE_INDEX.json` + viewer copy), `screenshot_targets.py` (pick jump targets from the dump).
- **Deleted-message sweep:** `cache_search.py` - byte-search of the Camoufox profile for known deleted phrases; skips auth stores and redacts token-like context.
