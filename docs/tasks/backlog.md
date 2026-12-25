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

Until then SeedWasp keeps running the same cogs as Dronefly from the same repos, and is in
scope for the 0.7 cutover like Dronefly is. Note that SeedWasp is where new servers land, so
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

**`[p]user list` without Guild Members is deliberate, not a gap (decided 2026-12-24).** The
list exists as a member-wide review, and `:wave:` is only useful there because it means "has
left the server": that makes the record actionable (drop a never-active joiner who left; weigh a
long-time member's departure). Without the intent `guild.get_member()` finds nobody, so *every*
line would claim a departure - an arbitrary-state signal, worse than none. So the list omits
what it cannot know: no `:wave:` (`MembershipReporter(members_intent=False)`, passed by the cog
from `bot.intents.members`) and no mention (a convenience only, since the id is printed). The
id and iNat user are still all there, which is everything the review needs except "is a
member". A reviewer can check one person by pasting the id into the Discord client search
box: that lists messages from or mentioning them, and opening one and their profile shows
whether they are in the server. We deliberately do **not** advertise this in bot messages, nor
fall back to `guild.fetch_member()` per user (an API call each, unverified without the intent).
Covered by `dronefly-discord/tests/members_test.py` and the `degraded.user-list` step.

**Live coverage.** `dronefly-bots/checklists/intents.toml`. CuckooBee cannot have those
intents (it historically crossed the 10,000-user line through Red's support server, which
triggered Discord's privileged-intent review, and we deliberately never applied), which makes it the permanent way to exercise a gateway that
never delivers message text and a partial member cache. Apis is the small instance that has
them, and covers the enabled half - see the Parked item above for keeping that true between
releases.

**Still manual.** The `,mydata 3rdparty` rendering and the gateway-level absent-intent
behaviour - `dronefly-bots/checklists/intents.toml`.

**Care (standing instruction).** They are only "optional" while the cog really degrades
gracefully: without Message Content the listeners do not fire, and without Guild Members
membership status is unavailable. Do not add hard checks.

