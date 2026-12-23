# Backlog: small parked items

Status: living list (started 2026-12-23) for items too small to warrant their own
doc. Bigger efforts get their own file in this directory.

Nothing parked right now.

The first entry - disclosing the optional privileged intents in the inatcog end
user data statement - was implemented on 2026-12-23 via Red 3.5's
`optional_privileged_intents` / `required_privileged_intents` metadata; see
`dronefly/inatcog/info.json` and `dronefly/inatcog/tests/test_info_json.py`.

They degrade rather than gate: `inatcog/intents.py` logs one warning per missing
intent after startup, appends the same explanation to the setting/status output of
the affected features (autoobs, dot_taxon, `[p]user list`), and the feature help
says so. Settings are never refused - do not turn these into hard checks.

Live coverage of the absent-intent paths is `dronefly-bots/checklists/intents.toml`:
CuckooBee cannot have those intents (it sits in Red's support server, so Discord's
privileged-intent review applies and we deliberately never applied), which makes it the
permanent way to exercise a gateway that never delivers message text and a partial member
cache. Apis is the small instance that has them, and covers the enabled half.

## inatcog end user data statement: disclose the optional privileged intents

**Status:** parked (recorded 2026-12-23)

**Why.** Red shows a cog's `end_user_data_statement` via `,mydata` and in the cog
info - it is the disclosure users actually see, and it is separate from
`PRIVACY-POLICY.md`. The cog relies on two **optional** privileged intents:

- **Guild Members** - membership list maintenance: it checks whether each Discord
  user recorded in Dronefly's config is (still) a member of the guild and shows
  their status in the list.
- **Message Content** - listener-based features: `autoobs` and `dot_taxon` read
  message text to spot iNaturalist URLs/taxa.

`PRIVACY-POLICY.md` already discloses both (Message content line 23, Guild Members
line 25). The in-cog statement does not mention them:

> "This cog stores user ids linked to corresponding external API user ids for the
> purpose of fetching their information from the API, and user preferences for the
> cog."

**What.** Extend `inatcog/info.json` → `end_user_data_statement` to add: the cog
requests optional privileged intents; Guild Members is used for membership-list
status; Message Content is used by the listener features; without them those
features are unavailable but the rest of the cog works; and nothing from either
intent is stored by us beyond what the statement already discloses.

**Where.**

- `dronefly/inatcog/info.json` (`end_user_data_statement`) - the change.
- `dronefly/PRIVACY-POLICY.md` - already covers it; keep the wording aligned so the
  two do not drift.
- `INSTALL.md` / `CONTRIBUTING.md` if either grows a "bot setup / intents" note.
- Release note: the statement is user-visible in `,mydata` output.

**Care.** Only call them "optional" if the cog really degrades gracefully: today
the listeners simply do not fire without Message Content, and membership status is
unavailable without Guild Members. Verify both, and consider logging one warning at
cog load when either intent is missing, so the missing-feature reports explain
themselves.
