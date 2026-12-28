"""Common game record shared by every source."""

from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True)
class Game:
    game_id: str
    league: str
    game_date: date
    start_time: datetime  # US Eastern time
    away_team: str
    home_team: str
    away_score: int | None  # None until the game starts
    home_score: int | None
    status: str

