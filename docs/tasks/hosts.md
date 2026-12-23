# Hosts: primary, standby, and what a failover actually takes

Status: verified 2026-12-23 against both hosts with `dronefly-bots/bin/check_standby`
(which reproduces every claim here, read-only, in about a minute).

The bots are pull-based (Discord gateway), so there is no DNS or load balancer to
flip: a failover means restoring data and starting services somewhere else. The
standby is a *cold* one - it receives tarballs and nothing else - which is why it
drifts without anyone noticing.

| | primary | standby |
|---|---|---|
| host | `bgpc` (Halifax) | `atutuwej.wrweo.ca` |
| role | runs Dronefly, Dumbo, Polistes, SeedWasp | receives `redbot-setup backup` tarballs |
| OS | Debian 13 trixie | Debian 13 trixie, 218 GiB free |
| code | `/home/redbot/dronefly-monorepo` + 7 sibling checkouts (see below) | **legacy single repo** `/home/redbot/dronefly-devel` |
| python | pyenv 3.11.10 -> `dronefly-monorepo/.venv` (uv) | `dronefly-devel/.venv` (3.11.4) **and** pyenv `red-3.5` (3.11.10) |
| Red | 3.5.26 (PyPI), aiohttp 3.9.5, filelock 4.3.2 | 3.5.24 in *both* envs, aiohttp 3.9.5, filelock 3.32.7 |
| dronefly | 0.6.dev4 editable | 0.5.3 / 0.2.3 / 0.2.0 from PyPI |
| service | `red@.service` enabled; `uv run --directory .../dronefly-monorepo python -O -m redbot %I` | `red@.service` **disabled**; ExecStart -> pyenv `red-3.5/bin/python`; plus a stale 2022 *user* unit on `python3.9` |
| instances running | all four | none |
| instance data | `~/.local/share/<Bot>` (Red JSON) | same paths, restored 2026-05-11 |
| backups | `~/backups/redbot` -> `hope.edennet` (port 2202) + `atutuwej`, 04:00 daily | 3,272 tarballs mirrored in |

Primary checkouts and what they are actually on (2026-12-23):

| repo | branch | HEAD |
|---|---|---|
| `dronefly-monorepo` | `main` | `c313490` |
| `dronefly` | `red-3.5.26` | `fb07d0f` |
| `dronefly-core` | `feature/core-writable-workspace` | `fd9cbe5` |
| `dronefly-discord` | `main` | `caa8b62` |
| `dronefly-cli` | `main` | `75b9dd9` |
| `dronefly-miner` | `main` | `023f763` |
| `Red-DiscordBot` | `3.5.8-fixes` | `8e118733` (2024-04-01) |
| `dronefly-bots` | `main` | `be714fb` |

Note the mix: production is *not* on the fork yet (the venv resolves Red from PyPI
3.5.26 while the checkout sits on a 2024 branch), and `dronefly-core` is on a feature
branch. The standby has to mirror what production runs, not an idealised branch.

## What a failover would take today

`check_standby` on 2026-12-23: **11 passed, 28 failed** (39 checks), after the backup
repair described below. The instance data directories, `taxa.db`, free space, the tarball
mirror (current as of 2026-12-23) and the unit file's presence are in place. Missing:

1. **Every repo.** The standby has no `dronefly-monorepo` and none of its siblings, so
   there is no code to run - only the legacy `dronefly-devel` checkout (0.5.3 era).
2. **The environment.** No `dronefly-monorepo/.venv`; the two environments that do
   exist are on Red 3.5.24 with the 0.5.x/0.2.x cog libraries.
3. **A working unit.** `red@.service` is disabled, and its ExecStart points at the
   pyenv environment instead of `uv run --directory .../dronefly-monorepo`. The stale
   user unit (2022, `python3.9`) and `~/.config/systemd/user/red.env` should be removed
   so they cannot shadow the real one.
4. **Secrets.** `/etc/systemd/system/red.env` is the token/credential file the unit
   reads. Confirm it is present and current on the standby (it is root-owned and
   readable only by root, so this check needs `sudo`).

## The backup path bug (2026-12-21 .. 2026-12-23) - repaired

Found while auditing the standby's tarball age. `bin/backup_redbot` passed a *relative*
destination to `redbot-setup`, but `uv run --directory <dir>` changes directory to the
monorepo first. So since the monorepo-based script was installed on 2026-12-20:

- tarballs were written to `/home/redbot/dronefly-monorepo/backups/redbot`
  (4 bots x 2026-12-20..23 = 16 files, ~16 MiB and growing);
- the following `rsync` ran with cwd `$HOME` and re-published
  `/home/redbot/backups/redbot`, which had been frozen at 2026-12-20 ever since;
- both mirrors therefore held 2026-12-20 data, and cron exited 0 the whole time.

**Repaired 2026-12-23**, as `redbot` on `bgpc`: the 16 misfiled tarballs were adopted into
`~/backups/redbot`, the monorepo `backups/` directory removed, the fixed script installed
over `~/bin/backup_redbot` (sha256 `39e4500…`), and a run published a coherent set - 3,292
tarballs on the primary and the same count on the standby, newest per bot
`2026-12-23T13-38`. `check_standby` went from 7 to 11 passing checks; its four backup checks
are the ones that flipped.

The script now refuses to publish a stale mirror: if no tarball is newer than an hour it
skips both rsyncs and exits non-zero. Exit codes alone did not catch this incident - every
step succeeded while rsync mirrored old data - so the freshness assertion is the guard that
would have.

`check_standby` should pass for repos, env, service and data before a failover can be trusted;
the ordering that gets it there - and the merge and cutover that follow - is
`cutover-0.7.md`.

**Follow-up, done 2026-12-23.** `~/dronefly-bots` on `bgpc` still held the *buggy* script
(it had been stale at `be714fb` since before the uv-launch change), so copying from that
checkout would have silently reverted the fix. `dronefly-bots` was pushed, the checkout
fast-forwarded to `43e00e7`, and `~/bin/backup_redbot` + `~/bin/restore_redbot` are now
symlinks into `~/dronefly-bots/bin/`, matching the existing `~/bin/dronefly-miner.sh`. The
old file is kept as `~/bin/backup_redbot.pre-symlink` for a rollback.

That makes `git pull` in the checkout the *only* deployment step for these scripts - which
is the property that was missing when the installed copy drifted ahead of the repo. Keep it
that way: do not copy scripts into `~/bin` by hand again.


## Making the standby ready (the manual steps, in order)

Run as `redbot` on `atutuwej`, from the same refs the primary is on. This is the
"align it once" pass; the section after it is how to keep it aligned.

1. **Clone the monorepo and its siblings** into `/home/redbot`, on the *same branches
   and commits* as the primary (`git clone` then `git checkout <sha>`), plus
   `dronefly-bots`. At minimum: `dronefly-monorepo`, `dronefly`, `dronefly-core`,
   `dronefly-discord`, `dronefly-cli`, `dronefly-miner`, `Red-DiscordBot`,
   `dronefly-bots`. When production moves to the fork, this must include the fork
   checkout on `dronefly/3.5`, because the bot's pyproject resolves Red from it by path.
2. **Materialise the environment**: `uv sync --locked` in `dronefly-monorepo`. The
   pyenv 3.11.10 interpreter is already present; `.python-version` in the monorepo pins
   what uv will look for.
3. **Install the unit** so the standby's service is the primary's service: copy
   `/etc/systemd/system/red@.service` (ExecStart must be
   `uv run --directory /home/redbot/dronefly-monorepo ...`), copy
   `/etc/systemd/system/red.env`, then `systemctl daemon-reload` and
   `systemctl enable red@.service` (enable only - do not start).
4. **Retire the old paths**: disable/mask the user-level unit in
   `~/.config/systemd/user/`, remove `python3.9` from `~/.local/bin` if nothing uses
   it, and drop the `red-3.5` pyenv environment once nothing references it. Leaving
   three competing interpreters on the box is how the wrong one gets started in a panic.
5. **Restore practice data**: run `bin/restore_redbot` (or untar the newest tarball per
   bot into `~/.local/share/<bot>`) so the instance dirs exist with current schema and
   `instance.json`, then confirm `bin/check_standby` reports no repo/env/service/data
   failures.
6. **Rebuild the miner DB** if `~/.local/share/dronefly-miner/taxa.db` is missing or
   older than the release notes allow: `uv run dronefly-miner build` (long, ~800 MiB
   download). Today's copy is from 2026-11-20 and fine for a failover warm-up.
7. **Rehearse**: stop one bot on the primary, start it on the standby, check a command,
   then reverse. A standby that has never run a bot is a plan, not a capability.

## Keeping it ready instead of assuming

- **`bin/check_standby`** (this repo) compares the standby with the host you run it
  from: repo origins/branches/HEADs, venv Python and the six packages production
  resolves, the unit's enabled state and ExecStart, instance dirs, newest tarball age,
  free space. It exits non-zero, so it can gate a release or run from cron.
  Run it weekly, after any deployment that changes refs, and as pre-flight in the
  release pass.
- **Nightly code refresh on the standby** (not yet automated): `git fetch` +
  `git checkout <primary sha>` per repo, then `uv sync --locked`. Safe precisely
  because the standby runs nothing. Without it, "ready" decays the moment production
  is redeployed.
- **The failover runbook** is `dronefly-bots/checklists/failover.toml`, walked with
  `bin/run_checklist`. Its pre-flight runs `check_standby`, so the runbook starts by
  proving the target is worth failing over to.

## Decisions this doc assumes

- The standby tracks production's **actual** refs, including `dronefly-core` on a
  feature branch, rather than some cleaner branch - a failover has to reproduce what
  was running.
- The standby stays **cold** (services enabled, never started) rather than warm. Two
  live copies of the same bot token fight over the gateway session; a warm standby
  would need a token swap, which is a bigger change than the restore itself.
- Restore point is the **newest daily tarball**, i.e. up to 24h of settings data can be
  lost in a failover. The workspace DB (once 0.7 ships) lives inside the instance dir,
  so it rides along in the same tarball - after 0.7, a standby running pre-0.7 code
  cannot read a restored database, which is the strongest argument for keeping the
  standby's code current.
- **A tarball contains no cog code.** `create_backup` excludes `CogManager/cogs/` and
  `RepoManager/repos/` and records only each repo's `{url, name, branch}`; reinstalling is
  `redbot-setup restore`'s job (Red 3.5.25+, so production has it). `bin/restore_redbot`
  only untars, so a host without the cogs would come up with none - and this standby,
  with its 2026-05 copies, would come up on stale ones without saying so. Moving the
  runbook to `redbot-setup restore --no-prompt` is recorded in `backlog.md`.
