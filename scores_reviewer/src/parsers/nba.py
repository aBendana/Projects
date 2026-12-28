"""Parser for the NBA.com daily scoreboard."""

import json
from datetime import date

from bs4 import BeautifulSoup

from src.game import Game
from src.parsers.errors import ScoreboardError
from src.utils.time_conversion import utc_to_eastern

SCHEDULED, LIVE, FINAL = 1, 2, 3
STATUS_NAMES = {SCHEDULED: "scheduled", LIVE: "live", FINAL: "final"}


def build_url(game_date: date) -> str:
    return f"https://www.nba.com/games?date={game_date.isoformat()}"


def parse_games(page: BeautifulSoup, game_date: date) -> list[Game]:
    """Extract the games for one date from the JSON embedded in the page."""
    script = page.find("script", id="__NEXT_DATA__")
    if script is None:
        raise ScoreboardError("scoreboard data not found in the page")

    try:
        props = json.loads(script.string)["props"]["pageProps"]
        if props["hasError"]:
            raise ScoreboardError("NBA.com reported an error")
        if props["selectedDate"] != game_date.isoformat():
            raise ScoreboardError(f"page shows {props['selectedDate']}, not {game_date}")

        feed = props["gameCardFeed"]
        if feed["nextPageToken"]:
            raise ScoreboardError("the game list is incomplete (more than one page)")

        return [
            _parse_card(card["cardData"], game_date)
            for module in feed["modules"]
            for card in module["cards"]
            if card["cardType"] == "game"
        ]
    except (KeyError, TypeError, ValueError) as error:
        raise ScoreboardError(f"unexpected page structure: {error!r}") from error


def _parse_card(data: dict, game_date: date) -> Game:
    away, home = data["awayTeam"], data["homeTeam"]
    code = data["gameStatus"]
    text = data["gameStatusText"].strip()

    if text.upper() in ("PPD", "POSTPONED"):
        status = "postponed"
    else:
        status = STATUS_NAMES[code]

    # Games that have not been played have no score. Zero would look like a real one.
    has_score = status in ("live", "final")
    return Game(
        game_id=data["gameId"],
        league="NBA",
        game_date=game_date,
        start_time=utc_to_eastern(data["gameTimeUtc"]),
        away_team=away["teamTricode"],
        home_team=home["teamTricode"],
        away_score=int(away["score"]) if has_score else None,
        home_score=int(home["score"]) if has_score else None,
        status=status,
    )
