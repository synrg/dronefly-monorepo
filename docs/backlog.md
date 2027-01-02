# Backlog: small parked items

Status: living list (started 2026-12-23) for items too small to warrant their own
doc. Bigger efforts get their own file in this directory. Only work still to do lives
here: finished items are deleted, and the git history (with the commit message that
removed them) is the record.

## Parked

### Command/display refactor: the rest of the Source / Display / Menu work (paused for review)

**Recorded 2027-01-02.** `docs/display-actions.md` is the plan: what landed since
`v0.7.1.dev1` (CLI `user` commands, `CommandResult`, `*Formatter` → `*Display`,
`CLICommands` moved to `dronefly-cli`, source paging API) and what is left (break the
Display ↔ Source cycle, get embed rendering out of the sources, view state on the
display with opaque handles, displays' actions and menus as bindings). It also lists
the review and checklist steps for what is landed and the versioning recommendation
(a new `0.7.2.dev1` base for the breaking parts; `0.7.1.dev2` keeps its ops scope).
Paused mid-flight so the operator can review and walk the checklists before the
risky half continues.

### Restore `inatcog`'s Red Downloader install (planned for Red 3.6)

**Recorded 2026-12-27.** The README/INSTALL now say the cog cannot be installed with
`[p]cog install` and point at the frozen `legacy-0.6` branch for a working install. The
plan we publish is "back with Red 3.6". Two things have to be true, and
neither is the pre-release dependencies we used to assume:

1. ~~**The 0.7 libraries are published.**~~ **Done 2026-12-28:** `0.7.0.dev2` is on
   PyPI for `dronefly-core`, `dronefly-discord`, `dronefly-cli` and `dronefly-miner`
   (the metadata gaps were closed first - see `docs/roadmap.md`, *The publish pass*).
   `inatcog/info.json`'s pins now resolve.
2. **Red's `filelock` pin agrees with ours.** Upstream Red 3.5.25+ pins
   `filelock==3.16.1` and our floor is `>=4.3.2,<5`, so
   `Red-DiscordBot>=3.5.26,<4` in `info.json` cannot resolve against PyPI even once (1)
   is true (`ResolutionImpossible`, verified 2026-12-27). Red 3.6 carries the uplifted
   pins (aiohttp 3.14.5, filelock 4.5.1 - upstream #6736, already in our fork), which is
   why 3.6 is the plan.

Decisions to make when it is un-parked: whether `Red-DiscordBot` stays in `info.json`
at all (it makes pip install a second, upstream copy of Red into `Downloader/lib` -
inert, because the lib dir is `sys.path.append`-ed - and it is the requirement that
creates the conflict; `min_bot_version` already states the floor), and whether the exact
`==0.7.0.devN` pins between our packages become ranges once third parties install them.

Un-parking also means **reverting the Red-Index entry**: a PR to
`Cog-Creators/Red-Index` taking the `@legacy-0.6` suffix off `repositories.yaml` line 39, so
the Index offers the default branch again (done 2026-12-27 as #204 in the other direction).

### Backup cogs: what already shipped, and what a fork patch would still add

**Recorded 2026-12-23.** Verified against upstream GitHub and against our fork.

**The memory checks out, with a twist.** No PR is titled "backup cogs". The capability is
`redbot-setup restore` - **#6709**, merged **2026-05-13** into **3.5.25**, closing #2947
("[Backup/Downloader] Option to auto-reinstall cogs from backup"), which had carried the
**3.6.0** milestone until 2026-03-29. It is already in our fork (base tag 3.5.26) as
`a234fc1e`, alongside #6755 (repo list in the backup) and #6864 (docs on what a backup
contains). So we are not waiting on 3.6 for this: it shipped two minor releases ago, and
upstream 3.5.26 has it too.

**What it does** (`create_backup` + `restore_instance`):

- the tarball holds instance data plus `cogs/RepoManager/repos.json` - `{url, name,
  branch}` per repo - and deliberately **excludes** `CogManager/cogs/`,
  `RepoManager/repos/`, `Downloader/lib/`, `Audio/logs/`, `Lavalink.jar` and
  `__pycache__` (the comment in `create_backup` states the reason: those "can be
  reinstalled using the restore command");
- `redbot-setup restore` re-adds the repos and **reinstalls the cogs**
  (`--skip-downloader-restore` opts out; `--no-prompt` makes it scriptable).

**What it does not do** - the real opening for a fork patch:

1. **No pinned revisions.** `repos.json` records the branch, not the installed commit, so
   a restore takes whatever that branch points at now. A restore can therefore silently
   change cog code, or fail when the branch was renamed.
2. **No cog code in the tarball.** A repo that is deleted, or a private repo we lose
   access to, cannot be restored at all - #6864 documents this as a known limitation, and
   it is precisely the scenario a backup exists for.

**Why it matters to us now** (found while auditing the standby; see `dronefly-bots/docs/hosts.md`): our
failover untars the tarball with `bin/restore_redbot`, which restores *data only* - the
cog code is absent by design. The standby happens to have cogs from 2026-05, so a
failover today would come up on that stale code and nothing would say so.

**Investigate, in this order:**

1. Move the failover runbook onto `redbot-setup restore --no-prompt` instead of the
   untar path, and measure it: what it pulls, how per-repo failures surface, and what it
   does when a repo has vanished. This needs no fork patch and unblocks nothing else.
2. If (1) shows revision drift actually hurting, record **pinned revisions** at backup
   time and honour them at restore - small, well-scoped, and carryable ahead of upstream
   precisely because we will be running the fork.
3. Only then weigh embedding the cog code itself in the tarball. Self-contained backups
   that survive a deleted repo, at the cost of size, licensing questions, and staleness.

**The fork is no longer a blocker for (2) and (3).** When this was recorded the production
bots did not run the fork yet (Red 3.5.26 from PyPI, `/home/redbot/Red-DiscordBot` on
`3.5.8-fixes`), so a backup format extended only in the fork would have been a trap. The
0.7 cutover (2026-12-27) moved production and the standby onto the fork itself
(`dronefly/3.5`, both hosts - `dronefly-bots/docs/hosts.md`, *After the cutover*), so the
format is native across our fleet. A restore into stock Red would still ignore or reject
the extra data, but nothing else runs 0.7 (Downloader installs are unsupported this
series). Item (1) needs no fork patch and comes first either way.

### Standby: automate the decay (nightly refresh, weekly check_standby) and drill it

**Recorded 2026-12-23 with the standby item; the align pass is done, but the automation
is not.** The standby tracks production's `main` heads since the 0.7.1.dev1 promotion
(2027-01-02) and `check_standby` passes all 53 checks (`dronefly-bots/docs/hosts.md`).

**What remains.** (1) ~~The refresh transport and its timers.~~ **Done 2026-12-30:**
`bin/publish_standby` / `bin/apply_standby` on 10-minute systemd user timers on both
hosts (`dronefly-bots/docs/hosts.md`, *The standby sync bundle*), verified end to end
(9 repos and 2 bots per bundle, `repos: 8 updated`, `venv: synced`). (2) `bin/check_standby`
on a schedule, weekly and in the release pass, so a
gap is reported before it is needed; the checker exits non-zero, so it can gate a release.
**Implemented 2027-01-02:** `systemd/check-standby.{service,timer}` (weekly, primary only)
and the `jobs` group in `bin/check_standby`; install with
`sudo systemctl enable --now check-standby.timer` on the primary
(`dronefly-bots/docs/hosts.md`, *Scheduled host jobs*), and keep running it in the
release pass. (3) The failover
drill (`checklists/failover.toml`): stop one bot on the primary, start it on the standby,
check a command, then reverse - a standby that has never run a bot is a plan, not a
capability. (4) Housekeeping from `dronefly-bots/docs/history/cutover-0.7.md` §8: delete
`~/bin/backup_redbot.old` and `~/bin/dronefly-miner-old.sh`, and
`~/bin/backup_redbot.pre-symlink` after one clean night.

### Automatic failover and failback: UPS-armed prep, a frozen standby, and a soaked return

**Recorded 2026-12-29. Parked - a plan, nothing built.** Standby automation is on
`docs/roadmap.md`'s 0.7 ops-quality list, not scheduled. The manual runbook being automated is
`dronefly-bots/checklists/failover.toml` (3 pre-flight + 16 steps, 35-50 min, walked by hand
with `bin/run_checklist`); the topology and the cold-standby decision are in
`dronefly-bots/docs/hosts.md`. It builds on the *Standby: automate the decay* item above
(nightly refresh, scheduled `check_standby`, the drill). The scenario matrix for the manual
run-throughs and the team training - every failover case, how to stage it and what the
automation must do in it - is `dronefly-bots/docs/failover-drills.md` (drafted 2026-12-30).

**What an outage costs today.** The runbook needs a person, a shell and the better part of an
hour before anyone can talk to the bots again. The data it lands on is the newest **04:00
daily tarball**, so up to 24h of settings, aliases and user profiles are lost (`hosts.md`,
*Decisions*); the 0.7 workspace DB rides that same tarball. Nothing watches for an outage: the
first signal is someone noticing the bots have gone quiet.

**1. A UPS event on the primary does the prep while the battery still has charge.** Confirmed
2026-12-29: the primary at Halifax has a CyberPower EC650LCD under NUT, its NUT UPS name is
`ec650lcd`, and `upsc`/`upscmd` work from `synrg@bgpc` (the instant-command list is in the
reference block below). What was still unverified was the event side on `bgpc` - `upsmon`
raising `ONBATT` on mains loss, `LOWBATT`/`FSD` before shutdown and `ONLINE` on restoration,
and where its `NOTIFYCMD`/`POWERDOWNFLAG` hooks point - so checking `upsmon.conf` was step
zero.

**Step zero, answered 2026-12-30 (the event side is live).** The journal shows the hook
firing: `/etc/nut/nut-notify.sh` (a world-readable stub logging `logger -t nut-notify`,
with empty `ONBATT`/`ONLINE`/`LOWBATT` cases) ran for `ONBATT`/`ONLINE` on 2026-10-18,
11-06, 11-07, 11-20 (that one 1h07m on battery) and 11-24, and `COMMBAD`/`COMMOK` on
11-24 and 12-09 - so `NOTIFYCMD` is wired to it. `LOWBATT`/`FSD` have not been seen yet.
`upsmon.conf` itself (root:nut 0640) is not readable as `synrg`: `POWERDOWNFLAG`,
`MINSUPPLIES` and the exact `NOTIFYCMD` line still want a `sudo` read. The hook is where
the prep goes. On `ONBATT`:

- **The local fence first, because a storm that takes the power can take the uplink with it.**
  `systemctl disable` the four `red@<Bot>.service` instances and set the host's role marker to
  `standby`. That is what stops a restored primary from bringing its bots up alongside the
  standby - two live copies of the same token fight over the gateway session (`hosts.md`,
  *Decisions*) - and it costs nothing if the power comes back in ten seconds.
- **Then, as far as the link allows:** a fresh `backup_redbot` set (it already checkpoints each
  workspace DB's WAL before copying), the final one-way workspace copy (section 2), `setup.sh
  sync --from redbot@bgpc` plus `bin/check_standby` on the standby, and a notice to the
  operator that an outage is armed.

On `ONLINE` before any failover, undo the arm (re-enable the units, clear the role) - a short
dip is a non-event. On `LOWBATT`/`FSD`, finish what remains and let the system go down. None
of this decides the failover or times the shutdown: once the primary is gone the standby
cannot be told anything, so the failover decision is the standby's (section 4). Nor may
anything here be a prerequisite: a hard crash, a dead UPS or an outage that starts as a network
fault does the same job with no prep at all, only on older data.

**Reference: the primary's UPS (2026-12-29, `upscmd -l ec650lcd` on `bgpc`).** CyberPower
EC650LCD, NUT UPS name `ec650lcd`. `upscmd -l` lists the *commands the UPS accepts*, not the
events `upsmon` raises: beeper control (`beeper.enable`, `beeper.disable`, `beeper.mute`; the
`beeper.on`/`beeper.off` entries are marked obsolete), battery tests
(`test.battery.start.quick`, `test.battery.start.deep`, `test.battery.stop`), load and shutdown
control (`load.off`, `load.off.delay`, `load.on`, `load.on.delay`, `shutdown.return`,
`shutdown.stayoff`, `shutdown.stop`) and driver commands (`driver.killpower`, `driver.reload`,
`driver.reload-or-error`, `driver.reload-or-exit`).

**The edge's power is separate and unmonitored (2026-12-30).** The Bell FTH hub (with its ONT)
and `hope` sit on their own older UPS - a dumb APC with no communications channel - while
`bgpc` is on the NUT-monitored `ec650lcd`. This plan can only see the primary's events, so a
primary that still has power but has lost its internet (edge UPS down) is not a signal here
today, and the edge's runtime is unknown. An intelligent, NUT-compatible UPS for the FTH/edge
system is part of the team-operations overhaul (`dronefly-bots/docs/team-operations.md` §7); when
it exists, the prep should consume its events too. A stopgap the operator has already used (and
can reuse until then) is to hotspot `bgpc` through the operator's phone while physically attending
Halifax, to get the primary briefly operational and finish the manual failover - the last failover
needed it because the manual steps were slow, which the standby sync work removes.

What the list means for this plan:

- **The hardware and driver side exist.** NUT is installed and the UPS is supported; the
  remaining unknown is the `upsmon` side on `bgpc` (notification hook or exit script,
  `POWERDOWNFLAG`, `MINSUPPLIES`) - check `upsmon.conf` first.
- **`test.battery.start.quick` / `.deep` give the prep path a drill without an outage.** A
  battery test should raise `ONBATT` and then `ONLINE`; pair it with the failover drill (the
  *Standby: automate the decay* item) and a dry-run switch so an armed prep does not actually
  fail over. Whether this model reports `OB` during a test is one of the things the drill
  settles.
- **`shutdown.return` and `shutdown.stayoff` exist, so NUT's own low-battery path has the
  command it needs** (cut the load and return when power is back, or remain off). The failover
  script still does not command the UPS: the primary shuts itself down on `LOWBATT`/`FSD` and
  the standby's poll decides the rest. `shutdown.stayoff` is a last resort for keeping a
  misbehaving primary off, and a manual one.
- **`shutdown.stop`, `load.on` and `load.on.delay` exist for cancelling** a UPS-initiated
  shutdown when `ONLINE` arrives before the failover (the disarm above) - the UPS-side
  counterpart of re-enabling the units. `load.on.delay` could also give a returning primary a
  boot delay, but nothing needs it while the host comes up on mains and the boot guard holds
  the bots.
- **`beeper.mute`** is the only cosmetic entry - worth a line in the prep if the alarms are
  loud through a long outage.

**2. One-way workspace continuity, primary -> standby.** The state that has to survive the gap
is the permanent workspace data in each instance's `workspace.db` - the `scopes`, `scope_links`,
`scoped_settings`, `scoped_aliases`, `user_profiles` and `scope_memberships` tables, plus
`schema_meta` for the version. The housekeeping table, `menu_sessions`, is excluded; the schema
comment already calls it "per-instance runtime state, never exported". The copy keeps
`red_import_done` (a `scoped_settings` row in the `("workspace", "global")` scope) with it, so
the standby does not re-import the frozen `settings.json` over the top of the carried data -
the standing rule for that cookie.

- **Direction is one way, primary -> standby.** Nothing the standby holds is merged back; the
  standby is a copy, so there is no conflict rule to invent, and the return (section 5) is the
  same operation in reverse.
- **How:** the standby is cold, so the sync replaces its `workspace.db` rather than replicating
  into a live one - checkpoint the primary's DB (`PRAGMA wal_checkpoint(TRUNCATE)`, as
  `backup_redbot` does), copy the file, delete `menu_sessions` from the copy. No row-level
  replication is needed for six small tables. Both hosts must be on the same schema version,
  which `check_standby`/`setup.sh sync` already assert; `SchemaVersionError` refuses a DB from
  newer code, and older code on a newer DB is the same failure.
- **Cadence:** the daily tarball is the fallback, not the continuity. The routine sync should be
  far more frequent than nightly (and is cheap next to a tarball), and the UPS prep forces one
  final run; together they bound what a failover can lose to minutes instead of a day. A stale
  or failed sync belongs in `bin/check_standby`: the 2026-12-21 frozen-mirror bug is exactly
  what a silent gap looks like.
- **Not covered:** Red's per-instance JSON (`core/settings.json`, the cogs' settings,
  `Downloader/settings.json`) lives outside `workspace.db` and still comes from the newest
  tarball, which is what the prep's forced backup is for. Reinstalling the cog code at restore
  is the *Backup cogs* item above and is still unsolved here.

- **Transport: publish on the primary, apply on the standby (decided and implemented
  2026-12-30).** The network is one-way, and the sync is built to that. `bgpc` is LAN-only
  (public reachability means a port forward on the Bell FTH hub, not set up;
  `team-operations.md` keeps `hope` out
  of plans) while `atutuwej` is public, and the direction that works is primary -> standby:
  `backup_redbot` rsyncs to it as `redbot` every night and `check_standby` ssh's in as
  `synrg`. Standby -> primary - what `setup.sh sync --from redbot@bgpc` and a standalone pull
  of `workspace.db` need - is the missing direction (`team-operations.md` finding 5). Two
  shapes were considered and rejected: a tunnel across `hope` (the operator's personal jump,
  on the unmonitored edge UPS that dies first, and it would exist only when a person sets it
  up) and a push that runs the sync from the primary (it cannot deliver when the primary is
  the thing that died - the case the standby exists for). So the transfer stays one-way and
  the decision splits in two: **publish** on the primary, **apply** on the standby.
  - **Publish** - `bin/publish_standby`, on the systemd user timer `standby-publish.timer`
    (redbot on `bgpc`, every 10 minutes; a separate workspace-only job, not part of
    `backup_redbot`'s 04:00 run - the tarball stays the fallback). It writes a bundle: per
    bot the checkpointed `workspace.db` with `menu_sessions` dropped (when the table
    exists - production's schema-5 DB predates it), plus `deployed.json` - per repo the
    branch, HEAD and origin (the three calls `setup.sh sync --from` makes today), per bot
    the schema version and the snapshot's sha256, and a publish id and timestamp. One
    `rsync` to the standby over the same host, user, key and invocation `backup_redbot`
    already uses: no new ingress, no port forward, no `hope`. A failed snapshot publishes
    nothing - the previous bundle stays whole.
  - **Apply** - `bin/apply_standby`, on `standby-apply.timer` (redbot on the standby,
    every 10 minutes, two after the publish tick): read the manifest locally, fetch and
    check out the refs from origin as `sync` does today, `uv sync --locked` when a
    checkout changed, refuse on a schema mismatch, replace each cold instance's DB
    atomically. It reconciles rather than replays - a run the standby already matches does
    nothing, no applied-id bookkeeping - and needs no link to the primary, so the last
    bundle is replayable after the primary is gone, the property a pull cannot have at
    failover. It refuses while a Red instance runs on the host and, changing nothing
    further, on a dirty checkout, an unpushed commit or a bundle sha256 mismatch (a torn
    or incomplete bundle).
  - **`--from host` stays.** The WireGuard overlay (`team-operations.md`) is the eventual
    path that makes the original pull work, and then `--from` is just another ref source.
    `bin/check_standby` reads the same manifest - the bundle-age check and the repo
    comparison against it, in place of its live ssh ref-reads. A manifest published to
    the origin rather than the mirror - a deploy record, and the pinned-revision record
    the *Backup cogs* item wants - is a later addition, not this.

**3. No revived persistent interactions on the standby (decided).** Posted-menu state is not
carried to the standby. The operator's bias, recorded as the plan's rule: the discontinuity a
failover imposes - minutes between the interaction that posted a menu and the process that
would have to honour the next press - invites odd behaviour if the old sessions were revived.
What is left behind is `menu_sessions`, the compressed state of posted `TaxonMenu`/`CountMenu`
messages that lets their buttons survive a **process restart on the same host**
(`inatcog.menu_sessions` restores unexpired rows in `initialize()`, with `MENU_SESSION_VERSION`,
remaining lifetime and the stale-menu seal). That machinery assumes the same host's message
and author caches and the same process lineage; the standby has none of them, and the rows
still in-window are the worst ones to guess at. So the housekeeping table is never carried
across a host move in either direction - the rule is "the permanent tables move,
`menu_sessions` does not" - and the standby starts with it empty. Consequence, accepted: a
pre-outage menu's button fails at Discord the way an expired one already does; menus posted on
the standby work normally, because only permanent state is frozen (section 4).

**4. Failover, run on the standby: freeze first, then carry, then start.** Trigger: the outage
is armed (section 1) and the primary is unreachable past a threshold, or the primary's
`LOWBATT` was signalled.

1. **Freeze persisted changes, before copying anything.** The failover procedure, run on the
   backup host, freezes *permanent* workspace writes for the duration of the outage, so the
   standby's permanent state stays identical to the frozen snapshot and there is nothing to
   merge when the primary comes back. Housekeeping (`menu_sessions`, runtime rows) is not
   frozen - the outage should not also cost people the menus they post on the standby. The
   fence is one workspace-level marker honoured where permanent writes already go through
   `WorkspaceConfig` and the core `WorkspaceController` (the layer the `red_import_done`
   cookie uses), not a check per command, so every caller is covered. A refused write must be
   an honest bot reply - the bot is on the standby and setting changes are paused - never a
   silent no-op.
2. **Carry** the last one-way snapshot (section 2), with `menu_sessions` dropped.
3. **Then the rest of the runbook**: restore the non-workspace data from the newest tarball,
   `redbot-setup restore` for the cog code, refs and venv as the existing `env.*` steps do,
   start one instance and prove it. Set this host's role marker to `primary`.

Where the fence lives must not let it ride the one-way copy into the primary: a fence stored
as a row in `scoped_settings` would be carried and freeze the primary on failback. A control
file in the instance data dir, or a table outside the carried set, is the shape; settle it
with the implementation.

**5. Watching for the primary, the soak, and the failback.** While the standby serves, it polls
the primary: ssh answers (the existing pre-flight's check), the primary's UPS reports on-line
(`upsc ec650lcd` shows `OL`, not `OB`/`LB`/`FSD`), and its boot id is unchanged - optionally
that the primary still reaches Discord. All of it
must hold *continuously* for a configured soak (`soak_minutes`), and any `ONBATT` or reboot
restarts the clock. The reason for the soak is the scenario this plan exists for: in a
storm-generated outage the first restoration of power is routinely followed by another drop,
so "it answered for a minute" is not the host being back. The length is a parameter to choose
from the outages actually seen, long enough to have covered the restoration gaps.

Once the soak passes, fail back:

- **Stop the standby's four instances first, then start the primary's.** The order in the brief
  ("bring up the primary bots, then take down the standby ones") cannot be literal: the same
  token live on both hosts flaps the gateway session, so the standby must be down before the
  primary's units start (the same rule as preflight 1).
- **Confirm the primary has the snapshot the outage ran on** - the file the standby served. If
  the crash cost the primary its last writes, carry the standby's snapshot back in the same
  one-way operation before starting anything.
- **Bring the primary up and prove it** (the runbook's `start.banner`/`start.command`), then
  return the standby to its cold, aligned state (backup/monitor cron republished, `setup.sh
  sync`, `check_standby` clean).
- **Unfreeze last.** Permanent workspace changes are accepted again only once the primary is
  proven to serve, with the standby's copy aligned from it. A failback that hangs halfway
  leaves the bots readable rather than half-open for writes.

**The standby cannot poll the primary (2026-12-30).** `bgpc` is LAN-only and the standby
has no route to it - `ssh redbot@bgpc` from the standby fails on the name alone, whether
the primary is up or down (verified) - so section 4's "primary unreachable past a
threshold", this section's live poll and `failover.toml`'s old pre-flight cannot be the
standby's signal on this network. The signal has to ride the bundle stream instead: the
publish is a 10-minute heartbeat; the prep writes `armed` (with the primary's own `upsc`
state and boot id) into the manifest; silence past the threshold is "gone or cut off"
and resumed publishes with `OL` are "back". The runbook's pre-flight now reads the
bundle age and leaves the final confirmation to a session that can reach `bgpc` (the LAN,
a hotspot, hope). Widen the bundle for the heartbeat and settle the split-brain guard
with it. **Decided 2026-12-30:** a WireGuard overlay with the standby as hub
(`dronefly-bots/docs/standby-overlay.md`) - once it is up, the standby's live poll works
over `10.254.0.11`; the heartbeat in the bundle stays as the layer that survives the
overlay being down.

**The hard part: one live host per token, and no split brain.** The manual guard is preflight 1
("if the primary answers, stop here"); the only host-role check in the repo today is
`bin/restore_redbot`'s `hostname = bgpc` refusal. Three pieces are fixed above - disable the
primary's units at prep; a role marker per host; a boot-time guard (`ExecStartPre`) that
refuses to start unless this host's marker says it serves, covering the unprepped crash where
the units were still enabled and systemd starts them on restore. The hole is a partition where
both hosts think they serve: the primary never saw the prep (so its marker is still `primary`),
the standby times out and takes over, and both pass their own marker check. Closing it needs a
mutual check or a lease - the boot guard asks the standby whether it is serving and fails
closed if it cannot find out - and an unreachable threshold long enough that a slow link is
not a dead host. Settle that first; the rest is bookkeeping.

**Where it would live.** Scripts and units in `dronefly-bots/bin/` and `dronefly-bots/systemd/`
(next to `check_standby`, `backup_redbot`, `run_checklist`), the freeze enforcement in
`dronefly-core`'s workspace controller with the refusal text in `inatcog`, and tests in both.
`checklists/failover.toml` stays as the manual override and the drill, with the steps
automation takes removed; `bin/check_standby` grows checks for sync age, role markers, fence
state and the expected unit enablement; `dronefly-bots/docs/hosts.md` gains the roles and the
automatic path in the same change.

**Decisions to make when it is picked up.**

- **Freeze: refuse permanent writes on the standby (as planned) or queue them for the unfreeze?**
  Refusing keeps the one-way copy exact and the failback trivial; queueing gives users their
  settings changes during an outage but reintroduces a merge.
- **Automatic failover, or an operator confirm?** And if automatic, the split-brain guard above.
- **The soak length**, and whether a host running on battery counts as "back" (it should not).
- **Whether the UPS events reach the standby at all** - the storm may cut the uplink before the
  power - and what the standby does when the prep never arrived (fail over on the timeout, on
  the older snapshot).
- **Sync cadence and transport**: decided and implemented (section 2) - publish and apply
  as 10-minute systemd user timers.
- **The user-facing side of the freeze**: which commands a paused permanent write affects, the
  wording, and the notice that the bots are on the standby.

### Team-maintained operations: a WireGuard overlay, per-bot workspaces, containerised production

**Recorded 2026-12-30. Parked - a plan, nothing built.** The design, the verified state of
`bgpc`/`hope`/`atutuwej`, the access matrix and the phased order of work are in
`dronefly-bots/docs/team-operations.md`; this is the pointer.

It covers: a dedicated WireGuard overlay (10.254.0.0/24) with `bgpc` as the hub - the
Bell-supplied FTH hub can forward a UDP port to it, so `hope` (only the operator's personal SSH
jump today) stays out of the plan; **one Unix account and one workspace per production bot**, so a
fork or dependency bump can be staged on one bot instead of hitting all four at once (the
2026-12-28 `wikipedia` breakage is the motivating case; automation makes four workspaces no more
work than one); production in Docker on `bgpc`, started through the same `red@<Bot>.service`
names the standby uses; and per-person team accounts on `bgpc` with the standby's `systemctl`
verbs and none of `redbot`/`docker`/root. `atutuwej` stays native systemd, and its existing
team SSH + sudoers is left as it is.

Two findings besides the design: the Discord token is at rest in `core/settings.json` (0644 in a
0755 home, and Red's JSON driver replaces the file, so a file chmod would not stick - the
directory must be `0700`), and the `docker` group is root-equivalent, so the team never gets it.
A constraint the split must respect: Dronefly and SeedWasp share the iNaturalist rate limiter
today (a SQLite DB + file lock under `dronefly-core`'s per-home data dir), so splitting accounts
would split the quota; four options are recorded (separate iNat quota pools, another backend,
one shared SQLite dir, or leaving those two on one account), and the last two are the practical
near-term choices. Where the standby lives is also open: `atutuwej` today, or an offer to
colocate it at a Dronefly development team member's home facility in BC (more stable power,
could be containerised; the operator's bias is to keep Halifax primary and move the standby,
and that member would join the team). One hardware item sits alongside it: the FTH/edge system
(the Bell hub, its ONT and `hope`) is on an old dumb UPS with no monitoring, so the UPS-armed
failover plan cannot see it - replacing it with an intelligent UPS is part of the overhaul. The
eleven open questions (hub, account names, deploy rights, host shell/`hidepid`, standby
workspace shape, journal access, backup sets, unit names, the rate limiter, standby host, edge
UPS) are listed in the doc.

### Dumbo and Polistes third-party cogs: smoke test on the fork

**Recorded 2026-12-27; automated and outbound-API pass done 2026-12-29.** Both were
restarted on 0.7 last and their cogs updated to the repo heads (`dronefly-bots` README),
and all their cogs load - but their *own* cog sets were never exercised by `cogs.toml`,
which covers Dronefly's and SeedWasp's set. On 2026-12-29 `check_cogs --resolve 3.12 3.13
3.14` is all ok on both (Dumbo 23 installed with `wdict` idle, Polistes 11) and every
outbound API their extra cogs call was probed with the fork's aiohttp; the results and
dispositions are in `dronefly-bots/docs/third-party-cogs.md` (auxiliary-bot runtime pass).
Nothing fork-related broke: the findings are pre-existing upstream breakage (`dictionary`'s
intermittent HTML, `aiart`'s dead backends, two `randimals` commands).

**What remains.** The manual half (`checklists/cogs.toml`) has still not been walked on
Dumbo or Polistes - a command per cog, plus listeners and loops across a restart and a soak
day. They are best-effort for 0.7, so it stays parked until one of their cogs is needed.

### Alert when Apis loses a privileged intent

**Recorded 2026-12-23.**

**Why.** `inatcog/intents.py` logs one warning per missing optional privileged intent at
startup, but nothing watches it. Apis is the instance the release checklists use for the
*enabled* half (`dronefly-bots/checklists/intents.toml`, section 3), and it keeps `Guild
Members` / `Message Content` only because it stays a small bot. Reaching 10,000 users,
which triggers Discord's privileged-intent review (irreversible once triggered), or being
removed and re-invited to a server, takes them away silently - and today the first signal is a checklist pre-flight,
i.e. during a release instead of before one.

**What.** A daily check that pages on any `privileged intent` line from the Apis journal:

```
journalctl -u red@Apis --since '-1 day' | grep 'privileged intent'
```

Put it where the other instance health checks live, and give any future load-bearing
instance the same treatment.

**Then.** Cite the alert from `intents.toml` pre-flight step 2 instead of leaving the
tester to grep by hand.

**Done 2027-01-02:** `bin/check_intents` (exit 0 clear, 1 warning, 2 no log) and
`systemd/check-intents.{service,timer}` (daily user timer for the Apis owner), cited from
`intents.toml` pre-flight step 2. Apis is a *console* instance (`bin/apis.sh`), so the
check reads Red's per-instance `latest.log`/`previous.log` rather than journald; the
`journalctl -u red@<Bot>` case the item originally sketched is `--journal-unit red@<Bot>`
(plus `--since`), for an instance that runs under `red@.service`. **Remaining:** install
and enable the user timer on the dev host (`loginctl enable-linger` for the Apis owner),
per `hosts.md` *Scheduled host jobs*.

### Merge SeedWasp onto Dronefly

**Recorded 2026-12-25 (corrected the same day). Deferred until well after 0.7, and not
urgent.** Not opposed, but it needs a **verified** bot first, in Discord's sense: bot
verification, which requires a team-maintained bot and is what lets a bot be on more than
100 servers. None of our bots is verified. It has nothing to do with privileged-intents
approval, which is a separate gate triggered at 10,000 users (see `.clinerules`); Dronefly
already went through that one.

**Why it is not urgent (operator's policy, 2026-12-25).** When someone asks to add Dronefly
to their server, the default is permission to invite SeedWasp only, and only for a server
that is small (checked against the per-server stats logged to a mods-only channel in the
Dronefly support server). That, plus gradual attrition of servers from Dronefly, keeps both
the individual and the combined server counts low enough that a merge has not been pressing.

My arithmetic, not the operator's reasoning: Dronefly's 71 servers plus SeedWasp's 54 is
125 if none overlap, over 100, and about 13,800 members before any overlap. So absorbing
SeedWasp would push the receiving bot past 100 servers, which is where verification
matters, and past 10,000 users. Check that against Discord's rules before planning on it.

Until then SeedWasp keeps running the same cogs as Dronefly from the same repos; it went
through the 0.7 cutover with Dronefly on 2026-12-27. Note that SeedWasp is where new servers land, so
it is the bot whose user count is allowed to move; watching it against 10,000 is the
operator's call, made by hand.

Its old stated purpose, "test instance for the Red 3.5 / discord.py 2.0 migration", is
history: it has end users now.

### Help and user documentation: standards, and how much is "just enough"

**Recorded 2026-12-24. Deferred, low priority - a direction, not a plan.** Nothing here is
scheduled; it records the reasoning so the next person to ask "should we write more help?"
starts from the conclusion instead of rediscovering it.

**What exists today, and what it does not cover.** The truncation guardrail
(`dronefly/scripts/check_help_limits.py`, its `help_limits_baseline.txt`, the pre-commit
hook and `inatcog/tests/test_help_limits.py`) stops help generated from docstrings from
silently exceeding Red's embed limits, so over-long help cannot creep into the code
unnoticed. It says nothing about *how much* help a command should carry or what belongs in
help at all. That larger question is this item.

**Why not the usual answer.** Some cog authors keep a full documentation site (GitHub pages,
readthedocs) with sections that each command's help links to. Their work is admirable, but
it is not the direction here, for three reasons:

1. **Help is losing value as app commands grow.** Command help is message-command shaped
   by history. App (slash) commands are meant to be self-explanatory - parameters,
   descriptions and autocomplete are the documentation - so they need far less reference
   text. Better help can even work against us: a user who reads the help pages is steered
   to the message-based commands and never discovers how much easier the app commands are.
   We are **not** proposing to mention both in the help; the point is that every increment
   of slash-command adoption lowers the return on elaborate help docstrings.
2. **The worthier goal is self-explanatory commands.** Put the effort into names,
   parameter descriptions, defaults, autocomplete and error messages that say what to do
   next, so that discovery happens by using the bot rather than by reading about it.
3. **People do not read.** Even readers in a hurry for one answer will ask someone else if
   the first page they open does not give it. Observed over time: members rarely open
   command help, and almost never a subcommand page; most type `,help` once and never
   again. Help designed for thorough readers serves very few people.

**Standing guidance until this is picked up.**

- Keep help to the barest that a user needs; if a command needs a long explanation, first
  ask whether the command (its name, parameters, output or errors) should change instead.
- Prefer improving the command's own self-description (app command parameter
  descriptions, autocomplete, actionable error text) over adding docstring text.
- Do not build a documentation site, or link command help out to one, on the strength of
  this item. Staying under the limits is the guardrail's job; "just enough" is a design
  judgement.

**When this is revisited.** The project is mature enough to need real user documentation,
and the intent is to fill that gap eventually - just not yet. The open questions then are:
a short standard for what a help docstring must contain (one summary line, the arguments
that are not obvious, at most one example); where task-oriented, "how do I..." material
lives for the users who do want it; and whether the app-command parameter descriptions are
audited for the same "just enough" standard as the docstrings.

### Refresh documentation screenshots and the participant guide (later 0.7.x)

**Recorded 2026-12-30. Parked for a later `0.7.1.devN`.** The 2026-12-29 text pass
(`dronefly-doc` `f11ac78`) replaced reaction-menu wording in the participant guide with
the component buttons and select controls, but the embedded screenshots still show the
old reaction-based UI. The docs site is due a refresh of those images (and its general
presentation) after the 0.7.1 menu work settles.

**What is dated.** `dronefly-doc/docs/guide_for_participants.rst` embeds 73 images from
`docs/Pictures/` (many with LibreOffice export-ID names, plus `tab.jpg`,
`searchplace.JPG`, `inatyear.jpg`, `bonapkey.jpg`, `mapkey.png`, `frenchweather.jpg`).
The reaction-era screenshots include the taxon display buttons (`|image15|`,
`|image16|` show the reaction row under the taxon image and `|image17|`-`|image21|`
are the old reaction icons), the `,tab` example `|image69|` (`tab.jpg`, with the old
`#` and emoji reactions), and `|image67|` (`searchplace.JPG`, a 2020 screenshot of the
old `,s place` command with A/B reactions). The wiki `Home`/`Server-owner-guide` and
`dronefly-bots` docs have no reaction-era images; this is primarily `dronefly-doc`.

**Decisions so far (2027-01-02, operator over the plan; the rest is still under
review):**

- Screenshots are taken on **Dronefly** (the production bot - "the star of the show"),
  not on Apis/CuckooBee as the earlier "when picked up" note said.
- **Discord Basics**: drop the 12 Discord-client screenshots (they oriented iNat members
  who had never used Discord, from the days of the server's VC events) and point at
  Discord's own documentation instead.
- **Set Up Your Roles**: no screenshot (the role buttons are Polistes; text is enough).
- **Participating**: no channel-by-channel screenshots.
- Proposal still to review: a canonical Dronefly tour in its own page (the
  `dronefly_bot.rst` TODO) with ~9 assets (stills plus 3 GIFs of the interactive menus),
  the participant guide trimmed to server material and Dumbo/other-bot screenshots
  dropped, appendices A-B as text, the icon legend kept, and a `screenshots.toml`
  checklist on Dronefly (~20 min core pass) plus an image-reference/size guard.

**When picked up:**

- Take fresh screenshots on **Dronefly** for the taxon display buttons, `,tab`/paging,
  search results/select and any other affected examples.
- Replace the affected files in `docs/Pictures/`, update the `.. |imageN|` substitutions
  and captions in `guide_for_participants.rst`, and check the command examples around
  them against the current commands.
- Prefer descriptive filenames for new images and remove superseded ones.
- Rebuild the Sphinx docs and check for missing/extra images and warnings.
- This is the concrete first piece of the roadmap's "later docs/checklist maintenance"
  candidate for `0.7.1.devN`; a wider docs refresh can follow if needed.

### Our own stats module instead of relying on commandstats

**Recorded 2026-12-27**, prompted by the reaction-button `react …` failure (closed as obsolete
when the reaction menus were retired in 0.7.1). Direction, not a plan: nothing here is
scheduled for 0.7.

**Why.** `commandstats` (Flare-Cogs) is a thin event bridge: our cog calls
`bot.dispatch("commandstats_action", ctx)` from three listener sites and five reaction branches
(`inatcog/listeners.py`), and the cog's `on_commandstats_action` calls
`record(str(ctx.command), ctx.guild)`. That buys a **name and a count**, per guild and global,
plus a session cache - nothing else. Two consequences:

1. **It is fragile where it is thinnest.** The recording path has several silent drop points
   (emoji mapping, `bot.cached_messages`, `reaction.me`, the embed guard - see the entry above),
   so an event that is dispatched can vanish without a log line. Nothing asserts that a counter
   moved, so the breakage went unnoticed for a long time.
2. **It is coarse where we would want detail.** There is no room for what Dronefly actually
   wants to know: which Dronefly actions are used (commands, reaction-menu actions, lookups,
   autocomplete), how often, how well (cache hits, iNat call outcomes, latency), and whether the
   recorder is alive at all.

**And we do not use it.** The counts are collected constantly and read rarely - only when a
usage question or a release checklist forces it. That is how the `react` rows broke on Dronefly
without anyone noticing. It is worth keeping for what it is good at - counting third-party
command usage - but it should stop being the only place our own numbers live.

**What to build (tentative).** A small stats surface we own:
- **recording** of Dronefly actions from one place in the cog, cheap enough to call on hot
  paths; ideally a helper that also works from a `PartialContext` (which is what the reaction
  and listener paths have);
- **reading**: an owner-only command (and maybe `dronefly-cli`) that answers "what has been
  used since <time>", so the numbers are actually looked at;
- **a liveness self-check**: a line in the status/health output that shows the counters moved,
  so a silent breakage is visible next time - the lesson from this one.

**Decisions to make when it is picked up:**
- **Where it lives / stores.** `dronefly-core` owns it if it is portable (`dronefly-bots` and any
  non-Red port can use it); the store is either a new table in the workspace DB (schema v6, and
  it rides in Red's backup with the rest of the instance data) or a separate `stats.db` per
  instance (no schema coupling, but outside the workspace DB's lifecycle and backup story).
  Schema v5 is deployed by 0.7, so a v6 bump is a real cost and belongs after the cutover.
- **What is counted.** Counters only, no per-user rows (keeps it clear of Red's
  `red_delete_data_for_user` obligations); whether to keep timestamps for time-windowed
  queries, and if so the retention.
- **Cost.** The recorder must not add an await-heavy call to message listeners; a counter
  increment with a batched flush is the shape to aim for.
- **Relationship to `commandstats`.** It stays installed for third-party command usage counts;
  whether the `inatcog` -> `commandstats` bridge stays for its command counts or is dropped in
  favour of our own counters is an open question. The reaction menus and their branches were
  retired in 0.7.1 (`docs/reaction-menus.md`), leaving only the command/listener dispatches.

**Where it points.** `dronefly-bots/docs/third-party-cogs.md`'s inventory already has `commandstats` as
**inline - collect our own command stats**; this item is that work made concrete. Note also that
`dronefly-bots/docs/third-party-cogs.md` leans on `commandstats` to "quantify usage before deciding" which cogs to
shed - our own stats module would make that argument cheaper and more reliable.

### Non-Discord permission enforcement and the known-in default switch

**Recorded 2026-12-26.** `dronefly/core/permissions.py` maps the three `manage_*` capabilities
to their role settings and grant policy, and provides `membership_role_holder()` /
`membership_known_in()` for ports without Discord. Nothing calls the resolvers yet:
`dronefly-cli` has no place/project alias-write commands, and Bombus is still on the
pre-workspace API.

**When the CLI gains writable aliases:** wire `check_capability()` with the membership resolvers,
and decide how a manager role is granted in a non-Discord workspace (today the only shape is a
`scope_memberships` row with `role = "manager"`; there is no command to grant or revoke membership
roles). Discord admin/mod-gated commands stay port-level; there is no plan for a cross-port model
of those yet.

**Optional: an explicit "trust known_in" setting.** The switch is currently implicit - leaving
`manage_places_role` / `manage_projects_role` unset is how a server trusts users known in the
server. It is deliberate and documented in the `inat set` help; reconsider only if the implicit
form proves confusing in a checklist or support context.

### Natural-language query parsing: the lark sketch and the slash-command direction

**Recorded 2026-12-27**, when closing out the `lark-parser` branch.

**What existed.** The branch (`dronefly-core`, tip `8263f55`, 2023-12-17) had exactly one commit
of its own, `6e01ca6` (2023-02-25) - "Initial version of lark-parser grammar" - adding a 36-line
`dronefly/core/parsers/natural.lark` sketch (reproduced below) and the `lark` dependency. Nothing
imported it; the branch's other two commits were already on `main`. The branch was deleted with
the other superseded ones (SHA in `dronefly-bots/docs/history/cutover-0.7.md`), and the sketch is copied here so it is not
lost to git GC.

**The complaint.** The free-text query grammar is hand-rolled and brittle:
`dronefly-core/dronefly/core/parsers/natural.py` (~224 lines), `unixlike.py` (~176) and
`url.py` (~81) - macros, option keywords, taxon selectors, quoted phrases. The idea was to move
to a real grammar (`lark`) instead of ad-hoc scanning.

**The direction actually taken.** Better slash commands - explicit parameters, autocomplete and
descriptions - so there is less free text to parse in the first place. That is where the effort
went, which is why this stays parked.

**When to revisit.** Only if slash-command coverage stalls while free text is still the main
input surface. Then choose between a `lark` grammar (a dependency, error messages, performance,
learning curve) and a tokenizer rework of `natural.py` + `unixlike.py`. Not a priority.

```lark
%import common.INT
%import common.LETTER
%import unicode.WS

OPTION_KEYWORD: /by|id-by|not-by|except-by|from|in-prj|on|since|until|added-on|added-since|added-until|opt|rank|with|per/i
MACRO: /rg|nid|oldest|newest|reverse|my|home|faves|spp|species|unseen/i
GROUP: /unknown|waspsonly|mothsonly|herps|lichenish|nonflowering|nonvascular|inverts|seaslugs|allfish/i
KEYWORDS: OPTION_KEYWORD | MACRO | GROUP
UNQUOTED_WORD: /\w+/ui
FOUR_LETTER_CODE: LETTER ~ 4

start: macros (WS taxon_selector_list)? (WS options)? | options | taxon_selector_list (WS options)*

macros: MACRO (WS MACRO)*

options: option (WS option)*

option: MACRO | GROUP | (OPTION_KEYWORD WS option_words)

taxon_selector_list: taxon_selector ("," taxon_selector)*

taxon_selector: id | GROUP | (taxon_words (WS in_selector)?)

taxon_words: FOUR_LETTER_CODE | option_words

option_words: phrase_or_word (WS phrase_or_word)*

phrase_or_word: phrase | UNQUOTED_WORD

id: INT

in_selector: "in" WS taxon_words

phrase: "\"" words? "\""

words: UNQUOTED_WORD (WS UNQUOTED_WORD)*
```

### Miner refresh as a systemd timer, and other outside-of-dev lifecycle jobs

**Recorded 2026-12-28. Parked.** The bot hosts start services with systemd
(`dronefly-bots/systemd/red@.service` + `red.env`, one `red@<Bot>.service` per instance) but
every *scheduled* job is still a hand-maintained user crontab:

- **Miner rebuild** - `redbot`'s crontab runs `~/bin/dronefly-miner.sh` at 01:00 daily, which
  runs `nice -n 19 ... uv run dronefly-miner build` with output to
  `~/.local/share/dronefly-miner/build.log` (the recipe is `dronefly-miner/README.md`
  *Example scheduled build*, which still names a stale `/home/synrg/.local/bin/uv`). The
  developer's own `synrg` account keeps the same sort of entry for the dev instances. Nothing
  compares those crontabs between hosts or records them in the repo.
- **Nightly backup** - `~/bin/backup_redbot` at 04:00, also a crontab entry
  (`dronefly-bots/README.md`, `checklists/failover.toml` `publish.cron`).
- **Standby** - nothing schedules the miner build there: `hosts.md` step 6 rebuilds `taxa.db`
  by hand and `failover.toml` `publish.cron` tells the operator to copy the primary's crontab
  entries (including the miner rebuild). `bin/check_standby` checks only that `taxa.db` exists
  and is non-empty (~line 246), not how old it is.

**Why it matters.** A stale `taxa.db` degrades autocomplete silently - no log line, no alert -
and a failover onto a standby whose DB was never refreshed inherits the staleness. Scheduled
jobs that live only in `crontab -l` are invisible to `check_standby`, the release checklists
and git; the 2026-12-21 frozen-mirror bug (cron exited 0 for days) is the same class of
failure - nothing asserted freshness.

**When picked up** (the miner timer; the backup job is the obvious second candidate - decide
whether to fold it in or keep the scope explicit): **decided 2027-01-02 - the backup is
folded in** as `backup-redbot.timer` (04:00, `bin/backup_redbot`), so no crontab entries
remain on the bot hosts.

1. Add `dronefly-bots/systemd/dronefly-miner.service` + `dronefly-miner.timer` next to
   `red@.service`: `User=redbot`, `Nice=19`, `After=`/`Wants=network-online.target`,
   `Persistent=true`, daily 01:00 local, logs to the journal instead of `build.log`.
   ExecStart goes through the monorepo venv because production runs the unreleased set:
   `uv run --directory /home/redbot/dronefly-monorepo dronefly-miner build`. The
   standalone-user form (`uvx dronefly-miner build`) is not the fleet's.
   **Done 2027-01-02.**
2. Install and `systemctl enable --now` it on both primary and standby; update `hosts.md`
   (*Keeping it ready*, step 6) and change `failover.toml` `publish.cron` to enable the timer
   instead of copying crontab lines. Delete `~/bin/dronefly-miner.sh` (and the
   `~/bin/dronefly-miner-old.sh` housekeeping item) once the timer is live.
   **Docs done 2027-01-02** (`hosts.md` *Scheduled host jobs* + steps 3 and 6,
   `failover.toml` `publish.cron`); the **units are installed** on both hosts
   (`dronefly-miner.timer` enabled, `check-standby.timer` on the primary; `check_standby`
   is 58 checks). **Open:** the standby's first rebuild (`sudo systemctl start
   dronefly-miner` - a freshly enabled timer does not backfill) and deleting the old
   `~/bin/dronefly-miner.sh` crontab entry on the primary.
3. Replace the crontab recipe in `dronefly-miner/README.md` with the unit install (or point
   at `dronefly-bots/systemd/`) and fix its stale `uv` path.
   **Done 2027-01-02** - and it points at `scripts/dronefly-miner.sh` for a host without the
   fleet checkout.
4. Extend `bin/check_standby` with a `taxa.db` age check and/or the timer's enabled state on
   both hosts, so freshness is measured like the rest of the standby.
   **Done 2027-01-02:** the `jobs` group - `dronefly-miner.timer` enabled on both hosts, the
   primary's `check-standby.timer` enabled, and `taxa.db` no older than 35 days on both
   hosts.
5. Open decisions: how the dev host's `synrg` DB is scheduled (user unit with lingering, a
   `miner@.service` template on `User=%i`, or leave `synrg`'s cron alone); and whether
   `setup.sh` grows a task for this - it deliberately touches no systemd units (`cmd_sync`
   says so), and `setup.sh` is a workspace tool assuming sibling checkouts, so a `setup.sh`
   task would be a check/report, not the lifecycle mechanism for standalone users. (The
   dev host's current `synrg` cron entry is broken anyway: `scripts/dronefly-miner.sh`
   defaults `REPO_DIR` to `$HOME/dronefly-monorepo`, which moved to `~/work`.)

**Reversed for the standby (2027-01-02):** the standby is not to build `taxa.db` at all.
`atutuwej` is an 80 GB disk / 4 GB RAM / 2 vCPU VPS, the build needs ~30 GiB of disk while
downloading, and the ~29 GB observation archive cache is dead weight on a cold standby for
a database under 800 MB. The primary pushes its built `taxa.db` after the nightly build
instead (it already builds it; over FTH the upload beats a standby rebuild). So the
standby's `dronefly-miner.timer` comes out, the archives are deleted there, and the `jobs`
checks change with it - see `docs/roadmap.md`, the `0.7.1.dev2` scope. The open standby
rebuild in step 2 is superseded by the first push. **Scripts done 2027-01-02:**
`bin/push_taxa_db`, `bin/refresh_taxa_db_copies`, `taxa-push.{service,timer}`, and the
`jobs` checks (miner and push timers on the primary, no miner timer on the standby,
standby `taxa.db` sha256 equal to the primary's, each `taxa-<Instance>.db` copy equal to
its host's master). **Corrected the same day:** the standby needs the per-instance
`taxa-<Instance>.db` copies too, not just `taxa.db` - `inatcog` opens an instance's own
copy when one exists and reloads it on an mtime change, so a stale copy wins over a fresh
master. `bin/refresh_taxa_db_copies` refreshes them (content-checked - size then sha256,
not mtime, since a mirrored master keeps the primary's older mtime - byte-identical and
atomic) as `ExecStartPost=` of `dronefly-miner.service` on the primary - the crontab
wrapper the timer replaced had been the only thing doing that - and from
`bin/push_taxa_db` on the standby, which passes the primary's copy names (`--copies`) so
a missing copy is created and an extra one fails the push. Only `inatcog` instances have
a copy (Dronefly and SeedWasp; Dumbo and Polistes never read `taxa.db`), and
`check_standby` fails when the primary lacks one or the two hosts' copy names differ;
that instance list is hardcoded fleet knowledge for now - `docs/ops-inventory.md` is the
parked plan to make it configuration and report WARN/INFO where the miner is not
required. **Done 2027-01-02:** the units are installed, the standby's miner timer and
archive cache are gone, the first push mirrored the master and refreshed the copies, and
`check_standby` (as `redbot`) passes 65 checks, 0 failed (`dronefly-bots/docs/hosts.md`,
*Scheduled host jobs*).

**Fail early when the CPU cannot run Polars (2027-01-02):** the standby's one build attempt
downloaded the ~31 GB and then died with SIGILL (exit 132) - its CPU lacks the AVX/AVX2
features the installed `polars-runtime-32` needs, and Polars only warns at import, after
the download. `dronefly-miner build` now checks the runtime's required CPU features before
downloading and exits non-zero with the missing features and the remedy
(`polars[rtcompat]`). **Done in `dronefly-miner`** (`dronefly/miner/cpu.py`,
`tests/cpu_test.py`); see `docs/roadmap.md`, `0.7.1.dev2`.

Note the build is safe to schedule while the bot serves reads: `load_fts_data()` builds
`taxa.db.building` and `replace()`s `taxa.db` atomically; keep that invariant if the build code
is touched. Downloads only happen when the upstream DWC-A archives are newer (7-day
observation / 28-day taxonomy cadence), so a daily timer mostly exits without work; a build
takes under half an hour and needs ~30 GiB of disk while downloading.

### Standalone Dronefly (no Discord bot): fuller CLI, lifecycle, and a web GUI direction

**Recorded 2026-12-28. Parked - a direction, not a plan.** This becomes pressing only when
Dronefly is useful all on its own, apart from running a Discord bot - which very few users
will want to do today. Nothing here is scheduled.

**What exists.** `dronefly-cli` is an interactive TUI built on `dronefly-core` alone
(`taxon`, `user`, `init`/`import`/`export`). Since 2027-01-02 it opens the standalone
workspace (`~/.local/share/dronefly-core/workspace.db` with `workspace.toml` as the
read-only overlay, when `init --with-db` has created one), which gives it `user add`,
`user remove`, `user list` and `user set` (`home` place, `lang`); Discord-only user
settings (`known`, `server`) are deliberately left out - editing those, or a live bot's
`workspace.db`, stays a manual `sqlite3` job. Without that DB it falls back to the
legacy TOML model and `INAT_PLACE_ID`/`INAT_USER_ID` env vars. Aliases and
permission-gated writes are not there yet. `dronefly-miner` has
one command, `build` (no `status`/`verify`; the up-to-date check is inside `build`). `setup.sh`
is a workspace tool that assumes a monorepo and its sibling checkouts. Scheduled refresh,
data-freshness checks and configuration all live outside these, in shell recipes and crontabs
(see the entry above).

**At that stage** the concern is a self-contained operator experience:

- **CLI:** a more complete command set - configuration, workspace management, alias/permission
  writes (the `dronefly.core.permissions` resolvers are unwired outside Discord; see
  *Non-Discord permission enforcement and the known-in default switch* above), and a way to
  drive the miner or check its DB.
- **Lifecycle:** supported scheduling that does not assume a `redbot` account on a monorepo
  host (systemd timers or generated unit files, plus docs for other schedulers).
- **GUI:** possibly, if built probably static web pages rendering the rich outputs, maybe
  driven by a JS harness over the CLI, rather than a server.
- **Packaging is a prerequisite either way:** standalone users install published packages
  (`dronefly-core`, `dronefly-cli`, `dronefly-miner` on PyPI), not a sibling-checkout venv -
  the publishing step is already wanted by the *Restore `inatcog`'s Red Downloader install*
  item.

**Until then** keep `setup.sh` a workspace tool and do not grow scheduling/CLI/web surface on
the strength of this item.
