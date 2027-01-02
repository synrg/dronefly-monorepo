# Displays, actions and menus: the rest of the command refactor

Status: **paused mid-flight (2027-01-02) for review and checklists.** Step 1a
landed; the rest waits on the operator reading the code and walking the
checklists below. Layer rules and the "how to add a command" checklist live in
`dronefly-core/docs/commands.md`; this file is the plan for what is left and how
to verify what is done.

## What is done (since `v0.7.1.dev1`)

| Repo | Commits | What |
|---|---|---|
| `dronefly-core` | `0c0eb24` | Core never imports redbot; parse errors are `ArgumentError`s (this is what let `dronefly --help` reach the CLI at all). |
| `dronefly-core` | `e07bde6` | `default_user_ref()` on the workspace contract; `run_user_set` clear semantics; CLI `user add/remove/list/set` on the SQLite workspace (Discord settings refused). |
| `dronefly-core` | `53100d1`, `c52bbbe`, `06d823c`, `74ec840`, `0f50bce` | `*Formatter` → `*Display` rename (menu snapshots accept both names); `CommandResult` + typed results; services take `ctx` and read the workspace from it; `resolve_inat_user`/`parse_inat_user_ref`; `format_user_settings`; `CLICommands` moved out to `dronefly-cli`; `docs/commands.md`; source paging API `page(n)`/`page_count()` and dead `is_paginating` removed. |
| `dronefly-cli` | `e6229d9`, `0166fd5`, `b05a9bd` | Layered workspace session, `user add/remove/list/set`, help index skips port services, `CLICommands` now lives here (`dronefly_cli/commands.py`), tests moved with it. |
| `dronefly-discord`, `dronefly` | renames | `*Display` and `page()`/`page_count()` follow-ups. No behaviour change yet: the cog still has its own `user` commands. |

## What is left

### Step 1b — break the Display ↔ Source cycle (core)

Sources still hold and render their display: `TaxonListSource`,
`ObservationSearchSource`, `CountsSource` take `formatter=`/`counts_formatter=`
and set `formatter.source = self`; `CountSource(count, display)` and
`TaxonSource(display)` *are* a display wrapper; every source still has
`format_page`; `CountsSourceMixin` proxies the display's counts settings.

- Sources become data + paging only: `page(n)`, `page_count()`, `count`,
  `per_page`, `query_response`, `meta`, `per_rank` …; no display, no rendering.
- The builder constructs the pair; the **display** holds its source (one-way).
- `CountsSourceMixin`'s display-facing bits (`counts_source`, the toggles) move
  onto the displays (`TaxonDisplay`/`CountDisplay` already own
  `counts_formatter`/`counts_page`).
- `TaxonListDisplay.last_page()` stops reading `self.source._cache`.

Call sites: `query/formatters.py`, `dronefly_cli/commands.py`
(`life`, `taxon_list`), `dronefly/discord/menus.py`, the cog
(`commands/{taxon,obs}.py`, `embeds/inat.py`, `menu_sessions.py`), and the
tests that build the pairs.

### Step 1c — get rendering out of the sources; port renderers

The four `dronefly/discord/menus.py` source subclasses (`ObservationSearchSource`,
`TaxonListSource`, `CountSource`, `TaxonSource`) exist only to wrap the
display's markdown in embeds (`Page x/y` footer, url, per-observation images).
Replace them with renderer functions in `dronefly-discord`; that is also the
first half of moving `format_embed_dict` out of core (the Rich renderer moves to
`dronefly-cli`, `render_markdown` stays in core).

### Step 2 — view state on the display

Today page/selection live on `Context` (`page_formatter`, `page_number`,
`selected`) for the CLI and on the menu (`current_page`, `ctx.selected`) for
Discord, `per_rank`/`entries` on the source, and only `image_number` on the
display. Consequence: a restored `TaxonMenu`/`CountMenu` comes back on page 0,
while the photo index survives.

- `Display.view_state()` / `restore(state)` covering page, selection, per_rank,
  image index, ancestors/counts toggles.
- `Context` keeps a handle registry (`displays: {handle: display}`, `current`)
  instead of `page_formatter`/`page_number`/`selected`; `next` etc. act on
  `current`.
- Snapshot/restore (`menus/state.py`, `inatcog/menu_sessions.py`) includes the
  view state; the store key stays opaque (`menu_sessions.message_key`).

### Step 3 — actions in core

```python
@define(frozen=True)
class Action:
    id: str                    # core constant: "next_page", "per_rank", "select", ...
    label: str                 # label / emoji hint for button ports
    kind: str                  # "display" (changes this display) | "bridge" (opens another command)
    takes: Optional[str] = None  # None | "page" | "index" | "query"
    enabled: bool = True

class Display:
    def actions(self) -> list[Action]: ...
    async def apply(self, ctx, action_id, arg=None) -> "ActionResult | Bridge": ...
```

- The semantics now in Discord callbacks move here: `per_rank` cycling
  (`leaf → main → any → selected taxon's rank`), `leaf`/`direct`/`common`,
  image navigation, and bridges (`show_taxon`, `show_observation`, `user`,
  `home_place`, `taxonomy`).
- `apply` takes the **invoking** ctx; `Bridge` carries intent only, the port
  executes it.
- Open decision: whether action ids rename the Discord `custom_id`s
  (`forward` → `next_page`, `last_item` → `last_page`, `taxon_image_select` →
  `select_image`, …) or keep them. The inactive-menu fallback views register
  those ids, so a rename updates `MENU_BUTTON_CUSTOM_IDS`/`MENU_SELECT_CUSTOM_IDS`
  and their guard tests.

### Step 4 — menus as bindings

Discord components keep presentation attributes and `custom_id == action.id` and
call the display's `apply`; `DiscordBaseMenu` re-renders from the result. The
CLI maps typed words to action ids (`next`/`prev`/`page`/`sel`, later
`per rank`, `leaf`, `show`). The cog's `user` commands are then ported onto the
core services (keeping DM-only-self, guild `known_in`, member conversion,
`can_manage_users`, confirmations, embeds, menus and the `known`/`server`
settings) — **that** part needs live verification on Apis/CuckooBee and
`smoke.toml`/`menus.toml` before production.

## Decisions already made (do not re-litigate)

- Source → Display is **one-way**; sources never render.
- The display owns view state; `apply(ctx, …)` takes the invoking context.
- Displays are addressed by **opaque handles**; "current" is only a pointer;
  nothing keys on position. Message ids / CLI handles are a port's address, not
  core identity. (Keeps a future "act on an earlier display" open.)
- **Records, not message history**: `,last` becomes a query over stored display
  records; a *reference* (`ref`, issue #214) names an entity, a *record* names a
  query + view state; issues #47/#214. History is discovery at most, never state.
- Portable settings are core's (`home`, `lang`); `known`/`server`/`known_in`
  stay the cog's.
- Embed dicts move to `dronefly-discord`; `render_markdown` stays in core.
- Services raise `ArgumentError`/`LookupError`/`CommandError`; policy is an
  argument (`allow_redefine`); results are `CommandResult`s.

## Review and verification for what is landed

**Code to read** (nothing is bot-facing yet except the renames):

- `dronefly-core`: `dronefly/core/commands/base.py` (services),
  `commands/results.py` (`CommandResult`), `parsers/natural.py` (Red-free
  `BadArgument`), `query/user.py` (`resolve_inat_user`), `models/workspace.py`
  (`default_user_ref`), `menus/source.py` (paging contract),
  `docs/commands.md`.
- `dronefly-cli`: `dronefly_cli/commands.py` (moved from core),
  `dronefly_cli/main.py` (workspace, help index), `workspace.py`.
- `dronefly-discord` / `dronefly`: the `*Display` and `page()` renames only.

**Automated**: from `../dronefly`: `./setup.sh test` (core 237, discord 68,
bot 188, cli 61, miner 1) and `./setup.sh lint`.

**Manual** (`dronefly-bots/checklists/`, prove on **Apis** first):

- `smoke.toml` — the bot code changed (renames); confirm nothing regressed.
- `menus.toml` — especially `persistence.*`: `menus/state.py` now accepts both
  `QualifiedTaxonFormatter`/`QualifiedTaxonDisplay` (and `TaxonFormatter`/
  `TaxonDisplay`) in `formatter_type`, so a **pre-existing posted menu** must
  still restore after a reload/restart, and a newly posted one must survive too.
- `config-layer.toml` — unchanged this round, but the CLI's `user` commands are
  the first writers through `update_user_profile` outside the cog.
- CLI spot checks: `init --with-db`, `user list`, `user add <login>`, `user set`,
  `user set home <name>`, `user remove`, `--help`, and an unbalanced quote
  (`obs by "unterminated`) reporting a message rather than a traceback.

**Versioning**: `0.7.1.dev1` is published and promoted. The breaking renames and
the `CLICommands` move make this a new MINOR base rather than another `devN` of
0.7.1 — see `docs/roadmap.md`, *Candidate `0.7.2.dev1`*. `0.7.1.dev2` keeps its
recorded ops scope.

