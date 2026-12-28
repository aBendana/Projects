"""Offline tests with fictional games."""

import json
from datetime import date

import pytest
from bs4 import BeautifulSoup

from src.parsers.errors import ScoreboardError
from src.parsers.nba import parse_games

DAY = date(2026, 1, 15)


def make_page(status=3, text="Final", away=101, home=99, **props):
    card = {
        "gameId": "001",
        "gameStatus": status,
        "gameTimeUtc": "2026-01-16T00:30:00Z",
        "gameStatusText": text,
        "awayTeam": {"teamTricode": "AAA", "score": away},
        "homeTeam": {"teamTricode": "BBB", "score": home},
    }
    page_props = {
        "hasError": False,
        "selectedDate": "2026-01-15",
        "gameCardFeed": {
            "nextPageToken": None,
            "modules": [{"cards": [{"cardType": "game", "cardData": card}]}],
        },
    } | props
    data = json.dumps({"props": {"pageProps": page_props}})
    html = f'<script id="__NEXT_DATA__" type="application/json">{data}</script>'
    return BeautifulSoup(html, "html.parser")


@pytest.mark.parametrize("text", ["Final", "Final/OT"])
def test_final_game(text):
    [game] = parse_games(make_page(text=text), DAY)
    assert (game.away_team, game.away_score) == ("AAA", 101)
    assert (game.home_team, game.home_score) == ("BBB", 99)
    assert game.status == "final"
    assert game.league == "NBA"
    assert f"{game.start_time:%Y-%m-%d %H:%M}" == "2026-01-15 19:30"


@pytest.mark.parametrize(
    ("text", "status"), [("7:00 pm ET", "scheduled"), ("PPD", "postponed")]
)
def test_unplayed_game_has_no_score(text, status):
    [game] = parse_games(make_page(status=1, text=text, away=0, home=0), DAY)
    assert game.status == status
    assert game.away_score is None
    assert game.home_score is None


@pytest.mark.parametrize(
    "page",
    [
        BeautifulSoup("<html></html>", "html.parser"),
        make_page(selectedDate="2026-01-14"),
        make_page(hasError=True),
        make_page(gameCardFeed={}),
        make_page(status=9),
        make_page(home=None),
        make_page(gameCardFeed={"nextPageToken": "abc", "modules": []}),
    ],
)
def test_bad_page_raises_error(page):
    with pytest.raises(ScoreboardError):
        parse_games(page, DAY)
