# Discord web-client DOM reference (as verified in real harvests, Dec 2026)

Class-name suffixes (`_2i8Bfm`, `_SY_P2T`, …) are build-specific and change between Discord releases. Prefer **id attributes** and **structural predicates** (`class^="avatar_"`, `role="article"`) over exact class strings.

## The scroller (virtualized message list)
```js
[...document.querySelectorAll('*')].find(e =>
  e.getAttribute('role') === 'group' &&
  e.scrollHeight > e.clientHeight + 100 &&
  e.clientHeight > 200)
```
The list is virtualized: only ~60 message nodes exist at a time while the client fetches history in ~26-message batches (`GET /api/v9/channels/<id>/messages?before=<snowflake>&limit=26`). This is why large scroll jumps silently skip messages.

## Message node
```html
<li id="chat-messages-<channel>-<message-id>"
    data-list-item-id="chat-messages__chat-messages-<channel>-<message-id>"
    class="messageListItem_...">
  <div class="message_... cozyMessage_... groupStart_... hasReply_..." role="article"
       aria-labelledby="message-reply-context-<id> uid_3 message-content-<id> uid_4 message-timestamp-<id>">
    ...
```
Harvest selector: `[id^="chat-messages-<channel>-"]`. Message ID = the snowflake suffix (encodes creation time).

## Author / header
```html
<h3 class="header_..." aria-labelledby="message-username-<id> message-timestamp-<id>">
  <span id="message-username-<id>" class="headerText_...">
    <span class="username_... twoColorGradient..." data-text="Zinky" role="button">Zinky</span>
    <span><span role="button"><img alt="Role icon, Developer / Engineer" class="roleIcon_..."></span></span>
    <span id="_r_60_" class="hiddenVisually_...">Developer / Engineer</span>
  </span>
  <span class="timestamp_..."><span>
    <time id="message-timestamp-<id>" datetime="2026-08-15T15:07:36.981Z">8/15/26, 6:07 PM</time>
  </span></span>
</h3>
```
Extraction rule: scope to `id="message-username-<id>"`, then take the username span's **own text** or its `data-text` attribute. Taking `span.text()` naively produces `ModeratorNameWithRole` (role text bleeds in). The `<time datetime>` is UTC ISO; its visible text is the client's local time.

## Grouped messages (cozy grouping)
Consecutive messages by the same author within a few minutes have **no `<h3>` header**. Their author must be **inherited from the previous message** in ID order. This is the single biggest source of "Unknown" authors and of count differences between header-attributed and grouped-inherited counting.

## Avatar
`<img class="avatar_... clickable_..." src="https://cdn.discordapp.com/avatars/...">` inside the message node. Regex `class="avatar_` works; the decoration image (`avatarDecoration_`) is separate and must not be confused with it.

## Reply context
```html
<div id="message-reply-context-<id>" class="repliedMessage_..." aria-label="Zinky replying to bvlob">
  <div class="repliedMessageClickableSpine_..." aria-label="Jump To Reply" role="button"></div>
  <img class="replyAvatar_...">
  <span class="username_..." data-text="@bvlob">@bvlob</span>
  <div class="repliedTextPreview_..." role="button">
    <div id="message-content-1538204014435635211" class="repliedTextContent_...">I feel like anthropic does it for another reason</div>
  </div>
</div>
```
- `aria-label` = `<author> replying to <target>`.
- The quoted preview is a `div id="message-content-<REFERENCED-ID>"` - that id is the **replied-to message id**.
- When the original was deleted: `<span class="repliedTextPlaceholder_...">Original message was deleted</span>` and no referenced id.
- The harvested HTML contains **no href** for the jump link (Discord uses a JS spine button), so build the referenced message URL yourself: `https://discord.com/channels/<guild>/<channel>/<referenced-id>`.

## Content
`<div id="message-content-<id>" class="markup_... messageContent_...">…</div>`.
Match the **exact id** - a naive `[id^="message-content-"]` will hit the replied preview of another message. Inner markup: `<br>`, `<strong>`, `<em>`, `<code>`, `<pre>`, `<a href>`, `<span class="mention">`, `<img class="emote">`, lists, blockquotes, `blockquote`.

## Accessories
`<div id="message-accessories-<id>">`: reaction buttons (`aria-label` contains "reaction"), attachment images (`src` contains `/attachments/`), embeds, stickers. Attachments are URLs; files are not embedded in a DOM harvest.

## Pitfalls checklist
- Grouped message -> inherit author/avatar.
- Role/tag text bleeding into usernames -> own-text or `data-text`.
- Replied preview mistaken for own content -> exact id equality.
- `chat-messages-…` id uses the **channel** id, not the guild id.
- Client timestamps are local; the `datetime` attribute is UTC. Store UTC, label conversions.
- Edited messages show an "(edited)" marker.
- Bots: h3 may carry a `BOT` tag; bot authors are still messages.
- The DOM changes shape between Discord builds: re-inspect `message-reply-context` and username spans at the start of a new scrape instead of trusting this file blindly.
