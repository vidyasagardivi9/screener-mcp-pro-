"""Shared, rate-limited, retrying HTTP client for talking to screener.in."""

from __future__ import annotations

import asyncio
import time

import httpx
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential_jitter

from ..config import Settings
from ..robots import check_allowed


def _is_retryable(exc: BaseException) -> bool:
    if isinstance(exc, httpx.TransportError):
        return True
    if isinstance(exc, httpx.HTTPStatusError):
        status = exc.response.status_code
        return status == 429 or status >= 500
    return False


class ScreenerHTTPClient:
    """A single shared client: politeness pacing + retries + a short-lived page cache."""

    def __init__(self, settings: Settings, cache_ttl_seconds: float = 300.0):
        self._settings = settings
        self._client = httpx.AsyncClient(
            headers={"User-Agent": settings.user_agent},
            timeout=15.0,
            follow_redirects=True,
        )
        self._request_lock = asyncio.Lock()
        self._last_request_at = 0.0
        self._cache: dict[str, tuple[float, str]] = {}
        self._cache_ttl_seconds = cache_ttl_seconds

    @property
    def cookies(self) -> httpx.Cookies:
        return self._client.cookies

    async def aclose(self) -> None:
        await self._client.aclose()

    async def _pace(self) -> None:
        async with self._request_lock:
            elapsed = time.monotonic() - self._last_request_at
            wait_for = self._settings.request_delay_seconds - elapsed
            if wait_for > 0:
                await asyncio.sleep(wait_for)
            self._last_request_at = time.monotonic()

    @retry(
        retry=retry_if_exception(_is_retryable),
        stop=stop_after_attempt(3),
        wait=wait_exponential_jitter(initial=1, max=8),
        reraise=True,
    )
    async def _get(self, url: str, **kwargs) -> httpx.Response:
        await self._pace()
        response = await self._client.get(url, **kwargs)
        response.raise_for_status()
        return response

    async def get_text(self, url: str, *, use_cache: bool = True) -> str:
        check_allowed(url)
        if use_cache:
            cached = self._cache.get(url)
            if cached and (time.monotonic() - cached[0]) < self._cache_ttl_seconds:
                return cached[1]
        response = await self._get(url)
        text = response.text
        if use_cache:
            self._cache[url] = (time.monotonic(), text)
        return text

    async def post(self, url: str, *, data: dict, headers: dict | None = None) -> httpx.Response:
        check_allowed(url)
        await self._pace()
        return await self._client.post(url, data=data, headers=headers or {})
