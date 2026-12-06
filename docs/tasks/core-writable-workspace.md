# Task: Core writable workspace/config contract + Red Config migration + Bombus onboarding (Phase C)

Status: **planned / not started** (updated 2026-12-05). Captured here so a fresh
task context can execute incrementally without re-deriving architectural decisions.

Related completed work:
- Phase 1/2 (user badge parity, shared `parse_user_reference`) — committed.
- Phase A+B (`dronefly-discord` `.config` → `.workspace` fixes, `dronefly.discord.users`,
  `dronefly.discord.members`, and `format_user_settings` extraction) — committed.

## Goal
Make `dronefly-core` the authoritative, frontend-agnostic persistence and domain layer
so Red `Config` is no longer the source of truth. This unblocks:
- sharing writable user/space/event settings (`user add/remove/set`, place/project
  aliases, defaults) across `dronefly` (Red), `bombus` (discord.py), and `dronefly-cli`;
- migrating off Red `Config` cleanly (one-way import + cutover) rather than maintaining
  two parallel authorities long-term;
- running the shared user command in **Bombus** without Red.

## Architectural Decisions (Locked In)
1. **Persistence backend (`SQLAlchemy` in `dronefly-core`):**
   - Use SQLAlchemy as the core persistence engine (SQLite default for local CLI/bot
     deployments; clean path to PostgreSQL and/or a future private API service).
   - Keep `config.toml` strictly as a **human-authored, read-only** seed/overlay layer.
     Do **not** write runtime mutations back to `config.toml` or JSON files.
   - Schema versioning starts fresh at **Schema v5** in `dronefly-core` (informed by
     `INatCog` schema v4, dropping deprecated fields such as `user_projects` and
     `project_emojis`).
2. **Core domain vs. Port authority & policy:**
   - Push domain concepts and conceptual counterparts down into `dronefly-core`
     (`users`, `places`, `projects`, `events`, scope links, and abstract membership
     tokens/tags).
   - External systems remain authoritative for external state:
     - **iNaturalist** is authoritative for actual project membership.
     - **Discord** is authoritative for live Discord role membership (abstractly a
       read/write "membership token/tag" in Core; whether tokens are self-assigned,
       manager-granted, or unused is **port/event policy**, not a Core constraint).
   - Discord-only bot mechanics (`bot_prefixes`, `autoobs`, `dot_taxon`, `listen`,
     Discord role/channel ID bindings) stay out of portable Core entities (handled via
     port-specific settings/extensions in `dronefly-discord` / `dronefly`).
3. **Loose, cycle-safe Scopes & Links:**
   - Do **not** impose a rigid hierarchy (e.g., fixed `channel`/`role` levels or
     tree-only structures) in `dronefly-core`, as ports may use non-hierarchical or
     tag-based scoping (e.g., Discord forum tags).
   - Represent scopes in Core as loose/opaque identifiers/keys associated with settings
     and entities. Ports construct and order the scope chain per entity/command
     (e.g., `["user", "server", "hub_server", "global"]`).
   - Support directed links between scopes in Core with **cycle/loop detection** during
     traversal. Port-specific restrictions (such as Discord's policy that a server is
     either a *hub* or a *satellite*, never both) live in `dronefly-discord`, not Core.

## Current State (Verified)
- `dronefly-core` `Workspace`/`BaseWorkspace` is **read-only**: `user`, `inat_user_id`,
  `inat_place_id`, `inat_project_id`, `get_event_projects`, `is_member`, plus
  Discord-facing aliases `user_id`/`place_id`.
- `CoreConfigWorkspace` loads `config.toml` read-only (`load_workspace`, `CONFIG_PATH`).
- Bot `ContextWorkspace` wraps Red `Config` (read + write via Red), holding schema v4
  state (`global`, `guild`, `channel`, `user`).
- `dronefly-discord` holds shared Discord user/member lookup helpers and
  `format_user_settings`.
- **Bombus is stale:** imports `dronefly.core.models.config.Config` (renamed to
  `Workspace` in core commit `ee117df`), calls `Context(config=Config())`, uses
  `file:///` URLs, a `sys.path` hack, and `setuptools`, with only `taxon`/`image`
  commands implemented.

## Proposed Design & Phased Execution

### Step 1: SQLAlchemy Persistence & Loose Scope Model (`dronefly-core`)
- Introduce `dronefly/core/storage/` (or `dronefly/core/config/`) with SQLAlchemy models
  and async/sync repository methods backed by SQLite by default (`state.db` /
  configurable DB URL).
- Core tables / entities (Schema v5):
  - **Scopes & ScopeLinks:** opaque `(scope_type, scope_id)` keys + directed
    parent/linked edges with cycle-safe graph traversal.
  - **Scoped Settings / Aliases:** key-value settings (`home`, `lang`, etc.), place
    aliases (`places`), project aliases (`projects`), and event definitions
    (`events` / `event_projects` portable metadata).
  - **Users & Scope Memberships:** user records (`inat_user_id`, `inat_login`,
    `lang`, `home`, `known_all`) and per-scope user associations (`known_in` / space
    membership, local aliases).
- Implement `CompositeWorkspace` / `LayeredWorkspace` combining:
  1. Writable SQLAlchemy store (primary authority), and
  2. Read-only `TomlOverlay` (`config.toml` for human-curated overrides/defaults).
- Keep `CoreConfigWorkspace` / `load_workspace` as backwards-compatible shims during
  transition.

### Step 2: Writable `Workspace` API & Real `user_add` (`dronefly-core` + `dronefly-cli`)
- Extend `BaseWorkspace` / `Workspace` with explicit read/write contract:
  - Scope resolution: `resolve(entity_type, key, scope_chain)` (cycle-safe, supporting
    reserved aliases like `me` and `home` via the same underlying alias mechanism).
  - User CRUD: `user`, `set_user`, `clear_user`, `all_users`, `find_users_by_inat_id`.
  - Space/domain CRUD: `get_scope`, `set_scope_value`, `get_places`, `get_projects`,
    `get_events`, plus domain **import/export** (JSON/TOML dump & load for instance/server
    bootstrapping).
- Update `user_add` (and add `user_remove` / `user_set`) in `dronefly-core` to persist
  directly via `Workspace` instead of instructing users to hand-edit `config.toml` and
  restart `dronefly-cli`.
- Clarify `is_member` contract: Core checks scope membership records (used by CLI and
  non-guild contexts), while Discord ports may combine or override with live guild
  membership resolution.

### Step 3: Red `Config` Migration & Cutover (`dronefly` + `dronefly-discord`)
- Build a one-time migration utility/command in `dronefly` to export Red `Config`
  schema v4 data (`GLOBAL`, `GUILD`, `USER`, `MEMBER`) into the `dronefly-core`
  SQLAlchemy store:
  - Portable domain data (`inat_user_id`, `home`, `lang`, `known_in`, `known_all`,
    `places`, `projects`, portable `event_projects`, hub/satellite `server` links) →
    migrated into `dronefly-core` SQLAlchemy DB.
  - Discord-only bot settings (`bot_prefixes`, `autoobs`, `dot_taxon`, `listen`,
    `manage_*_role`, `active_role`, `beta_role`, `inactive_role`, event Discord role
    bindings) → remain in a slim Discord-only Red `Config` or Discord port extension
    store, decoupled from `Workspace`.
- Cut `dronefly`'s `ContextWorkspace` over to read/write the `dronefly-core` store
  directly (retiring Red `Config` as authority for iNat entities).
- Move `format_user_settings` (or a core plain-text/data formatter counterpart) into
  `dronefly-core` so CLI and Discord share formatting logic while `dronefly-discord`
  handles embed rendering.

### Step 4: Shared Command Services & Bombus Onboarding
- Extract framework-agnostic command services in `dronefly-core/dronefly/core/commands/user.py`
  (`show_user`, `add_user`, `remove_user`, `show_settings`, `set_setting`, `list_users`).
- Modernize **Bombus**:
  - Add `bombus` to `dronefly-monorepo` `[tool.uv.sources]`/members; drop `file:///`
    URLs and `sys.path` hacks; migrate `setuptools` → `uv_build`.
  - Replace `Config` / `Context(config=...)` with `Workspace` / `Context(workspace=...)`
    backed by the `dronefly-core` SQLAlchemy store.
  - Wire `user` / `me` app commands onto the shared core services + `dronefly-discord`
    helpers/embeds.

## Risks / Open Questions
- **Async vs. Sync SQLAlchemy in `dronefly-core`:** Decide whether Core's store uses
  `sqlalchemy.ext.asyncio` (`aiosqlite`) natively (matching Discord bots) or sync
  SQLAlchemy wrapped cleanly for async callers.
- **ID mapping across ports:** Discord uses integer snowflakes (`discord:<id>`), while
  CLI uses local profile keys (`cli:<name>` or `#<id>`). Prefixing or namespacing
  scope/actor identifiers in Core avoids collisions if a single DB is shared across
  ports.
- **Interaction context protocol:** Red `Context` vs. `discord.py` `Interaction`
  (`send`, `typing`, `clean_prefix`) needs a clean protocol in `dronefly-discord`
  (expanding `InteractionContext`) and a pagination/menu replacement for Red menus in
  `dronefly-discord/menus.py`.
- **Cross-repo release coordination:** Landing Steps 1–2 requires coordinated version
  bumps across `dronefly-core`, `dronefly-discord`, `dronefly`, and `dronefly-cli`
  (`uv lock`).
