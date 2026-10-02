import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

import elo
import match_model
import simulate
from fixtures_2026 import GROUPS, ROUND_OF_32, validate


# The World Cup dataset (engine/data/results.csv) is gitignored and downloaded
# on demand, so it is absent on a fresh checkout. Tests that read it skip rather
# than fail: the league refresh never touches it, and CI has no reason to pull
# 3.6 MB of international results just to exercise the dormant World Cup engine.
needs_wc_dataset = pytest.mark.skipif(
    not elo.RESULTS_CSV.exists(),
    reason="engine/data/results.csv absent (World Cup dataset, fetched on demand)",
)


# --- Elo ------------------------------------------------------------------

def test_expected_score_symmetry():
    assert elo.expected_score(1500, 1500) == pytest.approx(0.5)
    e = elo.expected_score(1600, 1500)
    assert e + elo.expected_score(1500, 1600) == pytest.approx(1.0)
    assert e > 0.5
    # home advantage helps
    assert elo.expected_score(1500, 1500, h=100) > 0.5


def test_goal_multiplier():
    assert elo.goal_multiplier(0) == 1.0
    assert elo.goal_multiplier(1) == 1.0
    assert elo.goal_multiplier(-2) == 1.5
    assert elo.goal_multiplier(3) == pytest.approx(14 / 8)
    assert elo.goal_multiplier(5) == pytest.approx(2.0)


def test_k_factor():
    assert elo.k_factor("FIFA World Cup") == elo.K_WORLD_CUP
    assert elo.k_factor("FIFA World Cup qualification") == elo.K_QUALIFIER
    assert elo.k_factor("Friendly") == elo.K_FRIENDLY
    assert elo.k_factor("UEFA Euro") == elo.K_CONTINENTAL
    assert elo.k_factor("Copa América") == elo.K_CONTINENTAL


def test_replay_conserves_rating_sum():
    df = pd.DataFrame({
        "date": pd.to_datetime(["2020-01-01", "2020-01-02"]),
        "home_team": ["A", "C"],
        "away_team": ["B", "A"],
        "home_score": [2, 0],
        "away_score": [0, 1],
        "tournament": ["Friendly", "Friendly"],
        "neutral": [False, True],
    })
    ratings, _ = elo.replay(df)
    total = sum(ratings.values())
    assert total == pytest.approx(3 * elo.START_RATING)
    assert ratings["A"] > elo.START_RATING  # won both


# --- Match model ----------------------------------------------------------

@pytest.fixture(scope="module")
def model():
    return match_model.MatchModel(a=0.18, b=0.75, rho=-0.05)


def test_matrix_sums_to_one(model):
    for diff in (-400, -100, 0, 150, 500):
        m = model.scoreline_matrix(diff)
        assert m.sum() == pytest.approx(1.0)
        assert (m >= 0).all()


def test_probs_sum_and_monotonic(model):
    prev_home = 0.0
    for diff in (-200, 0, 200, 400):
        p = model.predict(diff)["probs"]
        assert p["home"] + p["draw"] + p["away"] == pytest.approx(1.0)
        assert p["home"] > prev_home  # stronger team → higher win prob
        prev_home = p["home"]


def test_even_match_is_symmetric(model):
    p = model.predict(0)["probs"]
    assert p["home"] == pytest.approx(p["away"], abs=1e-9)


# --- Fixtures encoding ----------------------------------------------------

@needs_wc_dataset
def test_structure_matches_dataset():
    summary = validate()
    assert summary["problems"] == []
    assert summary["fixtures"] == 72
    assert summary["teams"] == 48


# --- Simulation -----------------------------------------------------------

def _group_a_fixture(home, away, hs, as_):
    return {
        "id": "T", "match_no": 0, "date": pd.Timestamp("2026-06-11"),
        "group": "A", "home": home, "away": away,
        "home_score": hs, "away_score": as_, "city": "x", "country": "x",
        "neutral": True, "played": True,
    }


def test_head_to_head_tiebreaker():
    """T1 and T2 tie on points/GD/GF; T1 beat T2 so T1 must finish first.
    Same for T3 over T4 in third place."""
    t1, t2, t3, t4 = GROUPS["A"]
    fx = pd.DataFrame([
        _group_a_fixture(t1, t2, 1, 0),
        _group_a_fixture(t1, t3, 1, 0),
        _group_a_fixture(t4, t1, 1, 0),
        _group_a_fixture(t2, t3, 1, 0),
        _group_a_fixture(t2, t4, 1, 0),
        _group_a_fixture(t3, t4, 1, 0),
    ])
    rng = np.random.default_rng(0)
    n = 64
    standings = simulate.simulate_groups(fx, {}, None, n, rng)["A"]
    tid = simulate.TID
    assert (standings["first"] == tid[t1]).all()
    assert (standings["second"] == tid[t2]).all()
    assert (standings["third"] == tid[t3]).all()


def test_thirds_slot_matching_valid():
    """Any 8-of-12 combination must yield a slot assignment where every
    slot gets a distinct group from its own candidate set."""
    from itertools import combinations

    slots = {
        no: set(away[2:])
        for no, _, _, _, away in ROUND_OF_32
        if away.startswith("3:")
    }
    rng = np.random.default_rng(1)
    combos = list(combinations("ABCDEFGHIJKL", 8))
    sample = [combos[i] for i in rng.choice(len(combos), 60, replace=False)]
    for combo in sample:
        match = simulate._match_thirds_to_slots(frozenset(combo))
        assert sorted(match.keys()) == sorted(slots.keys())
        assert len(set(match.values())) == 8
        for no, g in match.items():
            assert g in combo


def test_completed_knockout_forces_real_winner():
    """A decided tie must advance the real winner with probability 1,
    regardless of ratings — penalties included (winner field, not score)."""
    teams = simulate.ALL_TEAMS
    a, b = teams.index("Spain"), teams.index("Qatar")
    completed = {frozenset({"Spain", "Qatar"}): "Qatar"}  # giant-killing
    uniq = np.array([[a, b], [b, a]])
    probs = simulate._pair_advance_probs(
        uniq, "Houston", None, {}, completed, {}
    )
    assert probs[0] == 0.0  # Spain listed first, but Qatar advanced
    assert probs[1] == 1.0


@needs_wc_dataset
def test_undecided_knockout_still_uses_model():
    df = elo.load_results()
    ratings, train = elo.replay(df, collect_from="2015-01-01")
    model = match_model.fit(train)
    teams = simulate.ALL_TEAMS
    a, b = teams.index("Spain"), teams.index("Qatar")
    probs = simulate._pair_advance_probs(
        np.array([[a, b]]), "Houston", model, ratings, {}, {}
    )
    assert 0.5 < probs[0] < 1.0  # Spain heavy favourite, never certain


def test_stage_for_date_windows():
    import build

    assert build.stage_for_date("2026-06-28T19:00Z") == "r32"
    assert build.stage_for_date("2026-07-04T01:00Z") == "r32"  # late kickoff
    assert build.stage_for_date("2026-07-04T19:00Z") == "r16"
    assert build.stage_for_date("2026-07-09T19:00Z") == "qf"
    assert build.stage_for_date("2026-07-14T19:00Z") == "sf"
    assert build.stage_for_date("2026-07-18T19:00Z") == "third"
    assert build.stage_for_date("2026-07-19T19:00Z") == "final"


@needs_wc_dataset
def test_no_knockouts_means_unchanged_behaviour():
    """Regression: during the group stage (empty knockout feed) the
    forecast must be identical to the pre-conditioning engine."""
    df = elo.load_results()
    ratings, train = elo.replay(df, collect_from="2015-01-01")
    model = match_model.fit(train)
    base = simulate.run(ratings, model, n=500, seed=11)
    conditioned = simulate.run(ratings, model, n=500, seed=11, knockouts=[])
    assert base == conditioned


@needs_wc_dataset
def test_small_simulation_is_coherent():
    df = elo.load_results()
    ratings, train = elo.replay(df, collect_from="2015-01-01")
    model = match_model.fit(train)
    result = simulate.run(ratings, model, n=2000, seed=7)

    teams = result["teams"]
    assert len(teams) == 48
    assert sum(t["win_cup"] for t in teams) == pytest.approx(1.0, abs=0.01)
    assert sum(t["reach_final"] for t in teams) == pytest.approx(2.0, abs=0.01)
    assert sum(t["advance"] for t in teams) == pytest.approx(32.0, abs=0.01)
    assert sum(t["win_group"] for t in teams) == pytest.approx(12.0, abs=0.01)
    for t in teams:
        # monotone funnel: can't reach a later stage more often than earlier
        assert t["advance"] >= t["reach_r16"] >= t["reach_qf"] \
            >= t["reach_sf"] >= t["reach_final"] >= t["win_cup"]
