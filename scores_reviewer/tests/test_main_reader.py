"""Offline tests for MainReader. No request leaves the computer."""

import time
from collections.abc import Callable

import httpx
import pytest

from src.readers.main_reader import MainReader, ReaderError

URL = "https://scores.test/games"

Handler = Callable[[httpx.Request], httpx.Response]


@pytest.fixture
def fake_web(monkeypatch: pytest.MonkeyPatch) -> Callable[[Handler], None]:
    """Make httpx.get answer with a handler instead of using the network."""

    def install(handler: Handler) -> None:
        def fake_get(url: str, **options) -> httpx.Response:
            with httpx.Client(transport=httpx.MockTransport(handler)) as client:
                return client.get(url, **options)

        monkeypatch.setattr(httpx, "get", fake_get)

    return install


@pytest.fixture(autouse=True)
def waits(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Record the waits between attempts instead of really waiting."""
    recorded = []
    monkeypatch.setattr(time, "sleep", recorded.append)
    return recorded


def answer_in_order(*responses: httpx.Response) -> Handler:
    """Return one response per attempt. An extra attempt fails the test."""
    remaining = list(responses)

    def handler(request: httpx.Request) -> httpx.Response:
        assert remaining, "the reader made more attempts than expected"
        return remaining.pop(0)

    return handler


def make_reader(**options) -> MainReader:
    return MainReader(url=URL, sport="basketball", league="NBA", **options)


def test_constructor_stores_sport_and_league():
    reader = make_reader()
    assert (reader.sport, reader.league) == ("basketball", "NBA")


def test_read_page_returns_parsed_html(fake_web):
    fake_web(lambda request: httpx.Response(200, html="<title>Scores</title>"))
    page = make_reader().read_page()
    assert page.title.string == "Scores"


def test_read_page_sends_expected_request(fake_web):
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, html="")

    fake_web(handler)
    make_reader(timeout_seconds=3).read_page()

    [request] = requests
    assert str(request.url) == URL
    assert request.headers["User-Agent"] == MainReader.HEADERS["User-Agent"]
    assert request.extensions["timeout"]["read"] == 3


def test_read_page_follows_redirects(fake_web):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/games":
            return httpx.Response(302, headers={"Location": "/new-games"})
        return httpx.Response(200, html="<title>New page</title>")

    fake_web(handler)
    assert make_reader().read_page().title.string == "New page"


@pytest.mark.parametrize("status_code", [403, 404, 429, 500])
def test_error_status_raises(fake_web, status_code):
    fake_web(lambda request: httpx.Response(status_code))
    with pytest.raises(ReaderError):
        make_reader().read_page()


@pytest.mark.parametrize("error", [httpx.ReadTimeout, httpx.ConnectError])
def test_connection_failure_raises(fake_web, error):
    def handler(request: httpx.Request) -> httpx.Response:
        raise error("simulated failure", request=request)

    fake_web(handler)
    with pytest.raises(ReaderError) as caught:
        make_reader().read_page()
    assert isinstance(caught.value.__cause__, error)


@pytest.mark.parametrize("status_code", [429, 500, 502, 503, 504])
def test_temporary_error_is_retried(fake_web, waits, status_code):
    fake_web(
        answer_in_order(
            httpx.Response(status_code),
            httpx.Response(200, html="<title>Scores</title>"),
        )
    )
    assert make_reader().read_page().title.string == "Scores"
    assert waits == [1]


def test_connection_failure_is_retried(fake_web, waits):
    attempts = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(request)
        if len(attempts) == 1:
            raise httpx.ReadTimeout("simulated failure", request=request)
        return httpx.Response(200, html="<title>Scores</title>")

    fake_web(handler)
    assert make_reader().read_page().title.string == "Scores"
    assert waits == [1]


def test_gives_up_after_max_attempts(fake_web, waits):
    fake_web(answer_in_order(*[httpx.Response(503) for _ in range(3)]))
    with pytest.raises(ReaderError):
        make_reader(max_attempts=3).read_page()
    assert waits == [1, 2]


@pytest.mark.parametrize("status_code", [403, 404])
def test_permanent_error_is_not_retried(fake_web, waits, status_code):
    fake_web(answer_in_order(httpx.Response(status_code)))
    with pytest.raises(ReaderError):
        make_reader().read_page()
    assert waits == []


def test_url_without_protocol_is_not_retried(waits):
    reader = MainReader(url="scores.test", sport="basketball", league="NBA")
    with pytest.raises(ReaderError):
        reader.read_page()
    assert waits == []


def test_waits_the_time_the_site_asks_for(fake_web, waits):
    fake_web(
        answer_in_order(
            httpx.Response(429, headers={"Retry-After": "7"}),
            httpx.Response(200, html=""),
        )
    )
    make_reader().read_page()
    assert waits == [7]


@pytest.mark.parametrize("retry_after", ["3600", "Wed, 30 Dec 2026 10:00:00 GMT"])
def test_does_not_retry_if_the_wait_is_too_long(fake_web, waits, retry_after):
    fake_web(
        answer_in_order(httpx.Response(429, headers={"Retry-After": retry_after}))
    )
    with pytest.raises(ReaderError):
        make_reader().read_page()
    assert waits == []


def test_reader_error_says_what_failed(fake_web):
    fake_web(lambda request: httpx.Response(404))
    with pytest.raises(ReaderError) as caught:
        make_reader().read_page()

    error = caught.value
    assert (error.league, error.url) == ("NBA", URL)
    assert str(error) == f"NBA page {URL} failed: HTTP 404"
    assert isinstance(error.__cause__, httpx.HTTPStatusError)


def test_reader_error_always_has_a_reason(fake_web):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("", request=request)

    fake_web(handler)
    with pytest.raises(ReaderError, match="failed: ReadTimeout"):
        make_reader().read_page()


def test_invalid_url_raises_reader_error(waits):
    reader = MainReader(url="https://scores.test:bad", sport="basketball", league="NBA")
    with pytest.raises(ReaderError) as caught:
        reader.read_page()
    assert isinstance(caught.value.__cause__, httpx.InvalidURL)
    assert waits == []


def test_read_json_returns_data_and_sends_api_key(fake_web):
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"data": [1, 2]})

    fake_web(handler)
    assert make_reader(api_key="fake-key").read_json() == {"data": [1, 2]}
    assert requests[0].headers["Authorization"] == "fake-key"


def test_no_api_key_sends_no_authorization(fake_web):
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, html="")

    fake_web(handler)
    make_reader().read_page()
    assert "Authorization" not in requests[0].headers


def test_read_json_rejects_other_content(fake_web):
    fake_web(lambda request: httpx.Response(200, html="<html></html>"))
    with pytest.raises(ReaderError, match="not JSON"):
        make_reader().read_json()


def test_error_does_not_show_the_api_key(fake_web):
    fake_web(lambda request: httpx.Response(401))
    with pytest.raises(ReaderError) as caught:
        make_reader(api_key="fake-key").read_json()
    assert "HTTP 401" in str(caught.value)
    assert "fake-key" not in str(caught.value)
