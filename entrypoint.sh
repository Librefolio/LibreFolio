#!/bin/sh
# =============================================================================
# LibreFolio — Docker Entrypoint
# =============================================================================
# WHY THIS EXISTS:
# Docker daemon creates bind-mount directories as root when they don't exist
# on the host. The 'user:' directive in compose only affects the process inside
# the container, NOT host directory creation. So we must:
#   1. Start as root (default Docker behavior)
#   2. Fix ownership of the data directory
#   3. With the idle suspension of Fly.io on, hand its API socket to that user
#   4. Drop to non-root user via gosu (PID 1 replacement)
#
# This is the same pattern used by postgres, mysql, redis official images.
# =============================================================================

set -e

DATA_DIR="${LIBREFOLIO_DATA_DIR:-/app/backend/data/prod-docker}"
# Numeric ids, not names: the build's UID/GID can collide with existing
# base-image groups, so a named user/group is not guaranteed to exist.
TARGET_IDS="${LIBREFOLIO_UID:-1000}:${LIBREFOLIO_GID:-1000}"

# Shutdown budget (LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS: 8 s by default, 0 = no
# limit, otherwise 2-600): uvicorn may spend 3/8 of it draining the requests in
# flight, the server the rest (backend/app/config/sleep_wake.py makes the same
# sum). A value set by hand in UVICORN_TIMEOUT_GRACEFUL_SHUTDOWN wins; one the
# server cannot use counts as the default, and the server logs it. Values are
# trimmed of spaces at both ends, as the server does.
trim() { printf '%s' "$1" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//'; }
if [ -z "$(trim "${UVICORN_TIMEOUT_GRACEFUL_SHUTDOWN:-}")" ]; then
    shutdown_budget=$(trim "${LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS:-}")
    case "$shutdown_budget" in
        "" | *[!0-9]*) shutdown_budget=8 ;;
    esac
    while [ "${shutdown_budget#0}" != "$shutdown_budget" ]; do
        shutdown_budget="${shutdown_budget#0}"
    done
    case "$shutdown_budget" in
        "") shutdown_budget=0 ;;
        ????*) shutdown_budget=8 ;;
    esac
    if [ "$shutdown_budget" -ne 0 ] && { [ "$shutdown_budget" -lt 2 ] || [ "$shutdown_budget" -gt 600 ]; }; then
        shutdown_budget=8
    fi
    if [ "$shutdown_budget" -gt 0 ]; then
        shutdown_drain=$((shutdown_budget * 3 / 8))
        [ "$shutdown_drain" -ge 1 ] || shutdown_drain=1
        export UVICORN_TIMEOUT_GRACEFUL_SHUTDOWN="$shutdown_drain"
    fi
fi

# LIBREFOLIO_IDLE_SUSPEND_MODE=fly: the app asks Fly.io to suspend the machine
# on this Unix socket, and connecting to it takes write permission. Fly creates
# it root:root 0755 at every boot, so only root can give it, before the drop.
# Only the owner changes: group and permissions stay, and nobody else gets in.
# Only a real socket is given, never a link (-h does not follow one either).
# Nothing here may stop the boot: what goes wrong is one line on stderr. The
# socket is waited for, 5 s at most: once root is gone it cannot be given.
FLY_API_SOCKET="/.fly/api"
give_fly_socket() {
    waited=0
    while [ ! -e "$FLY_API_SOCKET" ] && [ ! -L "$FLY_API_SOCKET" ] && [ "$waited" -lt 5 ]; do
        sleep 1
        waited=$((waited + 1))
    done
    if [ ! -e "$FLY_API_SOCKET" ] && [ ! -L "$FLY_API_SOCKET" ]; then
        echo "entrypoint.sh: idle suspension: no $FLY_API_SOCKET after $waited s, this machine cannot suspend itself" >&2
    elif [ -L "$FLY_API_SOCKET" ] || [ ! -S "$FLY_API_SOCKET" ]; then
        echo "entrypoint.sh: idle suspension: $FLY_API_SOCKET is not a socket, left as it is" >&2
    elif ! chown -h "${TARGET_IDS%%:*}" "$FLY_API_SOCKET"; then
        echo "entrypoint.sh: idle suspension: $FLY_API_SOCKET could not be given to user ${TARGET_IDS%%:*}, this machine cannot suspend itself" >&2
    fi
}

# If running as root, fix permissions and drop privileges
if [ "$(id -u)" = "0" ]; then
    # Ensure data dir exists and is owned by target user
    mkdir -p "$DATA_DIR"
    chown -R "$TARGET_IDS" "$DATA_DIR"
    # Same reading of the mode as backend/app/config/sleep_wake.py: any case, trimmed
    case "$(trim "${LIBREFOLIO_IDLE_SUSPEND_MODE:-}")" in
        [Ff][Ll][Yy]) give_fly_socket || true ;;
    esac
    # Drop to non-root and re-exec
    exec gosu "$TARGET_IDS" "$@"
fi

# Already running as non-root (e.g. user: directive in compose) — just exec
exec "$@"

