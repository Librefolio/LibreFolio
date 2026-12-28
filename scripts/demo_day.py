"""Whether a recording of the public demo, begun on the CI server now, ends on the day it begins.

Its parts are of one day, the test database's. `dev.py mkdocs demo` asks before it records; the job `public-demo` of the
release workflow also asks right after its checkout, `python3 scripts/demo_day.py`: too late, it is red before the
builds and says when to run it again. Standard library only: nothing is installed yet by then.
"""

from __future__ import annotations

import sys
from datetime import UTC, datetime, timedelta

# The nightly of 26/12/2026 recorded the euro in 46 minutes. These leave room for the parts still to be added: a euro alone
# over 80 minutes, or every currency over 120, is a reason to look at what is recorded, not to raise them.
WHOLE_S = 130 * 60
"""The time a recording of every currency may take on the CI server: then it ends by itself, and the parts cut off are missing."""

ALONE_S = 85 * 60
"""The same for one currency."""

STEP_S = 160 * 60
"""The recording and the wait for midnight before it, together."""

AROUND_S = 30 * 60
"""What the step does besides: the database before, the site and its visit after. Seven minutes on 26/12/2026."""

JOB_S = 6 * 60 * 60
"""The most a job may take on GitHub's servers: the limits of the steps of the demo's job fit in it, together."""

REACH_S = 15 * 60
"""How long the job takes to get from its start to the demo: an estimate, to be measured on its first run. In the job of the gallery, six runs of December 2026 took 8 to 14 minutes for the installation and the same builds."""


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
