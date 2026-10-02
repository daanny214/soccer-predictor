"""Tests for the league engine — the code that actually produces the forecasts.

Deliberately offline: everything here runs on synthetic frames or pure
functions, so CI never depends on football-data.co.uk being up or on a cached
download existing. The World Cup engine is covered separately in
test_engine.py.
"""

import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

import league_data


# --- Season detection -----------------------------------------------------
# This is what froze the site once already: the season was pinned to a
# constant, so the engine kept forecasting a season that had finished.

@pytest.mark.parametrize("today, expected", [
    (date(2026, 8, 15), 2026),   # mid-August: new season under way
    (date(2026, 12, 31), 2026),  # December: same season
    (date(2027, 1, 1), 2026),    # January: still the season that began in 2026
    (date(2027, 5, 24), 2026),   # May: final matchdays
    (date(2027, 6, 30), 2026),   # June: season over, next not yet open
    (date(2027, 7, 1), 2027),    # July: roll over to the season about to start
])
def test_current_season_start_follows_the_calendar(today, expected):
    assert league_data.current_season_start(today) == expected


def test_season_boundary_is_july_not_january():
    """A naive implementation would use the calendar year and be wrong for
    half of every season — January to June belongs to the previous start."""
    december = league_data.current_season_start(date(2026, 12, 20))
    january = league_data.current_season_start(date(2027, 1, 10))
    assert december == january == 2026


def test_default_end_tracks_the_live_season():
    """DEFAULT_END is what the loader fetches up to. If it ever stops
    tracking the current season, the site silently goes stale."""
    assert league_data.DEFAULT_END == league_data.current_season_start()
    assert league_data.DEFAULT_START < league_data.DEFAULT_END


# --- football-data season codes -------------------------------------------

@pytest.mark.parametrize("year, code", [
    (2005, "0506"),
    (2024, "2425"),
    (2026, "2627"),
    (1999, "9900"),   # century rollover
    (2009, "0910"),   # leading zeros preserved
])
def test_season_code_matches_football_data(year, code):
    assert league_data.season_code(year) == code


def test_season_code_is_always_four_digits():
    for year in range(1995, 2035):
        assert len(league_data.season_code(year)) == 4


# --- Cache policy ---------------------------------------------------------

def test_combined_cache_expires():
    """The pickle holds the in-progress season, so an unbounded cache would
    pin every later build to the matchday of the first one."""
    assert league_data.CACHE_TTL > 0
    assert league_data.CACHE_TTL <= 24 * 3600
