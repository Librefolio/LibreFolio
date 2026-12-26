"""Whether a recording of the public demo, begun on the CI server now, ends on the day it begins.

Its parts are of one day, the test database's. `dev.py mkdocs demo` asks before it records; the release workflow also
asks in its first steps, `python3 scripts/demo_day.py`, so a release published too late is red before the
builds. Standard library only: nothing is installed yet by then.
"""

from __future__ import annotations

import sys
from datetime import UTC, datetime, timedelta

# From the nightly of 26/12/2026: its parts, without what is no longer recorded, take about 41 minutes for the euro and 62
# for every currency. The first run that records fewer periods is to be measured, and these set again on it.
WHOLE_S = 90 * 60
"""The time a recording of every currency may take on the CI server: then it ends by itself, and the parts cut off are missing."""

ALONE_S = 60 * 60
"""The same for one currency."""

STEP_S = 110 * 60
"""The recording and the wait for midnight before it, together."""

AROUND_S = 30 * 60
"""What the step does besides, not measured there yet: the database and the builds before, the site and its visit after."""

OTHERS_S = (154 + 40 + 20) * 60
"""The other steps of the job: the gallery, the images, the installation with the builds and the guide."""

JOB_S = 6 * 60 * 60
"""The most a job may take on GitHub's servers: the demo's step at its limit and the others fit in it, six minutes to spare."""

REACH_S = 15 * 60
"""How long the workflow takes to get from its start to the demo: 8 to 14 minutes in six runs of December 2026."""


def room(currency: str | None) -> int:
    """The time a recording may take: of ``currency`` alone, or of every one."""
    return ALONE_S if currency else WHOLE_S


def wait_before(now: datetime, room: float = WHOLE_S) -> float | None:
    """The seconds to wait before a recording as long as ``room``: 0 when the day is long enough, None when midnight is too far to wait for."""
    left = (midnight_after(now) - now).total_seconds()
    if left >= room:
        return 0
    return left if room + left <= STEP_S else None


def midnight_after(now: datetime) -> datetime:
    return (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)


def main(now: datetime) -> int:
    reached = now + timedelta(seconds=REACH_S)
    if wait_before(reached) is not None:
        print("✅ The public demo can be recorded within one day")
        return 0
    again = midnight_after(reached) - timedelta(seconds=REACH_S)
    print(f"::error title=Too late for the public demo::It takes up to {WHOLE_S // 60} minutes and must end before midnight UTC. Run this job again from {again:%H:%M} UTC on {again:%Y-%m-%d}.")
    return 1


if __name__ == "__main__":
    sys.exit(main(datetime.now(UTC)))
