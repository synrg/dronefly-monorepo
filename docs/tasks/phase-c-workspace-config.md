# Task: Core writable workspace/config contract + Bombus onboarding (Phase C)

Status: **deferred / not started** (recorded 2026-12-04). Out of scope for the
current user-command refactor; captured here so the context does not need to be
re-derived.

Related completed work:
- Phase 1/2 (user badge parity, shared `parse_user_reference`) — committed.
- Phase A+B (`dronefly-discord` `.config` → `.workspace` fixes, `dronefly.discord.users`
  extraction, `dronefly.discord.members` extraction) — in working trees.

## Goal
Provide a frontend-agnostic, **writable** config/workspace facility in `dronefly-core`
so the Red `Config` store is no longer the only way to persist user/guild/global
settings. This unblocks:
- sharing user CRUD (`user add/remove/set`) and settings display across frontends;
- running the same user command in **Bombus** (pure discord.py) without Red.

## Current state (verified)
- `dronefly-core` `Workspace`/`BaseWorkspace` is **read-only**: `user`, `inat_user_id`,
  `inat_place_id`, `inat_project_id`, `get_event_projects`, `is_member`, plus the new
  Discord-facing aliases `user_id`/`place_id`.
- `CoreConfigWorkspace` loads TOML read-only (`load_workspace`, `CONFIG_PATH`).
- Bot `ContextWorkspace` is a Red `Config` adapter (read + write via Red), with legacy
  method names `user_id`, `place_id`, `project_id` alongside the core `inat_*` names.
- `dronefly-discord/menus.py` `.config` references are fixed; `dronefly_ctx` =
  `self.inat_client.ctx` (core `Context`, which has `workspace`, not `config`).
- **Bombus is stale**: imports `dronefly.core.models.config.Config` (renamed to
  `Workspace` in core commit `ee117df refactor: config -> workspace`) and calls
  `Context(config=Config())`. It also uses absolute `file:///` sources, a `sys.path`
  hack, and the `setuptools` backend. It has only `taxon`/`image` commands.

## Proposed design
### 1. `dronefly-core/dronefly/core/config/`
- `base.py`: extend `BaseWorkspace` with writes and scopes:
  - user: `user`, `set_user`, `clear_user`, `all_users`
  - guild/global: `guild`, `set_guild`, `all_guilds`, global accessors
  - `save()`, `schema_version`
  - `user_id(user_ref, anywhere=True)`, `is_member`, `event_projects`, `defaults`
    (home/lang precedence)
- `toml.py`: `TomlWorkspace` (read/write TOML; CLI).
- `json.py`: `JsonWorkspace` (bots/Bombus).
- `scoped.py`: `ScopedWorkspace` (user → guild → global fallbacks; subsumes
  `get_dronefly_user_defaults`).
- Keep `CoreConfigWorkspace`/`load_workspace` as compatibility shims.

### 2. Red adapter (stays in `dronefly`)
- `ContextWorkspace` → `RedConfigWorkspace` implementing the contract over Red `Config`.
- Move `get_home_server`/`get_hub_server`/`known_in`/`known_all` handling behind it.
- `get_valid_user_config`/`has_valid_user_config` become workspace methods (Red impl
  raises `LookupError` for compatibility).

### 3. Unify data access
- `get_inat_user`/`INatUserTable` → core client (`users.from_ids`,
  `users.from_dronefly_users`) + `workspace.user_id`.
- Add core `UserSettingsFormatter` (known/server/home/lang) and
  `user_stats_url(year, login)`.
- Decide `is_member` semantics: stored flag (CLI/config) vs derived guild membership
  (Discord). Document the chosen contract.
- `#<id>` local user keys remain a CLI-workspace concept unless the Discord workspace
  gains an equivalent table.

### 4. Shared command bodies (Phase D, after the contract)
- `dronefly-core/dronefly/core/commands/user.py`: framework-agnostic services
  (`show_user`, `add_user`, `remove_user`, `show_settings`, `set_setting`, `list_users`)
  returning data/strings.
- `dronefly-discord`: render those results to embeds.
- `dronefly` (Red) and `bombus` (app commands): declarations + ctx adapter + backend.

### 5. Bombus onboarding
- Add `bombus` to `dronefly-monorepo` `[tool.uv.sources]`/members; drop absolute
  `file:///` URLs and the `sys.path` hack; switch `setuptools` → `uv_build`.
- `dronefly.core.models.config.Config` → `Workspace`; `Context(config=...)` →
  `Context(workspace=...)`; wire a `JsonWorkspace`.
- Implement `user`/`me` as app commands on the shared services.
- Separate catch-up task for other Dronefly features (beyond taxon/image).

## Risks / open questions
- Red `Context` vs interaction contexts (`send`, `typing`, `clean_prefix`) need a
  protocol; `dronefly.discord.commands.InteractionContext` exists but is minimal.
- Config schema migrations (`schema_version`, `known_in`, nested `event_projects`)
  must be preserved when moving off Red.
- Red menus/predicates have no direct discord.py equivalent; `dronefly-discord/menus.py`
  is the intended replacement but is not yet wired for `user list`.
- Version bumps required when the contract lands: `dronefly-core`, `dronefly-discord`,
  and all dependent pins (`dronefly`, `dronefly-cli`), then `uv lock`.
