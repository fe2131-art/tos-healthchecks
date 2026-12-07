# Healthchecks for TOS 7 (TerraMaster App Center package)

A TOS 7 **Docker application package** for
[Healthchecks](https://healthchecks.io/) — an open-source cron job
monitoring service that listens for HTTP "pings" from cron jobs,
backup scripts and scheduled tasks, and alerts you when a check-in
does not arrive on schedule — for TerraMaster NAS devices running
TOS 7.0+.

Healthchecks is a dead-man's-switch monitor: each job pings a unique
URL when it runs, and the service raises the alarm when a ping is
late or missing. It ships with a web dashboard, a REST API and 25+
notification integrations, all in a single container with a SQLite
database — no external database is needed. Packaged from the official
Healthchecks Docker image (BSD-3-Clause license). There is no default
account: Sign up in the web UI emails you a login link, so it needs
working SMTP settings in the app configuration; without SMTP, create
the first account with `manage.py createsuperuser` inside the
container instead.

## Package contents

The submitted package (`healthchecks-fe2131art.tar.gz`, attached to
this repository's Releases) follows the TOS 7 Application Development
Guide, Chapter 9 (Docker Development) and contains exactly four files:

| File | Description |
|---|---|
| `config.ini` | Application metadata (JSON) |
| `healthchecks-fe2131art.lang` | Multilingual listing text (26 languages) |
| `healthchecks-fe2131art.svg` | Application icon (original artwork, drawn for this package) |
| `docker-compose.yml` | Container orchestration (Compose Spec 3.8) |

The package runs the **official upstream Docker image**
`healthchecks/healthchecks:v5.0.3` (multi-architecture: `linux/amd64` +
`linux/arm64`), pinned to a fixed version tag. The image runs as its
own system user `hc` by design and stores checks, users, projects and
ping history in the SQLite database at `/data/hc.sqlite`, mounted from
the app's data folder. The image ships its own healthcheck
(`./fetchstatus.py`, which GETs `/health`); `/health` answers 200
`OK` as soon as the server is up, before any login.

Web UI port: **18100** (host) → 8000 (container). The web UI, REST
API and ping endpoints all share this one port.

## Rebuilding

`build_packages.py` rebuilds the dual-architecture packages from
`src/healthchecks/` (same builder the upstream packaging used):

```sh
python3 build_packages.py [--publisher "Developer Name"]
```

The build is deterministic: rebuilding the same sources reproduces
the same sha256 for both archives.
