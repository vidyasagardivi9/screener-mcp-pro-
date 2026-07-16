"""Best-effort, lazy Screener.in login.

Verified against the live login page on 2026-07-16: a plain Django-style
form (csrfmiddlewaretoken + username + password, POST to /login/), no
CAPTCHA or other bot-detection challenge present. Since every v1 tool works
on public company pages that don't require a login, this module never
raises -- it just tries once, records whether it worked, and lets callers
proceed anonymously either way. Session cookies live only in the shared
httpx client's in-memory cookie jar for the process lifetime; nothing is
written to disk, and the password is never logged.
"""

from __future__ import annotations

from bs4 import BeautifulSoup

from .config import Settings
from .scraper.client import ScreenerHTTPClient
from .scraper.urls import LOGIN_PAGE, LOGIN_SUBMIT


class ScreenerSession:
    def __init__(self, client: ScreenerHTTPClient, settings: Settings):
        self._client = client
        self._settings = settings
        self._login_attempted = False
        self._authenticated = False
        self._last_error: str | None = None

    @property
    def has_credentials(self) -> bool:
        return self._settings.has_credentials

    @property
    def login_attempted(self) -> bool:
        return self._login_attempted

    @property
    def authenticated(self) -> bool:
        return self._authenticated

    @property
    def last_error(self) -> str | None:
        return self._last_error

    async def ensure_login(self) -> bool:
        if self._login_attempted:
            return self._authenticated
        self._login_attempted = True

        if not self.has_credentials:
            return False

        try:
            login_page_html = await self._client.get_text(LOGIN_PAGE, use_cache=False)
            soup = BeautifulSoup(login_page_html, "lxml")
            token_input = soup.find("input", {"name": "csrfmiddlewaretoken"})
            if token_input is None or not token_input.get("value"):
                self._last_error = "Could not locate CSRF token on screener.in's login page."
                return False

            response = await self._client.post(
                LOGIN_SUBMIT,
                data={
                    "csrfmiddlewaretoken": token_input["value"],
                    "username": self._settings.username,
                    "password": self._settings.password,
                    "next": "",
                },
                headers={"Referer": LOGIN_PAGE},
            )

            if "sessionid" in self._client.cookies:
                self._authenticated = True
                return True

            self._last_error = f"Login did not succeed (HTTP {response.status_code}); staying anonymous."
            return False
        except Exception as exc:  # noqa: BLE001 - login must never raise
            self._last_error = f"Login attempt failed: {exc}"
            return False
