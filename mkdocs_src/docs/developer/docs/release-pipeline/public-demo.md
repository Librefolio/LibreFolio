# 🎬 The Public Demo

The public demo is the app itself on recorded answers: a static site, with no server behind it. Two jobs of
`release.yml` record it and publish it, beside `release-pipeline`.

```mermaid
flowchart LR
    T([Trigger]) --> R["release-pipeline: images and guide"]
    T --> D["public-demo: record, make the site, visit it"]
    R --> S{"Stable release, both green?"}
    D --> S
    S -->|yes| P["publish-demo"]
    S -->|no| O["Nothing is published"]
```

**Why jobs of its own.** A job may last six hours, and the gallery and the demo do not fit in one. Apart, a broken demo
stops neither the images nor the guide: it is not published, and the one online stays.

---

## 🎥 Recording: `public-demo`

1. **Is there time today?** `scripts/demo_day.py`, on every ref but `dev`, right after the checkout.
2. **The installation**, with the [shared action](setup.md#shared-setup).
3. **The builds of the test server**: `dev.py server --test --build-only`. They come first because the recording reads the
   API description they write.
4. **The recording**: `dev.py mkdocs demo all --workers 4`. It records every part from the test server, makes the site in
   `frontend/demo-site/` and visits it with no backend.
5. **The artifacts**: the site in `public-demo` (7 days) and, after a red part, its reports in `public-demo-failures`
   (3 days).

| | Nightly (`dev`) | Prerelease, manual run | Stable release |
|---|---|---|---|
| Recorded | the euro alone (`--currency EUR`) | every currency (`--strict`) | every currency (`--strict`) |
| A red part | a warning in the job summary | the job is red | the job is red |
| Published | no | no | yes |

**A recording is of one day.** Its parts must share the date of the test database, so they cannot cross midnight UTC.
The limits are in `scripts/demo_day.py`:

| Limit | Minutes |
|-------|---------|
| Every currency | 130 |
| The euro alone | 85 |
| The recording and the wait for midnight before it | 160 |
| The whole step, with the site and its visit | 190 |

- **Near midnight, the job waits for it**, when the wait and the recording fit together in 160 minutes.
- **Too far to wait**, the job stops. On every ref but `dev` it stops before the installation, and says from what time to
  run it again.
- **A recording over its limit ends by itself.** The site is made with the good parts, and the others are listed as
  missing.

---

## 📤 Publishing: `publish-demo`

It waits for the other two jobs, and runs on a stable release only. It downloads `public-demo` and pushes it as one commit
to the demo's own repository, with `frontend/scripts/demo/publish.mjs`.

| Setting of the repository | What it is |
|---------------------------|------------|
| `DEMO_REPOSITORY`, variable | The demo's repository, as `owner/name` |
| `DEMO_DEPLOY_KEY`, secret | A deploy key of that repository, with write access |
| `DEMO_CLOUD_URL`, variable | Optional: the `https://` address of the «Cloud» link |

- **Without the repository or the key**, the job writes a notice, publishes nothing and stays green.
- **It is the only job that sees the key**, in its last step, and it installs no package.
- **It refuses** a site with missing parts, or recorded by another version than the images'.

---

## 🔁 When something is red

- **The recording**: **Re-run failed jobs** records it again, then publishes it. `release-pipeline` is not repeated.
- **The publishing alone**: run that job again. Or publish from a computer: check out the release's tag, put the content
  of the `public-demo` artifact, kept 7 days, in `frontend/demo-site/`, then run, in a host terminal at the project root:

```bash
./dev.py mkdocs demo-publish --to git@github.com:owner/name.git --cloud https://example.com   # --cloud: only with a «Cloud» link
```

---

## 🔗 Related

- 🚀 **[Release & CI/CD Pipeline](index.md)** — the three jobs and their triggers
- 🧰 **[Runner, Caches and Setup](setup.md)** — the installation the two building jobs share
