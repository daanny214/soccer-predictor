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


# --- The engine/web contract ----------------------------------------------
# predictions/<slug>.json is the entire interface to the site. If the engine
# drops a field, the build stays green and the page breaks in the browser —
# so the shape is asserted here, against web/src/lib/types.ts.

import json  # noqa: E402
import tempfile  # noqa: E402

FIXTURE_FIELDS = {
    "id", "matchday", "date", "venue", "neutral", "home", "away", "probs",
    "lambdas", "goals", "double_chance", "team_goals", "clean_sheet",
    "win_to_nil", "draw_no_bet", "handicap", "total_goals_dist", "score_grid",
    "scorelines", "confidence", "rationale",
}
FORECAST_FIELDS = {"team", "win_title", "top4", "top6", "relegation",
                   "exp_points", "exp_rank"}
BACKTEST_FIELDS = {"tournament_tested", "n_matches", "brier", "log_loss",
                   "brier_uniform_baseline", "brier_base_rate_baseline",
                   "calibration"}
CONFIDENCE = {"close_match", "slight_favourite", "clear_favourite",
              "strong_favourite"}


@pytest.fixture(scope="module")
def built():
    """One synthetic league through the real build, start to finish."""
    rng = np.random.default_rng(0)
    teams = [f"T{i:02d}" for i in range(10)]
    rows = []
    for season in (2024, 2025, 2026):
        pairs = [(h, a) for h in teams for a in teams if h != a]
        if season == 2026:
            pairs = pairs[:20]                      # season in progress
        for i, (h, a) in enumerate(pairs):
            rows.append({
                "date": pd.Timestamp(f"{season}-08-15") + pd.Timedelta(days=i),
                "time": "15:00", "league": "E0", "league_name": "Premier League",
                "season": f"{season}/{(season + 1) % 100:02d}", "season_start": season,
                "home": h, "away": a,
                "home_goals": int(rng.integers(0, 4)),
                "away_goals": int(rng.integers(0, 4)),
            })
    rated, finals = club_ratings.add_ratings(pd.DataFrame(rows))
    with tempfile.TemporaryDirectory() as d:
        payload, _ = build_league.build_league(
            "E0", 2026, matches=rated, market_model=_M, backtest_model=_M,
            live_ratings=finals["E0"], out_dir=Path(d))
    return payload


def test_payload_has_every_block_the_site_reads(built):
    assert set(built) >= {"generated_at", "model_version", "league", "ratings",
                          "fixtures", "season", "backtest"}
    assert set(built["league"]) >= {"code", "slug", "name", "country"}
    assert set(built["season"]) >= {"simulations", "teams", "table"}


def test_every_fixture_carries_every_field(built):
    for f in built["fixtures"]:
        assert FIXTURE_FIELDS <= set(f), FIXTURE_FIELDS - set(f)
        assert f["confidence"] in CONFIDENCE
        assert set(f["probs"]) == {"home", "draw", "away"}
        assert sum(f["probs"].values()) == pytest.approx(1.0, abs=0.02)


def test_only_played_fixtures_carry_a_result(built):
    played = [f for f in built["fixtures"] if "result" in f]
    assert played, "a season in progress must have some results"
    assert len(played) < len(built["fixtures"]), "and some still to come"
    for f in played:
        assert set(f["result"]) == {"home_score", "away_score"}
    for f in built["fixtures"]:
        if "result" not in f:
            assert f.get("date_estimated") is True


def test_score_grid_is_a_distribution(built):
    for f in built["fixtures"][:5]:
        grid = np.array(f["score_grid"])
        assert grid.ndim == 2
        assert (grid >= 0).all()
        assert grid.sum() <= 1.0 + 1e-6
        assert len(f["total_goals_dist"]) >= 5


def test_every_team_has_a_full_season_forecast(built):
    teams = {r["team"] for r in built["ratings"]}
    for t in built["season"]["teams"]:
        assert FORECAST_FIELDS <= set(t)
        for k in ("win_title", "top4", "top6", "relegation"):
            assert 0.0 <= t[k] <= 1.0, (t["team"], k, t[k])
    assert {t["team"] for t in built["season"]["teams"]} == teams


def test_backtest_block_is_complete(built):
    bt = built["backtest"]
    assert BACKTEST_FIELDS <= set(bt)
    assert bt["n_matches"] > 0
    assert bt["calibration"]
    for point in bt["calibration"]:
        assert {"bucket", "predicted", "actual"} <= set(point)


def test_ids_are_unique(built):
    ids = [f["id"] for f in built["fixtures"]]
    assert len(ids) == len(set(ids))


# --- The data actually committed for the site -----------------------------

DATA_DIR = Path(__file__).parent.parent.parent / "web" / "src" / "data"


@pytest.mark.skipif(not DATA_DIR.exists(), reason="site data not present")
@pytest.mark.parametrize("path", sorted(DATA_DIR.glob("*.json")))
def test_committed_league_files_match_the_contract(path):
    payload = json.loads(path.read_text())
    if path.name == "season-calibration.json":
        assert {"seasons", "forecasts", "sure", "sure_early", "title_bands"} <= set(payload)
        for t in [*payload["sure"].values(), payload["sure_early"]]:
            assert 0 <= t["came_true"] <= t["n"]
        return
    if path.name == "index.json":
        assert {"generated_at", "model_version", "leagues"} <= set(payload)
        for lg in payload["leagues"]:
            assert {"code", "slug", "name", "country"} <= set(lg)
        return
    assert set(payload) >= {"generated_at", "model_version", "league",
                            "ratings", "fixtures", "season", "backtest"}
    assert FIXTURE_FIELDS <= set(payload["fixtures"][0])
    assert FORECAST_FIELDS <= set(payload["season"]["teams"][0])
    assert BACKTEST_FIELDS <= set(payload["backtest"])


# --- ML features: no leakage ----------------------------------------------
# The benchmark's whole claim is that the model is scored out of sample. If a
# feature sees its own match, the scores are flattering fiction and nothing
# about the output would look wrong.

import features as feat  # noqa: E402


def _fixture_run(n_teams=6, rounds=4, seed=1):
    rng = np.random.default_rng(seed)
    teams = [f"T{i}" for i in range(n_teams)]
    pairs = [(h, a) for h in teams for a in teams if h != a][: n_teams * rounds]
    rows = [{
        "date": pd.Timestamp("2024-08-10") + pd.Timedelta(days=7 * i),
        "league": "E0", "season_start": 2024,
        "home": h, "away": a,
        "home_goals": int(rng.integers(0, 4)), "away_goals": int(rng.integers(0, 4)),
    } for i, (h, a) in enumerate(pairs)]
    rated, _ = club_ratings.add_ratings(pd.DataFrame(rows))
    return rated.reset_index(drop=True)


def test_a_match_never_sees_its_own_result():
    """Flip one match's score. Its OWN features must not move — only matches
    after it may. This is the property the out-of-sample claim rests on."""
    m = _fixture_run()
    base, _, _ = feat.build_features(m)

    target = len(m) // 2
    flipped = m.copy()
    flipped.loc[target, "home_goals"] = 9        # a result nothing could ignore
    flipped.loc[target, "away_goals"] = 0
    after, _, _ = feat.build_features(flipped)

    pd.testing.assert_series_equal(
        base.iloc[target], after.iloc[target], check_names=False)


def test_a_changed_result_does_reach_later_matches():
    """Guards the test above from being vacuous: if features ignored history
    entirely, 'own result invisible' would pass for the wrong reason."""
    m = _fixture_run()
    base, _, _ = feat.build_features(m)
    flipped = m.copy()
    flipped.loc[0, "home_goals"] = 9
    flipped.loc[0, "away_goals"] = 0
    after, _, _ = feat.build_features(flipped)
    assert not base.equals(after), "features appear not to use history at all"


def test_a_teams_first_match_has_no_form():
    """Nothing precedes it, so form must be absent rather than invented."""
    m = _fixture_run()
    f, _, _ = feat.build_features(m)
    first = m.index[(m.home == m.home.iat[0])][0]
    assert np.isnan(f.home_form.iat[first])


def test_form_averages_only_earlier_matches():
    m = _fixture_run()
    f, _, _ = feat.build_features(m)
    team = m.home.iat[0]

    earlier_points = []
    for row in m.itertuples():
        if row.home == team or row.away == team:
            gf, ga = ((row.home_goals, row.away_goals) if row.home == team
                      else (row.away_goals, row.home_goals))
            pts = 3 if gf > ga else 0 if gf < ga else 1
            idx = row.Index
            if idx > 0 and (m.home.iat[idx] == team) and earlier_points:
                want = np.mean(earlier_points[-feat.WINDOW:])
                assert f.home_form.iat[idx] == pytest.approx(want)
            earlier_points.append(pts)


def test_feature_matrix_matches_the_declared_columns():
    m = _fixture_run()
    f, y, out = feat.build_features(m)
    assert list(f.columns) == feat.FEATURES
    assert len(f) == len(y) == len(out) == len(m)


def test_labels_encode_the_outcome():
    m = _fixture_run()
    _, y, out = feat.build_features(m)
    for i, row in enumerate(out.itertuples()):
        expected = (0 if row.home_goals > row.away_goals
                    else 2 if row.home_goals < row.away_goals else 1)
        assert y[i] == expected


def test_rest_days_are_capped():
    """An uncapped gap (a promoted side's summer) would dwarf every other
    feature's scale."""
    m = _fixture_run()
    f, _, _ = feat.build_features(m)
    rest = pd.concat([f.home_rest, f.away_rest]).dropna()
    assert rest.max() <= 14
    assert (rest >= 0).all()


# --- Data freshness -------------------------------------------------------
# A build can succeed perfectly and still forecast from football that stopped
# arriving weeks ago. In October 2026 football-data published nothing for
# three weeks while the site kept stamping a fresh "last updated" on it.

import build_all  # noqa: E402
from datetime import date as _date  # noqa: E402


def test_payload_says_how_fresh_the_results_are(built):
    """generated_at is when the build ran; data_through is how recent the
    football is. Conflating them is what let the site look live while it
    was not."""
    assert built["data_through"] is not None
    played = [f for f in built["fixtures"] if "result" in f]
    assert built["data_through"] == max(f["date"][:10] for f in played)


def test_data_through_never_runs_ahead_of_the_build():
    rest = build_league._remaining_fixtures(_part_season(), _CFG, 2)
    assert rest.date.min() > _part_season().date.max()


@pytest.mark.parametrize("through, today, expected", [
    ("2026-10-09", _date(2026, 10, 9), 0),     # played today
    ("2026-10-02", _date(2026, 10, 9), 7),     # a normal week
    ("2026-09-20", _date(2026, 10, 9), 19),    # the October 2026 break
])
def test_days_stale_counts_from_the_last_result(through, today, expected):
    assert build_all.days_stale(through, today) == expected


def test_days_stale_handles_a_season_not_started():
    assert build_all.days_stale(None) is None


def test_a_normal_matchweek_gap_is_not_flagged():
    assert build_all.days_stale("2026-10-02", _date(2026, 10, 9)) <= build_all.STALE_AFTER_DAYS


# --- Freshness: behind, or just no football? -------------------------------
# In October 2026 a 19-day gap was taken for a stalled source. It was an
# international break. These pin the difference.

from datetime import timedelta  # noqa: E402

import freshness  # noqa: E402


def _scoreboard(finished=0, scheduled=0):
    done = {"status": {"type": {"completed": True}}}
    todo = {"status": {"type": {"completed": False}}}
    return {"events": [done] * finished + [todo] * scheduled}


def test_a_break_with_no_football_is_not_behind():
    """The October 2026 case: 19 days, nothing played anywhere -> healthy."""
    n = freshness.missing_results("E0", "2026-09-20", _date(2026, 10, 9),
                                  fetch=lambda url: _scoreboard())
    assert n == 0
    flagged = build_all.report_freshness(
        [("E0", "Premier League", "2026-09-20")], _date(2026, 10, 9),
        check=lambda *a: 0)
    assert flagged == []


def test_matches_espn_has_and_we_lack_are_flagged():
    n = freshness.missing_results("E0", "2026-09-20", _date(2026, 10, 9),
                                  fetch=lambda url: _scoreboard(finished=1))
    assert n > 0
    flagged = build_all.report_freshness(
        [("E0", "Premier League", "2026-09-20")], _date(2026, 10, 9),
        check=lambda *a: 3)
    assert flagged == ["Premier League"]


def test_only_finished_matches_count():
    assert freshness.finished(_scoreboard(finished=2, scheduled=5)) == 2


def test_recent_results_get_time_to_appear():
    """football-data publishes twice a week. A match played yesterday that is
    not in the file yet is normal, not a stall."""
    asked = []
    freshness.missing_results("E0", "2026-10-08", _date(2026, 10, 11),
                              fetch=lambda url: asked.append(url) or _scoreboard(1))
    assert asked == []
    days = freshness.days_to_check("2026-10-01", _date(2026, 10, 11))
    assert days[0] == _date(2026, 10, 2)
    assert days[-1] == _date(2026, 10, 11) - timedelta(days=freshness.GRACE_DAYS)


def test_espn_is_asked_one_day_at_a_time():
    """ESPN rejects date ranges with HTTP 400 — every URL must be one day."""
    asked = []
    freshness.missing_results("SP1", "2026-09-20", _date(2026, 10, 9),
                              fetch=lambda url: asked.append(url) or _scoreboard())
    assert asked and all("esp.1" in u and "-" not in u.split("dates=")[1] for u in asked)


def test_unreachable_espn_falls_back_to_counting_days():
    assert freshness.missing_results("E0", "2026-09-20", _date(2026, 10, 9),
                                     fetch=lambda url: None) is None
    flagged = build_all.report_freshness(
        [("E0", "Premier League", "2026-09-20"), ("SP1", "La Liga", "2026-10-05")],
        _date(2026, 10, 9), check=lambda *a: None)
    assert flagged == ["Premier League"]       # 19 days trips it, 4 does not


def test_every_league_has_an_espn_feed():
    assert set(freshness.ESPN) == set(LEAGUES)


# --- Season calibration yardstick ------------------------------------------
# season_calibration.py is how every change to the season forecast gets
# judged. If it could see the future, it would flatter whatever it measured.

import season_calibration as cal  # noqa: E402


def _two_seasons():
    return _matches([
        ("2023-08-01", 2023, "A", "B", 2, 0),
        ("2023-08-08", 2023, "B", "A", 1, 1),
        ("2024-08-01", 2024, "A", "B", 0, 1),
        ("2024-08-08", 2024, "B", "A", 3, 0),   # after the cutoff below
    ])


def test_calibration_ratings_never_see_past_the_cutoff():
    """Change a result after the cutoff: the starting ratings must not move."""
    league = _two_seasons()
    season = league[league.season_start == 2024].reset_index(drop=True)
    before = cal.ratings_at(league, season, n_played=1)

    league.loc[3, ["home_goals", "away_goals"]] = [0, 9]
    season = league[league.season_start == 2024].reset_index(drop=True)
    assert cal.ratings_at(league, season, n_played=1) == before


def test_calibration_ratings_do_use_games_before_the_cutoff():
    """Guards the test above from passing because nothing is used at all."""
    league = _two_seasons()
    season = league[league.season_start == 2024].reset_index(drop=True)
    before = cal.ratings_at(league, season, n_played=1)

    league.loc[2, ["home_goals", "away_goals"]] = [9, 0]
    season = league[league.season_start == 2024].reset_index(drop=True)
    assert cal.ratings_at(league, season, n_played=1) != before


def test_reliability_reports_overconfidence():
    """Says 95% and is right half the time: 'actual' must read 0.5, not 0.95."""
    p = np.array([0.95, 0.95, 0.05, 0.05])
    hit = np.array([1, 0, 0, 0])
    table = cal.reliability(p, hit)
    top = table.loc[table.predicted > 0.9].iloc[0]
    assert top.n == 2
    assert top.predicted == pytest.approx(0.95)
    assert top.actual == pytest.approx(0.5)
    assert table.n.sum() == len(p)


def test_calibration_summary_counts_sure_calls_honestly():
    """The site quotes these numbers verbatim, so they must be exact counts."""
    rows = pd.DataFrame({
        "league": "E0", "season": 2024, "cutoff": cal.CUTOFFS[0],
        "team": ["A", "B", "C", "D"],
        "win_title": [0.95, 0.92, 0.03, 0.00], "won_title": [True, False, False, False],
        "top4": [0.99, 0.99, 0.50, 0.10], "made_top4": [True, True, True, False],
        "relegation": [0.0, 0.0, 0.2, 0.95], "relegated": [False, False, False, True],
    })
    s = cal.summary(rows)
    assert s["sure"]["win_title"] == {"n": 2, "came_true": 1, "predicted": 0.935}
    assert s["sure_early"]["n"] == 2 and s["sure_early"]["came_true"] == 1
    assert s["sure"]["relegation"]["came_true"] == 1
    assert s["forecasts"] == 1


# --- Club badges never clash within a league --------------------------------
# The site badges a club with three letters (fifaCode in web/src/lib/format.ts):
# a fixed code if it has one, else the first three letters of its name. In
# October 2026 five pairs of league rivals shared a badge (both Manchester
# clubs read MAN). This reads the site's own code lists, so a newly promoted
# club that collides fails CI instead of quietly shipping.

import re  # noqa: E402
import unicodedata  # noqa: E402

FORMAT_TS = Path(__file__).parent.parent.parent / "web" / "src" / "lib" / "format.ts"


def _ts_codes(name: str) -> dict:
    """The `name` Record from format.ts, parsed: {"Man City": "MCI", ...}."""
    src = FORMAT_TS.read_text()
    body = re.search(rf"{name}: Record<string, string> = \{{(.*?)\n\}};", src, re.S).group(1)
    pairs = re.findall(r'^\s*(?:"([^"]+)"|(\w+)):\s*"([A-Z]{3})"', body, re.M)
    return {quoted or bare: code for quoted, bare, code in pairs}


def _badge(team: str, fixed: dict) -> str:
    """Python twin of fifaCode()."""
    if team in fixed:
        return fixed[team]
    letters = re.sub(r"[^a-zA-Z]", "", unicodedata.normalize("NFD", team))
    return (letters or team)[:3].upper()


@pytest.mark.skipif(not FORMAT_TS.exists(), reason="site source not present")
def test_badge_code_lists_parse():
    """Guards the test below: an unparsed list would make it pass vacuously."""
    clubs = _ts_codes("CLUB_CODES")
    assert clubs["Man City"] == "MCI" and clubs["Man United"] == "MUN"
    assert len(_ts_codes("FIFA_CODES")) >= 40


@pytest.mark.skipif(not FORMAT_TS.exists() or not DATA_DIR.exists(),
                    reason="site source or data not present")
def test_no_two_clubs_in_a_league_share_a_badge():
    fixed = {**_ts_codes("FIFA_CODES"), **_ts_codes("CLUB_CODES")}
    clashes = []
    for path in sorted(DATA_DIR.glob("*.json")):
        payload = json.loads(path.read_text())
        if "ratings" not in payload:
            continue
        seen = {}
        for team in (r["team"] for r in payload["ratings"]):
            seen.setdefault(_badge(team, fixed), []).append(team)
        clashes += [f"{path.stem}: {code} = {teams}" for code, teams in seen.items()
                    if len(teams) > 1]
    assert not clashes, "clubs share a badge — add them to CLUB_CODES:\n" + "\n".join(clashes)
