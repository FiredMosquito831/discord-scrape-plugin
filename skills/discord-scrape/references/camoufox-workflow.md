# Camoufox / Playwright MCP workflow (how we actually drove the scrape)

The browser is the user's already logged-in Camoufox profile, driven through the Playwright MCP tools. One driver at a time; never touch tabs the user did not ask about; never read the Discord token or auth files.

## Tool inventory used
| Tool | Use in the scrape |
|---|---|
| `browser_navigate` | open `https://discord.com/channels/<guild>/<channel>` or a message link for a jump |
| `browser_evaluate` | run the harvest/scroll/audit JS snippets (the core of everything) |
| `browser_take_screenshot` | sampled segment captures; also reading rendered math/UI state |
| `browser_snapshot` | accessibility tree when a selector needs re-inspection |
| `browser_click` / `browser_mouse_click_xy` / `browser_mouse_wheel` / `browser_mouse_move_xy` | real user-like interaction (hover, wheel scroll, focus) |
| `browser_type` (`slowly:true`) | typing into form fields with real key events |
| `browser_find` | locate text/refs in the snapshot without dumping the whole tree |
| `browser_tabs` | list/new/select tabs; relaunches the backend when it died |
| `browser_engine_status` | backend health (running / exited / profile lock / restart history) |
| `browser_wait_for` | bounded waits for async widgets/renders (never unbounded polling) |
| `browser_file_upload` | upload files when a form requires them |
| `browser_run_code_unsafe` | last resort: raw Playwright Python in the server process (used only for what a named tool could not do) |
| `browser_press_key` | keyboard keys (Enter, Tab) |

Tool schemas are loaded on demand (`ToolSearch` -> `select:<name>`); load only what a step needs.

## The working pattern (proven)
1. **Anchor:** navigate to the channel; confirm the page title/snapshot shows it. Record the newest message ID via a harvest.
2. **Harvest:** `browser_evaluate` with the harvest function (see `harvesting-protocol.md`). Returns the running dump size - use it as the checkpoint number.
3. **Step:** one evaluate call scrolls 8-10 small steps (15-20% viewport each, ~320 ms sleeps) and harvests after every step. Each call returns a small status object (scrollTop, harvested count), not the dump.
4. **Persist:** after every segment, blob-download the dump (or read it out in chunks) before the next call. `window.__chatDump` does not survive navigation or reload.
5. **Audit:** density per day, continuity gaps, reply references (scripts in `scripts/` run outside the browser on the persisted dump).
6. **Repair:** navigate a message link inside a gap, harvest around it, merge by ID.
7. **Repeat** until the cutoff; then merge all parts and export formats.

## Bounded waits, resumable chunks
- A single `browser_evaluate` may run ~120 s before the harness backgrounds it. Keep each call short and self-contained; design every step so the next call can resume from the persisted dump.
- Use `browser_wait_for` with explicit time/text conditions; never poll forever.

## Known failure modes and fixes
| Symptom | Cause | Fix |
|---|---|---|
| Backend exited / "Target closed" | Camoufox backend dies between sessions | `browser_tabs` (list) relaunches; `browser_engine_status` shows restart history |
| Page blank / tab list shows unrelated tabs | The browser restored other user tabs | Select the right tab or navigate directly; never interact with unrelated tabs |
| Dump vanished | In-page JS store cleared by navigation | Re-harvest from the anchor; always persist to disk each segment |
| Widget/canvas empty after reload (e.g. form captcha) | Async mount needs dwell + interaction; one-shot server token | Poll until mounted before interacting; if it stays empty, pause rather than hammer |
| Rate limit ("too many submissions") | Server-side limiter | Stop, wait for cooldown (observed ~20 min), then continue in batches |
| Click at coordinates hit the wrong element | Layout shifted after scroll | Prefer element-targeted clicks; re-screenshot before coordinate clicks |
| `browser_evaluate` timeout | Long scroll loop | Shorter loops per call; resume from persisted state |

## Security discipline in the browser session
- Never read, print, store or use the Discord authorization token, cookies, local storage auth values, or Gmail OAuth token files. Request-shape capture (URL + header *names*) is the maximum.
- Profile searches for deleted-message recovery must skip auth stores (`key4.db`, `logins.json`, `cookies.sqlite`, `webappsstore.sqlite`) and redact token-like context before output.
- Screenshots are of the working window only; scan them for secrets before sharing.
- Do not upload or download private material to third-party services from the browser without explicit instruction.
