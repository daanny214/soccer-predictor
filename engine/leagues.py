"""Registry of the leagues we forecast.

One entry per league. Adding a league is just a new League() here — the rest of
the engine is league-agnostic and reads everything it needs (size, relegation
places, home advantage) from this config. Codes are football-data.co.uk
division codes, so the data loader can fetch each one directly.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class League:
    code: str          # football-data.co.uk division code, e.g. "E0"
    slug: str          # url/file-safe id, e.g. "premier-league"
    name: str          # display name
    country: str
    n_teams: int       # teams in the division
    relegation: int    # automatic relegation places (bottom N)
    europe: int        # ~UEFA qualification places (top N) — informational
    home_adv: float = 60.0   # Elo home-advantage points (club football); tunable per league later


# Clean, full double round-robin leagues (everyone plays everyone home & away).
LEAGUES: dict[str, League] = {
    "E0":  League("E0",  "premier-league", "Premier League", "England",     20, 3, 5),
    "SP1": League("SP1", "la-liga",        "La Liga",        "Spain",       20, 3, 5),
    "I1":  League("I1",  "serie-a",        "Serie A",        "Italy",       20, 3, 5),
    "D1":  League("D1",  "bundesliga",     "Bundesliga",     "Germany",     18, 2, 5),
    "F1":  League("F1",  "ligue-1",        "Ligue 1",        "France",      18, 2, 4),
    "N1":  League("N1",  "eredivisie",     "Eredivisie",     "Netherlands", 18, 2, 3),
    "P1":  League("P1",  "primeira-liga",  "Primeira Liga",  "Portugal",    18, 2, 3),
    "T1":  League("T1",  "super-lig",      "Süper Lig",      "Turkey",      18, 4, 3),
}

# Split/playoff-format leagues (Belgium B1, Scotland SC0, Greece G1) load fine as
# raw match data but need custom season simulation — added in a later step.


def get(code: str) -> League:
    return LEAGUES[code]


def all_codes() -> list[str]:
    return list(LEAGUES)
