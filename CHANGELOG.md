# Changelog

All notable changes to `scrapier-youtube-playlist` are recorded here.
This project follows [Semantic
Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-10-28

First release. Wraps the `youtube-playlist` endpoint.

### Added

- `YoutubePlaylist` and `AsyncYoutubePlaylist`, with identical surfaces.
- `playlist` and `playlist_page`.
- `bulk()` and `job()` for the v1 background job form, with `Job`/`AsyncJob` handles that poll, wait and reattach by id.
- A typed error hierarchy under `ScrapierError`, including `InsufficientCreditsError` carrying `.balance` and `.required`, and `RateLimitError` carrying `.retry_after`. 429/503/5xx and transport failures retry with jittered backoff; 400/401/404 and a 402 about the balance do not.
- `scrapier-youtube-playlist` command-line tool, JSON-only on stdout.
- `fetch()` as an escape hatch for parameters not yet wrapped.
- `py.typed`, so type checkers see the annotations.

### Renamed parameters

The wire name is kept in `_params.py` and nowhere else:

- `url` for the wire's `urls`.

### Notes on the API

Measured against the live endpoint and documented in the README rather
than smoothed over:

- **It does not paginate, and the rows are under ``videos``.** Measured
live: a 37-video playlist returned all 37 in one response with
``next_cursor`` ``None``, so there is no ``iter_`` method here. (The
declared schema names ``playlist_info`` as the rows key; the live
response puts the playlist's own details there and the videos under
``videos``.)

- **``is_playable`` false means a deleted or private video.** YouTube
keeps the slot in the playlist, so the row exists with most fields
empty. Counting rows without checking this overstates a playlist's real
contents.

- **``channel`` is the video's uploader, not the playlist owner.** A
curated playlist is mostly other people's videos; the owner is in
:meth:`playlist_info`.

- ``view_count`` is YouTube's display string and ``view_count_int`` is
the number. Use the latter for arithmetic.

[0.1.0]: https://github.com/devscraper-007/scrapier-youtube-playlist/releases/tag/v0.1.0
