# PC Game Recommender

Find the Steam games your PC can run, ranked from most to least worth playing.

A small Windows program reads your hardware and opens the site with your specs filled in. The site compares them with the requirements of about 1,000 popular Steam games.

## Features

- **PC scan:** reads your processor, memory and graphics card. It needs no admin rights and installs nothing.
- **Four verdicts:** Runs well, Runs, Might run and Won't run, with a check for each requirement.
- **Ranking by reviews:** a game with 97% positive from 200,000 reviews beats one with 100% from 30.
- **Filters:** verdict, genre, minimum score and title search.
- **No scan needed:** on any system, you can use the specs your browser detects or type in your own.

## Setup

You need Windows, Python 3.12 and Node.js 20.19+ or 22.12+. Run these in PowerShell:

```powershell
git clone https://github.com/Re-Avadhut/GamesRecommender.git
cd GamesRecommender

# Build the website
cd frontend
npm install
npm run build

# Build the PC scanner
cd ..
powershell -ExecutionPolicy Bypass -File scanner\build.ps1

# Install the backend and download the games (about 30 minutes for 1,000)
cd backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m app.catalog.refresh --limit 1000

# Start the site
.venv\Scripts\python -m uvicorn app.main:app
```

Open http://127.0.0.1:8000 and click **Scan my PC**.

You can stop the download and rerun it later to continue. For a quick try, use `--limit 50`.

The scanner is unsigned, so Windows may warn about an unknown publisher.

## Development

Run each in its own terminal:

```powershell
# From backend\
.venv\Scripts\python -m uvicorn app.main:app --reload

# From frontend\, then open http://localhost:5173
npm run dev
```

Run the backend tests from `backend\`:

```powershell
.venv\Scripts\python -m pytest
```

| Folder | Contents |
|---|---|
| `backend/` | FastAPI server, game matching and ranking, Steam downloader |
| `frontend/` | React and Vite website |
| `scanner/` | C# PC scanner, built with the compiler included in Windows |
| `legacy/` | The original static site, kept for reference |

## How games are scored

The score is the share of positive Steam reviews, pulled toward 50 when there are few reviews:

```
score = 100 * (p - (p - 0.5) * 2^(-log10(reviews + 1)))
```

Here `p` is the positive share, from 0 to 1. By default the list shows playable games scoring 70 or more.

## Limits

- Verdicts are estimates based on requirements developers write as free text. Check the Steam page before you buy.
- The list starts from the most-owned Steam games, so smaller ones can be missing.

Game data comes from [SteamSpy](https://steamspy.com) and the Steam store. This project is not affiliated with Valve.
