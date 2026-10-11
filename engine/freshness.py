"""Is football-data behind, or was there simply no football?

A gap since the newest result means one of two things, and only one is a
problem. In October 2026 the files stopped at 20 September for 19 days and it
was taken for a stalled source — it was an international break, and no league
played until 9 October. Counting days cannot tell the two apart.

So ask a second source what was actually played. ESPN's public scoreboards
(the same feed the site uses for live scores) list every finished match; if
ESPN has results newer than our newest that are old enough for football-data
to have published them, the source really is behind.

Network only at the edges: fetching is injected, so the logic is tested
offline.
"""

import gzip
import json
from datetime import date, datetime, timedelta, timezone
from urllib.request import Request, urlopen

# football-data code -> ESPN league code (mirrors ESPN_LEAGUE in web/src/lib/live.ts)
ESPN = {"E0": "eng.1", "SP1": "esp.1", "I1": "ita.1", "D1": "ger.1",
        "F1": "fra.1", "N1": "ned.1", "P1": "por.1", "T1": "tur.1"}

# football-data publishes Sunday and Wednesday nights, so a result can
# legitimately be up to ~4 days old before it appears.
GRACE_DAYS = 4
MAX_DAYS = 45      # never walk further back than this, one request per day

# One day per request: ESPN answers date RANGES with HTTP 400 (Oct 2026).
URL = "https://site.api.espn.com/apis/site/v2/sports/soccer/{league}/scoreboard?dates={day:%Y%m%d}"


def _fetch(url: str) -> dict | None:
    try:
        with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=10) as r:
            raw = r.read()
        if raw[:2] == b"\x1f\x8b":           # ESPN gzips whether asked or not
            raw = gzip.decompress(raw)
        return json.loads(raw)
    except Exception:
        return None


def finished(payload: dict) -> int:
    """Matches in one scoreboard response that have been played to the end."""
    return sum(bool(e.get("status", {}).get("type", {}).get("completed"))
               for e in payload.get("events", []))


def days_to_check(data_through: str, today: date, grace: int = GRACE_DAYS) -> list[date]:
    """Days after our newest result that football-data should have covered by now."""
    start = datetime.strptime(data_through, "%Y-%m-%d").date() + timedelta(days=1)
    end = today - timedelta(days=grace)
    start = max(start, end - timedelta(days=MAX_DAYS - 1))
    return [start + timedelta(days=i) for i in range((end - start).days + 1)]


def missing_results(code: str, data_through: str | None, today: date | None = None,
                    fetch=_fetch) -> int | None:
    """Finished matches ESPN has that football-data should have but doesn't.

    0 is healthy, however long the gap — nobody played. None means it could not
    be checked (no results yet, or ESPN unreachable); the caller falls back to
    counting days.
    """
    if not data_through or code not in ESPN:
        return None
    today = today or datetime.now(timezone.utc).date()
    total = 0
    for day in days_to_check(data_through, today):
        payload = fetch(URL.format(league=ESPN[code], day=day))
        if payload is None:
            return None
        total += finished(payload)
    return total
