"""Official Python client for the Scrapier ``youtube-playlist`` endpoint.

Scrape a YouTube playlist's videos and its own details.

Reads a playlist: every video in it, in playlist order, plus the
playlist's own title, owner, description and counts from
:meth:`playlist_info`.

One request for the whole playlist -- it does not paginate.

::

    from scrapier_youtube_playlist import YoutubePlaylist

    client = YoutubePlaylist(api_key="sk_live_...")   # or $SCRAPIER_API_KEY

    url = "https://www.youtube.com/playlist?list=PLObrtcm1Kw6Odq5ks2R3bbJUGVVwQF-vw"
    print(client.playlist_info(url))

    for video in client.playlist(url):
        if video["is_playable"]:
            print(video["position"], video["view_count_int"],
                  video["title"][:50])

For many inputs at once there is ``client.bulk(...)``, which submits a
background job instead of paging.

:class:`AsyncYoutubePlaylist` is the same surface, awaited.

One package per endpoint: this one wraps ``youtube-playlist`` and
nothing else. See the README for the other Scrapier endpoint packages.

Create a key at https://app.scrapier.io/dashboard/api-keys.
"""
from ._endpoints import ENDPOINT, ITEMS_KEY, SLUG, BULK_INPUT_KEY
from ._http import DEFAULT_BASE_URL, ENV_API_KEY, ENV_BASE_URL
from ._version import __version__
from .async_client import AsyncYoutubePlaylist
from .client import YoutubePlaylist
from .errors import (
    APIError,
    AuthenticationError,
    BadRequestError,
    ConfigurationError,
    InsufficientCreditsError,
    JobFailedError,
    NotFoundError,
    RateLimitError,
    ScrapeTimeoutError,
    ScrapierError,
    ServerError,
    ServiceUnavailableError,
    TransportError,
)
from .jobs import AsyncJob, Job
from .models import Page

__all__ = [
    "__version__",
    "YoutubePlaylist",
    "AsyncYoutubePlaylist",
    "Page",
    "Job",
    "AsyncJob",
    "ScrapierError",
    "ConfigurationError",
    "TransportError",
    "APIError",
    "BadRequestError",
    "AuthenticationError",
    "InsufficientCreditsError",
    "NotFoundError",
    "RateLimitError",
    "ServiceUnavailableError",
    "ScrapeTimeoutError",
    "ServerError",
    "JobFailedError",
    "DEFAULT_BASE_URL",
    "ENV_API_KEY",
    "ENV_BASE_URL",
    "ENDPOINT",
    "SLUG",
    "ITEMS_KEY",
    "BULK_INPUT_KEY",
]
