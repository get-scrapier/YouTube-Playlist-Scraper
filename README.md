[![YouTube Playlist Scraper API by Scrapier](assets/banner.svg)](https://scrapier.io?utm_source=github&utm_medium=referral&utm_content=youtube-playlist-scraper)

# YouTube Playlist Scraper for Python

Scrape a YouTube playlist to JSON: every video in order, with views and titles, plus the playlist's own details. Built on the [Scrapier API](https://scrapier.io?utm_source=github&utm_medium=referral&utm_content=youtube-playlist-scraper):
one HTTPS request, no headless browser to run, no parser to maintain.

[![tests](https://github.com/get-scrapier/YouTube-Playlist-Scraper/actions/workflows/test.yml/badge.svg)](https://github.com/get-scrapier/YouTube-Playlist-Scraper/actions/workflows/test.yml)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)](pyproject.toml)
[![Get a free API key](https://img.shields.io/badge/Get_a_free_API_key-F4511E)](https://app.scrapier.io/dashboard/api-keys?utm_source=github&utm_medium=referral&utm_content=youtube-playlist-scraper)

[Quickstart](#quickstart) · [Fields](#what-it-does) · [CLI](#command-line) · [FAQ](#faq)

## Quickstart

1. Get an API key from the [Scrapier dashboard](https://app.scrapier.io/dashboard/api-keys?utm_source=github&utm_medium=referral&utm_content=youtube-playlist-scraper). No credit card needed to start.
2. Install:

   ```bash
   pip install git+https://github.com/get-scrapier/YouTube-Playlist-Scraper
   ```

3. Run:

```python
from scrapier_youtube_playlist import YoutubePlaylist

client = YoutubePlaylist(api_key="sk_live_...")   # or set SCRAPIER_API_KEY

url = "https://www.youtube.com/playlist?list=PLObrtcm1Kw6Odq5ks2R3bbJUGVVwQF-vw"
print(client.playlist_info(url))

for video in client.playlist(url):
    if video["is_playable"]:
        print(video["position"], video["view_count_int"],
              video["title"][:50])
```

The same code is in [`examples/quickstart.py`](examples/quickstart.py).

## Use cases

- **Course and series indexing**
- **Dataset building**
- **Content audits**
- **Video research**

## What it does

Reads a playlist: every video in it, in playlist order, plus the
playlist's own title, owner, description and counts from
:meth:`playlist_info`.

One request for the whole playlist -- it does not paginate.

Wraps the Scrapier `youtube-playlist` endpoint.

## Calling it

```python
rows = client.playlist(url)   # a list
page = client.playlist_page(url)
page.items          # the same rows
page.data           # the whole envelope
```

One request. This endpoint does not paginate, so there is no cursor and
no `iter_` method.

## Also in the envelope

This endpoint returns more than rows. These read the extra payloads, one
request each:

- **`playlist_info()`** — The playlist itself -- title, description, owner, video count, view count, thumbnail and when it was last updated.

## Fields you actually get back

Observed on live responses, not copied from a schema.

| Field | Notes |
|---|---|
| `video_id`, `video_url` | identity |
| `title` | the video's title |
| `position` | where it sits in the playlist |
| `view_count`, `view_count_int` | views as YouTube's string and as a number |
| `duration`, `duration_label`, `duration_seconds` | how long it is, three ways |
| `published_time` | when it went up |
| `channel` | who made it -- not necessarily the playlist owner |
| `is_live`, `is_playable` | **check ``is_playable``** -- a deleted or private video still occupies a position |
| `thumbnail` | the cover image |
| `video_info`, `playlist_info` | nested detail blocks |
| `input_url`, `extracted_at` | echoes your input, and when |

## Quirks worth knowing

**It does not paginate, and the rows are under ``videos``.** Measured
live: a 37-video playlist returned all 37 in one response with
``next_cursor`` ``None``, so there is no ``iter_`` method here. (The
declared schema names ``playlist_info`` as the rows key; the live
response puts the playlist's own details there and the videos under
``videos``.)

**``is_playable`` false means a deleted or private video.** YouTube
keeps the slot in the playlist, so the row exists with most fields
empty. Counting rows without checking this overstates a playlist's real
contents.

**``channel`` is the video's uploader, not the playlist owner.** A
curated playlist is mostly other people's videos; the owner is in
:meth:`playlist_info`.

``view_count`` is YouTube's display string and ``view_count_int`` is the
number. Use the latter for arithmetic.

## Async

`AsyncYoutubePlaylist` exposes every method `YoutubePlaylist` does, with
identical arguments.

```python
import asyncio
from scrapier_youtube_playlist import AsyncYoutubePlaylist

async def main():
    async with AsyncYoutubePlaylist() as client:
        rows = await client.playlist(url)

asyncio.run(main())
```

## Bulk jobs

For hundreds of inputs, submit one background job instead of paging:

```python
job = client.bulk([...], max_items=1000)   # up to 10,000 per input
print(job.job_id, job.status)

rows = job.wait(timeout=1800, poll_interval=5)
```

Reattach from another process with `client.job(job_id)`, then read
`job.data`.

Submits are deduplicated server-side on the request parameters, so an
identical submit returns the job the first one created — including when
that job **failed**. Vary a parameter to force a fresh attempt.

## Errors

Everything derives from `ScrapierError`, so one `except` can catch the
lot while you still get to be specific when it matters.

```python
from scrapier_youtube_playlist import InsufficientCreditsError, RateLimitError, ScrapierError

try:
    rows = client.playlist(url)
except InsufficientCreditsError as exc:
    print(f"out of credits: {exc.balance} left, {exc.required} needed")
except RateLimitError as exc:
    print(f"slow down for {exc.retry_after}s")
except ScrapierError as exc:
    print(f"something else: {exc}")
```

| Exception | When |
|---|---|
| `ConfigurationError` | no API key, or a reserved parameter was passed |
| `TransportError` | the request never got a response |
| `BadRequestError` | 400 — bad input |
| `AuthenticationError` | 401 — bad or missing key |
| `InsufficientCreditsError` | 402 with a balance — carries `.balance` and `.required` |
| `NotFoundError` | 404 |
| `RateLimitError` | 429 — carries `.retry_after` |
| `ScrapeTimeoutError` | 504 — the scrape itself ran out of time |
| `ServiceUnavailableError` | 503 |
| `ServerError` | 5xx |
| `JobFailedError` | a bulk job finished in `failed` — carries `.errors` |
| `APIError` | the base for anything with a status code |

429, 503, 5xx and transport failures are retried automatically with
jittered backoff that honours `Retry-After`. 400, 401, 404 and a 402
about your balance are not — retrying those only wastes time.

## Command line

```bash
export SCRAPIER_API_KEY=sk_live_...

scrapier-youtube-playlist <url>
```

JSON on stdout and nothing else, so it pipes. Global flags (`--api-key`,
`--base-url`, `--timeout`, `--jsonl`, `--indent`) work anywhere on the
line. Exit codes: `0` success, `2` usage or configuration, `3` API
error.

## Client reference

```python
YoutubePlaylist(
    api_key=None,        # falls back to $SCRAPIER_API_KEY
    base_url=None,       # falls back to $SCRAPIER_BASE_URL, then the default
    timeout=120.0,
    max_retries=3,       # for 429/503/5xx and transport failures
    http_client=None,    # bring your own httpx.Client
)
```

The key is sent in the `X-API-Key` header only — never in a URL or a
request body, so it will not end up in a proxy log.

Every call also accepts `method="GET"` if you would rather the
parameters went in the query string, `use_proxy=True` to route the
scrape through Scrapier's proxy pool, and `raw_data=True` to get the
upstream payloads instead of parsed rows.

Python 3.9+. The only dependency is `httpx`. Ships `py.typed`.

## FAQ

### Is this YouTube Playlist Scraper free?
The client code is MIT-licensed. It needs a Scrapier API key, and requests are
billed in credits; failed requests are not billed. See
[pricing](https://scrapier.io/pricing?utm_source=github&utm_medium=referral&utm_content=youtube-playlist-scraper). You can start without a credit card.

### Do I need proxies or a headless browser?
No. The scrape runs on Scrapier's servers and returns JSON.

### How do I scrape in bulk?
Use [bulk jobs](#bulk-jobs): submit many inputs as one background job, then `job.wait()`.

### Can an AI agent use this?
Yes. See [`AGENTS.md`](AGENTS.md), or connect the
[Scrapier MCP server](https://docs.scrapier.io/ai/mcp/?utm_source=github&utm_medium=referral&utm_content=youtube-playlist-scraper).

## More from Scrapier

180+ endpoints across 35+ platforms: [browse them all](https://github.com/get-scrapier).

## Support

[Open an issue](https://github.com/get-scrapier/YouTube-Playlist-Scraper/issues) or read the [docs](https://docs.scrapier.io/?utm_source=github&utm_medium=referral&utm_content=youtube-playlist-scraper).

## License

MIT. See [LICENSE](LICENSE).
