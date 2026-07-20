# api/bin-api/ — UK council scraper library (vendored fork)

> **Third-party code.** This is a fork of the open-source
> [UKBinCollectionData](https://github.com/robbrad/UKBinCollectionData) project
> (`uk_bin_collection`, GPL). Treat the bulk of it as upstream — prefer pulling fixes from
> upstream over hand-editing, and keep local changes minimal and clearly marked so future
> merges stay clean. The canonical docs are this project's own `README.md`, `wiki/`, and `docs/`.

## Role in Binzy

This is the **server-side fallback** in the bin-fetch pipeline (see root `CLAUDE.md`). It
handles councils that can't be scraped on-device — those needing Selenium/a browser or
complex sessions. It's self-hosted (target: a cheap VPS, replacing the old AWS setup) and
invoked by the `fetch-bin-data` Supabase edge function.

## Layout

- `uk_bin_collection/` — The library: one scraper module per council + shared collect logic.
- `uk_bin_collection_api_server/` — HTTP wrapper Binzy actually calls: `server.py`,
  `Dockerfile`, `docker-compose.yml`, `swagger.yaml`. This is the deployable surface.
- `custom_components/` — Home Assistant integration (upstream; not used by Binzy).
- `tests/` (under `uk_bin_collection/`), `conftest.py`, `pytest.ini`, `behave.ini` — Test
  suites, incl. BDD (`behave`) integration tests against live council sites.
- `pyproject.toml` (Poetry), `Makefile` — Build/dev tasks.

## When adding a council here

- First ask whether it could be done **client-side** instead (`client/config/council-scrapers.ts`)
  — that's the preferred, cheaper path. Only add here if it genuinely needs a browser or
  complex sessions.
- Follow the upstream scraper pattern (subclass the shared base, implement `parse_data`).
- Respect councils' infrastructure: scrape at a sensible frequency, per the upstream notice.
