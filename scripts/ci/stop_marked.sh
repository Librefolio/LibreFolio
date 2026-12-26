#!/bin/sh
# Stop every process an earlier step of the job left running.
#
# usage: stop_marked.sh <mark>
#
# When a step runs out of its time the runner stops its shell, and what the shell had started can go on: the public demo
# of 26/12/2026 left its test server up, and the gallery found the port taken. A step that may end like that sets
# LF_CI_STEP=<mark> in its env: every process under it inherits it, also a server or a browser in a group of its own.
# This stops them all, by that mark alone, and names each. It warns when one survives, and does not fail the job for it.
# It looks at every process of the computer, so it runs only where the job has one to itself: on the CI.
set -u

mark="LF_CI_STEP=${1:?usage: stop_marked.sh <mark>}"
if [ "${GITHUB_ACTIONS:-}" != "true" ]; then
    echo "stop_marked.sh runs only in GitHub Actions: nothing was stopped." >&2
    exit 1
fi

# The marked processes, without this script and what it runs: it has no mark.
marked() {
    for environment in /proc/[0-9]*/environ; do
        if tr '\0' '\n' <"${environment}" 2>/dev/null | grep -qxF "${mark}"; then
            pid="${environment#/proc/}"
            echo "${pid%/environ}"
        fi
    done
}

# Again: a process may start another one while the first list is read.
for _ in 1 2 3; do
    left="$(marked)"
    [ -z "${left}" ] && break
    for pid in ${left}; do
        echo "Stopping ${pid}: $(tr '\0' ' ' <"/proc/${pid}/cmdline" 2>/dev/null | cut -c1-150)"
        kill -KILL "${pid}" 2>/dev/null
    done
    sleep 1
done

left="$(marked)"
if [ -n "${left}" ]; then
    echo "::warning title=Processes left by ${1}::still running: $(echo "${left}" | tr '\n' ' ')"
    exit 0
fi
echo "Nothing of ${1} is running."
exit 0
