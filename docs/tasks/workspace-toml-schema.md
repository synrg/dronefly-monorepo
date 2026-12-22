# Workspace TOML Schema (Schema v5)

Canonical TOML layout for `dronefly-core` workspace state, shared by
`toml_builder.py` (TOML -> SQLite), `toml_exporter.py` (SQLite -> TOML),
`red_json_importer.py` (Red JSON -> SQLite), `dronefly-cli` `init`/`import`/
`export`, and `ReadOnlyTomlOverlay`.

## Conventions

1. A property that refers to a Dronefly database entity (a scope) does not
   need an `_id` or `_key` suffix. Examples: `scope`, `member`, `source`,
   `target`, `member_event`, `default_user`.
2. `inat_*_id` properties keep `_id`. They are iNaturalist identifiers, not
   Dronefly DB entities.
3. Scope reference forms:
   - If the property name already implies the namespace (`default_user`,
     `member_event`), use a bare id: `default_user = 1`, `member_event = 1`.
   - If the target scope is a child scope of the current section, use the
     list form: `["<namespace>", <id>]`, e.g. `member = ["user", 1]`.
   - If the target scope is not a child scope of the current section, use
     the dotted path form: `"workspace.1.event.1"` (i.e. `".".join(ScopePath)`).
   - `["<namespace>", "<raw db key>"]` is also accepted for losslessness.
4. In the database, scope reference settings are stored as the JSON-safe
   list `["<namespace>", "<key>"]` so import/export is symmetric.
5. Local ids vs. DB keys:
   - TOML section ids are local to their parent section. The event section
     is `[workspace.<ws>.event.<local event id>]`.
   - The DB key for an event scope is `("<namespace>", "<ws>:<local event id>")`
     via `server_event_scope_key`. One module owns the conversion both ways
     (`scope_path_to_key` / `scope_key_to_path` in `models/workspace.py`).
6. Event sections:
   - The section key is the local event id, never the project id.
   - `inat_project_id` is an ordinary property of the event section.
   - Event alias rows (`kind="event"`) get `target_id = inat_project_id`.
   - The legacy `project_id` property is retired.
7. Memberships nest in the section that owns `scope`:
   `[[workspace.<ws>.event.<n>.membership]]` with `member = ["user", 1]`.
8. Structural links (`contains`, `inherits`, `owns_event`) are derived from
   section nesting. They are not written as `[[link]]` entries; only
   non-structural links are exported as top-level `[[link]]` (path form).
9. `member_event` is a configurable setting on the workspace scope (`["event", "<ws>:<n>"]`
   in the DB, bare local id in TOML). It replaces the hardwired "ever"
   event used by `UserFormatter` for the member badge. Only workspaces have
   this setting.
10. A leading underscore marks node metadata (`_label`, `_created_at`,
    `_updated_at`, plus any extra keys). On import the underscore is
    stripped, so `_env` becomes `metadata["env"]`; on export it is re-added
    without doubling.

## Layout

```toml
_label = "global"          # root scope metadata (top level)
default_user = 1           # root scope setting -> ["user", "1"]
inat_place_id = 6712       # root ([defaults]) setting

[aliases.place]            # root scope aliases
can = 6712
ns = { id = 6853, slug = "nova-scotia-ca" }

[cli]                      # ("cli", "default") scope
per_page = 20
inat_place_id = 6712

[user.1]                  # ("user", "1"): profile columns + settings
inat_user_id = 424242
inat_place_id = 6789
lang = "en"
known_all = true

[workspace.1]              # ("workspace", "1")
_label = "Halifax"
member_event = 1           # -> ["event", "1:1"]

[workspace.1.defaults]     # merged as plain settings on the workspace scope
inat_place_id = 130864

[workspace.1.aliases.place]
hfx = 27573

[workspace.1.event.1]      # ("event", "1:1"): local event id is the key
alias = "ever"             # event alias -> target_id = inat_project_id
inat_project_id = 29487
main = true
emoji = ["😆"]
role = ""                  # Discord role binding (port-specific; kept lossless)
teams = []                 # Discord teams (port-specific; kept lossless)

[[workspace.1.event.1.membership]]
member = ["user", 1]       # dotted "user.1" is equivalent
role = "member"
active = true

[[link]]                   # non-structural links only, path form
source = "workspace.1"
target = "workspace.global"
relation = "review"
priority = 5
```

## Importer-specific notes

- `red_json_importer.py` builds event scopes from Red's `event_projects`,
  numbered sequentially per guild in Red's insertion order. The abbreviation
  becomes the `kind="event"` alias, and `inat_project_id`, `main`, `emoji`,
  `role`, `teams` become settings. A main `ever` event sets the workspace's
  `member_event`.
- `server` / `banned` have no `user_profiles` column in schema v5, so they
  are imported as settings on the user scope.
- `ReadOnlyTomlOverlay` is built on `build_from_toml`, so it reads exactly
  this layout (there is no second schema).
