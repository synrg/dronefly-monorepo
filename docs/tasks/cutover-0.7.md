# Cutover plan: 0.7 (workspace DB) onto the production bots

Status: **planned, nothing merged or deployed yet.** Written 2026-12-23 to survive an
interruption; every claim below was verified that day. Related:
`core-writable-workspace.md` (what the release is), `hosts.md` (primary/standby state),
`backlog.md` (what is deliberately out of scope).

## Work windows

| window | kind of work | sections |
|---|---|---|
| Wed 2026-12-23 10:00-14:00 | day job, no work here | - |
| Wed afternoon, before fatigue | **mundane only**: unblock, then walk checklists on Apis/CuckooBee | 1, 2 |
| Thu 2026-12-24 (Christmas Eve, full day) | thinking-heavy: review, merge, tag, standby, cutover | 3-8 |

If the Thursday window collapses, the safe stopping points are marked **STOP**. Everything
before a STOP leaves production untouched.

## Verified state, 2026-12-23 (re-verify before merging)

| repo | branch | HEAD | origin/main | ahead | suite |
|---|---|---|---|---|---|
| dronefly-core | feature/core-writable-workspace | `70ed70c` | 0.5.4.dev5 | 30 | 175 passed |
| dronefly-discord | feature/core-writable-workspace | `4ffb9ce` | 0.2.4.dev5 | 9 | 47 passed |
| dronefly-cli | feature/core-writable-workspace | `bd5a96f` | 0.3.2.dev3 | 24 | 15 passed |
| dronefly-miner | main | `fa2391b` | 0.2.1.dev1 | 4 (unpushed) | 1 passed |
| dronefly | feature/core-writable-workspace | `6fed6a8` | 0.6.dev4 | 24 | 47 passed |
| dronefly-monorepo | feature/core-writable-workspace | `c612eb4` | 0.1.1 | 30 | - |
| dronefly-bots | main | `dd71ebc` | pushed | 0 | - |
| Red-DiscordBot (fork) | dronefly/3.5 | `6d028932` | pushed | 4 patches | 213 (tests/core) |

Also green: `uv lock --check` in all six, `dep_health divergence --fail`, `dep_health audit`
(2 Red-inherited advisories, 0 ours), all branches pushed to origin. The version set is
0.7.0.dev1 everywhere with mirrored pins and `inatcog/info.json` in step.

## 1. Close the two gaps first (about 20 min, mundane)

**1a. Push `dronefly-miner`.** `git -C dronefly-miner push origin main` (4 commits, including
"Start the 0.7.0 dev series as one matched set").

Why it blocks: the bot's CI checks out every sibling **at its default branch**
(`.github/workflows/tests.yml`; only the fork gets an explicit `ref`), and the bot's lock pins
`dronefly-miner>=0.7.0.dev1`. Until miner's main says 0.7.0.dev1, the bot's PR cannot go green.

**1b. Fix the backup checkpoint path.** `dronefly-bots/bin/backup_redbot` hardcodes
`~/.local/share/Red-DiscordBot/data/<instance>/cogs/INatCog/workspace.db`, but production's
instances live at `~/.local/share/<Bot>` (`~/.config/Red-DiscordBot/config.json`). Today it
silently finds nothing; after cutover it would keep finding nothing and tarball a live WAL DB.

Fix: read the instance `DATA_PATH`s from that config, checkpoint each
`<DATA_PATH>/cogs/INatCog/workspace.db`, and print a line per instance (or per skip).
Deploying it is `git -C ~/dronefly-bots pull` on bgpc - `~/bin/backup_redbot` is a symlink
into that checkout.

Acceptance: pre-cutover it prints no `checkpointed` line (no DBs yet) but names the paths it
looked at; post-cutover it prints four.


## 2. Test rounds on Apis and CuckooBee (mundane, afternoon)

Neither instance is running, and **neither has a data directory** under `~synrg` or `~redbot`
today (both have config entries only). Two ways to run the rounds, both worthwhile:

- **A. Empty instances** (`redbot-setup` for Apis and CuckooBee, data under `~synrg/.local/share/`):
  proves startup, the "nothing to import" path, and the intent notices. Cheap, 10 minutes.
  First run on CuckooBee found a real bug here: Red creates a never-configured cog's
  `settings.json` as `{}`, and the importer rejected it ("Could not locate GUILD/USER section"),
  disabling every command. Fixed in `red_json_importer` (an unconfigured file is an empty bundle,
  logged as `Nothing to import ...`, no cookie set); a non-empty unrecognizable file still raises.
  Covered by `dronefly-core/tests/red_json_importer_test.py` and
  `inatcog/tests/test_workspace_migrate.py`.
- **B. Restored production data into a scratch instance** (untar a real tarball into
  `~synrg/.local/share/Apis`, run as synrg): exercises the **real** Red JSON import and the
  parity steps. This is the rehearsal that matters, and the closest thing to the cutover we can
  do without touching production.

Run them as **synrg from the dev workspace**, so no state is shared with production. The
scripts live in `dronefly-bots/bin/` (symlinked into `~/bin`) and log to each instance's
`core/logs/latest.log`, not the journal:

```bash
apis.sh          # or: cuckoobee.sh   (both wrap bin/run_dev_bot <Instance>)
```

Run the checklists from `~/work/dronefly-bots` (`bin/run_checklist checklists/<name>.toml`), so
reports land in its gitignored `reports/`, not in this repo.

Progress (2026-12-24): **A (empty instances) is done**: Apis and CuckooBee both started on empty
config and reported "Nothing to import". `smoke.toml` is **done** (7 passed, 0 failed, run on
Apis before the log-reading and `,restart` rewrite of its steps; judged not worth re-running
because nothing it checks changed, and the next run will show if that call was wrong).
Next: `intents.toml`, then `config-layer.toml` with B.

Checklist order, and what each proves:

1. `smoke.toml` (Apis) - loads, DB path, fork banner (`3.5.26 (Dronefly fork)`), alias round-trip.
   **Done.**
2. `intents.toml` - CuckooBee first (absent intents: settings still save, features inert, notices
   appear) then Apis (enabled: no notices, features work). Needs the new `info.json` and help loaded.
3. `config-layer.toml` (Apis, option B) - the import, parity against the pre-import snapshot, the
   `red_import_done` cookie across a restart, permissions at the config boundary, postflight
   (`schema_meta` = 5, counts).

Treat every failure as a bug or a missing automated test before §7 - that is the rule in
`dronefly-bots/checklists/README.md`, and this is the last cheap moment to obey it.

## 3. Careful review (Thursday, thinking-heavy)

Per repo: `git log --oneline origin/main..HEAD` and `git diff --stat origin/main...HEAD`. Use
`git diff -w` where the line-ending pass dominates - most of `dronefly`'s 14k changed lines are
the LF normalization, not logic.

| repo | files | + / - |
|---|---|---|
| dronefly-core | 41 | +6961 / -360 |
| dronefly-discord | 8 | +1086 / -40 |
| dronefly-cli | 11 | +1510 / -39 |
| dronefly-miner | 7 | +567 / -38 |
| dronefly | 61 | +13796 / -11179 |
| dronefly-monorepo | - | scripts, locks, docs |

Re-read these specifically, because they are load-bearing or hard to reverse:

- `dronefly-core/dronefly/core/workspace/db.py` and `controllers/workspace_controller.py` -
  transactions, WAL, the `SchemaVersionError` guard, the schema-5 migration.
- `dronefly-core/dronefly/core/models/workspace.py` - `is_member`, `member_event`, alias writes.
- `dronefly/inatcog/workspace_migrate.py` - the cookie gate and `apply_bundle`'s upsert (it
  **overwrites** newer DB values, so restore-before-import ordering matters).
- `dronefly/inatcog/checks.py` (`_can_manage`), `inatcog/intents.py` + `info.json` (the new
  disclosure and the degradation contract).
- `Red-DiscordBot/DRONEFLY-PATCHES.md` against `_fork_info.DIVERGENCES` - four patches, and
  nothing silently widened.
- `dronefly-bots/bin/backup_redbot`, `bin/check_standby`, and the four checklists.

Decide here: is anything better **dropped** than carried - unfinished CLI writable commands, or
stale items in the "Follow-ups (next)" list of `core-writable-workspace.md`?

One known testing gap to close in this section: the fork's own suite was last run as
`pytest tests/core` (213 passed); `tests/core/_downloader` was skipped because `pytest-mock` is
not in the shared venv. Run the **full** Red suite, with that dependency, before production
depends on the fork - patch 4 touches `core_commands`, `_events` and `_debuginfo`.

## 4. Merge to main (Thursday)

Order is forced by CI, not preference: every dependent checks out its siblings **at main**.

1. `dronefly-core` → main
2. `dronefly-discord` and `dronefly-cli` (both pin `core==0.7.0.dev1`) → main
3. `dronefly-miner` → main (should already be there from 1a)
4. `dronefly` (pins `discord==0.7.0.dev1`, `miner>=0.7.0.dev1`; CI also checks out the fork at
   `dronefly/3.5`) → main
5. `dronefly-monorepo` → main

Each PR must be green against *merged* mains; a red run in step 2 that is really a missing step-1
merge is the likely failure mode. `dronefly-doc` pins the bot from `git@main` with a frozen lock:
refresh it in this round or accept a stale docs build (decide, cheap either way).

**STOP 1** - production is still on 0.6 and untouched. Safe place to leave it for another day.

## 5. Tag the set

Tag each merged `main` at the same SHA set with `v0.7.0.dev1` (or `v0.7.0` if we decide to call it
a release; see decisions). Record the eight SHAs in this doc - production will be pinned to them,
and `check_standby` compares SHAs.

```bash
for r in dronefly-core dronefly-discord dronefly-cli dronefly-miner dronefly dronefly-monorepo; do
  git -C ../$r tag -a v0.7.0.dev1 -m "0.7.0.dev1" && git -C ../$r push origin v0.7.0.dev1
done
```

## 6. Align the standby (Thursday, before cutover)

Walk "Making the standby ready" in `hosts.md`, at the tag from §5: clone the eight repos, `uv
sync --locked`, install the primary's `red@.service` + `red.env`, retire the pyenv and 2022
user-unit paths, restore practice data, confirm `bin/check_standby` has no repo/env/service/data
failures. Do it **before** the cutover: afterwards the tarballs carry schema-5 databases, and a
standby on 0.5.x code cannot read them - the failover target would be invalid exactly when we
need it.

**STOP 2** - merge + standby aligned, production still on 0.6.

## 7. Production cutover (Thursday)

Window: quiet hours; announce in the support server first. Steps in order - step 2 is the one
that fails silently if skipped.

1. **Pre-flight** (`checklists/config-layer.toml`): snapshot `,user list`, `,inat show
   home/server/events`, `,place list`, `,project list`; then `bin/backup_redbot`; copy the newest
   tarball aside as the rollback artifact.
2. **Fork checkout first**: `git -C /home/redbot/Red-DiscordBot checkout dronefly/3.5` +
   `pull --ff-only` (it is on `3.5.8-fixes @ 8e118733`). Both pyprojects resolve Red **by path**,
   so skipping this makes `uv sync` install **Red 3.5.8** and every `min_bot_version = 3.5.26`
   cog refuse to load - with no error until the bot starts.
3. **Land the refs**: check out the §5 tag in `/home/redbot/{dronefly-monorepo,dronefly,
   dronefly-core,dronefly-discord,dronefly-cli,dronefly-miner}` (currently mixed: monorepo `main`
   `c313490`, bot `red-3.5.26`, core on the feature branch, discord/cli/miner on `main`).
4. **`uv sync --locked`** in the monorepo; confirm `uv run python -c "import redbot;
   print(redbot.__version__)"` -> `3.5.26` and that `,info` will show `(Dronefly fork)`.
5. **Harden the unit** (once): change ExecStart to `uv run --frozen` after the explicit sync, so a
   start cannot re-resolve. `daemon-reload` after editing.
6. **Restart one instance**: `systemctl restart red@Dronefly`; watch for `Red Config migrated to
   workspace DB` (once) or no import (fresh DB), and no CRITICAL. Check `,user <someone>`.
7. **Restart the rest**: Dumbo, Polistes, SeedWasp; spot-check one command each.
8. **Walk the rest of `config-layer.toml`**: parity with the snapshot, second restart does not
   re-import, permissions, events/badge, postflight (`schema_meta` = 5, counts).
9. **First 0.7 backup**: run `bin/backup_redbot`, confirm four `checkpointed` lines and that the
   tarball contains `cogs/INatCog/workspace.db` with no stray `-wal`/`-shm`; then `check_standby`.

**Rollback**: 0.7 never writes Red Config, so revert = restore the §7.1 tarball + check out the
old refs + restart. Write that sentence into the release note so nobody improvises at 2am.

## 8. Close-out (Thursday)

- Backlog: move the cutover-adjacent items, add anything discovered.
- `hosts.md`: post-cutover state (prod refs = tag, DBs present, backup checkpoint live).
- `core-writable-workspace.md`: phase status, and carry forward or close the "Follow-ups (next)".
- Release note for users: intents disclosure in `,mydata`/help, the fork banner, per-instance DB
  (nothing they must do), rollback caveat.
- Housekeeping: delete `~/bin/backup_redbot.old`, `~/bin/dronefly-miner-old.sh`; after one clean
  night, `~/bin/backup_redbot.pre-symlink`; schedule `bin/check_standby` weekly.

## Decisions needed (mine, if you don't overrule)

1. **Publish to PyPI or stay monorepo-deployed?** Recommend monorepo-only for this cutover:
   `0.7.0.dev1` 404s on all four packages, and `inatcog/info.json` pins it, so `[p]cog install` by
   third parties cannot resolve. That is consistent with "downloader installs unsupported this
   series" - but record it, don't leave it implicit.
2. **Version name**: deploy `0.7.0.dev1` (recommended; bump to `0.7.0` when we publish) or promote
   to `0.7.0` now. Either way the tag in §5 matches the pyprojects.
3. **`pyinaturalist` / `pyinaturalist-convert` are `rev = "main"` git sources** in the monorepo
   pyproject. `--locked` deploys pin them, but the next `uv lock` moves them. Recommend pinning the
   commits in the same round as the cutover.
4. **Where Apis/CuckooBee run for §2** (dev workspace + `~synrg` data is the recommendation), and
   whether §2 uses option A or B (B is worth the extra twenty minutes).

## Explicitly not in scope

`redbot-setup restore` runbook change, pinned cog revisions in backups, the Apis intent alert,
third-party cog retirement (`third-party-cogs.md`), `dronefly-doc` lock refresh. All are in
`backlog.md` with their reasoning intact.
