import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

import elo
import match_model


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
