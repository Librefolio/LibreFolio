---
name: devpy-docker
description: "Use this skill when the user needs to build Docker images, deploy with docker-compose, check container status, or manage Docker-based deployments of LibreFolio."
---

# Docker Operations

## Commands

```bash
./dev.py docker build                  # Build image (git-versioned tag)
./dev.py docker build --tag myimg:v1   # Custom tag
./dev.py docker build --no-cache       # Force full rebuild
./dev.py docker build --light          # Light variant: no docs images (tag *-light)
./dev.py docker rebuild                # Build + stop + restart (one command)
./dev.py docker up                     # Start containers (detached)
./dev.py docker up --no-detach         # Start in foreground
./dev.py docker down                   # Stop containers
./dev.py docker restart                # Restart containers (down + up -d)
./dev.py docker logs                   # View logs
./dev.py docker logs -f                # Follow logs
./dev.py docker status                 # Container status
./dev.py docker exec user list         # Run a dev.py command inside the container
```

## Image Tagging

Tags are auto-generated from git:
- On a tag: `librefolio:v1.2.3`
- After commits: `librefolio:v1.2.3-5-gabcdef`
- No tags: `librefolio:v0.0.0-gabcdef`
- Dirty on exact tag is **suppressed** (build artifacts cause false dirty)

The `latest` tag is always applied alongside the versioned tag.

## Image Variants

Two variants, selected by the Dockerfile build-arg `DOCS_VARIANT=full|light`:

- **full** (default) — complete image, documentation images included (docs work offline)
- **light** (`--light`) — documentation text pages only; the docs images (gallery
  screenshots, hundreds of MB) are pruned in an intermediate build stage and load
  on demand from the online docs site → viewing them requires internet

Tags get a `-light` suffix (`librefolio:latest-light`, `librefolio:v1.2.3-light`).
To run the light image via compose, set `LIBREFOLIO_IMAGE=librefolio:latest-light`
in `.env` (compose defaults to `librefolio:latest`).

## Pre-Build Steps

`docker build` automatically ensures:
1. Frontend build is up-to-date
2. MkDocs build is up-to-date
3. JS library cache is refreshed
4. `requirements.txt` is generated from `Pipfile.lock`

## Docker Compose

`docker-compose.yml` uses the `librefolio:latest` image. Requires `.env` file (copy from `.env.example`).

## Dockerfile Architecture

Single-image runtime: Python 3.13-slim with pre-built frontend and docs copied in. No Node.js in the image — frontend is built on host.

```text
Dockerfile flow:
  python:3.13-slim → pip install requirements.txt
  → avatars-webp (default avatars PNG → WebP q85) + backend-src (backend/ without the PNGs)
  → COPY backend/ (from backend-src), the WebP avatars, scripts/, dev.py
  → COPY frontend/build/, mkdocs_src/site/
  → uvicorn backend.app.main:app
```

