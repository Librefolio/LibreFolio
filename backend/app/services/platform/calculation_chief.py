"""The chief of a shared calculation: one process that has the libraries loaded, and forks helpers for a single job.

```
server ── job ──> chief ── forks ──> helper, helper, …
                    │  the places of the tasks wait in a pipe: a free helper takes the next one
                    <── place + answer ── each helper's own pipe
server <── answers, in the order of the tasks
```

What a task computes is the caller's: a function that takes bytes and gives bytes, named by its path. Rules of this
process, and why:

- **It never opens a thread.** A fork copies one thread only: a lock another one held would stay closed for ever. So one
  loop waits for the helpers' answers, the server's end and the next look at the memory; and with a second thread of the
  operating system, whoever opened it, the chief works alone.
- **It never waits for one helper.** An answer is read a part at a time: a helper that stops half way through its own holds
  nobody.
- **A task that fails, or whose helper dies, has no answer here** (None). The server computes it again itself, and there
  the error keeps its class. A task never says «failed» in its answer for want of memory, files or threads: that is true
  of this process, not of the data (``utils/runtime/process_errors.py``).
- **It writes no log.** The lines of a task travel with its answer, and the server writes them in its own file, for the
  request that asked. A task without an answer leaves its lines here: the server writes them anew.
- **Over the memory ceiling it hands out nothing more:** each helper ends the task it holds, and the chief does the rest
  alone. The same when somebody else takes the memory, and less than half of the reserve is left free.
- **When its time is up** it hands out nothing more either: each helper ends the task it holds, and the rest has no answer.
  A helper that does not end it soon is ended, so that the answers of the others go back.
- **If the memory ends all the same**, the system ends a helper first, then the chief, and the server last.
- **No helper outlives the server.** While the server lives, it ends them with the chief, as one process group; when it is
  gone, the chief does. A helper whose chief was killed cannot deliver its next answer, so it leaves.

The module stays light: it is loaded before the numeric libraries are told to use one thread (``worker_process``).
"""

from __future__ import annotations

import contextlib
import gc
import os
import pickle
import signal
import stat
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from multiprocessing import Pipe
from multiprocessing.connection import Connection, wait
from typing import NoReturn

from backend.app.logging_config import ChildLine, HeldLines, configure_child_logging, get_logger
from backend.app.services.platform.memory_cleanup import clean_less_often
from backend.app.services.platform.memory_limits import memory_free_bytes, memory_held_bytes
from backend.app.services.platform.worker_process import MessageReader, end_before_the_others, resolve_handler, server_gone_signal, write_message
from backend.app.utils.runtime.process_errors import process_errors_leave

logger = get_logger(__name__)

Calculation = Callable[[bytes], bytes]

#: A task's place travels as one byte, which no two helpers can read by halves: more tasks go in more rounds.
ROUND_TASKS = 255
#: How often the chief looks at the memory: what it and its helpers hold, and what is left free.
_MEMORY_LOOK_SECONDS = 0.5
#: A helper's number for the system's choice, the highest there is: above its chief's (``worker_process``).
_HELPER_SCORE = 1000
_FAILED, _DONE = b"\x00", b"\x01"

#: What this process has to say, until the job's result takes it to the server.
_held = HeldLines()


@dataclass(frozen=True, slots=True)
class CalculationJob:
    """What the server asks: every limit comes from there, the chief only holds to it."""

    function_path: str
    tasks: list[bytes]
    #: At most: fewer when the memory does not hold them.
    helpers: int
    reserve_bytes: int
    helper_bytes: int
    ceiling_bytes: int
    #: On ``time.monotonic()``, one clock for every process of the machine: from this moment no task is begun.
    hand_back_at: float
    #: And from this one no helper is waited for.
    let_go_at: float
    #: The server's: the lines under it are not kept.
    log_level: int

    def time_is_up(self) -> bool:
        return time.monotonic() >= self.hand_back_at


@dataclass(frozen=True, slots=True)
class CalculationResult:
    #: One per task, in order; None where the server must compute it.
    answers: list[bytes | None]
    #: The most helpers a round had; 0 when the chief worked alone.
    helpers: int
    #: The most memory seen in use by the chief and its helpers; None when nobody looked, or it cannot be read.
    held_bytes: int | None
    #: The chief stopped handing out tasks because of the ceiling.
    over_ceiling: bool
    #: Or because too little was left free.
    memory_short: bool
    #: The time was up before the last task: those left are the server's.
    out_of_time: bool
    #: The classes of the errors that left a task without an answer.
    errors: list[str]
    #: For the server's log: the chief's own, then those of each answer, in the order of the tasks.
    lines: list[ChildLine]


@dataclass(frozen=True, slots=True)
class _Answer:
    data: bytes
    lines: list[ChildLine]


@dataclass(slots=True)
class _Done:
    """What a job has so far."""

    answers: list[_Answer | None]
    errors: set[str] = field(default_factory=set)


def compute(function: Calculation, task: bytes) -> bytes:
    answer = function(task)
    if not isinstance(answer, bytes):
        raise TypeError(f"a calculation answers bytes, not {type(answer).__name__}")
    return answer


def _compute_apart(function: Calculation, task: bytes) -> _Answer:
    with process_errors_leave(), _held.apart() as lines:
        return _Answer(compute(function, task), lines)


def helpers_that_fit(wanted: int, free_bytes: int, *, helper_bytes: int) -> int:
    """How many helpers to fork: 0 when only one fits, which would do what the chief does alone, and hold more memory."""
    fit = min(wanted, max(0, free_bytes) // helper_bytes)
    return fit if fit >= 2 else 0


def lead(job: CalculationJob) -> CalculationResult:
    """The chief's work for one job (``SpawnWorkerPool`` calls it in the chief's process)."""
    configure_child_logging(_held, job.log_level)
    _held.lines = []  # those of a job that failed belong to another request
    clean_less_often()  # and no more: _Round sets the objects apart by itself, for as long as its helpers live
    function = resolve_handler(job.function_path)
    done = _Done([None] * len(job.tasks))
    most_helpers, held, over_ceiling = 0, None, False
    memory_short = False
    for start in range(0, len(job.tasks), ROUND_TASKS):
        if job.time_is_up():
            break
        places = range(start, min(start + ROUND_TASKS, len(job.tasks)))
        helpers = 0 if over_ceiling else _helpers_now(job, len(places))
        if helpers:
            crew = _Round(function, job, places, done)
            crew.run(helpers)
            most_helpers = max(most_helpers, crew.helpers)
            held = max((share for share in (held, crew.held_bytes) if share is not None), default=None)
            over_ceiling = crew.over_ceiling
            memory_short = memory_short or crew.memory_short
            places = crew.left
        _work_alone(function, job, places, done)
    return CalculationResult(
        answers=[answer and answer.data for answer in done.answers],
        helpers=most_helpers,
        held_bytes=held,
        over_ceiling=over_ceiling,
        memory_short=memory_short,
        out_of_time=None in done.answers and job.time_is_up(),
        errors=sorted(done.errors),
        lines=_held.lines + [line for answer in done.answers if answer for line in answer.lines],
    )


def _threads() -> int:
    """The threads the operating system sees: a library may open one Python does not know of."""
    return len(os.listdir("/proc/self/task"))


def _helpers_now(job: CalculationJob, tasks: int) -> int:
    wanted = min(job.helpers, tasks)
    if wanted < 2:
        return 0
    if (threads := _threads()) > 1:
        # Right answers, slowly, for ever: said aloud, or nobody would look for the library that opened it
        logger.warning("Calculation not shared out: its process has more than one thread", threads=threads, tasks=tasks)
        return 0
    if memory_held_bytes((os.getpid(),)) is None:
        logger.warning("Calculation not shared out: the memory it holds cannot be measured, so nothing would stop its helpers", tasks=tasks)
        return 0
    free = memory_free_bytes()
    return 0 if free is None else helpers_that_fit(wanted, free - job.reserve_bytes, helper_bytes=job.helper_bytes)


def _work_alone(function: Calculation, job: CalculationJob, places: range | list[int], done: _Done) -> None:
    gone = server_gone_signal()
    for place in places:
        if wait([gone], 0):
            os._exit(1)
        if job.time_is_up():
            return
        try:
            done.answers[place] = _compute_apart(function, job.tasks[place])
        except Exception as error:
            done.errors.add(type(error).__name__)


class _Round:
    """At most ``ROUND_TASKS`` tasks shared out among helpers forked for them."""

    def __init__(self, function: Calculation, job: CalculationJob, places: range, done: _Done) -> None:
        self._function = function
        self._job = job
        self._places = places
        self._done = done
        self._crew: dict[Connection, int] = {}
        self._readers: dict[Connection, MessageReader] = {}
        self._look_at = 0.0
        self.helpers = 0
        self.held_bytes: int | None = None
        self.over_ceiling = False
        self.memory_short = False
        #: The places nobody was given: the chief's own work, if there is time.
        self.left: list[int] = []

    def run(self, helpers: int) -> None:
        turns, give = os.pipe()
        # All the turns at once, then no writer: whoever finds the pipe empty has finished
        os.write(give, bytes(range(len(self._places))))
        os.close(give)
        gc.freeze()  # the collector would write on objects the helpers share, and each would get a copy of its own
        try:
            for _ in range(helpers):
                if not self._add_helper(turns):
                    break
            self.helpers = len(self._crew)
            self._gather(turns)
            self._take_back(turns)  # nothing, unless every helper died or none could be forked
        finally:
            gc.unfreeze()
            os.close(turns)

    def _add_helper(self, turns: int) -> bool:
        receiver, sender = Pipe(duplex=False)
        try:
            pid = os.fork()
        except OSError:  # no more processes allowed: the ones there are will do
            receiver.close()
            sender.close()
            return False
        if pid == 0:
            self._help(turns, sender)
        sender.close()
        self._crew[receiver] = pid
        self._readers[receiver] = MessageReader(receiver)
        return True

    def _help(self, turns: int, sender: Connection) -> NoReturn:
        """A helper's whole life. Nothing of the chief's may run in it, so it always ends here."""
        try:
            end_before_the_others(_HELPER_SCORE)
            _let_go_of_the_pipes(keep={turns, sender.fileno()})
            while turn := os.read(turns, 1):
                try:
                    answer = _DONE, pickle.dumps(_compute_apart(self._function, self._job.tasks[self._places[turn[0]]]), pickle.HIGHEST_PROTOCOL)
                except Exception as error:
                    answer = _FAILED, type(error).__name__.encode()
                write_message(sender, turn, *answer)
        finally:
            os._exit(0)

    def _gather(self, turns: int) -> None:
        gone = server_gone_signal()
        in_time = True
        while self._crew:
            ready = wait([*self._crew, gone], _MEMORY_LOOK_SECONDS)
            if gone in ready:
                for pid in self._crew.values():
                    os.kill(pid, signal.SIGKILL)
                os._exit(1)
            for receiver in ready:
                self._receive(receiver)
            if in_time and self._job.time_is_up():
                in_time = False
                self._take_back(turns)
            if time.monotonic() >= self._job.let_go_at:
                for pid in self._crew.values():
                    os.kill(pid, signal.SIGKILL)
            if in_time and not (self.over_ceiling or self.memory_short) and time.monotonic() >= self._look_at:
                self._look_at = time.monotonic() + _MEMORY_LOOK_SECONDS
                self._look_at_the_memory(turns)

    def _receive(self, receiver: Connection) -> None:
        try:
            message = self._readers[receiver].read_part()
        except (EOFError, OSError):  # it has finished, or it died: the task it held stays without an answer
            pid = self._crew.pop(receiver)
            del self._readers[receiver]
            receiver.close()
            os.waitpid(pid, 0)
            return
        if message is None:
            return
        place, body = self._places[message[0]], memoryview(message)[2:]
        if message[1:2] == _DONE:
            self._done.answers[place] = pickle.loads(body)
        else:
            self._done.errors.add(str(body, "utf-8"))

    def _look_at_the_memory(self, turns: int) -> None:
        held = memory_held_bytes((os.getpid(), *self._crew.values()))
        if held is not None:
            self.held_bytes = max(held, self.held_bytes or 0)
            self.over_ceiling = held > self._job.ceiling_bytes
        free = memory_free_bytes()
        self.memory_short = free is not None and free < self._job.reserve_bytes // 2
        if self.over_ceiling or self.memory_short:
            self._take_back(turns)

    def _take_back(self, turns: int) -> None:
        """Empty the pipe of the turns: no helper finds another one, and what is left is the chief's."""
        while taken := os.read(turns, ROUND_TASKS):
            self.left += (self._places[turn] for turn in taken)


def _let_go_of_the_pipes(*, keep: set[int]) -> None:
    """Put nothing in place of every pipe a helper was born with, but its own two.

    An open copy would hide from the server that the chief is gone, and from a helper that nobody reads its answers. The
    numbers stay taken: an object of the chief's that still closes one, later, closes nothing of the helper's.
    """
    nothing = os.open(os.devnull, os.O_RDWR)
    for name in os.listdir("/proc/self/fd"):
        number = int(name)
        if number <= 2 or number in keep:
            continue
        with contextlib.suppress(OSError):  # the folder's own number, already closed
            mode = os.fstat(number).st_mode
            if stat.S_ISFIFO(mode) or stat.S_ISSOCK(mode):
                os.dup2(nothing, number, inheritable=False)
