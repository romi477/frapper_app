# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.1] — 2026-12-24

Random picks stop repeating what was just shown. Tags are stored without punctuation.

### Changed

- Random picks (Tag mode with an empty field, Count mode, `/f`, `/t`, `/c`) skip tags shown recently: the API remembers up to 1000 tags per language (at most half of the available ones) until it restarts

### Fixed

- Punctuation no longer ends up in tags: phrases created or edited in the web UI kept it all, the listener only dropped `,` and `.`. An exact search (`tag==`) now finds them. Existing tags are cleaned when the API starts; phrase texts and highlights do not change
- Punctuation in a tag query is ignored, and clicking a tag puts it into the search field without punctuation
- Story tags also drop a trailing `:`, `;`, `!` and `…`

## [1.1.0] — 2026-12-20

Web UI redesign to match the Android client: one set of sizes, flat plates, a new top strip. Random picks (Tag without a tag, Count) are now spread evenly over constructions.

### Added

- **Top strip** in the language color: `FRAPPER ▾` menu on the left, the four canvas dots in the center, a `PL | EN` switch on the right
- **FRAPPER menu**: Reset all canvases (`⌘K`), Keyboard shortcuts (`F1`), Stats (phrase counts), API docs, GitHub, Log out, and a footer with the signed-in account and the app version. Stats now works by click, so it is available on touch screens
- The last clicked card keeps a language-colored outline
- Toolbar counter shows `cards / unique tags`
- The badges window lists tags as chips with a repeat count (`×N`); clicking a chip searches that tag (Stories tags search Stories)

### Changed

- Shared size tokens (`--radius` 10px, `--row` 32px, `--gap` 8px) and Android text colors; plates are flat: no grain, header blur or card shadows (popups and dialogs keep theirs)
- Highlights: amber `#fde08a` in the original, muted gray in the translation; the original line is neutral text instead of the language color
- Mode tabs are text tabs of equal width with a 2px underline, in the order Count, Tag, Date, Tail, Slice, then a divider and Stories
- The toolbar is its own plate with the card count and the query-panel arrow on the right; the arrow hides only the modes and the input (`⌘E`) and is language-colored while they are hidden
- Cards use tighter padding and an 8px gap
- A search started from a card (tag badge, date, story tag, or a chip in the badges window) re-opens the query panel if it is collapsed, so the text it wrote is visible
- **Count** is the default query mode (on load and when Stories becomes unavailable); `Shift+↑/↓` steps through the modes in tab order
- A random tag (Tag mode with an empty field, `/f`, `/t`) is now picked evenly among distinct tags. Before, the tag came from a random row, so tags shared by many cards came up far more often
- `fetch-count` (Count mode, `/c`) returns one random card per construction tag first and repeats a tag only when there are fewer distinct tags than requested

### Removed

- Header links (language, ⌘ Keys, Reset, Logout), the version badge, the hover stats tooltip and the full-width collapse strip; their actions moved into the menu, the `PL | EN` switch and the toolbar arrow

## [1.0.2] — 2026-11-23

Web UI polish: macOS shortcuts and a lighter header.

### Added

- **⌘ Keys** in the header: hover or focus opens a popup listing every keyboard shortcut (hidden on narrow screens); `F1` pins it open (`Esc` or a click elsewhere closes it)

### Changed

- All shortcuts use `⌘` instead of `Ctrl`. Shortcuts that macOS browsers reserve moved: language switch `⌘J` (was `Ctrl+Q`), reset all canvases `⌘K` (was `Ctrl+R`), reset canvas `⌘D` (was `Ctrl+L`). Unchanged letters: `⌘I` add item, `⌘F` focus query, `⌘E` collapse header, `⌘S` save dialog
- Header links (language, Keys, Reset, Logout) are borderless, one size (68px), tightly spaced, and Reset/Logout get small icons, lift on hover and sink when pressed; language and Keys sit on the left, Reset and Logout on the right
- The `FRAPPER` title is smaller (15px) and centered; the "phrase trainer" subtitle is removed, which saves a header line
- Clicking anywhere on a card header (not only the arrow, and not only when collapsed) collapses or expands the card; its buttons, links and text selection keep working
- Holding a shortcut no longer repeats it, and `⌘`+`Shift` combinations are left to the browser
- The header no longer clips overflowing content (it sits above the canvas toolbar so popups are not cut off)

## [1.0.1] — 2026-10-05

Bug-fix release from a full code review.

### Security

- Phrase tag search (`/api/phrase/target-tag`, `/translate-tag`) no longer interpolates the tag into raw SQL: it is a bound parameter. Before, an authenticated request could run SQL and, through Pony's `$expr` evaluation in raw SQL, arbitrary Python in the API process
- Story HTML is re-serialized through an allowlist sanitizer on the server (`sanitize_html`) and in the web UI (on save and on render). The old regex blacklist let entity-encoded `javascript:` links, `<meta refresh>`, `<base>` and similar through

### Fixed

#### API

- `python -m app` now runs `ensure_db` before the models bind and check the database: a missing, empty or outdated SQLite file no longer crash-loops the API
- Tags with an apostrophe (e.g. `don't`) no longer return 500; `%` and `_` in a tag are matched literally
- `POST /api/phrase` skips phrases that already exist (or repeat within the batch) instead of rejecting the whole screenshot with 409
- `fetch-tail` serves only active phrases and takes the last `tail` rows by id (deleted ids no longer widen the pool)
- `DELETE /api/phrase/{id}` returns 404 for a missing phrase
- `POST /api/phrase-meta` is idempotent for the same message; a malformed `datetime_created` returns 422 instead of 500
- HTML stories keep the closing `>` of the root `</div>`; a migration step repairs bodies saved without it
- Plain-text stories containing `<` without a later `>` (e.g. `a<b`) are no longer truncated, and text after a trailing `&` is kept

#### Listener

- One failing screenshot no longer crashes the worker: it is parked in Redis DB 1; an unreachable API leaves the key queued for the next pass
- A key that already exists in DB 1 is replaced instead of being re-processed every 5 seconds
- Each phrase block of a screenshot keeps its own `metadata` (size, position, thresholds)
- Highlight sampling no longer wraps to the bottom row for words at the top edge or divides by zero on zero-width boxes

#### Bot

- `/l <tail>` works (it raised `IndexError`); `/l` and `/s` no longer match unrelated or over-long commands
- `/d` of a missing id replies "Not Found" instead of "OK"
- API and Redis calls run off the event loop with timeouts; failures are reported in the chat instead of freezing the bot or failing silently

#### Web UI

- Results fetched before a language switch keep their language, so edit/delete hit the right table
- "Today" in Date mode uses the local date (it was UTC)
- Deleting a phrase that is already gone removes the card instead of showing an error

### Changed

- The SQLite database lives in `data/` (`SQLITE_DB_PATH=data/frapper.db`); Compose mounts the directory and requires `SQLITE_DB_PATH`
- Redis persists the queue (AOF on the `redis-data` volume) and uses `noeviction` instead of `allkeys-lru`
- HTTP calls from the bot and listener (`FrapperApiClient`) time out after 30 seconds
- Removed the unused `TG_FRAPPER_ID` setting

### Added

- Pytest suites for `core`, `api`, `bot` and `listener`, run with `./scripts/run-tests.sh`

## [1.0.0] — 2026-09-04

Initial release of Frapper.

### Added

#### Pipeline

- Telegram ingest of Reverso-style phrase screenshots (Polish and English channels)
- OCR listener with highlight detection → word masks and construction tags
- Redis work queue between bot and listener (failed jobs retained in a separate DB)
- Shared `frapper_core` package (schemas, Redis keys, API client, mask rebuild, OCR constants)
- SQLite persistence via FastAPI + Pony ORM (`phrase_meta`, `phrase_pl`, `phrase_en`, `text_en`)

#### API

- Phrase endpoints: create (bulk + manual), fetch by tag / count / slice / tail / date / id, stats, update, delete
- Phrase-meta create and lookup for Telegram message correlation
- English Stories (`text_en`): create, list (optional tag filter), get, update, delete
- Text body normalization (plain text or single `<div class="window">` HTML dialogue)
- HTTP Basic Auth on API, web UI, and optional Swagger/ReDoc (`/docs`, `/redoc`, `/openapi.json`)
- Unauthenticated `/health` probe for Compose
- Tag search rules: substring for longer tags, exact match otherwise, trailing `==` for forced exact

#### Telegram bot

- Photo ingest into the phrase pipeline
- Commands: `/c`, `/s`, `/l`, `/f`, `/t`, `/d` (super-user), `/start`
- Highlighted phrase replies rebuilt from word masks

#### Web UI (`/web`)

- Single-page app with PL / EN language switch
- Query modes: Tag, Tail, Count, Slice, Date (with day navigation and count prefetch), Stories (EN only), debug ID
- Four fixed result canvases with horizontal carousel and line indicators
- Canvas toolbar: clear, collapse/expand all, shuffle, add item, dedupe, badges list (with copy), card count
- Canvas switch resets to Tag mode for a fresh construction search
- Phrase cards with mask highlights, edit/delete, collapse, date → Date mode, tag → Tag mode
- Story cards with lazy body load, HTML or plain text, tags, upload from disk, edit/delete
- Create/edit dialogs for phrases (click-to-toggle mask) and Stories
- YouGlish pronunciation (⌘ + double-click a word on an EN phrase target)
- Collapsible header, silver app shell, muted PL / azure EN themes
- Header chrome links (language, Reset, Logout); brand → GitHub; version badge → Swagger
- Card ↔ dialog morph animations; keyboard shortcuts; Logout via Basic Auth clear

#### Docs & tooling

- `README.md`, `CLAUDE.md`, Docker Compose stack (`compose.yaml`)
- UV workspace with locked dependencies (`pyproject.toml` / `uv.lock`)
- DB `ensure_db` / `migrate_db.py`, fixture loader, `scripts/docker-logs.sh`

[1.1.1]: https://github.com/romi477/frapper_app/releases/tag/v1.1.1
[1.1.0]: https://github.com/romi477/frapper_app/releases/tag/v1.1.0
[1.0.2]: https://github.com/romi477/frapper_app/releases/tag/v1.0.2
[1.0.1]: https://github.com/romi477/frapper_app/releases/tag/v1.0.1
[1.0.0]: https://github.com/romi477/frapper_app/releases/tag/v1.0.0
