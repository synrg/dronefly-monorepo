# Backlog: small parked items

Status: living list (started 2026-12-23) for items too small to warrant their own
doc. Bigger efforts get their own file in this directory. Implemented items move to
`## Done` at the end so their reasoning survives.

## Parked

### Backup cogs: what already shipped, and what a fork patch would still add

**Recorded 2026-12-23.** Verified against upstream GitHub and against our fork.

**The memory checks out, with a twist.** No PR is titled "backup cogs". The capability is
`redbot-setup restore` - **#6709**, merged **2026-05-13** into **3.5.25**, closing #2947
("[Backup/Downloader] Option to auto-reinstall cogs from backup"), which had carried the
**3.6.0** milestone until 2026-03-29. It is already in our fork (base tag 3.5.26) as
`a234fc1e`, alongside #6755 (repo list in the backup) and #6864 (docs on what a backup
contains). So we are not waiting on 3.6 for this: it shipped two minor releases ago, and
production's PyPI 3.5.26 has it today as well.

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

**Why it matters to us now** (found while auditing the standby; see `hosts.md`): our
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

**Blocker for (2) and (3), not (1):** the production bots do not run the fork yet - the
venv resolves Red 3.5.26 from PyPI and `/home/redbot/Red-DiscordBot` sits on
`3.5.8-fixes` (verified in `hosts.md`). A backup format extended only in the fork would be
a trap while production is on stock Red: a restore into stock Red would ignore or reject
the extra data. Item (1) works on stock Red and should be done regardless.

### Standby host: align it with the monorepo layout, then keep it current

**Recorded 2026-12-23.** See `docs/tasks/hosts.md` for the verified gap list.

`atutuwej.wrweo.ca` is a cold standby: it receives daily tarballs and nothing else, so its
runtime has drifted to a legacy single-repo checkout (dronefly 0.5.3, Red 3.5.24 in a
pyenv env) with `red@.service` disabled and pointed at that pyenv interpreter. A failover
today needs the eight checkouts, a `uv sync --locked`, a new unit, and secrets before it
can start a bot.

**What.** Do the "Making the standby ready" pass in `hosts.md` (clone the repos at
production's refs, `uv sync --locked`, install the primary's unit + `red.env`, retire the
pyenv and user-unit paths), then drill it: move one bot over for a few minutes and back.

**Then.** Automate the decay: a nightly `git fetch` + `git checkout <primary sha>` +
`uv sync --locked` on the standby (safe - it runs nothing), and `bin/check_standby` on a
schedule (weekly and in the release pass) so a gap is reported before it is needed. The
checker exits non-zero, so it can gate a release.

**Why it cannot wait for 0.7:** from 0.7 the backup tarballs carry a schema-versioned
workspace DB inside the instance dir. A standby still on 0.5.x code cannot read a restored
0.7 database, so "restore the newest tarball" stops working at the same moment the release
ships.

### Alert when Apis loses a privileged intent

**Recorded 2026-12-23.**

**Why.** `inatcog/intents.py` logs one warning per missing optional privileged intent at
startup, but nothing watches it. Apis is the instance the release checklists use for the
*enabled* half (`dronefly-bots/checklists/intents.toml`, section 3), and it keeps `Guild
Members` / `Message Content` only because it stays a small bot. Growing past the server
count that triggers Discord's privileged-intent review, or being removed and re-invited to
a server, takes them away silently - and today the first signal is a checklist pre-flight,
i.e. during a release instead of before one.

**What.** A daily check that pages on any `privileged intent` line from the Apis journal:

```
journalctl -u red@Apis --since '-1 day' | grep 'privileged intent'
```

Put it where the other instance health checks live, and give any future load-bearing
instance the same treatment.

**Then.** Cite the alert from `intents.toml` pre-flight step 2 instead of leaving the
tester to grep by hand.

## Done

### Backup path bug: misfiled tarballs and a three-day-stale mirror

**Done 2026-12-23.** `bin/backup_redbot` passed a *relative* destination to `redbot-setup`,
but `uv run --directory` chdirs to the monorepo first, so tarballs from 2026-12-21..23 were
written to `dronefly-monorepo/backups/redbot` while the following rsync (cwd `$HOME`)
republished the frozen 2026-12-20 set to both mirrors - with every step exiting 0.

Repaired on `bgpc` as `redbot`: the 16 misfiled tarballs were adopted, the monorepo
`backups/` directory removed, the fixed script installed (`39e4500…`), and one run published
a coherent set - 3,292 tarballs on the primary and on the standby, newest per bot
`2026-12-23T13-38`. `bin/check_standby` went from 7 to 11 passing checks.

The script now also **refuses to publish a stale mirror** (no tarball newer than an hour =>
skip both rsyncs, exit non-zero), because exit codes alone proved insufficient.

**Follow-up, done 2026-12-23:** `dronefly-bots` pushed, `~/dronefly-bots` on `bgpc`
fast-forwarded to `43e00e7`, and `~/bin/{backup,restore}_redbot` symlinked into the checkout
(the old copy kept as `~/bin/backup_redbot.pre-symlink`). `git pull` is now the only
deployment step for those scripts - details in `hosts.md`.

### inatcog end user data statement: disclose the optional privileged intents

**Done 2026-12-23**, via Red 3.5's `optional_privileged_intents` /
`required_privileged_intents` metadata.

**Why it mattered.** Red shows a cog's `end_user_data_statement` via `,mydata` (in the
`,mydata 3rdparty` attachment) and in the cog info - it is the disclosure users actually
see, and it is separate from `PRIVACY-POLICY.md`, which already named both intents
(Message content line 23, Guild Members line 25). The in-cog statement did not, so it
lagged the policy:

- **Guild Members** - membership list maintenance: whether each Discord user recorded in
  Dronefly's config is (still) a member of the guild, and their status in the list.
- **Message Content** - listener features: `autoobs` and `dot_taxon` read message text to
  spot iNaturalist links and taxa.

**What shipped.** The two `info.json` keys plus the extended statement
(`optional_privileged_intents` with an empty `required_privileged_intents`, because Red's
schema makes the second mandatory once the first is present), `inatcog/intents.py` for the
warnings, and the disclosure in the feature help. Tests: `test_info_json.py` runs the
declaration through Red's own `ensure_privileged_intents`; `test_intents.py` covers the
notice wording, the startup logging and the help notes.

**Degradation (as shipped).** They degrade rather than gate: `inatcog/intents.py` logs one
warning per missing intent after startup, appends the same explanation to the setting/status
output of the affected features (autoobs, dot_taxon, `[p]user list`), and the feature help
says so. Settings are never refused.

**Live coverage.** `dronefly-bots/checklists/intents.toml`. CuckooBee cannot have those
intents (it sits in Red's support server, so Discord's privileged-intent review applies and
we deliberately never applied), which makes it the permanent way to exercise a gateway that
never delivers message text and a partial member cache. Apis is the small instance that has
them, and covers the enabled half - see the Parked item above for keeping that true between
releases.

**Still manual.** The `,mydata 3rdparty` rendering and the gateway-level absent-intent
behaviour - `dronefly-bots/checklists/intents.toml`.

**Care (standing instruction).** They are only "optional" while the cog really degrades
gracefully: without Message Content the listeners do not fire, and without Guild Members
membership status is unavailable. Do not add hard checks.

