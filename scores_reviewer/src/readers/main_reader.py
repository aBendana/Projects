"""Main reader: downloads web pages (HTML) and API responses (JSON)."""

import time
from typing import Any

import httpx
from bs4 import BeautifulSoup

from src.utils.http import describe_error, get_wait_seconds, is_temporary

MAX_WAIT_SECONDS = 30


class ReaderError(Exception):
    """A page could not be read. Says which league and URL failed."""

    def __init__(self, league: str, url: str, reason: str) -> None:
        super().__init__(f"{league} page {url} failed: {reason}")
        self.league = league
        self.url = url


class MainReader:
    """Reads the web page or API of one sport and league."""

    HEADERS = {"User-Agent": "scores-reviewer/0.1"}

    def __init__(
        self,
        url: str,
        sport: str,
        league: str,
        timeout_seconds: float = 15,
        max_attempts: int = 3,
        api_key: str | None = None,
    ) -> None:
        self.url = url
        self.sport = sport
        self.league = league
        self.timeout_seconds = timeout_seconds
        self.max_attempts = max_attempts
        self.api_key = api_key

    def read_page(self) -> BeautifulSoup:
        """Read a web page and return its parsed HTML.

        Raises ReaderError if the page cannot be read.
        """
        return BeautifulSoup(self._read().text, "html.parser")

    def read_json(self) -> Any:
        """Read an API response and return its data.

        Raises ReaderError if the API cannot be read or does not return JSON.
        """
        response = self._read()
        try:
            return response.json()
        except ValueError as error:
            reason = "the response is not JSON"
            raise ReaderError(self.league, self.url, reason) from error

    def _read(self) -> httpx.Response:
        """Download the URL and turn any failure into a ReaderError."""
        try:
            return self._fetch_with_retries()
        except (httpx.HTTPError, httpx.InvalidURL) as error:
            reason = describe_error(error)
            raise ReaderError(self.league, self.url, reason) from error

    def _fetch_with_retries(self) -> httpx.Response:
        """Repeat the download while the failure is temporary."""
        attempt = 1
        while True:
            try:
                return self._fetch()
            except httpx.HTTPError as error:
                if attempt >= self.max_attempts or not is_temporary(error):
                    raise
                wait_seconds = get_wait_seconds(error, attempt)
                if wait_seconds > MAX_WAIT_SECONDS:
                    raise
            time.sleep(wait_seconds)
            attempt += 1

    def _fetch(self) -> httpx.Response:
        """Make one attempt to download the URL."""
        headers = dict(self.HEADERS)
        if self.api_key is not None:
            headers["Authorization"] = self.api_key

        response = httpx.get(
            self.url,
            headers=headers,
            timeout=self.timeout_seconds,
            follow_redirects=True,
        )
        response.raise_for_status()
        return response
