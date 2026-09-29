"""Download and load football-data.co.uk match CSVs into one clean, unified
per-match table across leagues and seasons.

Raw CSVs are cached under engine/data/leagues/<code>/<season>.csv (gitignored,
downloaded fresh like the World Cup results.csv). `load_matches()` returns a
tidy pandas DataFrame with consistent column names and types — the single input
to feature engineering (next step).

Run directly to build the cache and print a coverage summary:
    engine/.venv/bin/python engine/league_data.py
"""

import time
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import pandas as pd

from leagues import LEAGUES

DATA_DIR = Path(__file__).parent / "data" / "leagues"
CACHE_FILE = DATA_DIR / "_combined.pkl"   # parsed full dataset, for instant reloads
BASE_URL = "https://www.football-data.co.uk/mmz4281"
USER_AGENT = "Mozilla/5.0"
CACHE_TTL = 6 * 3600   # seconds before the combined pickle is rebuilt


def current_season_start(today: date | None = None) -> int:
    """Season start year for a date — 2026 means the 2026/27 season.

    Seasons run August to May, so January-June belongs to the season that
    began the previous calendar year. July is the gap: nothing is playing,
    and football-data has not opened the new file yet, so it counts as the
    season about to start.
    """
    d = today or datetime.now(timezone.utc).date()
    return d.year if d.month >= 7 else d.year - 1


DEFAULT_START = 2005                    # first season start year; 2005 -> "0506"
DEFAULT_END = current_season_start()    # the season being played right now

# football-data raw column -> our clean name. Columns absent in a file are
# simply skipped, so older/thinner files still load.
COLUMNS = {
    "Date": "date", "Time": "time",
    "HomeTeam": "home", "AwayTeam": "away",
    "FTHG": "home_goals", "FTAG": "away_goals", "FTR": "result",
    "HS": "home_shots", "AS": "away_shots",
    "HST": "home_sot", "AST": "away_sot",
    "HC": "home_corners", "AC": "away_corners",
    "HF": "home_fouls", "AF": "away_fouls",
    "HY": "home_yellows", "AY": "away_yellows",
    "HR": "home_reds", "AR": "away_reds",
    "B365H": "odds_home", "B365D": "odds_draw", "B365A": "odds_away",
}

# canonical column order every league ends up with (missing -> NaN)
CANON = [
    "date", "time", "league", "league_name", "season", "season_start",
    "home", "away", "home_goals", "away_goals", "result",
    "home_shots", "away_shots", "home_sot", "away_sot",
    "home_corners", "away_corners", "home_fouls", "away_fouls",
    "home_yellows", "away_yellows", "home_reds", "away_reds",
    "odds_home", "odds_draw", "odds_away",
]


def season_code(start_year: int) -> str:
    """2005 -> '0506' (football-data's season file code)."""
    return f"{start_year % 100:02d}{(start_year + 1) % 100:02d}"


def _download(code: str, start_year: int, force: bool = False) -> Path | None:
    dest = DATA_DIR / code / f"{season_code(start_year)}.csv"
    dest.parent.mkdir(parents=True, exist_ok=True)
    # A finished season never changes, so its cached file is good forever. The
    # season being played gains a matchday every week — always re-fetch it, or
    # the forecast silently freezes at whenever it was first downloaded.
    in_progress = start_year >= current_season_start()
    if dest.exists() and dest.stat().st_size > 1000 and not force and not in_progress:
        return dest
    url = f"{BASE_URL}/{season_code(start_year)}/{code}.csv"
    try:
        data = urlopen(Request(url, headers={"User-Agent": USER_AGENT}), timeout=30).read()
    except (URLError, HTTPError, TimeoutError):
        return dest if dest.exists() else None      # offline: last copy beats nothing
    if len(data) < 1000:  # a real season file is tens of KB; smaller = missing
        return dest if dest.exists() else None
    dest.write_bytes(data)
    return dest


def _read_one(path: Path, league, start_year: int) -> pd.DataFrame | None:
    try:
        raw = pd.read_csv(path, encoding="latin-1", on_bad_lines="skip")
    except Exception:
        return None
    if "HomeTeam" not in raw.columns or "FTHG" not in raw.columns:
        return None

    present = {k: v for k, v in COLUMNS.items() if k in raw.columns}
    df = raw[list(present)].rename(columns=present).copy()
    df = df.dropna(subset=["home", "away", "home_goals", "away_goals"])
    if df.empty:
        return None

    df["home"] = df["home"].astype(str).str.strip()
    df["away"] = df["away"].astype(str).str.strip()
    for c in ("home_goals", "away_goals"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["home_goals", "away_goals"])
    df["home_goals"] = df["home_goals"].astype(int)
    df["away_goals"] = df["away_goals"].astype(int)

    df["date"] = pd.to_datetime(df["date"], dayfirst=True, format="mixed", errors="coerce")
    df = df.dropna(subset=["date"])
    if df.empty:
        return None

    df["league"] = league.code
    df["league_name"] = league.name
    df["season_start"] = start_year
    df["season"] = f"{start_year}/{(start_year + 1) % 100:02d}"
    return df.reindex(columns=CANON)


def load_league(code: str, start: int = DEFAULT_START, end: int = DEFAULT_END,
                force: bool = False) -> pd.DataFrame:
    """All matches for one league across seasons, as a clean DataFrame."""
    league = LEAGUES[code]
    frames = []
    for year in range(start, end + 1):
        path = _download(code, year, force=force)
        if path is None:
            continue
        one = _read_one(path, league, year)
        if one is not None and len(one):
            frames.append(one)
    if not frames:
        return pd.DataFrame(columns=CANON)
    return pd.concat(frames, ignore_index=True)


def load_matches(codes: list[str] | None = None, start: int = DEFAULT_START,
                 end: int = DEFAULT_END, force: bool = False) -> pd.DataFrame:
    """The unified match table across all requested leagues, sorted by date.

    The full default dataset (all leagues, all seasons) is cached to a pickle
    after the first build, so repeat calls reload in a fraction of a second
    instead of re-parsing every CSV. `force=True` re-downloads and rebuilds it.
    """
    codes = codes or list(LEAGUES)
    full_default = (codes == list(LEAGUES) and start == DEFAULT_START and end == DEFAULT_END)

    if full_default and not force and CACHE_FILE.exists():
        # Expires, because it contains the in-progress season. Without a TTL the
        # first build of the day would pin every later one to the same matchday.
        if time.time() - CACHE_FILE.stat().st_mtime < CACHE_TTL:
            return pd.read_pickle(CACHE_FILE)

    parts = [load_league(c, start, end, force) for c in codes]
    parts = [p for p in parts if len(p)]
    if not parts:
        return pd.DataFrame(columns=CANON)
    out = (pd.concat(parts, ignore_index=True)
           .sort_values(["date", "league"], kind="stable")
           .reset_index(drop=True))

    if full_default:
        out.to_pickle(CACHE_FILE)
    return out


if __name__ == "__main__":
    import time

    t0 = time.time()
    df = load_matches()
    dt = time.time() - t0

    print(f"\nLoaded {len(df):,} matches across {df['league'].nunique()} leagues "
          f"in {dt:.1f}s\n")
    print(f"{'League':<16}{'matches':>9}{'seasons':>9}   date range")
    print("-" * 60)
    for code, g in df.groupby("league", sort=False):
        name = LEAGUES[code].name
        span = f"{g['date'].min():%Y-%m} → {g['date'].max():%Y-%m}"
        print(f"{name:<16}{len(g):>9,}{g['season'].nunique():>9}   {span}")

    key = ["home_goals", "home_sot", "home_corners", "home_yellows", "odds_home"]
    print("\nfeature coverage (non-null %):")
    for c in key:
        print(f"  {c:<14} {df[c].notna().mean() * 100:5.1f}%")

    print("\nsample rows:")
    cols = ["date", "league", "home", "away", "home_goals", "away_goals",
            "home_sot", "odds_home"]
    print(df[cols].tail(4).to_string(index=False))
