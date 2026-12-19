# discord-scrape - Discord channel scraper skill (plugin + marketplace)

Turn a logged-in Discord web session into a complete, audited proof bundle: **HTML viewer, txt, JSONL and a block transcript** (`user` / `replied to` / `message` / `time` / `message id`), with gap repair, density/continuity/reply audits and a deleted-message sweep. Built from a real 22,681-message, 4-month scrape.

## Layout

```
.claude-plugin/plugin.json       plugin manifest
.claude-plugin/marketplace.json  marketplace manifest
skills/discord-scrape/           the skill (SKILL.md, references/, scripts/)
AGENTS.md                        portable instructions for non-Claude agents
```

## Install

**Claude Code** (the only one with `/plugin`):
```
/plugin marketplace add <owner>/discord-scrape-plugin   # or a local path to this folder
/plugin install discord-scrape@discord-scrape-marketplace
```
Manage afterwards with `/plugin` (enable/disable/update/remove).

**Codex / Antigravity / OpenCode and other AGENTS.md-aware agents:** point the agent at this repository's `AGENTS.md`, or copy `skills/discord-scrape/` into that tool's skills directory. These tools do not have Claude Code's `/plugin` marketplace command; the skill content is the same.

## Quick start (any server)

1. Open the target channel in your logged-in browser (Camoufox recommended; any Playwright-MCP-capable browser works): `https://discord.com/channels/<GUILD_ID>/<CHANNEL_ID>`.
2. Read `skills/discord-scrape/SKILL.md`, then `references/harvesting-protocol.md` - it contains the harvest/scroll JS with `<GUILD>` and `<CHAN>` placeholders to fill.
3. Harvest upward in small overlapping steps, persisting the dump to disk after every segment.
4. Audit: `density_audit.py`, `continuity_audit.py`, `reply_ref_audit.py` (edit each script's config block first). Repair any gap by anchoring a message link inside it.
5. Merge: `merge_dumps.py` (+ `merge_jump_harvests.py` for repairs) -> final `chat_dump_<window>.json`.
6. Export: `python build_txt_formats.py --dump chat_dump_final.json --outdir exports --prefix chat` gives plain txt, JSONL and the block transcript; `build_discord_html.py` builds the viewer after you set its CONFIG.
7. Manifest: `bundle_manifest.py` writes `BUNDLE_INDEX.json` with SHA-256 per file.

Works for any public or member-accessible channel; the channel ID is the only server-specific input. Attachments and private sanctions are not in channel text (see `references/formats-and-exporters.md`).

## What the skill does

- Harvests a Discord channel through the **already logged-in browser** (Camoufox / Playwright MCP), never touching the token.
- Keeps every fidelity detail (raw message HTML, author, reply context, attachments URLs, reactions, edited markers, UTC timestamps, snowflakes).
- **Proves completeness**: per-day density, continuity gaps, reply-reference jump repairs, merge by message ID.
- Exports: primary JSON dump, plain txt, JSONL, block transcript, Discord-look HTML viewer, cleaned HTML fragments, sampled screenshots, SHA-256 bundle manifest.

## Safety

Only scrape channels/servers you are authorized to access, keep witness-private content private, and never attempt to bypass bans or extract credentials. The skill refuses token extraction by design.

## Support scripts

All scripts under `skills/discord-scrape/scripts/` are the actual ones used in production; each has a config block at the top (paths, dates, targets) to edit before running. `build_txt_formats.py` is self-contained; `build_discord_html.py` carries a CONFIG section.

Version 1.0.0
