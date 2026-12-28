"""Application flow: reads the arguments, gets the games and shows them."""

import argparse
import sys
from datetime import date

from src.config import ConfigError, get_balldontlie_key
from src.game import Game
from src.parsers import nba, nfl
from src.parsers.errors import ScoreboardError
from src.readers.main_reader import MainReader, ReaderError

SOURCES = {"nba": "NBA.com", "nfl": "balldontlie.io"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Show the scores for one date.")
    parser.add_argument("league", type=str.lower, choices=SOURCES, help="League to read")
    parser.add_argument("date", type=date.fromisoformat, help="Game date, YYYY-MM-DD")
    return parser.parse_args()


def get_nba_games(game_date: date) -> list[Game]:
    reader = MainReader(
        url=nba.build_url(game_date),
        sport="basketball",
        league="NBA",
    )
    return nba.parse_games(reader.read_page(), game_date)


def get_nfl_games(game_date: date) -> list[Game]:
    reader = MainReader(
        url=nfl.build_url(game_date),
        sport="football",
        league="NFL",
        api_key=get_balldontlie_key(),
    )
    return nfl.parse_games(reader.read_json(), game_date)


def print_games(games: list[Game], source: str) -> None:
    for game in games:
        away = "-" if game.away_score is None else game.away_score
        home = "-" if game.home_score is None else game.home_score
        print(
            f"{game.start_time:%Y-%m-%d %H:%M} ET  {game.away_team:<3} {away:>3} @ "
            f"{game.home_team:<3} {home:>3}  {game.status}"
        )
    print(f"{len(games)} games. Source: {source}")


def run() -> int:
    """Run the app and return its exit code."""
    args = parse_args()

    try:
        if args.league == "nba":
            games = get_nba_games(args.date)
        else:
            games = get_nfl_games(args.date)
    except (ConfigError, ReaderError, ScoreboardError) as error:
        print(
            f"Could not read {args.league.upper()} scores for {args.date}: {error}",
            file=sys.stderr,
        )
        return 1

    print_games(games, SOURCES[args.league])
    return 0
