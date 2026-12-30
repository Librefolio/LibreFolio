# 🎬 The Public Demo

The public demo is the app itself on recorded answers: a static site, with no server behind it. Two jobs of
`release.yml` record it and publish it, beside `release-pipeline`. It opens at
<https://librefolio.github.io/LibreFolio/demo/>, inside the site of the guide.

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

It waits for the other two jobs, and runs on a stable release only. It downloads `public-demo` and publishes it with
`scripts/pages_site.py`.

- **`DEMO_CLOUD_URL`**, a repository variable, optional: the `https://` address of «Cloud». Empty, the address online stays.
- **Of the two jobs of the demo, only this one may write** the repository. It installs no package.

### 🌿 One branch, two parts {: #one-branch }

The guide and the demo share `gh-pages`. Each command replaces its own part and keeps the other as it is online:

| Command of `dev.py` | Replaces | Keeps |
|---------------------|----------|-------|
| `mkdocs deploy` | The guide, at the root of the site | The demo, in `demo/` |
| `mkdocs demo-publish` | The demo, in `demo/` | The guide, and the «Cloud» address |
| `mkdocs demo-publish --links-only` | The «Cloud» address, one file | Everything else |

- **Every publication leaves the branch as one commit** with no parent.
- **Two publications at once**: the later push is refused, and it starts over from what is online, three times at most.

### 🚫 What the demo's publication refuses

Nothing online changes when:

- the demo's site is not whole, or parts of the recording are missing;
- it was recorded by another version than the images';
- the «Cloud» address is not `https://`;
- the branch has no guide yet: publish the guide first;
- guide and demo together would weigh more than 1,000 MB, what GitHub Pages takes. Above 900 MB it warns.

---

## 🔗 The «Cloud» link, by hand {: #cloud-link }

One address, in the demo's `demo/links.json`, turns on two things: the button in the demo's bar, which opens it, and the
box at the top of the guide's installation page, which has a link of its own.

Run in a host terminal at the project root, with push access to the repository. It records and builds nothing, and the
demo must already be online.

```bash
./dev.py mkdocs demo-publish --links-only --cloud https://example.com
```

Only `--no-cloud` turns both off:

```bash
./dev.py mkdocs demo-publish --links-only --no-cloud
```

A new demo published with neither option keeps the address online, and prints it. When there is none to keep, or it cannot
be read, the demo goes out without one and a warning says so.

!!! warning "`DEMO_CLOUD_URL` wins at the next stable release"

    When the variable has an address, the release puts it in the place of the one online. After a change by hand, give the
    variable the same address, or empty it.

---

## 🔁 When something is red

- **The recording**: **Re-run failed jobs** records it again, then publishes it. `release-pipeline` is not repeated.
- **The publishing alone**: run that job again. Or publish from a computer: check out the release's tag, put the content
  of the `public-demo` artifact, kept 7 days, in `frontend/demo-site/`, then run, in a host terminal at the project root:

```bash
./dev.py mkdocs demo-publish   # keeps the «Cloud» address online; --cloud https://example.com gives another
```

---

## 🔗 Related

- 🚀 **[Release & CI/CD Pipeline](index.md)** — the three jobs and their triggers
- 🧰 **[Runner, Caches and Setup](setup.md)** — the installation the two building jobs share
