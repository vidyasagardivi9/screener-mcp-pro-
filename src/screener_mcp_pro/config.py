"""Environment-driven configuration for screener-mcp-pro."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    username: str | None
    password: str | None
    request_delay_seconds: float
    user_agent: str

    @property
    def has_credentials(self) -> bool:
        return bool(self.username and self.password)


def load_settings() -> Settings:
    return Settings(
        username=os.environ.get("SCREENER_USERNAME") or None,
        password=os.environ.get("SCREENER_PASSWORD") or None,
        request_delay_seconds=float(os.environ.get("SCREENER_REQUEST_DELAY_SECONDS", "1.5")),
        user_agent=os.environ.get(
            "SCREENER_USER_AGENT",
            "screener-mcp-pro/0.1 (+https://github.com/vidyasagardivi9/screener-mcp-pro-)",
        ),
    )
