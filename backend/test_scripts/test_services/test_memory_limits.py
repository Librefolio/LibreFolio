"""How much memory this process may still take, and what a set of processes really holds (``services/platform/memory_limits.py``).

PURE: every file read is a copy under ``tmp_path``, laid out as the kernel lays it out; the last test reads this
process's own ``/proc`` and pins no figure.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

from backend.app.services.platform.memory_limits import memory_free_bytes, memory_held_bytes

MB = 1024 * 1024
#: What cgroup v1 reads without a limit: the largest signed 64-bit number, rounded down to a page.
V1_NO_LIMIT = 9_223_372_036_854_771_712


def _meminfo(available_mb: int | None) -> str:
    lines = ["MemTotal:       16000000 kB", "MemFree:          100000 kB"]
    if available_mb is not None:
        lines.append(f"MemAvailable:   {available_mb * 1024} kB")
    return "\n".join([*lines, "Buffers:            2000 kB", ""])


def _v2(directory: str, *, limit: int | str, used: int, inactive: int = 0, high: int | str | None = None) -> dict[str, str]:
    prefix = f"{directory}/" if directory else ""
    soft = {} if high is None else {f"{prefix}memory.high": f"{high}\n"}
    return {**soft, f"{prefix}memory.max": f"{limit}\n", f"{prefix}memory.current": f"{used}\n", f"{prefix}memory.stat": f"anon 5\nfile 9\ninactive_file {inactive}\nactive_file 3\n"}


def _v1(directory: str, *, limit: int, used: int, inactive: int = 0) -> dict[str, str]:
    prefix = f"memory/{directory}/" if directory else "memory/"
    # ``inactive_file`` is the group alone, ``total_inactive_file`` the group and the ones under it, as the usage is.
    return {
        f"{prefix}memory.limit_in_bytes": f"{limit}\n",
        f"{prefix}memory.usage_in_bytes": f"{used}\n",
        f"{prefix}memory.stat": f"inactive_file 1\ntotal_inactive_file {inactive}\n",
    }


def _write(root: Path, files: dict[str, str]) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    for path, text in files.items():
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    return root


def _free(tmp_path: Path, *, meminfo: str | None, cgroup: str | None, files: dict[str, str]) -> int | None:
    if meminfo is not None:
        (tmp_path / "meminfo").write_text(meminfo, encoding="utf-8")
    if cgroup is not None:
        (tmp_path / "cgroup").write_text(cgroup, encoding="utf-8")
    root = _write(tmp_path / "sys", files)
    return memory_free_bytes(proc_meminfo=tmp_path / "meminfo", proc_cgroup=tmp_path / "cgroup", cgroup_root=root)


@pytest.mark.parametrize(
    ("available_mb", "cgroup", "files", "free_mb"),
    [
        pytest.param(6000, "0::/\n", _v2("", limit=2048 * MB, used=500 * MB), 1548, id="v2-container-root"),
        pytest.param(6000, "0::/\n", _v2("", limit=2048 * MB, used=900 * MB, inactive=400 * MB), 1548, id="v2-files-the-system-can-free-are-not-used"),
        pytest.param(700, "0::/\n", _v2("", limit=2048 * MB, used=500 * MB), 700, id="v2-the-machine-has-less"),
        pytest.param(6000, "0::/a\n", _v2("a", limit="max", used=500 * MB), 6000, id="v2-no-limit"),
        pytest.param(6000, "0::/a/b\n", {**_v2("a/b", limit="max", used=100 * MB), **_v2("a", limit=1000 * MB, used=300 * MB)}, 700, id="v2-limit-on-an-ancestor"),
        pytest.param(6000, "0::/a/b\n", {**_v2("a/b", limit=900 * MB, used=100 * MB), **_v2("a", limit=1000 * MB, used=950 * MB)}, 50, id="v2-the-tightest-level-counts"),
        pytest.param(6000, "0::/\n", _v2("", limit=512 * MB, used=600 * MB), 0, id="v2-over-its-limit-is-zero"),
        pytest.param(6000, "0::/\n", _v2("", limit=512 * MB, used=100 * MB, inactive=300 * MB), 512, id="v2-more-files-than-used-is-the-whole-limit"),
        pytest.param(6000, "0::/\n", _v2("", limit="max", high=1000 * MB, used=300 * MB, inactive=100 * MB), 800, id="v2-slowed-down-over-high-with-no-limit"),
        pytest.param(6000, "0::/\n", _v2("", limit=2000 * MB, high=1000 * MB, used=300 * MB), 700, id="v2-high-comes-before-the-limit"),
        pytest.param(6000, "0::/\n", _v2("", limit=1000 * MB, high=2000 * MB, used=300 * MB), 700, id="v2-the-limit-comes-before-high"),
        pytest.param(6000, "0::/\n", _v2("", limit=1000 * MB, high="max", used=300 * MB), 700, id="v2-no-high"),
        pytest.param(6000, "0::/a/b\n", {**_v2("a/b", limit="max", high="max", used=100 * MB), **_v2("a", limit="max", high=500 * MB, used=300 * MB)}, 200, id="v2-high-on-an-ancestor"),
        pytest.param(6000, "9:memory:/docker/x\n0::/\n", _v1("docker/x", limit=2048 * MB, used=900 * MB, inactive=400 * MB), 1548, id="v1-limit"),
        pytest.param(6000, "9:memory:/docker/x\n", _v1("", limit=1024 * MB, used=24 * MB), 1000, id="v1-container-sees-itself-as-the-root"),
        pytest.param(6000, "9:memory:/docker/x\n", _v1("docker/x", limit=V1_NO_LIMIT, used=900 * MB), 6000, id="v1-no-limit-is-a-huge-number"),
        pytest.param(6000, "9:cpuset,memory:/a/b\n", {f"cpuset,{name}": text for name, text in _v1("a", limit=800 * MB, used=100 * MB).items()}, 700, id="v1-mounted-with-another-controller-and-an-ancestor"),
        pytest.param(6000, "4:cpu,cpuacct:/a\n", _v1("a", limit=100 * MB, used=0), 6000, id="v1-another-controller-is-not-memory"),
        pytest.param(6000, "0::/a\n", {}, 6000, id="no-cgroup-file"),
        pytest.param(6000, None, _v2("", limit=100 * MB, used=0), 6000, id="no-proc-cgroup"),
        pytest.param(6000, "not a line\n0::/\n", {"memory.max": "garbage\n", "memory.current": "5\n"}, 6000, id="garbage-is-no-limit"),
        pytest.param(6000, "0::/\n", {"memory.max": f"{512 * MB}\n"}, 6000, id="a-limit-without-its-usage-is-no-limit"),
        pytest.param(6000, "0::/\n", {"memory.max": f"{512 * MB}\n", "memory.current": f"{112 * MB}\n"}, 400, id="no-statistics-counts-every-file-as-used"),
    ],
)
def test_free_memory_is_the_smaller_of_the_machine_and_every_limit_above_the_process(tmp_path: Path, available_mb: int, cgroup: str | None, files: dict[str, str], free_mb: int) -> None:
    assert _free(tmp_path, meminfo=_meminfo(available_mb), cgroup=cgroup, files=files) == free_mb * MB


@pytest.mark.parametrize(
    "meminfo",
    [pytest.param(None, id="no-file"), pytest.param(_meminfo(None), id="no-available-line"), pytest.param("MemAvailable:   many kB\n", id="garbage"), pytest.param("MemAvailable:\n", id="empty")],
)
def test_without_the_machine_s_figure_the_free_memory_is_unknown_even_with_a_limit(tmp_path: Path, meminfo: str | None) -> None:
    assert _free(tmp_path, meminfo=meminfo, cgroup="0::/\n", files=_v2("", limit=2048 * MB, used=0)) is None


def test_held_memory_adds_each_process_s_own_share_and_skips_the_ones_gone(tmp_path: Path) -> None:
    proc = _write(
        tmp_path / "proc",
        {
            "11/smaps_rollup": "55d0-7ffc ---p 00000000 00:00 0    [rollup]\nRss:              204800 kB\nPss:               51200 kB\nPss_Dirty:         40000 kB\nPss_Anon:          30000 kB\n",
            "12/smaps_rollup": "55d0-7ffc ---p 00000000 00:00 0    [rollup]\nRss:              204800 kB\nPss:               10240 kB\n",
            "13/smaps_rollup": "nothing\n",
        },
    )
    assert memory_held_bytes((11, 12), proc=proc) == 60 * MB
    assert memory_held_bytes((11, 13, 14), proc=proc) == 50 * MB, "a process gone, or unreadable, counts nothing"
    assert memory_held_bytes((13, 14), proc=proc) is None, "nothing readable is not zero"
    assert memory_held_bytes((), proc=proc) is None


@pytest.mark.skipif(sys.platform != "linux", reason="reads this process's own /proc")
def test_the_real_files_of_this_process_are_read() -> None:
    free = memory_free_bytes()
    assert free is not None and free >= 0
    held = memory_held_bytes((os.getpid(),))
    assert held is not None and held > MB
