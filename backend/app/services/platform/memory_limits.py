"""The memory this process may still take, and what a set of processes really holds: the twin of ``tools/cpus.py``.

- ``memory_free_bytes``: the smaller of what the machine has left (``MemAvailable`` of ``/proc/meminfo``) and, for every
  cgroup limit above the process (v2 ``memory.max`` and ``memory.high``, v1 ``memory.limit_in_bytes``; each ancestor
  counts), the limit less the memory in use. Over ``memory.high`` nobody is ended, but the system slows the whole group
  down until it gives memory back: a limit all the same. The files the kernel can drop at once (``inactive_file``) are
  taken off the use: a container that has read many files would otherwise always look full. A file that cannot be read is
  no limit.
- ``memory_held_bytes``: the processes' proportional share (``Pss``), where a page shared by a process and its forks
  counts once. The resident size would count it once for each of them.

A leaf: only the standard library.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from pathlib import Path

__all__ = ["memory_free_bytes", "memory_held_bytes"]


def _read(path: Path) -> str:
    try:
        return path.read_text()
    except OSError:
        return ""


def _number(text: str | None) -> int | None:
    try:
        return int(text or "")
    except ValueError:
        return None


def _field(text: str, name: str) -> int | None:
    """The first number of the line that starts with ``name``, in the line's own unit."""
    for line in text.splitlines():
        words = line.split()
        if len(words) > 1 and words[0] == name:
            return _number(words[1])
    return None


def _kilobytes(text: str, name: str) -> int | None:
    value = _field(text, name)
    return None if value is None else value * 1024


def _left_under(limits: tuple[Path, ...], used: Path, statistics: Path, inactive_name: str) -> int | None:
    """What one cgroup level leaves under the smallest of its ``limits``; None without one, or when the use cannot be read.
    A limit that reads «max», or cannot be read, is none."""
    known = [limit for path in limits if (limit := _number(_read(path).strip())) is not None]
    used_bytes = _number(_read(used).strip())
    if not known or used_bytes is None:
        return None
    inactive = _field(_read(statistics), inactive_name) or 0
    return max(0, min(known) - max(0, used_bytes - inactive))


def _left_under_the_limits(proc_cgroup: Path, cgroup_root: Path) -> Iterator[int]:
    for line in _read(proc_cgroup).splitlines():
        parts = line.split(":", 2)
        if len(parts) != 3:
            continue
        _hierarchy, controllers, path = parts
        own = Path(path.lstrip("/"))
        for directory in (own, *own.parents):
            left = None
            if controllers == "":  # cgroup v2: one tree for every controller
                level = cgroup_root / directory
                left = _left_under((level / "memory.max", level / "memory.high"), level / "memory.current", level / "memory.stat", "inactive_file")
            elif "memory" in controllers.split(","):  # cgroup v1: the controller, mounted under its controllers' names
                level = cgroup_root / controllers / directory
                left = _left_under((level / "memory.limit_in_bytes",), level / "memory.usage_in_bytes", level / "memory.stat", "total_inactive_file")
            if left is not None:
                yield left


def memory_free_bytes(*, proc_meminfo: Path = Path("/proc/meminfo"), proc_cgroup: Path = Path("/proc/self/cgroup"), cgroup_root: Path = Path("/sys/fs/cgroup")) -> int | None:
    """The memory this process may still take, or None when the machine does not say what it has left."""
    available = _kilobytes(_read(proc_meminfo), "MemAvailable:")
    if available is None:
        return None
    # Without a limit cgroup v1 reads a huge number: what it leaves is never the smallest
    return min([available, *_left_under_the_limits(proc_cgroup, cgroup_root)])


def memory_held_bytes(pids: Iterable[int], *, proc: Path = Path("/proc")) -> int | None:
    """What these processes hold together, or None when none of them can be read. A process gone counts nothing."""
    shares = [share for pid in pids if (share := _kilobytes(_read(proc / str(pid) / "smaps_rollup"), "Pss:")) is not None]
    return sum(shares) if shares else None
