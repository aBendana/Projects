"""Offline tests with fictional games."""

from datetime import date

import pytest

from src.parsers.errors import ScoreboardError
from src.parsers.nfl import build_url, parse_games

DAY = date(2026, 1, 11)


def make_game(state="final", away=20, home=27, start="2026-01-11T18:00:00.000Z"):
    return {
        "id": 1,
        "date": start,
        "status_state": state,
        "visitor_team": {"abbreviation": "AAA"},
        "home_team": {"abbreviation": "BBB"},
        "visitor_team_score": away,
        "home_team_score": home,
    }


def make_response(*games, next_cursor=None):
    return {"data": list(games), "meta": {"per_page": 100, "next_cursor": next_cursor}}


def test_url_asks_for_two_days():
    url = build_url(date(2025, 12, 31))
    assert "dates[]=2025-12-31" in url
    assert "dates[]=2026-01-01" in url


@pytest.mark.parametrize(("away", "home"), [(20, 27), (17, 17), (0, 3)])
def test_final_game(away, home):
    [game] = parse_games(make_response(make_game(away=away, home=home)), DAY)
    assert (game.game_id, game.league, game.game_date) == ("1", "NFL", DAY)
    assert (game.away_team, game.away_score) == ("AAA", away)
    assert (game.home_team, game.home_score) == ("BBB", home)
    assert game.status == "final"
    assert f"{game.start_time:%Y-%m-%d %H:%M}" == "2026-01-11 13:00"


@pytest.mark.parametrize(
    ("state", "status"),
    [
        ("scheduled", "scheduled"),
        ("postponed", "postponed"),
        ("canceled", "cancelled"),
    ],
)
def test_unplayed_game_has_no_score(state, status):
    [game] = parse_games(make_response(make_game(state, away=0, home=0)), DAY)
    assert game.status == status
    assert (game.away_score, game.home_score) == (None, None)


def test_live_game():
    [game] = parse_games(make_response(make_game("in_progress", 7, 3)), DAY)
    assert (game.status, game.away_score, game.home_score) == ("live", 7, 3)


@pytest.mark.parametrize(
    ("start", "is_included"),
    [
        ("2026-01-12T01:20:00.000Z", True),  # Sunday 8:20 pm in New York
        ("2026-01-11T01:15:00.000Z", False),  # Saturday 8:15 pm in New York
        ("2026-01-12T18:00:00.000Z", False),  # Monday 1:00 pm in New York
    ],
)
def test_uses_the_date_in_eastern_time(start, is_included):
    games = parse_games(make_response(make_game(start=start)), DAY)
    assert bool(games) == is_included


def test_day_without_games():
    assert parse_games(make_response(), DAY) == []


@pytest.mark.parametrize(
    "response",
    [
        {},
        [],
        None,
        {"data": None, "meta": {}},
        make_response({"id": 1}),
        make_response(make_game(start="not a date")),
        make_response(make_game(start="2026-01-11T18:00:00")),
        make_response(make_game(home=None)),
        make_response(make_game(), next_cursor=99),
    ],
)
def test_bad_response_raises_error(response):
    with pytest.raises(ScoreboardError):
        parse_games(response, DAY)
