"""Parser for NFL games from the balldontlie API."""

from datetime import date, timedelta
from typing import Any

from src.game import Game
from src.parsers.errors import ScoreboardError
from src.utils.time_conversion import utc_to_eastern

# Names used by the API that are different in our records.
STATUS_NAMES = {"in_progress": "live", "canceled": "cancelled"}
UNPLAYED = {"scheduled", "postponed", "cancelled"}


def build_url(game_date: date) -> str:
    """Ask for two days, because a night game in the US is already the next day in UTC."""
    next_day = game_date + timedelta(days=1)
    return (
        "https://api.balldontlie.io/nfl/v1/games"
        f"?dates[]={game_date.isoformat()}&dates[]={next_day.isoformat()}&per_page=100"
    )


def parse_games(response: Any, game_date: date) -> list[Game]:
    """Extract the games played on one date, using US Eastern time."""
    try:
        if response["meta"].get("next_cursor"):
            raise ScoreboardError("the game list is incomplete (more than one page)")

        games = [_parse_game(data) for data in response["data"]]
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        raise ScoreboardError(f"unexpected API response: {error!r}") from error

    return [game for game in games if game.game_date == game_date]


def _parse_game(data: dict) -> Game:
    start_time = utc_to_eastern(data["date"])
    state = data["status_state"]
    status = STATUS_NAMES.get(state, state)
    away_score = data["visitor_team_score"]
    home_score = data["home_team_score"]

    if status in UNPLAYED:
        away_score = home_score = None
    elif status == "final" and (away_score is None or home_score is None):
        raise ScoreboardError(f"final game {data['id']} has no score")

    return Game(
        game_id=str(data["id"]),
        league="NFL",
        game_date=start_time.date(),
        start_time=start_time,
        away_team=data["visitor_team"]["abbreviation"],
        home_team=data["home_team"]["abbreviation"],
        away_score=away_score,
        home_score=home_score,
        status=status,
    )
