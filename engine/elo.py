"""The two Elo formulas the club ratings are built on (used by ratings.py).

    R_new = R_old + K · G · (S_actual − S_expected)
    E_A   = 1 / (1 + 10^((R_B − R_A + H) / 400))

- H: home advantage in Elo points (each league sets its own, in leagues.py).
- G: goal-difference multiplier (1 / 1.5 / (11+GD)/8) — below.
- K and the replay itself live in ratings.py.

Carried over from the 2026 World Cup engine this project grew out of; the
international-results pipeline that used to live here went with it.
"""


def goal_multiplier(goal_diff: int) -> float:
    gd = abs(goal_diff)
    if gd <= 1:
        return 1.0
    if gd == 2:
        return 1.5
    return (11.0 + gd) / 8.0


def expected_score(r_a: float, r_b: float, h: float = 0.0) -> float:
    """P-ish win expectancy for team A given ratings and A's home bonus h."""
    return 1.0 / (1.0 + 10.0 ** ((r_b - (r_a + h)) / 400.0))
