"""Asynchronous client for ``youtube-playlist``.

A mirror of :mod:`scrapier_youtube_playlist.client`: same method names,
same arguments, same return shapes, awaited. The two send byte-identical
payloads because both build them through
:mod:`scrapier_youtube_playlist._params`, and a test asserts the two
surfaces stay in step.
"""
from __future__ import annotations

import asyncio
from typing import Any, Dict, List, Optional, Sequence, Union

import httpx

from . import _endpoints as ep
from . import _http
from . import _params as p
from .jobs import AsyncJob
from .models import Page

__all__ = ["AsyncYoutubePlaylist"]


class AsyncYoutubePlaylist:
    """Scrape a YouTube playlist's videos and its own details.

    Reads a playlist: every video in it, in playlist order, plus the
    playlist's own title, owner, description and counts from
    :meth:`playlist_info`.

    One request for the whole playlist -- it does not paginate.

    Every call is authenticated with your Scrapier API key, sent in the
    ``X-API-Key`` header. The key is read from the ``api_key`` argument
    or, failing that, the ``SCRAPIER_API_KEY`` environment variable.

    ::

        async with AsyncYoutubePlaylist() as client:
            url = "https://www.youtube.com/playlist?list=PLObrtcm1Kw6Odq5ks2R3bbJUGVVwQF-vw"
            print(await client.playlist_info(url))

            for video in await client.playlist(url):
                if video["is_playable"]:
                    print(video["position"], video["view_count_int"],
                          video["title"][:50])

    Worth knowing before you parse the output:

    * **It does not paginate, and the rows are under ``videos``.** Measured
      live: a 37-video playlist returned all 37 in one response with
      ``next_cursor`` ``None``, so there is no ``iter_`` method here. (The
      declared schema names ``playlist_info`` as the rows key; the live
      response puts the playlist's own details there and the videos under
      ``videos``.)

    * **``is_playable`` false means a deleted or private video.** YouTube keeps
      the slot in the playlist, so the row exists with most fields empty.
      Counting rows without checking this overstates a playlist's real
      contents.

    * **``channel`` is the video's uploader, not the playlist owner.** A
      curated playlist is mostly other people's videos; the owner is in
      :meth:`playlist_info`.

    * ``view_count`` is YouTube's display string and ``view_count_int`` is the
      number. Use the latter for arithmetic.

    Args:
        api_key: Your Scrapier key. Defaults to ``$SCRAPIER_API_KEY``.
        base_url: API root. Defaults to ``$SCRAPIER_BASE_URL`` or
            ``https://proxy.scrapier.io``.
        timeout: Per-request read timeout in seconds. The server allows
            itself 45s for this endpoint.
        max_retries: Retries for 429/503/5xx and transport failures, with
            jittered backoff that honours ``Retry-After``.
        http_client: An ``httpx.AsyncClient`` to reuse.
            When given, the caller owns closing it; otherwise this client
            manages its own.

    Raises:
        ConfigurationError: No API key was found.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        timeout: float = 120.0,
        max_retries: int = 3,
        http_client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        self._config = _http.Config.build(api_key, base_url, timeout, max_retries)
        self._owns_client = http_client is None
        self._client = http_client or httpx.AsyncClient(
            timeout=self._config.http_timeout()
        )

    # ── lifecycle ─────────────────────────────────────────────────────────
    @property
    def base_url(self) -> str:
        return self._config.base_url

    async def aclose(self) -> None:
        """Close the underlying connection pool, if this client owns it."""
        if self._owns_client:
            await self._client.aclose()

    async def __aenter__(self) -> "AsyncYoutubePlaylist":
        return self

    async def __aexit__(self, *exc_info: Any) -> None:
        await self.aclose()

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return f"<AsyncYoutubePlaylist base_url={self._config.base_url!r}>"

    # ── transport ─────────────────────────────────────────────────────────
    async def _send(self, endpoint: str, request: Dict[str, Any]) -> Dict[str, Any]:
        """Send one request, retrying what is worth retrying."""
        headers = dict(self._config.headers())
        headers.update(request.pop("headers", None) or {})
        attempt = 0
        while True:
            response: Optional[httpx.Response] = None
            try:
                response = await self._client.request(
                    headers=headers, timeout=self._config.http_timeout(), **request
                )
            except httpx.HTTPError as exc:
                if not _http.should_retry(None, attempt, self._config.max_retries):
                    raise _http.wrap_transport_error(exc, endpoint) from exc
            else:
                if not _http.should_retry(response, attempt, self._config.max_retries):
                    return _http.raise_for_response(response, endpoint)
            await asyncio.sleep(_http.backoff_delay(attempt, response))
            attempt += 1

    # ── account ───────────────────────────────────────────────────────────
    async def account(self) -> Dict[str, Any]:
        """Who your Scrapier key belongs to, and what it has left. Free."""
        return await self._send("me", _http.account_request(self._config))

    async def credits(self) -> Optional[int]:
        """Credit balance on this key, or ``None`` if the API did not report one."""
        return ((await self.account()).get("credits") or {}).get("balance")

    # ── generic access ────────────────────────────────────────────────────
    async def fetch(
        self,
        params: Optional[Dict[str, Any]] = None,
        *,
        method: str = "POST",
    ) -> Page:
        """Call the endpoint with a raw payload and return one :class:`Page`."""
        body = await self._send(
            ep.SLUG, _http.v2_request(self._config, ep.SLUG, params or {}, method)
        )
        return _http.to_page(body, ep.SLUG, ep.ITEMS_KEY)

    async def _page(
        self, params: Dict[str, Any], method: str, items_key: Optional[str] = None
    ) -> Page:
        body = await self._send(
            ep.SLUG, _http.v2_request(self._config, ep.SLUG, params, method)
        )
        return _http.to_page(body, ep.SLUG, items_key or ep.ITEMS_KEY)

    # ── bulk jobs ─────────────────────────────────────────────────────────
    async def _poll(self, job_id: str) -> Dict[str, Any]:
        return await self._send(
            f"jobs/{job_id}", _http.job_request(self._config, job_id)
        )

    async def job(self, job_id: str) -> AsyncJob:
        """Re-attach to a job submitted earlier, by id, and poll it once."""
        handle = AsyncJob({"job": {"job_id": job_id}}, self._poll)
        return await handle.refresh()

    async def playlist_page(
        self,
        url: Any,
        *,
        use_proxy: Optional[bool] = None,
        raw_data: Optional[bool] = None,
        method: str = "POST",
    ) -> Page:
        """One record from ``youtube-playlist``, envelope included.

        Most callers want the plain record instead - see :meth:`playlist`.

        Args:
            url: A YouTube playlist URL, or a bare playlist id
                    (``PLObrtcm1Kw6...``).
        """
        p.require(url, None, "playlist_page")
        return await self._page(
            p.build(url, use_proxy, raw_data),
            method,
        )

    async def playlist(
        self,
        url: Any,
        **kwargs: Any,
    ) -> List[Dict[str, Any]]:
        """Scrape a YouTube playlist's videos and its own details.

        One request, and all the rows it returns. This endpoint does not
        paginate, so there is no cursor to follow and no ``iter_`` method
        -- what you get here is everything.
        """
        page = await self.playlist_page(url, **kwargs)
        return page.items

    async def playlist_info(
        self,
        url: Any,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """Read ``playlist_info`` out of the response envelope.

        The playlist itself -- title, description, owner, video count,
        view count, thumbnail and when it was last updated.

        One request. This payload sits in the envelope beside the rows and
        never paginates, so there is nothing to walk.
        """
        page = await self.playlist_page(url, **kwargs)
        return page.data.get("playlist_info") or {}

    async def bulk(
        self,
        urls: Union[Any, Sequence[Any]],
        *,
        max_items: Optional[int] = None,
        use_proxy: Optional[bool] = None,
        idempotency_key: Optional[str] = None,
    ) -> AsyncJob:
        """Submit many inputs as one background job.

        Where :meth:`playlist` runs one scrape inside the HTTP request,
        this queues the work and hands back a
        :class:`~scrapier_youtube_playlist.jobs.AsyncJob` to poll - the
        right shape for hundreds of inputs.

        ::

            job = await client.bulk([...], max_items=1000)
            rows = await job.wait(timeout=1800)

        Args:
            urls: One input or a sequence of them.
            max_items: Rows per input, up to 10,000.
            idempotency_key: Sent as an ``Idempotency-Key`` header for
                first-party callers that honour it. Measured against
                ``proxy.scrapier.io`` it makes no difference, because
                dedupe there is already keyed on the parameters.

        Submits are deduplicated server-side on the request's own
        parameters, so an identical request returns the job the first
        one created - **including when that job failed**. Vary a
        parameter to force a fresh attempt.
        """
        body = await self._send(
            ep.SLUG,
            _http.v1_request(
                self._config,
                ep.SLUG,
                p.bulk_build(
                    urls,
                    max_items,
                    use_proxy,
                ),
                idempotency_key,
            ),
        )
        return AsyncJob(body, self._poll)
