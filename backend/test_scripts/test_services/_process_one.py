"""Two ways to run a script as a container does, without a container: for the tests of processes that outlive their parent.

In a container the server is process 1: whoever loses its parent becomes its child, and stays as an ended process until the
server collects it. ``PR_SET_CHILD_SUBREAPER`` gives an ordinary process the same duty for everything below it.
Not a test module.
"""

from __future__ import annotations

#: Put before the script: its process is process 1.
BECOME_PROCESS_ONE = """
import ctypes
assert ctypes.CDLL(None, use_errno=True).prctl(36, 1, 0, 0, 0) == 0
"""

#: Run with the script as its first argument: process 1 is something else, and waits for the script alone (a supervisor of
#: several servers, a wrapper).
UNDER_A_PROCESS_ONE = BECOME_PROCESS_ONE + """
import subprocess, sys
sys.exit(subprocess.run([sys.executable, "-c", *sys.argv[1:]]).returncode)
"""


def as_in_a_container(script: str, *, process_one: str) -> list[str]:
    """The arguments of ``python -c`` that run ``script`` with ``process_one`` «the-server» or «another»."""
    return [BECOME_PROCESS_ONE + script] if process_one == "the-server" else [UNDER_A_PROCESS_ONE, script]
