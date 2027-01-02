# Operational inventory: hosts, instances, roles, and where ops config lives

Status: **parked plan, recorded 2027-01-02.** Nothing implemented and nothing scheduled;
revisit after the 0.7.1 release. Until then the fleet's expectations stay hardcoded with a
comment saying so (`dronefly-bots/bin/check_standby` `INATCOG_INSTANCES`).

## What exists today

Operational facts about our fleet are hardcoded in scripts and prose:

- `dronefly-bots/bin/check_standby`: `BOTS` (Dronefly, Dumbo, Polistes, SeedWasp),
  `INATCOG_INSTANCES` (Dronefly, SeedWasp - the only instances that read `taxa.db`), the
  timers it requires and which host runs them.
- `dronefly-bots/bin/publish_standby` / `apply_standby` (`REPOS`), and `hosts.md` as the
  hand-written record of the topology (primary `bgpc`, standby `atutuwej`).
- Configuration is per-user, which was right while the developer ran everything on their
  own account: `~/.config/dronefly/{config.toml,workspace.toml}` (from
  `dronefly-core/dronefly/core/constants.py`: `USER_CONFIG_DIR`, `WORKSPACE_TOML_PATH`,
  plus the scaffolding `CONFIG_PATH` with a TODO to remove it), data under
  `~/.local/share/{dronefly-core,dronefly-miner}`.
- Secrets today: bot tokens in `/etc/systemd/system/red.env` (the unit's
  `EnvironmentFile`); there is no general home for an operational credential.

## What the inventory would name

1. **Hosts**: role (`primary`, `standby`, `development`) and capabilities (can build
   `taxa.db`, privileged intents, disk headroom). `dronefly-miner` is an addon the bot can
   run without - autocomplete degrades (not gracefully yet: the app-command interaction
   still appears and returns no choices) - so "cannot build the miner payload" is a
   property of a host, not a fault.
2. **Instances**: name, host, role (`production` or `development`), and which cogs they
   load - `inatcog` or not - which is what decides whether `taxa.db` and its
   `taxa-<Instance>.db` copy apply at all. On production, Dronefly and SeedWasp load
   `inatcog`; Dumbo and Polistes do not. On the dev host, Apis does.
3. **Jobs**: the timers expected on each host (miner, taxa push, standby audit, backup,
   Apis intent check).
4. **Secret references**: the inventory names a credential (e.g. the Dronefly iNat account
   the events module will need); the value lives somewhere else.

## Severity: FAIL for us, WARN/INFO for anyone else

`bin/check_standby` has only PASS and FAIL. For our primary and standby a missing
`taxa-<Instance>.db` copy for an `inatcog` instance is a FAIL, because that is the fleet
the check was written for. Someone running the miner out of curiosity on a box that cannot
build it should see WARN or INFO, never FAIL. The inventory is what tells the two apart;
until it exists the fleet's expectations are hardcoded and the comment says so.

## Where the configuration should live

- **Host-level operations** (primary, standby): `/etc/dronefly/`, root-owned, readable by
  the service account - `inventory.toml` (no secrets) and a separate root-only file (or a
  systemd credential / `EnvironmentFile`) for secret values.
- **Per-user** (`~/.config/dronefly/`) stays for development and standalone use
  (`dronefly-cli`, a hand-run `dronefly-miner`).
- An explicit override (environment variable or flag) for tests and odd layouts.
- **Not `workspace.toml`**: that is per-workspace bot behaviour, stored in the workspace
  DB and edited by bot commands. The inventory is deployment fact about hosts and
  instances.

## Open questions (decide when picked up)

- The format and version of `inventory.toml`; authored per host, or one file distributed
  by the standby bundle.
- Owner: a small `dronefly-core` module (so `dronefly-cli` reads the same thing) or
  `dronefly-bots` only.
- How it relates to `hosts.md` (generated from the inventory?) and to Red's instance list
  (`data_manager.instance_name()`).
- How secret references are named, resolved and rotated; whether the events module's iNat
  account is a service credential or a bot/workspace setting.
- The audit's exit-code contract once WARN exists (weekly timer, checklist pre-flight).
- How a third-party install says "the miner is not used here" without editing an
  inventory file.

## Related

- `dronefly-bots/docs/hosts.md` - the current, verified topology and the operation of
  both hosts.
- `dronefly-bots/docs/team-operations.md` - the parked plan for shared team maintenance
  (WireGuard overlay, one account and workspace per bot, the containerised primary) which
  would need this inventory as its input.
- `dronefly-core/docs/workspace-toml-schema.md` - the workspace data layout, which this
  is deliberately separate from.
