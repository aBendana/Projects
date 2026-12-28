# Scores Reviewer

**In development · Built with AI assistance**

Look up NBA or NFL games by date from the command line. Each row shows the start time in US Eastern time (ET), away and home teams, scores, and game status. A dash means the score is unavailable.

## Quick start (PowerShell)

Run these commands from the project root with Python 3.15 installed.

```powershell
py -3.15 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py nba 2026-12-26
```

Use dates in `YYYY-MM-DD` format. NBA scores come from [NBA.com](https://www.nba.com/games) and require no API key.

For NFL scores, get a [balldontlie API key](https://app.balldontlie.io). Set `BALLDONTLIE_API_KEY` in the project root's `.env` file, using `.env.example` as a template.

```powershell
.\.venv\Scripts\python.exe main.py nfl 2026-12-27
```

## Offline tests

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

## Next step

Compare final scores against read-only PostgreSQL records and export discrepancies to CSV for manual review.
