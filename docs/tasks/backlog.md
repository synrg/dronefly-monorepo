# Backlog: small parked items

Status: living list (started 2026-12-23) for items too small to warrant their own
doc. Bigger efforts get their own file in this directory. Implemented items move to
`## Done` at the end so their reasoning survives.

## Parked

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

### Adopt the misfiled backups and deploy the fixed backup script

**Recorded 2026-12-23.** `bin/backup_redbot` passed a relative destination to
`redbot-setup`, but `uv run --directory` chdirs to the monorepo, so tarballs from
2026-12-21..23 landed in `dronefly-monorepo/backups/redbot` while both mirrors kept
republishing the 2026-12-20 set. Fixed in the repo; the primary still runs the old copy in
`~/bin`.

**What.** As `redbot` on `bgpc`: move the 16 misfiled tarballs into `~/backups/redbot`,
remove the empty monorepo `backups/` directory, install the fixed script from
`dronefly-bots/bin`, run it once, and confirm `bin/check_standby`'s backup checks pass
(< 48h everywhere). Check the crontab entry still points at `~/bin/backup_redbot`.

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

