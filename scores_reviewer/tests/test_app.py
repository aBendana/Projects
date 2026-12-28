"""Offline tests for the application flow."""

import sys

import pytest

from src import config
from src.app import run
from src.readers.main_reader import MainReader, ReaderError


@pytest.fixture(autouse=True)
def no_real_key(monkeypatch, tmp_path):
    """Keep the tests away from the real .env file."""
    monkeypatch.setattr(config, "ENV_FILE", tmp_path / ".env")
    monkeypatch.setenv("BALLDONTLIE_API_KEY", "")


def test_reader_error_is_shown_and_returns_1(monkeypatch, capsys):
    def fail(self: MainReader) -> None:
        raise ReaderError(self.league, self.url, "HTTP 404")

    monkeypatch.setattr(sys, "argv", ["main.py", "nba", "2026-01-15"])
    monkeypatch.setattr(MainReader, "read_page", fail)

    assert run() == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert "NBA scores for 2026-01-15" in output.err
    assert "HTTP 404" in output.err


def test_nfl_games_are_shown(monkeypatch, capsys):
    def answer(self: MainReader) -> dict:
        assert (self.league, self.api_key) == ("NFL", "fake-key")
        game = {
            "id": 1,
            "date": "2026-01-11T18:00:00.000Z",
            "status_state": "final",
            "visitor_team": {"abbreviation": "AAA"},
            "home_team": {"abbreviation": "BB"},
            "visitor_team_score": 20,
            "home_team_score": 27,
        }
        return {"data": [game], "meta": {"per_page": 100}}

    monkeypatch.setattr(sys, "argv", ["main.py", "NFL", "2026-01-11"])
    monkeypatch.setenv("BALLDONTLIE_API_KEY", "fake-key")
    monkeypatch.setattr(MainReader, "read_json", answer)

    assert run() == 0
    output = capsys.readouterr().out
    assert "2026-01-11 13:00 ET" in output
    assert "AAA  20 @ BB   27  final" in output
    assert "1 games. Source: balldontlie.io" in output


def test_missing_key_is_explained(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["main.py", "nfl", "2026-01-11"])
    assert run() == 1
    assert "BALLDONTLIE_API_KEY is missing" in capsys.readouterr().err


def test_key_is_read_from_env_file(monkeypatch):
    monkeypatch.delenv("BALLDONTLIE_API_KEY")
    config.ENV_FILE.write_text("BALLDONTLIE_API_KEY=file-key\n", encoding="utf-8-sig")
    assert config.get_balldontlie_key() == "file-key"
