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


# --- Club Elo replay ------------------------------------------------------

import pandas as pd  # noqa: E402

import numpy as np  # noqa: E402

import ratings as club_ratings  # noqa: E402
from leagues import LEAGUES  # noqa: E402


def _matches(rows, league="E0"):
    """Build the minimal frame _replay_one needs: one row per played match."""
    return pd.DataFrame([
        {"date": pd.Timestamp(d), "league": league, "season_start": s,
         "home": h, "away": a, "home_goals": hg, "away_goals": ag}
        for d, s, h, a, hg, ag in rows
    ])


def test_recorded_ratings_are_pre_match():
    """home_elo/away_elo must be the ratings BEFORE the result is applied.
    If a match ever saw its own outcome, every backtest score is fiction."""
    g, _ = club_ratings._replay_one(_matches([
        ("2020-08-01", 2020, "A", "B", 5, 0),
    ]))
    assert g.home_elo.iat[0] == club_ratings.START
    assert g.away_elo.iat[0] == club_ratings.START


def test_elo_updates_are_zero_sum():
    g, final = club_ratings._replay_one(_matches([
        ("2020-08-01", 2020, "A", "B", 2, 0),
    ]))
    moved = final["A"] - club_ratings.START
    assert moved > 0                                   # winner gains
    assert final["B"] - club_ratings.START == pytest.approx(-moved)


def test_rating_total_is_conserved_within_a_season():
    g, final = club_ratings._replay_one(_matches([
        ("2020-08-01", 2020, "A", "B", 2, 0),
        ("2020-08-08", 2020, "B", "C", 1, 1),
        ("2020-08-15", 2020, "C", "A", 0, 3),
        ("2020-08-22", 2020, "A", "B", 1, 2),
    ]))
    assert sum(final.values()) == pytest.approx(3 * club_ratings.START)


def test_bigger_win_moves_more():
    _, narrow = club_ratings._replay_one(_matches([("2020-08-01", 2020, "A", "B", 1, 0)]))
    _, rout = club_ratings._replay_one(_matches([("2020-08-01", 2020, "A", "B", 5, 0)]))
    assert rout["A"] > narrow["A"]


def test_promoted_team_starts_below_average():
    """A side appearing for the first time in season two is newly promoted and
    must not inherit the 1500 default, or it is rated as mid-table on day one."""
    g, _ = club_ratings._replay_one(_matches([
        ("2020-08-01", 2020, "A", "B", 1, 0),
        ("2021-08-01", 2021, "A", "NEW", 0, 0),
    ]))
    newcomer = g[g.season_start == 2021].away_elo.iat[0]
    assert newcomer == pytest.approx(club_ratings.PROMOTED)
    assert newcomer < club_ratings.START


def test_continuing_team_regresses_toward_the_mean():
    """Between seasons a strong side gives back part of its edge — without
    this, one dominant season echoes forever."""
    rows = [("2020-08-01", 2020, "A", "B", 5, 0)]
    _, after_one = club_ratings._replay_one(_matches(rows))
    strong = after_one["A"]

    g, _ = club_ratings._replay_one(_matches(
        rows + [("2021-08-01", 2021, "A", "B", 0, 0)]))
    carried = g[g.season_start == 2021].home_elo.iat[0]

    assert club_ratings.START < carried < strong
    expected = club_ratings.START + club_ratings.CARRYOVER * (strong - club_ratings.START)
    assert carried == pytest.approx(expected, abs=0.1)


def test_elo_diff_carries_home_advantage():
    g, _ = club_ratings._replay_one(_matches([("2020-08-01", 2020, "A", "B", 0, 0)]))
    assert g.elo_diff.iat[0] == pytest.approx(60.0)   # E0 home_adv, equal sides


def test_each_league_is_its_own_rating_pool():
    """Our data has no cross-league fixtures, so a La Liga side and a Premier
    League side share no scale — ratings must not be pooled."""
    m = pd.concat([
        _matches([("2020-08-01", 2020, "A", "B", 3, 0)], league="E0"),
        _matches([("2020-08-01", 2020, "X", "Y", 3, 0)], league="SP1"),
    ], ignore_index=True)
    _, finals = club_ratings.add_ratings(m)
    assert set(finals) == {"E0", "SP1"}
    assert set(finals["E0"]) == {"A", "B"}
    assert set(finals["SP1"]) == {"X", "Y"}


# --- Dixon-Coles baseline -------------------------------------------------

import baseline  # noqa: E402
import match_model  # noqa: E402

_M = match_model.MatchModel(a=0.18, b=0.75, rho=-0.05)


def test_predict_probs_survives_a_filtered_frame():
    """Regression: probabilities were written by index LABEL into a
    positional array. On a fresh 0..n-1 frame the two coincide and all is
    well; filter the frame first — the obvious thing to do — and it either
    runs off the end or silently lands on the wrong rows."""
    df = pd.DataFrame({"league": ["E0"] * 6,
                       "elo_diff": [0.0, 50, -50, 100, -100, 25]})
    tail = df.iloc[3:].copy()                      # index 3,4,5 — not 0,1,2
    got = baseline.predict_probs(tail, {"E0": _M}).p_home.to_numpy()
    want = _M.predict_batch(tail.elo_diff.to_numpy())[:, 0]
    assert got == pytest.approx(want)


def test_predict_probs_keeps_each_league_on_its_own_rows():
    """Two leagues interleaved: a row must get its own league's model, not
    whichever one happened to be processed last."""
    df = pd.DataFrame({
        "league": ["E0", "SP1", "E0", "SP1"],
        "elo_diff": [100.0, 100.0, -100.0, -100.0],
    })
    strong, weak = _M, match_model.MatchModel(a=0.30, b=0.60, rho=-0.02)
    out = baseline.predict_probs(df, {"E0": strong, "SP1": weak})
    for i, code in enumerate(df.league):
        model = strong if code == "E0" else weak
        assert out.p_home.iat[i] == pytest.approx(
            model.predict_batch(np.array([df.elo_diff.iat[i]]))[0, 0])


def test_probabilities_sum_to_one():
    df = pd.DataFrame({"league": ["E0"] * 4, "elo_diff": [-300.0, 0, 120, 400]})
    out = baseline.predict_probs(df, {"E0": _M})
    total = out.p_home + out.p_draw + out.p_away
    assert total.to_numpy() == pytest.approx(1.0)


def test_fit_baselines_gives_every_league_its_own_model():
    m = pd.concat([
        _matches([("2020-08-01", 2020, "A", "B", 2, 1),
                  ("2020-08-08", 2020, "B", "A", 0, 0)], league="E0"),
        _matches([("2020-08-01", 2020, "X", "Y", 3, 2),
                  ("2020-08-08", 2020, "Y", "X", 1, 1)], league="SP1"),
    ], ignore_index=True)
    rated, _ = club_ratings.add_ratings(m)
    models = baseline.fit_baselines(rated)
    assert set(models) == {"E0", "SP1"}
    assert models["E0"] is not models["SP1"]


def test_train_frame_uses_the_league_home_advantage():
    """Home advantage is per league. Picking up the wrong one skews every
    price in that division."""
    rated, _ = club_ratings.add_ratings(
        _matches([("2020-08-01", 2020, "A", "B", 1, 0)], league="E0"))
    assert baseline._train_frame(rated).home_adv.iat[0] == LEAGUES["E0"].home_adv


# --- Scoring (the published track record) ---------------------------------

def test_brier_rewards_confidence_only_when_right():
    y = np.array([0, 0])
    certain_right = np.array([[1.0, 0, 0], [1.0, 0, 0]])
    certain_wrong = np.array([[0.0, 0, 1.0], [0.0, 0, 1.0]])
    hedged = np.array([[1 / 3, 1 / 3, 1 / 3]] * 2)
    assert baseline.multiclass_brier(certain_right, y) == pytest.approx(0.0)
    assert baseline.multiclass_brier(certain_wrong, y) == pytest.approx(2.0)
    assert 0 < baseline.multiclass_brier(hedged, y) < 2.0


def test_log_loss_does_not_blow_up_on_a_zero():
    """A model that assigns 0 to what happened would give infinite loss and
    poison the whole average — it has to be clipped."""
    y = np.array([2])
    assert np.isfinite(baseline.log_loss(np.array([[0.5, 0.5, 0.0]]), y))


# --- Remaining-fixture derivation -----------------------------------------
# football-data publishes results, not schedules, so every upcoming fixture on
# the site is reconstructed from what the round-robin still owes. If this is
# wrong the whole season forecast is wrong, and nothing else would notice.

import build_league  # noqa: E402

_CFG = LEAGUES["E0"]


def _part_season(n_teams=10, n_played=20):
    """A season in progress: the first n_played pairings of a double
    round-robin, in a frame shaped like the real loader's output."""
    teams = [f"T{i:02d}" for i in range(n_teams)]
    pairs = [(h, a) for h in teams for a in teams if h != a][:n_played]
    return pd.DataFrame([
        {"date": pd.Timestamp("2026-08-15") + pd.Timedelta(days=i),
         "league": "E0", "season": "2026/27", "season_start": 2026,
         "home": h, "away": a, "home_goals": 1, "away_goals": 0,
         "played": True, "matchday": i // (n_teams // 2) + 1,
         "date_estimated": False}
        for i, (h, a) in enumerate(pairs)
    ])


def test_derived_plus_played_is_the_whole_round_robin():
    played = _part_season(n_teams=10, n_played=20)
    rest = build_league._remaining_fixtures(played, _CFG, 2)
    assert len(played) + len(rest) == 10 * 9          # every ordered pair, once


def test_no_fixture_is_scheduled_twice():
    played = _part_season()
    rest = build_league._remaining_fixtures(played, _CFG, 2)
    pairs = [(r.home, r.away) for r in rest.itertuples()]
    assert len(pairs) == len(set(pairs))


def test_already_played_pairings_are_not_repeated():
    played = _part_season()
    rest = build_league._remaining_fixtures(played, _CFG, 2)
    done = {(r.home, r.away) for r in played.itertuples()}
    assert not done & {(r.home, r.away) for r in rest.itertuples()}


def test_every_team_meets_every_other_home_and_away():
    played = _part_season()
    rest = build_league._remaining_fixtures(played, _CFG, 2)
    both = {(r.home, r.away) for r in played.itertuples()}
    both |= {(r.home, r.away) for r in rest.itertuples()}
    teams = sorted(set(played.home) | set(played.away))
    assert both == {(h, a) for h in teams for a in teams if h != a}
    assert not any(h == a for h, a in both)          # nobody plays themselves


def test_a_team_plays_at_most_once_per_matchday():
    played = _part_season()
    rest = build_league._remaining_fixtures(played, _CFG, 2)
    for md, group in rest.groupby("matchday"):
        sides = list(group.home) + list(group.away)
        assert len(sides) == len(set(sides)), f"matchday {md} double-books a team"


def test_matchdays_continue_from_the_season_so_far():
    played = _part_season()
    rest = build_league._remaining_fixtures(played, _CFG, start_matchday=7)
    assert rest.matchday.min() == 8
    assert rest.matchday.is_monotonic_increasing


def test_derived_dates_are_flagged_as_estimates():
    """The pairings are exact; the dates are not. If this flag is lost the
    site presents a guess in the same typeface as a confirmed kickoff."""
    rest = build_league._remaining_fixtures(_part_season(), _CFG, 2)
    assert rest.date_estimated.all()
    assert not rest.played.any()


def test_derived_dates_stay_inside_the_season():
    """Spacing them a week apart overran into a month with no football."""
    played = _part_season()
    rest = build_league._remaining_fixtures(played, _CFG, 2)
    assert rest.date.min() > played.date.max()
    assert rest.date.max() <= pd.Timestamp("2027-06-01")


def test_a_finished_season_owes_nothing():
    played = _part_season(n_teams=10, n_played=90)       # 10*9, all of it
    assert len(build_league._remaining_fixtures(played, _CFG, 18)) == 0


def test_an_implausible_division_is_rejected():
    """Better to fail the build than to publish a table with a team missing."""
    with pytest.raises(ValueError):
        build_league._remaining_fixtures(_part_season(n_teams=11, n_played=20), _CFG, 2)
    with pytest.raises(ValueError):
        build_league._remaining_fixtures(_part_season(n_teams=4, n_played=6), _CFG, 2)


def test_division_size_comes_from_the_data_not_the_config():
    """The Super Lig went 20 -> 18 and the config said 20. The data wins."""
    played = _part_season(n_teams=18, n_played=40)
    rest = build_league._remaining_fixtures(played, LEAGUES["E0"], 2)   # cfg says 20
    assert len(played) + len(rest) == 18 * 17


# --- Season Monte Carlo ---------------------------------------------------
# The title / top-four / relegation numbers the site leads with.

import simulate_season  # noqa: E402


def _season(n_teams=6, played_frac=0.5, seed=0):
    """A part-played season: real results in the first half, the rest open."""
    rng = np.random.default_rng(seed)
    teams = [f"T{i}" for i in range(n_teams)]
    pairs = [(h, a) for h in teams for a in teams if h != a]
    cut = int(len(pairs) * played_frac)
    rows = []
    for i, (h, a) in enumerate(pairs):
        done = i < cut
        rows.append({
            "home": h, "away": a, "played": done,
            "home_goals": int(rng.integers(0, 4)) if done else 0,
            "away_goals": int(rng.integers(0, 4)) if done else 0,
        })
    return pd.DataFrame(rows), {t: 1500.0 for t in teams}


def _points_so_far(games):
    pts = {t: 0 for t in set(games.home) | set(games.away)}
    for g in games[games.played].itertuples():
        if g.home_goals > g.away_goals:
            pts[g.home] += 3
        elif g.home_goals < g.away_goals:
            pts[g.away] += 3
        else:
            pts[g.home] += 1; pts[g.away] += 1
    return pts


def test_played_results_are_banked_not_resimulated():
    """Points already won carry into every simulation unchanged. With nothing
    left to play the forecast must reproduce the real table exactly — if the
    played matches were re-rolled instead, it would drift off it."""
    games, ratings = _season(played_frac=1.0)
    fc = simulate_season.simulate_table(games, ratings, _M, 60.0, relegation=1, n=200)
    real = _points_so_far(games)
    for r in fc.itertuples():
        assert r.exp_points == pytest.approx(real[r.team], abs=0.01)


def test_a_completed_season_has_no_uncertainty_left():
    games, ratings = _season(played_frac=1.0)
    fc = simulate_season.simulate_table(games, ratings, _M, 60.0, relegation=1, n=200)
    assert fc.win_title.max() == pytest.approx(1.0)
    assert (fc.win_title > 0).sum() == 1          # exactly one champion


def test_exactly_one_team_wins_each_simulation():
    games, ratings = _season()
    fc = simulate_season.simulate_table(games, ratings, _M, 60.0, relegation=1, n=500)
    assert fc.win_title.sum() == pytest.approx(1.0, abs=0.01)


def test_relegation_probabilities_fill_the_available_places():
    games, ratings = _season(n_teams=6)
    for places in (1, 2, 3):
        fc = simulate_season.simulate_table(
            games, ratings, _M, 60.0, relegation=places, n=500)
        assert fc.relegation.sum() == pytest.approx(places, abs=0.02)


def test_finishing_positions_nest():
    """Winning the league is a subset of finishing top four, which is a
    subset of top six. A ranking bug breaks that ordering."""
    games, ratings = _season(n_teams=8)
    fc = simulate_season.simulate_table(games, ratings, _M, 60.0, relegation=2, n=500)
    for r in fc.itertuples():
        assert r.win_title <= r.top4 + 1e-9 <= r.top6 + 1e-9


def test_expected_points_never_fall_below_points_already_won():
    games, ratings = _season()
    banked = _points_so_far(games)
    fc = simulate_season.simulate_table(games, ratings, _M, 60.0, relegation=1, n=500)
    for r in fc.itertuples():
        assert r.exp_points >= banked[r.team] - 0.01


def test_a_stronger_side_is_favoured():
    games, ratings = _season(played_frac=0.0)
    ratings["T0"] = 1900.0                        # clearly the best side
    fc = simulate_season.simulate_table(games, ratings, _M, 60.0, relegation=1, n=500)
    best = fc.sort_values("win_title", ascending=False).iloc[0]
    assert best.team == "T0"
    assert best.win_title > 0.5


def test_same_seed_gives_the_same_forecast():
    """The published numbers have to be reproducible from the committed data."""
    games, ratings = _season()
    a = simulate_season.simulate_table(games, ratings, _M, 60.0, relegation=1, n=300, seed=7)
    b = simulate_season.simulate_table(games, ratings, _M, 60.0, relegation=1, n=300, seed=7)
    pd.testing.assert_frame_equal(a, b)


def test_every_team_appears_exactly_once():
    games, ratings = _season(n_teams=8)
    fc = simulate_season.simulate_table(games, ratings, _M, 60.0, relegation=2, n=200)
    assert len(fc) == 8
    assert fc.team.is_unique
    assert set(fc.team) == set(games.home) | set(games.away)
