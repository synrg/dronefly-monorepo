# Roadmap: the 0.7 series, the 0.8 split, and publishing

Status: living plan, started 2026-12-28. Each decision carries the reason it was
taken so the next person does not relitigate it; small parked items stay in
`backlog.md`, operations in `dronefly-bots/docs/`, design in `dronefly-core/docs/`.

## Where we are (2027-01-02)

- Production (Dronefly and SeedWasp; Dumbo and Polistes do not load `inatcog`) and the
  standby **run `0.7.1.dev1` since the promotion on 2027-01-02** - the first production
  move since the 0.7 cutover (2026-12-27, `dronefly-bots/docs/history/cutover-0.7.md`).
  Both hosts are on the same `main` heads and `check_standby --remote` from the primary
  passes **53 checks, 0 failed** (`dronefly-bots/docs/hosts.md`, *After the 0.7.1.dev1
  promotion*). Verified with `smoke.toml` run from the `redbot` account on the primary
  plus selective `menus.toml`/`config-layer.toml` steps; the full menus and config-layer
  walks and the `failover.toml` drill were not run and stay open.
- **`0.7.1.dev1` is the published set** (PyPI, 2027-01-01) for the four libraries:
  `dronefly-core`, `dronefly-discord`, `dronefly-cli`, `dronefly-miner`. It opens
  the 0.7.1 dev series and carries the reaction-menu retirement (views and selects
  replace every reaction control, `SearchMenu` included), posted-menu persistence
  and restore across restarts, reload revival and stale sealing, the persistent
  inactive-menu fallback for unpersisted menus, the Markdown escaping fixes, the
  `menu_sessions` store in `dronefly-core`, and miner's `pyarrow` floor. The four
  earlier publishes were `0.7.0.dev1`-`.dev3` (2026-12-28). `dronefly` (the bot and
  its cogs) is not a PyPI package (`[tool.uv] package = false`) and `dronefly-doc`
  is not published; neither is needed for an install.
- Tags: `v0.7.1.dev1` marks this publish in all seven repos; the `v0.7.0.dev1`
  tags were advanced to that publish's commits and force-pushed (tag == published
  artifact), and `v0.7.0.dev2` / `.dev3` mark the second and third publishes.
- **A plain install of the CLI lands on the 0.7.1 set** (checked 2027-01-01): the
  pre-0.7 stable releases of `dronefly-cli` were deleted from PyPI, so
  `pip install dronefly-cli` and `uv pip install dronefly-cli` resolve
  the current dev version (and `dronefly-core` at the same version through its
  exact pin) with no flags. `uvx --from dronefly-cli dronefly` still needs
  `--prerelease=allow`: uv's default policy refuses a *transitive* pre-release pin,
  which pip accepts. See *The `dronefly-cli` install* below.
- **A Downloader install still does not work**, and publishing did not change
  that: Red 3.5.26 pins `filelock==3.16.1` against our `>=4.3.2,<5`. That is the
  remaining half of the parked *Restore `inatcog`'s Red Downloader install* item
  and it waits on Red 3.6. Publishing cleared its other half (the pinned
  `dronefly-*` requirements now resolve from PyPI).

### The `dronefly-cli` install: the showcase path (2026-12-28)

The operator's reason for publishing dev builds is that `pip install dronefly-cli`
is the cheapest way to show people what the project is doing without them running
a bot. Plain pip skips pre-releases, so the showcase only works if there is no
final release to prefer.

- **Yanking the pre-0.7 finals is not enough.** PEP 440 says "use a pre-release
  only when no final release exists", and pip applies that rule *before*
  discarding yanked files: with `0.2.2`-`0.3.1` yanked, pip kept the 16 final
  files, dropped the 10 pre-release files, then discarded the finals as yanked -
  `No matching distribution found`. uv is stricter: `all versions of dronefly-cli
  were yanked ... try: --prerelease=allow`.
- **So the finals were deleted** (`0.2.2`-`0.3.1`, permanent, 2026-12-28). With no
  finals left, both tools fall back to the highest pre-release: verified with a
  throwaway local index holding only `1.0.0.dev1`, then against PyPI -
  `pip install dronefly-cli` in a clean venv, and `uv pip install`, both give
  `dronefly-cli 0.7.0.dev1` + `dronefly-core 0.7.0.dev1` (now `0.7.1.dev1`), and
  `dronefly --help` runs.
- **`uvx` still needs `--prerelease=allow`**, and so does `uv pip compile`; that
  is a uv policy difference about the transitive pre-release pin, not something
  the published metadata can fix. The README documents it.
- **Rule for future releases:** while `dronefly-cli` is on a dev series it must
  have **no live final releases**, or a bare install silently goes back to a
  final. Publishing the 0.7.1 final ends the special case (a final wins by
  itself), and a later `0.8.0.devN` needs the same treatment - decide then
  whether to delete the 0.7.1 finals or to point the README at `--pre`.

## The 0.7 series

**Goal (operator, 2026-12-28):** get out something that can attract collaborators
and non-coding helpers - the way early collaborators helped with docs and planning
- not something ready-to-use for anyone but developers and the most intrepid early
adopters. That sets the bar: quality, clarity and a coherent story, not features.

**In scope** (all quality, no new user-facing features):

- the `react …` `commandstats` rows that stopped counting were superseded in the
  0.7.1 dev series: the reaction menus and their branches were retired, so
  `cogs.toml`'s `stats.action` step was retired instead (`docs/reaction-menus.md`);
- help, on the parked *"just enough"* standard: app-command parameter
  descriptions, autocomplete and actionable errors ahead of docstring prose; no
  documentation site on the strength of it;
- docs: `dronefly-doc` refresh, README/INSTALL accuracy, the release note;
- `dronefly-cli` improvements are allowed - it is a developer-facing tool;
- ops quality that is not user-facing: standby automation, the `dronefly-miner`
  systemd timer, cutover housekeeping (all backlog).

**Out of scope for 0.7:** new user-facing features; anything that would make the
CLI a user-facing product (see 0.8).

### Decision (2026-12-28): a stable 0.7.1 may depend on upstream prereleases

`dronefly-core`/`dronefly-discord` require `pyinaturalist>=1.0.0.dev3` and
`dronefly-miner` requires `pyinaturalist-convert>=0.10.0.dev0`; both are
prerelease-only upstream today. Accepted for the 0.7.1 final, on condition that
**the caveat is stated up front** - in the release post and on the package pages:
"0.7.1 requires unreleased upstream prereleases". (pip and uv resolve them
because the specifier itself names a prerelease.)

Consequence: **Red 3.6 is not a 0.7 blocker.** It gates only the Cog Index /
Downloader restore, which the 0.7 release note already confines to "0.7 goes back
on the Index with Red 3.6". The same applies to the upstream 1.0.0 / 0.10.0
finals: if they ship first, raise the floors and drop the caveat; if not, the
0.7.1 final goes out without them.

### Escape hatch: 0.7 → 0.8 (cut-off 2027-01-31)

0.7 is not to drag. If the quality list is not done by **2027-01-31**, cut
`0.7.1` from whatever the dev series holds, move the stragglers to `0.7.2` or
0.8, and open `0.8.0.dev1` (a new MINOR base across the matched set, monorepo
root tracking it). The escape costs only the release-note edit described above,
so there is no reason to let 0.7 become a siege.

### Closing the series

Bump the matched base to `0.7.1` in all six components, the pins,
`inatcog/info.json` and `BASE_DEPS`, relock each member and the root,
`setup.sh check`, `setup.sh test`, `setup.sh lint`, walk `smoke.toml` on Apis,
publish (§*The publish pass*), then post `dronefly-bots/docs/releases/0.7.md`
(the note written for the dev1 cutover; it needs a 0.7.1 pass).

## The 0.7.1 dev series (started 2026-12-29)

**Goal:** continue the 0.7 quality/reliability work as **dev releases only** -
`0.7.1.dev1`, `.dev2`, ... - with no final `0.7.1` cut while this series is active.
Production and the standby stay on their deployed refs until a checklist report
justifies promotion; PyPI publishing is not deployment.

**Workstreams for `0.7.1.dev1`:**

1. **Retire the reaction-based menus** (`docs/reaction-menus.md`, first). Delete the
   old reaction machinery and replace every remaining reaction surface with a view:
   `SearchMenu`, the `,last` bridge to `TaxonMenu`, `EmbedListMenu` community paging,
   and the `EmbedMenu` Stop-button replacement for cancel/keep notices. The
   `commandstats` `react …` backlog entry closes as obsolete and `cogs.toml`'s
   `stats.action` is retired.
2. **Finish posted-menu persistence and hardening** (second). The `menu_sessions`
   table, `MenuSessions` hooks and restart restore are already committed; finish the
   tests for schema upgrade/existing DB, corrupt/expired cleanup, message-delete
   cleanup and real `discord.py` re-registration; fix the `HomePlaceButton`
   interaction acknowledgement; extend reload/stale sealing to the owner-only
   paginated menus.
3. **`menus.toml` on Apis** (`dronefly-bots/checklists/menus.toml`): controls (no
   reaction buttons, select/button replacements), restart persistence, reload, cleanup,
   expiry, and optional permissions/soak. Add `smoke.toml` and `config-layer.toml`
   (workspace DDL touched) as gates for `dev1`.

**Candidates for later `0.7.1.devN`** (keep `dev1` menu-focused): standby automation
and scheduled `check_standby`; the `dronefly-miner` systemd timer and `taxa.db` age
check; the Apis privileged-intent alert; the `dronefly-doc` documentation and
screenshot refresh (backlog: *Refresh documentation screenshots and the participant
guide (later 0.7.x)*); later docs/checklist maintenance.

**0.7.1.dev2 scope (started 2027-01-02): scheduled host jobs and their alarms.** The
three ops candidates above, as one theme: `dronefly-miner` systemd timer + the `taxa.db`
age and timer checks in `bin/check_standby`, the weekly `check-standby.timer` on the
primary, and the Apis privileged-intent alert (`bin/check_intents` +
`check-intents.timer`). Also folded in: `backup-redbot.timer` replaces the 04:00 backup
crontab entry, so the bot hosts have no crontab jobs left. Units and scripts are in
`dronefly-bots` (`systemd/`, `bin/`, `docs/hosts.md` *Scheduled host jobs*); installing the
timers on the hosts is the operator's step. `dev2` is not bumped or published yet.

**Also in `dev2` (recorded 2027-01-02): the standby gets `taxa.db` by transfer from the
primary, not a local rebuild.** `atutuwej` is an 80 GB / 4 GB RAM / 2 vCPU VPS - well
below a build's spec (~30 GiB of disk: the ~28 GB `inaturalist-observations.dwca.zip`
plus the ~660 MB taxonomy archive and the intermediates; a build takes about half an hour
on a Ryzen 7 255 / 32 GB / NVMe) for a database that weighs under 800 MB, and the archive
cache on a cold standby buys nothing. The primary builds `taxa.db` daily anyway and its
FTH connection pushes 800 MB in a few minutes - most likely less time than the standby
would take to rebuild it directly. So back out the standby side of the miner timer:

- push `~/.local/share/dronefly-miner/taxa.db` from the primary after its nightly build,
  over the one working network direction (primary -> standby, like `bin/publish_standby`
  and `backup_redbot`), replacing the standby's file atomically on arrival (rsync's
  default temp-file-and-rename) so a running bot's autocompleter never reads a
  half-written DB - mirroring the master byte-for-byte (folding any WAL into it first) so
  the two hosts' sha256 match, which the audit checks;
- disable `dronefly-miner.timer` on the standby and delete its archives,
  `inaturalist-taxonomy.dwca/` and `taxon_aggregates.parquet` (~30 GB freed), keeping only
  `taxa.db`;
- `bin/check_standby`'s `jobs` group: stop requiring `dronefly-miner.timer` on the
  standby, and check the standby's `taxa.db` against the primary's (size or hash, not
  only age; the 35-day threshold stays as the backstop);
- `checklists/failover.toml`: enable `dronefly-miner.timer` on whichever host becomes the
  primary (as it already does for `backup-redbot.timer`); the ex-standby then builds its
  own DB and becomes the pusher.

**Also `dev2`, from that same failed rebuild (2027-01-02): `dronefly-miner` checks the CPU
before it downloads anything.** The standby's run pulled the ~31 GB of archives and then
died with SIGILL (status 132) inside Polars: `atutuwej`'s CPU lacks the AVX/AVX2 features
the installed `polars-runtime-32` requires, and Polars only *warns* about that when it is
imported - which the miner does not do until after the download, and then crashes. So the
miner detects the unsupported platform itself and fails early: `dronefly-miner build`
(through `load_fts_data()`) checks the installed Polars runtime's required CPU features
against the host's before any download and exits non-zero naming the missing features and
the remedy (`polars[rtcompat]`, or build on another host). `POLARS_SKIP_CPU_CHECK` still
bypasses it. The check probes in a child interpreter: on `atutuwej`, importing the Polars
runtime is itself enough to die with SIGILL, so the first version (which imported Polars
in-process) failed with status 132 and no message.

**Status (2027-01-02, after that failure):** the standby's rebuild is not a tidy-up any
more - the build cannot run on `atutuwej` at all. **Built:** the miner's CPU pre-flight
(`dronefly-miner` `a54b59d`, `tests/cpu_test.py`); `bin/push_taxa_db`,
`bin/refresh_taxa_db_copies` and `taxa-push.{service,timer}` plus the `jobs` changes in
`bin/check_standby` (`dronefly-bots`, `tests/test_standby_sync.py`); the docs
(`hosts.md`, `failover.toml`, the bots README). **Corrected the same day:** the DB a bot
reads is its own `taxa-<Instance>.db` copy when one exists (`inatcog/inatcog.py`), not
`taxa.db`, so the standby needs those copies as well as the master, and the crontab
wrapper the miner timer replaced had been the only thing refreshing them on the primary -
`bin/refresh_taxa_db_copies` now does it there (`ExecStartPost=` on
`dronefly-miner.service`) and from `bin/push_taxa_db` on the standby. **Readiness is the
copy set too:** only `inatcog` instances have a copy (Dronefly and SeedWasp; Dumbo and
Polistes never read `taxa.db`), the push mirrors the primary's copy names onto the standby
(`--copies`: create missing, refresh stale, fail on extras) and `check_standby` fails when
the primary lacks a copy for an `inatcog` instance or the two hosts' copy names differ.
The instance list is hardcoded fleet knowledge; `docs/ops-inventory.md` is the parked plan
to make it configuration (and to report WARN/INFO where the miner is not required).
**Done 2027-01-02:** on the primary, `taxa-push.{service,timer}` and the updated
`dronefly-miner.service` are installed and its copies refreshed; on the standby,
`dronefly-miner.{service,timer}` and the ~30 GB archive cache are gone (leaving `taxa.db`
and the two `taxa-<Instance>.db` copies); the first `bin/push_taxa_db` mirrored the master
and refreshed the standby's copies, and `bin/check_standby` (run as `redbot`) passes
**65 checks, 0 failed**. Two follow-up fixes came out of the first runs: the push mirrors
the master byte-for-byte (a sqlite-backup snapshot could not hash the same as the master
the audit compares), and the copy refresh compares content, not mtime (a mirrored master
keeps the primary's older mtime).

**Candidate `0.7.2.dev1` (recorded 2027-01-02): the CLI user commands and the
command/display refactor.** Since the `0.7.1.dev1` publish, the 2027-01-02 work landed
in `dronefly-core`, `dronefly-cli`, `dronefly-discord` and `dronefly` (commit list in
`docs/display-actions.md`): the CLI's `user add/remove/list/set` on the SQLite
workspace, `CommandResult` and ctx-scoped user services, the `*Formatter` → `*Display`
rename, `CLICommands` moved from core into `dronefly-cli`, the source paging API
(`page(n)`/`page_count()`), and the Red-free parser errors that fixed `dronefly --help`.
Part of that is a breaking library API change (the rename, the moved class, the service
and source signatures), so by the versioning rule - a series' base is bumped MINOR while
pre-1.0 for breaking changes - it belongs in a new base, **`0.7.2.dev1`**, rather than
another `devN` of the 0.7.1 line. `0.7.1.dev2` keeps its recorded scope (scheduled host
jobs and their alarms; no API change). Neither is bumped or published yet: the
2027-01-02 work waits on the operator's review and the checklists in
`docs/display-actions.md` first. Publishing `0.7.2.dev1` follows *The publish pass* with
the 0.7.2 base: bump every component's version, every exact pin, `inatcog/info.json` and
`BASE_DEPS` (`dronefly/scripts/update_dev_deps.py`), then `uv lock` in each member and the
root, and `uv lock --check` everywhere. The showcase install (`pip install dronefly-cli`)
stays on `0.7.1.dev1` until then.

**Parked until after the 0.7.1 release** (revisit then, one at a time):
`docs/dev-tooling.md` (prek, then coverage with goals, then ruff/nox/dotenv evaluated
one at a time), `docs/ebirdcog-split.md` (move `ebirdcog` to its own repo so `dronefly`
is `inatcog`-only), `docs/ops-inventory.md` (recorded 2027-01-02: hosts/instances/roles
as configuration - production vs development instances, primary vs standby hosts -
moving host-level ops config to `/etc/dronefly`, with secrets out of it and a WARN/INFO
severity for what the fleet does not require, such as the miner), and
`dronefly-bots/docs/live-harness.md` (a bot-token driver harness for the live gateway
checklist steps). Recorded 2026-12-30; no code changes yet.

**Status (2027-01-02):** `0.7.1.dev1` is published (2027-01-01, tags `v0.7.1.dev1`)
**and promoted**: production and the standby run it since 2027-01-02
(`dronefly-bots/docs/hosts.md`, *After the 0.7.1.dev1 promotion*; `check_standby
--remote`: 53 passed, 0 failed). The promotion was verified with `smoke.toml` from the
`redbot` account on the primary plus selective `menus.toml` and `config-layer.toml`
steps, not full walks. Still open: the full `menus.toml` (with the new
`persistence.inactive` step), the full `config-layer.toml` (core's workspace store
gained the `menu_sessions` methods), and the `failover.toml` drill.

**Publish pass:** the same matched-set bump/publish steps as *The publish pass*,
substituting `0.7.1.dev1`; every later in-series publish bumps only what changed and
stays a dev release. No public release note until a final `0.7.1` is considered.

**Decision (2027-01-01): 0.7.1 is the release line; there is no 0.7.0 final.** The
0.7.1 base exists to mark the menu and workspace changes (reaction menus retired,
posted-menu persistence, the `menu_sessions` store) rather than to keep a 0.7.0
final in reserve, so the final cut from this series is `0.7.1` and the escape-hatch
and closing-the-series steps above target it.

**Decision (2026-12-29):** include reaction-menu retirement in 0.7.1, before
finishing persistence/hardening; the operator accepted deferring the latter to keep
`dev1` coherent and chose `menus.toml` as the new checklist name.

## 0.8: two tracks

**Track A - keep moving things down into core.** Portability and layering work
with no user-visible feature: the Step 4 shared command services
(`dronefly/core/commands/user.py`) and Bombus onboarding, the `dronefly-discord`
`InteractionContext` protocol and a pagination/menu replacement for Red menus,
wiring `dronefly/core/permissions.py` resolvers for non-Discord ports, and the
"our own stats module" item (which is the natural first schema-v6 bump).

**Track B - user-facing, app-command led.** Continue the direction the miner
started: take advantage of what Discord app commands can do - explicit
parameters, autocomplete, descriptions, actionable errors - so the bot is
self-explanatory rather than documented. No specific features are planned yet;
this is a standing direction with a slot, and it retires the parked
natural-language-parsing and help items rather than adding to them. Existing
issues that fit this direction include #166 (taxon slash command with
autocomplete; its original API-limit concern predates the local `taxa.db`
autocompleter) and #218 (virtual taxa in autocomplete), neither scheduled here.

**Parked until 0.8 or later:** anything that turns `dronefly-cli` into a
user-facing product, including a GUI front-end (backlog: *Standalone Dronefly*).
It needs published packages (now true) and a lifecycle story first.

## Parked beyond 0.8

- `docs/inatcog-split.md` - split the monolithic `inatcog` into a base iNat cog (no
  privileged intents), a membership/events cog (Guild Members) and an auto-responders
  cog (`dot_taxon`/`autoobs`, optional Message Content), so bot owners only opt into
  the intents they need, and fold the third-party `welcome` cog's member
  arrival/departure signaling into the membership/events cog.
- `docs/red-dpy-cogs.md` - parallel development track to make our own cogs work on both
  Red and a pure `discord.py` bot from shared `dronefly-core`/`dronefly-discord`
  services and runtime adapters.
- `docs/tags-retirement.md` - replace the long, hand-maintained `tags` list and
  `retrigger` with source-first, discoverable third-party biodiversity resources
  (contextual links, source browse and source-qualified autocomplete).
- `docs/upstream-first.md` - work with upstreams first (improve pyinaturalist,
  iNaturalist and other sources before building custom), with the long-term
  Wikidata/Wikimedia source direction and the `taxa.db` synonymy gap-filling
  as its first concrete case.

None of these parked plans is on the immediate horizon for the 0.7.x or 0.8.x
releases; revisit later.

## The publish pass (repeat for 0.7.1)

What the first pass (2026-12-28) had to fix, kept as a checklist:

1. **Metadata invariants** - all four libraries: `[project.urls]` (Homepage,
   Source, Issues); `license-files = ["LICENSE"]` (uv_build does *not* glob it,
   so without the key a wheel carries the licence expression and no licence text;
   `dronefly-miner` had no `LICENSE` file at all); every directly imported
   third-party package declared (the pass found `attrs`, `platformdirs`,
   `requests`, `rich` and `pyinaturalist` arriving only transitively); no `git+`
   URLs in published dependencies; `dronefly-cli` builds with hatchling and must
   exclude `dronefly_cli/tests` from the wheel.
2. **`update_dev_deps.py` stays in step**: `BASE_DEPS` mirrors the published
   specifiers, and git URLs are opt-in (`--git-snapshots`). It rewrites the
   dependency arrays from `BASE_DEPS` and drops inline comments, so a note about
   a requirement belongs *above* `dependencies`, not beside it.
3. **Version discipline**: a `devN` that was never published is not bumped -
   `0.7.0.dev1` was published as-is rather than promoted to `.dev2`; the next
   publish in the series is the first real bump. PyPI versions are immutable, so
   the only undo is a yank.
4. **Build and publish in dependency order**: `dronefly-core` first, then
   `dronefly-discord`, `dronefly-cli`, `dronefly-miner` (discord and cli pin the
   core version exactly). `uv build --out-dir dist`, `uv publish --dry-run`,
   `uv publish --check-url https://pypi.org/simple` (idempotent on a re-run).
5. **Verify from the index**, in a throwaway venv with a *fresh uv cache* (uv's
   index cache lagged the upload by minutes and reported "no version"):
   `uv pip install --prerelease=allow 'dronefly-cli==0.7.0.dev2'
   'dronefly-miner==0.7.0.dev2' 'dronefly-discord==0.7.0.dev2'` (substitute the
   devN being published), then
   `dronefly --help`, `dronefly-miner --help`, an import of `dronefly.core` /
   `.discord` / `.miner`, and a check that each distribution carries its
   Project-URLs and licence. Finally move the `vX.Y.Z.devN` tags to the publish
   commits and push.
6. **Check the bare install** - the showcase path from *The `dronefly-cli`
   install*: in a clean venv, `pip install --dry-run dronefly-cli` and
   `uv pip install dronefly-cli` must resolve the dev version with **no flags**
   (so: no live final release of `dronefly-cli`), and
   `uvx --prerelease=allow --from dronefly-cli dronefly --help` must run.
7. **pax sdists** - PyPI warned on `dronefly_miner-0.7.0.dev1` (2026-12-28) that
   its sdist has GNU-style tar headers, and will require the pax format for all
   new sdists (warehouse#21012 is open with a promised warning and deprecation
   period; uploads already on PyPI stay as they are). `uv_build` before 0.14.0
   wrote GNU headers (`ustar  \0`; `dronefly-core` and `dronefly-discord` too),
   and uv/uv_build 0.14.0 (2026-12-17) writes pax (`ustar\0` + `00`, via
   `tar-codec`). **Done 2026-12-28, ahead of the next publish:** `uv` 0.14.0 is
   installed in all four environments, and `dronefly-core`, `dronefly-discord`,
   `dronefly-miner` and `dronefly` pin `uv_build>=0.14.0,<0.15`. The pin matters
   as much as the uv upgrade: with the old range uv 0.14 falls back to PEP 517
   and the old `uv_build` and still writes GNU headers. (`dronefly-cli`'s
   hatchling was already pax.) Fresh sdists from all three libraries now carry
   the pax magic; `0.7.0.dev1`/`.dev2` stay GNU on PyPI, and `0.7.0.dev3` is the
   first pax set. The uv upgrade also brought 0.14's breaking changes
   (content-addressed cache, system certificates on macOS/Windows).

## Decisions log

- **2026-12-28 - publish `0.7.0.dev1` as-is, not `.dev2`.** It had never been
  published (production ran it from a monorepo checkout), so the never-published
  rule applies, and the tag, the deployed refs, the release note and the
  checklists all already say `0.7.0.dev1`.
- **2026-12-28 - re-publish the set as `0.7.0.dev2`.** A release's PyPI description
  is fixed at upload, and `.dev1`'s still called the 0.7 code "unreleased" and gave
  the `uvx` line without `--prerelease=allow`, which is the wrong first impression
  for the one package meant to be tried out. First real bump of the series
  (`.dev1` was published); production and the standby stay on `.dev1`, since
  nothing in `.dev2` changes the bot.
- **2026-12-28 - publish `0.7.0.dev3`.** First pax sdist set and the team-framing
  pass (cog/repo metadata, READMEs, docs, PyPI authors); the Downloader/README text
  now names only the Red 3.6 `filelock` blocker. Production and the standby stay on
  `.dev1` - no bot behaviour changed since.
- **2026-12-28 - 0.7's audience is collaborators and early adopters**, so the
  series is quality-only and the release note leads with caveats.
- **2026-12-28 - 0.7.0 may depend on upstream prereleases**, provided the caveat
  is stated up front; Red 3.6 therefore gates only the Downloader/Index restore.
- **2026-12-28 - 0.7 → 0.8 cut-off at 2027-01-31.**
- **2026-12-28 - a CLI GUI (and any user-facing CLI work) is 0.8 or later**; 0.7
  may still improve the CLI as a developer tool.
- **2026-12-28 - delete `dronefly-cli`'s pre-0.7 finals** (`0.2.2`-`0.3.1`) so a
  bare install resolves the dev series. Yanking them first did not work: pip
  counts a yanked final as "a final exists" for the PEP 440 rule, finds nothing,
  and fails. The releases were unused and the deletion is permanent.
- **2026-12-28 - take the pax sdist fix now, hold the upload.** The uv upgrade on
  all four environments and the `uv_build` pin bump go in straight away, but
  `0.7.0.dev2` is already uploaded and PyPI leaves existing sdists in place, so
  there is no build-metadata-only devN: the next publish in the series is the
  first pax set.
- **2026-12-30 - Dependabot alerts are the signal, not the patches.** Dependabot
  security updates (the automated fix PRs) are off on all eight repos; a PR could only
  rewrite one repo's `uv.lock`. Alerts stay on; handle them with the normal rollout (floor
  or constraint, `BASE_DEPS`, every affected lock, `uv lock --check`, tests). First case:
  miner's pyarrow alert (CVE-2026-111497) - floor `>=26.0.1` (lock resolved 27.0.0), PR
  #3 closed unmerged.
- **2027-01-01 - publish `0.7.1.dev1`.** Opens the 0.7.1 dev series so the menu and
  workspace changes show up in the package version (they change bot behaviour, not
  just docs); the matched set, pins, `inatcog/info.json` and `BASE_DEPS` all bump.
  Production and the standby stay on `0.7.0.dev1`; the checklists are walked at the
  production move, not before the publish.
- **2027-01-01 - 0.7.1 is the release line; no 0.7.0 final.** The next final cut from
  this series is `0.7.1`, so the escape hatch (2027-01-31) and closing-the-series steps
  target it and the "0.7.0 final" references are gone.
- **2027-01-02 - promote `0.7.1.dev1` to production and the standby.** Both hosts to
  the same `main` heads; `check_standby --remote` from the primary: 53 passed, 0 failed.
  Verified with `smoke.toml` plus selective menus/config-layer steps rather than full
  checklist walks; the full menus and config-layer walks and the failover drill stay
  open.
- **2027-01-02 - the standby's `taxa.db` comes from the primary by transfer, not a local
  build.** The current `atutuwej` VPS has 80 GB disk, 4 GB RAM and 2 vCPUs - far below
  what a build needs, and not worth buying more for a <800 MB database whose only job on a
  cold standby is to be current. The primary already builds it daily and can upload it
  over FTH faster than the standby could build it; the standby's ~29 GB observation
  archive cache goes away. Units and `check_standby` checks change in the `dev2` pass
  above.
- **2027-01-02 - the standby's rebuild cannot run there, and `dronefly-miner` now says
  so.** `atutuwej`'s CPU lacks the AVX/AVX2 features `polars-runtime-32` needs; the build
  downloaded ~31 GB and died with SIGILL, and importing Polars is itself enough to die
  (so the pre-flight probes in a child process). The standby now stores `taxa.db` and the
  `inatcog` instances' copies, pushed byte-for-byte from the primary (`taxa-push.timer`,
  `bin/push_taxa_db`), with `bin/refresh_taxa_db_copies` refreshing the copies on both
  hosts by content (size, then sha256 - not mtime). Audit as `redbot` on the primary:
  65 checks, 0 failed. Instance roles and hosts become configuration in
  `docs/ops-inventory.md` (parked).
