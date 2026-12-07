"""Download the most-owned Steam games into the local database.

    python -m app.catalog.refresh --limit 1000

Safe to stop and rerun: anything fetched in the last week is skipped.
"""

import argparse
import json
import time
import urllib.error
import urllib.request
from contextlib import closing

from . import store

WEEK = 7 * 24 * 3600
DELAY = 1.5  # Steam allows roughly 200 store requests per 5 minutes
SPY_DELAY = 60  # SteamSpy allows one "all" page per minute
SPY_PAGE = 1000

KEEP = ("type", "name", "short_description", "header_image", "is_free", "pc_requirements",
        "mac_requirements", "linux_requirements", "platforms", "genres", "metacritic",
        "price_overview", "packages", "release_date", "content_descriptors")


class RateLimited(Exception):
    pass


def get_json(url: str):
    request = urllib.request.Request(url, headers={"User-Agent": "game-recommender/0.1"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as err:
        if err.code in (403, 429):
            raise RateLimited(url) from err
        raise


def fetch_detail(appid: int, get=get_json, sleep=time.sleep) -> dict | None:
    """Store data, or None if there's no store page. Waits out rate limits."""
    url = f"https://store.steampowered.com/api/appdetails?appids={appid}&cc=us&l=english"
    for wait in (60, 120, 300, 300, None):
        try:
            body = get(url)
            if body is None:  # Steam sometimes answers "null" instead of 429
                raise RateLimited(url)
        except RateLimited:
            if wait is None:
                raise
            print(f"  rate limited, waiting {wait}s", flush=True)
            sleep(wait)
            continue
        entry = body.get(str(appid)) or {}
        if not entry.get("success"):
            return None
        return {k: entry["data"][k] for k in KEEP if k in entry["data"]}


def most_owned(limit: int, get=get_json, sleep=time.sleep) -> list[dict]:
    apps = []
    for page in range((limit + SPY_PAGE - 1) // SPY_PAGE):
        if page:
            sleep(SPY_DELAY)
        apps += get(f"https://steamspy.com/api.php?request=all&page={page}").values()
    return apps[:limit]


def refresh(db, limit: int, get=get_json, sleep=time.sleep, now=time.time) -> None:
    apps = most_owned(limit, get, sleep)
    seen = store.fetched_times(db)
    for i, app in enumerate(apps, 1):
        appid, reviews = app["appid"], (app["positive"], app["negative"])
        if now() - seen.get(appid, 0) < WEEK:
            store.update_reviews(db, appid, *reviews)
            continue
        try:
            detail = fetch_detail(appid, get, sleep)
        except RateLimited:
            print("Steam is still rate limiting. Run this again later to continue.")
            return
        except (OSError, ValueError) as err:
            print(f"  {app['name']}: {err}; skipped", flush=True)
        else:
            # A vanished page doesn't erase good data we already have.
            if detail or appid not in seen:
                store.save(db, appid, *reviews, detail)
        if i % 25 == 0:
            print(f"{i}/{len(apps)}", flush=True)
        sleep(DELAY)
    print("Done.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--limit", type=int, default=1000)
    args = parser.parse_args()
    with closing(store.connect()) as db:
        refresh(db, args.limit)


if __name__ == "__main__":
    main()
