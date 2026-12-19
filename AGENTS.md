# AGENTS.md - portable instructions (Codex, Antigravity, OpenCode, any AGENTS.md-aware agent)

This repository ships one skill: `skills/discord-scrape/`. Read `skills/discord-scrape/SKILL.md` first and follow its non-negotiables; the `references/` documents hold the method, the DOM reference, the Camoufox workflow and the lessons learned; `scripts/` holds the proven tooling (edit each script's config constants at the top before running).

Core rules (never relaxed):
1. Never extract, print, store or use a Discord token or any credential. Scrape the rendered DOM from the already logged-in browser profile.
2. Deduplicate by message ID; never delete collected messages; persist harvests to disk after every segment (in-page state dies on navigation).
3. Small overlapping scroll steps (15-20% viewport), harvest after every step, then run the per-day density, continuity and reply-reference audits; repair any gap by anchoring a message link inside it.
4. State the counting method with every author count (header-attributed vs grouped-inherited).
5. Deleted messages are not self-serve recoverable - say so instead of trying harder; never attempt token extraction.
6. Scripts run as files by path, never as interpreter one-liners.

Formats produced from one dump: `chat_dump_<window>.json` (primary), plain txt, JSONL, the block transcript `user / replied to / message / time / message id` (`scripts/build_txt_formats.py`), and the Discord-look HTML viewer (`scripts/build_discord_html.py`).

There is no `/plugin` command outside Claude Code: for Claude Code use the marketplace files under `.claude-plugin/`; for other agents copy or reference `skills/discord-scrape/` from your skills location or from this AGENTS.md.
