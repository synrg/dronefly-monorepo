# Plan: shed third-party Red cogs

Status: **parked** (recorded 2026-12-23, no work started). This is a downstream
consequence of running our own Red fork; it is not part of the current release.

## Why

We now run `synrg/Red-DiscordBot@dronefly/3.5` so we are no longer bound to Red's
`==` pins or its Python floor. That freedom has a cost: **we also stop tracking
whatever Red 3.6 does to keep third-party cogs working**, and our fork already
moves parts of the runtime underneath them (Python 3.11-3.14 support, aiohttp
3.14, lifted `<3.10` cap, rich 15, textual 8). Every third-party cog is now an untested dependency of
ours, installed by Downloader into a directory Red's backup excludes
(`CogManager/cogs`) - so it is also the part of the deployment we cannot restore
without reinstalling.

Goal: **as few third-party cog dependencies as possible**, so that "Dronefly on
Red" has a small, known surface and the eventual move to Bombus/d.py is simpler.

## Decision tree (apply in this order)

For each loaded third-party cog:

1. **Can we simply stop using it** - nobody uses it, or it is broken? → drop.
2. **Can it live on a different instance?** (e.g. Dumbo, the general-purpose bot).
   Very few Dronefly/SeedWasp servers need it → sunset it with an announcement and
   a discontinuation date.
3. **Can a core Red cog replace it?** (e.g. the modlog bolt-ons we barely watch on
   Dronefly-enabled bots) → swap to core, then drop the third-party one.
4. **Can we inline it into Dronefly**, or ship our own d.py/Red-compatible cog we
   keep using while we work towards independence from Red? → own it.

Anything that survives all four is a deliberate, documented exception.

## Inventory: loaded on Dronefly (per `dronefly-bots/README.md`)

| cog | repo | what we use it for | tentative disposition |
|---|---|---|---|
| **tags** | phen-cogs | `,tags`; documented for participants as custom commands | **inline** - strongly attached. Long term: depend on TagScript alone and use it in our own commands (cleaner once we are on pure d.py/Bombus) |
| **welcome** | Trusty-cogs | `,help welcomeset`; arrival messages | **keep if it stays working** - mild attachment; first candidate to check against the fork |
| rss | aikaterna-cogs | journal/project Atom feeds | **move to Dumbo** + sunset notice |
| rssnotifier | JackCogs | ping a role when a feed updates | **move to Dumbo** + sunset notice (pairs with rss) |
| modlog | core | - | already core; keep |
| extendedmodlog | Trusty-cogs | shunt command logging to a mods-only channel | **drop or replace with core modlog** - we barely watch it |
| botstatus | Dav-Cogs | `,botstatus playing online ...` | **inline** - our own status handling |
| commandstats | Flare-Cogs | `,cmd` usage counts (owner only) | **inline** - collect our own command stats |
| serverstats | Trusty-cogs | counts reaction-button events our cog emits | **inline** - same stats story as commandstats |
| say | Laggrons-Dumb-Cogs | `,say #chan text`; installed from Laggron's `dpy2.0` branch | **inline or move to Dumbo** - trivial to own |
| fifo | Fox-V3 | scheduled `,ebird hybrids` runs per channel/location; we run our own PR branch | **sunset with ebirdcog** - see *ebird retirement instance* below |
| retrigger | Trusty-cogs | experimental `,tbird` = `,t` + `,xcsp` | **drop** unless used; experimental and ours-only |
| embedutils | phen-cogs | `embed global list` / `embed show` for `bonapkey`, `mapkey` | **inline or drop** - we generate embeds already |
| timezone | aikaterna-cogs | `,time me` / `,time compare` | **move to Dumbo** or inline if used on Dronefly servers |

Every other cog on Dronefly is core Red and out of scope for this plan. The
*installed* repo list is wider than this (AAA3A, Seina, vex, ...): configured
repos are not evidence of use, so prune repos that own no loaded cog.

## ebird retirement instance

`fifo` exists **only** to schedule `,ebird hybrids` for the ebird use case, and
`ebirdcog` is explicitly discontinued (kept frozen in this repo, no new work).
Rather than inlining a dead cog, retire the pair together:

- Stand up a **small vanilla Red instance** that runs only the frozen `ebirdcog`
  (and the minimum needed to schedule it), with none of the Dronefly stack.
- Migrate the one server that still uses it, then drop `fifo` from
  Dronefly/SeedWasp/Dumbo - and with it the Fox-V3 PR branch we maintain.
- Motivational note: that server's owner is the reason Dronefly exists at all, so
  the commitment is to *keep the service running*, not to keep a scheduling cog in
  the main bots. Consider whether even `fifo` is needed there (a plain Red task or
  cron may do), which would remove the last third-party cog from that path.

## Fork-compatibility risk (do this before trusting the fork in production)

Our fork changes the runtime under these cogs, so each **loaded** third-party cog
needs a smoke test on the fork:

- Python range: fork is `>=3.11,<3.15` (upstream's 3.6 range, backported). A cog that
  pins old Pythons or an old aiohttp will break.
- aiohttp 3.14: anything importing aiohttp internals (rather than `ClientSession`)
  is a candidate to break. `red-lavalink`/`aiohttp-json-rpc` still work in Red's
  own suite.
- Downloader cogs are **not** in Red's backup (`create_backup` excludes
  `CogManager/cogs`), so a restore needs reinstalling them - pin their commits in
  the `dronefly-bots` README when we next touch this.

Minimum bar before enabling a cog on Dronefly after a fork rebase: it loads, its
commands respond, and its background tasks (feeds, status loops) run for a day.

## Early next steps (when unparked)

1. Use `commandstats` (or Red's own logs) to quantify per-cog usage before
   deciding - "nobody uses it" should be data, not vibes.
2. Write the compatibility matrix above by loading each cog on the fork locally
   (3.11 and 3.13), recording load errors.
3. Announce the rss/rssnotifier sunset before moving them, then move.
4. Stand up the ebird retirement instance and migrate that server (see above), then
   drop `fifo` and its Fox-V3 PR branch from the main bots.
5. Only then start inlining (tags/TagScript last - it is the most valuable and the
   most entangled with the participant docs).

## Guardrail

Do not add a new third-party cog to Dronefly/SeedWasp. If a capability is needed,
prefer core Red, then our own cog, then Dumbo.
