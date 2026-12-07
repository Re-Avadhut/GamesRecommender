# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

PC Game Recommender: a React page detects the visitor's hardware, and a FastAPI backend decides which games it can run. `legacy/` holds the original static site for reference only.

## Commands

Backend, from `backend/` (Windows venv paths):

```
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m uvicorn app.main:app --reload
.venv/Scripts/python -m pytest
.venv/Scripts/python -m pytest tests/test_matching.py::test_verdict
```

Frontend, from `frontend/`:

```
npm install
npm run dev      # http://localhost:5173, proxies /api to 127.0.0.1:8000
npm run build
```

Production is one process: after `npm run build`, uvicorn also serves `frontend/dist` at http://127.0.0.1:8000. `dist` is looked for at startup, so restart uvicorn after the first build. There is no linter and there are no frontend tests.

## Architecture

`frontend/src/detect.js` reads specs → `App.jsx` posts them to `/api/recommendations` on every change (debounced) → `backend/app/matching.py` returns every game with a verdict and per-requirement checks. All matching rules live in the backend; the frontend only displays and filters.

- **Unknown is not failure.** A null spec or unrecognized GPU makes a check `unknown`. Any `fail` means `wont-run`, otherwise any `unknown` means `might-run`.
- **GPU tiers** (0-5, defined at the top of `matching.py`) come from regexes over the GPU name. Each game's `minGpuTier` must agree with that scale; `minGpu` is display text only.
- **RAM is tri-state.** Browsers round and cap memory, so `ramEstimated` turns most shortfalls into `unknown`. Editing the field clears the flag.
- **CPU is logical threads**, because that is what `navigator.hardwareConcurrency` reports.
- **JSON is camelCase, Python is snake_case**, converted by `CamelModel` in `models.py`.
- **`games.json` is validated at import**, so a bad entry stops the server from starting. `overrides` changes requirements for one OS; `minRamIntegrated` applies with integrated graphics.

Minimum specs came from Steam and official pages in December 2026, except Valorant's, which is unverified.
