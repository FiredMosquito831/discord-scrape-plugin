# Lessons learned (each earned by a real failure or measurement)

Read this before any scrape. Each line: the lesson, the evidence that makes it memorable.

## Completeness
- **Fast virtual-list scrolling silently skips messages.** A fast pass over 12 weeks missed 18-30 Nov 2026 entirely (13 zero days, including the 23 Nov incident day) because history loads in 26-message client batches while the viewport renders ~60. Use 15-20% viewport steps with harvest after every step.
- **A density audit is the only reliable detector.** Per-day counts from the merged dump showed the gap; the scroll log looked fine. Always run it, over the full range, and treat any zero/implausibly low day as a suspect skip until proven.
- **Density audits prove days, not completeness within a day.** The reply-reference audit (8 referenced IDs absent from the harvest) found edge messages the scroll missed; all 8 were live and were harvested by jump (+117 messages merged). Always audit referenced-but-absent IDs.
- **Zero days must be proven, not assumed.** 2026-09-12 had no messages; a direct jump from 11 Sep 17:23 UTC (id 1548021171067551866) to 13 Sep 09:55 UTC (id 1548633130208854139) showed nothing between - a genuinely quiet day, not a skip.
- **Continuity gaps > 12 h are usually real lulls.** 11 such gaps were all overnight/weekend except the verified Sep 11->13 gap (40.5 h). Prove any suspicious one by a direct jump.
- **Never trust an intermediate dump as final.** The bundle kept 4w (3,444), 12w (12,663), gap-fill and final 4m (22,681) dumps precisely so provenance could be checked later.

## Data handling
- **Persist to disk after every segment.** `window.__chatDump` disappeared on navigation more than once; one careful pass wrote only at the end and was lost. Blob-download the dump, then merge.
- **Dedupe by snowflake ID; never delete collected messages.** Merging partial dumps by ID is also how the jump repairs were folded in.
- **Keep the raw `html` field.** Every later format (author, reply target, block transcript, viewer) is derived from it; stripping it loses reply previews, reactions, attachments and role/tag text.

## Attribution and counts
- **Grouped messages have no header.** Consecutive messages by the same author inherit the previous author; ignoring this produced 1,711 Unknown authors in the first viewer build and systematic count differences (member X: 287 header-attributed vs 599-603 grouped-inherited; member Y after 14 Dec 14:41Z: 89 header vs 97 grouped).
- **State the counting method with every number.** Both counts are reproducible; a bare number is wrong.
- **Username spans contain role text.** Taking the span's full text yielded `ModeratorNameWithRole`; take own text children only (or the `data-text` attribute).
- **Match the message's exact content id.** `[id^="message-content-"]` hits the reply preview of another message; always compare to `message-content-<own-id>`.
- **Re-verify pasted third-party findings ID-by-ID against the dump.** Claims that looked authoritative contained two count errors and one mistyped Gmail ID (30/30 IDs verified, 15/15 sends verified, 3 corrections).

## Time and identifiers
- **Store UTC from `time[datetime]`; the client displays local time.** Convert before saying "recent"; mixed header zones must be normalised to UTC before sequencing.
- **Snowflakes encode time.** Sorting by ID and checking time agreement catches merge errors (a dump message whose timestamp contradicts its ID is a red flag).

## Tooling traps on this machine
- **PowerShell mangles inline Python** (`-c` one-liners with `$`, quotes, braces). Scripts as files, run by path.
- **`| tail` swallows exit codes.** Read the tool's own summary line.
- **Folder renames break hard-coded paths.** The `-4weeks` -> `-4months` rename broke three scripts with FileNotFoundError; grep for the old path after any rename.
- **Line endings:** scripted edits must read with `newline=""`, assert the anchor exactly once, and write the same newline back; never `sed -i`.
- **Backups before edits:** `.bak-<stamp>` beside every tracking file; never edit a backup.

## Browser session
- **Long evaluate calls background after ~120 s.** Chunk the work; resume from persisted state.
- **The backend can exit between sessions.** `browser_tabs` relaunches it; `browser_engine_status` shows the restart history.
- **Real user interaction matters.** Some widgets mount only after dwell + scroll + focus; poll for the mounted state before interacting, and never submit until the page's own checks are ready (a premature submit lost a draft and returned "verification challenge could not load").
- **Server-side rate limits exist.** After ~5 submissions the form answered "Too many submissions from your connection"; cooldown ~20 min, then continue. Batch with cooldowns, never hammer.

## Evidence discipline
- **Screenshots are samples, not proof of completeness.** Label them as sampled captures; the dump is the record.
- **Keyword counts are leads, not violations.** 102 insult/trolling-vocab hits mean 102 messages matched a vocabulary, nothing more.
- **Continued participation does not disprove private sanctions, and absence of a public sanction does not prove none.** DMs, timeouts and warnings are invisible in #chat text; ask for logs.
- **Never infer identity linkage between handles from the scrape.** handles that look related are not assumed to be one person; volume or opinion similarity proves nothing about account ownership.
- **Deleted messages are not self-serve recoverable.** Local caches yielded 0 hits, web exact phrases no copies, audit logs hold metadata only (~45 d), and retention is internal-only (public posts 180 d-2 y, backups 30-45 d, legal exceptions). Recovery = investigator/legal preservation or witness-held captures. Never extract the token to try harder.
