"""Monte Carlo simulation of the 2026 World Cup (PROJECT_SPEC.md §5.3).

Vectorized over N simulations:
1. Sample every unplayed group match from its Dixon-Coles scoreline matrix
   (played matches use their actual result in every sim).
2. Group standings: points → GD → goals → head-to-head (two-way) → random.
   Three-way-tie head-to-head mini-tables are approximated by pairwise
   comparison; beyond that, drawing of lots (random) — both are rare.
3. Top 2 advance + 8 best thirds; thirds are routed to bracket slots by
   constraint matching against FIFA's candidate-group sets (a valid
   assignment, not FIFA's exact published table — negligible for probs).
4. Knockouts to a champion; 90' draws resolved by a rating-weighted
   near-coin-flip (logistic at double scale: Elo diff / 800).

Output: per-team probabilities of winning the group, advancing, reaching
each stage, and winning the cup; plus expected group tables.
"""

import numpy as np
import pandas as pd

import elo
import match_model
from fixtures_2026 import (
    ALL_TEAMS,
    GROUPS,
    HOSTS,
    KNOCKOUT_ROUNDS,
    ROUND_OF_32,
    VENUE_COUNTRY,
    load_group_fixtures,
)

N_SIMS = 50_000
ET_SCALE = 800.0  # flattened Elo logistic for extra-time/penalties

TID = {t: i for i, t in enumerate(ALL_TEAMS)}
GROUP_NAMES = sorted(GROUPS)
N_TEAMS = len(ALL_TEAMS)


def _sample_match(model, elo_diff, n, rng):
    """Sample n (home_goals, away_goals) pairs from the scoreline matrix."""
    m = model.scoreline_matrix(elo_diff)
    flat = rng.choice(m.size, size=n, p=m.ravel())
    side = m.shape[0]
    return flat // side, flat % side


def _rank_key(pts, gd, gf, jitter):
    """Single sortable key per team-sim; higher = better."""
    return pts * 1e8 + (gd + 100.0) * 1e4 + gf * 1e1 + jitter


def simulate_groups(fixtures, ratings, model, n, rng):
    """Returns standings dict per group: arrays (n,) of team ids for
    positions 1-3, plus third-place stats for best-thirds ranking, plus
    expected points per team."""
    out = {}
    for g in GROUP_NAMES:
        teams = GROUPS[g]
        local = {t: i for i, t in enumerate(teams)}
        pts = np.zeros((n, 4))
        gd = np.zeros((n, 4))
        gf = np.zeros((n, 4))
        # mutual[i, j, sim] = +1 if local i beat j, -1 if lost, 0 draw
        mutual = np.zeros((4, 4, n), dtype=np.int8)

        for m in fixtures[fixtures["group"] == g].itertuples(index=False):
            i, j = local[m.home], local[m.away]
            if m.played:
                hg = np.full(n, int(m.home_score))
                ag = np.full(n, int(m.away_score))
            else:
                r_h = ratings.get(m.home, elo.START_RATING)
                r_a = ratings.get(m.away, elo.START_RATING)
                h = 0.0 if m.neutral else elo.HOME_ADV
                hg, ag = _sample_match(model, r_h + h - r_a, n, rng)

            pts[:, i] += np.where(hg > ag, 3, np.where(hg == ag, 1, 0))
            pts[:, j] += np.where(ag > hg, 3, np.where(hg == ag, 1, 0))
            gd[:, i] += hg - ag
            gd[:, j] += ag - hg
            gf[:, i] += hg
            gf[:, j] += ag
            sign = np.sign(hg - ag).astype(np.int8)
            mutual[i, j] = sign
            mutual[j, i] = -sign

        key = _rank_key(pts, gd, gf, rng.random((n, 4)))
        order = np.argsort(-key, axis=1)  # local team index by position

        # two-way head-to-head correction on adjacent fully-tied pairs
        sims = np.arange(n)
        for _ in range(2):
            for p in range(3):
                ta, tb = order[:, p], order[:, p + 1]
                tied = (
                    (pts[sims, ta] == pts[sims, tb])
                    & (gd[sims, ta] == gd[sims, tb])
                    & (gf[sims, ta] == gf[sims, tb])
                )
                beat = mutual[tb, ta, sims] > 0  # tb beat ta head-to-head
                swap = tied & beat
                order[swap, p], order[swap, p + 1] = tb[swap], ta[swap]

        gids = np.array([TID[t] for t in teams])
        third_local = order[:, 2]
        out[g] = {
            "first": gids[order[:, 0]],
            "second": gids[order[:, 1]],
            "third": gids[third_local],
            "third_pts": pts[sims, third_local],
            "third_gd": gd[sims, third_local],
            "third_gf": gf[sims, third_local],
            "exp_pts": {t: float(pts[:, local[t]].mean()) for t in teams},
        }
    return out


def best_thirds(standings, n, rng):
    """Boolean (n, 12): does group g's third-placed team advance?"""
    pts = np.stack([standings[g]["third_pts"] for g in GROUP_NAMES], axis=1)
    gd = np.stack([standings[g]["third_gd"] for g in GROUP_NAMES], axis=1)
    gf = np.stack([standings[g]["third_gf"] for g in GROUP_NAMES], axis=1)
    key = _rank_key(pts, gd, gf, rng.random((n, 12)))
    rank = np.argsort(np.argsort(-key, axis=1), axis=1)
    return rank < 8


def _match_thirds_to_slots(qualified_groups: frozenset[str]) -> dict[int, str]:
    """Assign 8 qualified third-place groups to the 8 third-place R32 slots,
    respecting each slot's candidate set. Backtracking, most-constrained
    slot first. Returns {match_no: group}."""
    slots = [
        (no, set(away[2:]) & qualified_groups)
        for no, _, _, _, away in ROUND_OF_32
        if away.startswith("3:")
    ]
    slots.sort(key=lambda s: len(s[1]))
    assignment: dict[int, str] = {}

    def backtrack(i: int, used: set[str]) -> bool:
        if i == len(slots):
            return True
        no, cands = slots[i]
        for g in sorted(cands - used):
            assignment[no] = g
            if backtrack(i + 1, used | {g}):
                return True
            del assignment[no]
        return False

    if not backtrack(0, set()):
        # No valid perfect matching for this combination (can happen with
        # candidate-set constraints): relax — assign leftovers arbitrarily.
        assignment.clear()
        used: set[str] = set()
        for no, cands in slots:
            pick = sorted(cands - used) or sorted(qualified_groups - used)
            assignment[no] = pick[0]
            used.add(pick[0])
    return assignment


def assign_third_slots(standings, qualifies, n):
    """For each third-place R32 slot: (n,) array of team ids."""
    masks = qualifies @ (1 << np.arange(12))
    slot_team = {
        no: np.zeros(n, dtype=int)
        for no, _, _, _, away in ROUND_OF_32
        if away.startswith("3:")
    }
    thirds = np.stack([standings[g]["third"] for g in GROUP_NAMES], axis=1)
    for mask in np.unique(masks):
        groups = frozenset(
            GROUP_NAMES[b] for b in range(12) if mask & (1 << b)
        )
        match = _match_thirds_to_slots(groups)
        sel = masks == mask
        for no, g in match.items():
            slot_team[no][sel] = thirds[sel, GROUP_NAMES.index(g)]
    return slot_team


def _knockout_state(knockouts):
    """Split the live knockout feed into decided ties and known pairings.

    completed: frozenset({a, b}) -> advancing team (covers extra time and
               penalties — ESPN's winner flag, not the scoreline, decides).
    known_pairs: every real pairing (scheduled or finished) — used to pin
               third-place slots to FIFA's actual bracket assignment, which
               our constraint matching only approximates.
    """
    completed: dict[frozenset, str] = {}
    known_pairs: list[frozenset] = []
    for k in knockouts or []:
        pair = frozenset((k["home"], k["away"]))
        known_pairs.append(pair)
        if k.get("state") == "post" and k.get("winner"):
            completed[pair] = k["winner"]
    return completed, known_pairs


def _pair_advance_probs(uniq, city, model, ratings, completed, cache):
    """Advance probability for each unique (a, b) team-id pair of a tie.
    Decided ties are forced to 1/0; undecided ones come from the model."""
    probs = np.empty(len(uniq))
    for k, (a, b) in enumerate(uniq):
        name_a, name_b = ALL_TEAMS[int(a)], ALL_TEAMS[int(b)]
        winner = completed.get(frozenset((name_a, name_b)))
        if winner is not None:
            probs[k] = 1.0 if winner == name_a else 0.0
            continue
        ck = (int(a), int(b), city)
        if ck not in cache:
            cache[ck] = _advance_prob(model, ratings, int(a), int(b), city)
        probs[k] = cache[ck]
    return probs


def _advance_prob(model, ratings, ta, tb, city):
    """P(team a advances) in a knockout tie, incl. host venue bonus."""
    host = VENUE_COUNTRY.get(city)
    name_a, name_b = ALL_TEAMS[ta], ALL_TEAMS[tb]
    r_a = ratings.get(name_a, elo.START_RATING) + (
        elo.HOME_ADV if host == name_a and name_a in HOSTS else 0.0
    )
    r_b = ratings.get(name_b, elo.START_RATING) + (
        elo.HOME_ADV if host == name_b and name_b in HOSTS else 0.0
    )
    p = model.predict(r_a - r_b)["probs"]
    p_et = 1.0 / (1.0 + 10.0 ** ((r_b - r_a) / ET_SCALE))
    return p["home"] + p["draw"] * p_et


def simulate_knockouts(standings, slot_team, ratings, model, n, rng,
                       knockouts=None):
    """Run the bracket; returns {stage: (n, k) participants}, champion (n,).

    knockouts (from live_results.load_knockouts) conditions the bracket on
    reality: decided ties always advance the real winner, and known real
    pairings pin third-place slots to FIFA's actual assignment (our
    constraint matching is only an approximation of their table).
    """
    completed, known_pairs = _knockout_state(knockouts)

    resolved: dict[str, np.ndarray] = {}
    for g in GROUP_NAMES:
        resolved[f"1{g}"] = standings[g]["first"]
        resolved[f"2{g}"] = standings[g]["second"]

    participants = {}
    cache: dict[tuple, float] = {}

    for stage, matches in KNOCKOUT_ROUNDS.items():
        stage_teams = []
        for no, _, city, s_home, s_away in matches:
            ta = slot_team[no] if s_home.startswith("3:") else resolved[s_home]
            tb = slot_team[no] if s_away.startswith("3:") else resolved[s_away]

            # Once groups are decided the "1X" side is constant; if ESPN
            # already shows that team's real R32 pairing, use FIFA's actual
            # third-place opponent instead of our approximation.
            if s_away.startswith("3:") and known_pairs and np.all(ta == ta[0]):
                name_a = ALL_TEAMS[int(ta[0])]
                for pair in known_pairs:
                    if name_a in pair:
                        opp = next(t for t in pair if t != name_a)
                        if opp in TID:
                            tb = np.full(n, TID[opp])
                        break

            stage_teams += [ta, tb]

            pairs = np.stack([ta, tb], axis=1)
            uniq, inv = np.unique(pairs, axis=0, return_inverse=True)
            probs = _pair_advance_probs(uniq, city, model, ratings,
                                        completed, cache)
            win_a = rng.random(n) < probs[inv]
            resolved[f"W{no}"] = np.where(win_a, ta, tb)

        participants[stage] = np.stack(stage_teams, axis=1)

    final_home, final_away = resolved["W101"], resolved["W102"]
    participants["final"] = np.stack([final_home, final_away], axis=1)

    city = "East Rutherford"  # the final, match 104
    pairs = np.stack([final_home, final_away], axis=1)
    uniq, inv = np.unique(pairs, axis=0, return_inverse=True)
    probs = _pair_advance_probs(uniq, city, model, ratings, completed, cache)
    champion = np.where(rng.random(n) < probs[inv], final_home, final_away)
    return participants, champion


def run(
    ratings: dict[str, float],
    model: match_model.MatchModel,
    n: int = N_SIMS,
    seed: int = 2026,
    knockouts: list[dict] | None = None,
) -> dict:
    rng = np.random.default_rng(seed)
    fixtures = load_group_fixtures()

    standings = simulate_groups(fixtures, ratings, model, n, rng)
    qualifies = best_thirds(standings, n, rng)
    slot_team = assign_third_slots(standings, qualifies, n)
    participants, champion = simulate_knockouts(
        standings, slot_team, ratings, model, n, rng, knockouts=knockouts
    )

    def rate(arr2d):
        counts = np.bincount(arr2d.ravel(), minlength=N_TEAMS)
        return counts / n

    reach_r32 = rate(participants["r32"])
    reach_r16 = rate(participants["r16"])
    reach_qf = rate(participants["qf"])
    reach_sf = rate(participants["sf"])
    reach_final = rate(participants["final"])
    win_cup = np.bincount(champion, minlength=N_TEAMS) / n

    win_group = np.zeros(N_TEAMS)
    for g in GROUP_NAMES:
        win_group += np.bincount(standings[g]["first"], minlength=N_TEAMS)
    win_group /= n

    teams_out = []
    for t in ALL_TEAMS:
        i = TID[t]
        teams_out.append({
            "team": t,
            "win_group": round(float(win_group[i]), 4),
            "advance": round(float(reach_r32[i]), 4),
            "reach_r32": round(float(reach_r32[i]), 4),
            "reach_r16": round(float(reach_r16[i]), 4),
            "reach_qf": round(float(reach_qf[i]), 4),
            "reach_sf": round(float(reach_sf[i]), 4),
            "reach_final": round(float(reach_final[i]), 4),
            "win_cup": round(float(win_cup[i]), 4),
        })
    teams_out.sort(key=lambda x: -x["win_cup"])

    groups_out = [
        {
            "group": g,
            "expected_table": sorted(
                ({"team": t, "exp_points": round(p, 2)}
                 for t, p in standings[g]["exp_pts"].items()),
                key=lambda x: -x["exp_points"],
            ),
        }
        for g in GROUP_NAMES
    ]
    return {"simulations": n, "teams": teams_out, "groups": groups_out}


if __name__ == "__main__":
    import time

    df = elo.load_results()
    ratings, train = elo.replay(df, collect_from=match_model.TRAIN_FROM)
    model = match_model.fit(train)

    t0 = time.time()
    result = run(ratings, model)
    print(f"{result['simulations']} sims in {time.time() - t0:.1f}s\n")
    print(f"{'team':25s} {'grp':>5s} {'adv':>5s} {'QF':>5s} {'SF':>5s} "
          f"{'final':>5s} {'cup':>5s}")
    for t in result["teams"][:15]:
        print(f"{t['team']:25s} {t['win_group']:5.1%} {t['advance']:5.1%} "
              f"{t['reach_qf']:5.1%} {t['reach_sf']:5.1%} "
              f"{t['reach_final']:5.1%} {t['win_cup']:5.1%}")
