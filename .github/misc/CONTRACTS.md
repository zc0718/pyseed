# pyseed Contracts

`pyproject.toml` is the single source of truth and the only consumer-facing configuration entry.
All project-specific switches live in `[tool.pyseed]` (`schema = 1`) and are read only through
`.github/misc/meta.py`; build tooling, gates and CI never define a second copy.

## Ownership zones

| Zone | Paths | Owner | Change rule |
|---|---|---|---|
| Template surface | patterns in `.github/misc/scaffold-paths.txt` (workflows, generic tooling under `.github/misc/`, skills, editor/devcontainer) | upstream template | modify only via `tolerated` + `patches/scaffold-forks.patch` in `.github/project/scaffold.json` (G1–G7, budget ratchet) |
| Project surface | `pyproject.toml`, `src/`, `tests/`, `README.md`, `docs/`, `.github/project/**`, `workspace/` | consuming project | free to edit; not counted as scaffold drift |
| Template text | `LICENSE`, `NOTICE` | upstream template, byte-pinned | hashed in `scaffold.json:template_text` (G5); never edit; third-party notices go to `.github/misc/THIRD_PARTY_NOTICES.md` |

`[tool.pyseed].is_template` is `true` only in the upstream pyseed repository. Template
instantiation flips it to `false` and renames `src/pyseed/` to `src/<import_name>/`.

## `[tool.pyseed]` fields

| Field | Meaning / default |
|---|---|
| `schema` | contract version; must be `1` |
| `is_template` | `true` only for the upstream template repo; instance identity checks key off this |
| `import_name` | Python package directory under `src/`; defaults to the normalised `[project].name` |
| `scaffold` | pinned template release version used by `scaffold_gate.py` |
| `template_repository` | upstream GitHub repository (`owner/repo`) used to fetch pinned releases |
| `coverage.all` | minimum line coverage floor (hit/found counts, ratchet-only: raise with tests, lower only with reason) |
| `coverage.core_scopes` | optional path prefixes for scope reports |
| `cython.scope` | explicit subset of `src/` Cythonized for source protection; absent/empty = no encryption, all source public; non-empty enables platform-specific wheels and disables sdist publication by default (`cython.allow_sdist = true` explicitly permits it with a warning) |
| `foreign.extensions` | non-Python source declarations (`c`, `cpp`, `cython`, `fortran`): each maps `module`, `language`, `sources`, optional `headers`, required `.pyi` `stub`; absent/empty = pure Python project |
| `interop.backend` / `interop.targets` | SWIG (or registered equivalent) external-API targets (`csharp`, `java`, `lua`, `ruby`, `go`; unknown/assembly targets rejected); requires a C ABI source under `foreign.extensions`; empty = disabled |
| `gui.desktop` / `gui.web` | independent optional GUI toggles; `desktop` = PySide6 + pyqtgraph only; `web` = Streamlit only in a container; both false by default |
| `release.platforms` | target platforms for the CLI wheel (default `linux`, `windows`, `macos`); desktop/web legs derive from `gui.*`; GUI legs are local/offline, not built in online CI |
| `workflow_triggers.*` | standing permission switches for CI pipelines (`build`, `tests`, `docs`, `security_scan`, `release`); commit emoji supply intent |

Unknown or malformed values fail loudly (`python .github/misc/gates.py config` / `metadata`).

## `src/` template-level constraints (enforced by `gates.py layout` / `metadata`)

1. `src/` contains exactly one top-level package directory: `src/<import_name>/` with `__init__.py`.
2. Non-public implementation lives under `src/<import_name>/_private/` (or `_`-prefixed modules);
   public modules outside `_private` may not import `_private`; consumers never see `_private` in
   the public API contract or docs.
3. Public API is exported only from `src/<import_name>/__init__.py` and registered in
   `.github/misc/contracts/public_api.json` with a reason; `CHECKLIST.md` is generated.
4. `py.typed` is present; native/Cython modules ship a matching `.pyi` stub; `gates.py stubs` runs
   `mypy.stubtest` when extensions are configured.
5. Instances (`is_template=false`) may not keep `pyseed` in the package name, `src/pyseed/` or
   project files; template tooling never hardcodes the package name.

## File placement (R15)

Root whitelist (`gates.py layout`): `pyproject.toml`, `README.md`, `LICENSE`, `NOTICE`,
`.gitignore`, `.editorconfig`, and a semantic-release-generated `CHANGELOG.md` (never hand-edited).
Everything else lives under `.github/misc/` (gates, configs, semantic-release/commitlint, contracts,
templates), `.github/workflows/`, `.github/project/` (downstream private gates + patches),
`.github/skills/`, `src/`, `tests/`, `docs/`, `.vscode/`, `.devcontainer/`.

## Tools & environment

No lockfile is committed and no environment manager is assumed: `venv + pip`, `conda`, `mamba`
and `uv` all work. Dev dependencies are `[project.optional-dependencies].dev`; CI runs the same
`.github/misc/gates.py` entry point used locally. Exit codes: `0` clean, `1` gate failure,
`2` setup error.

## Gates

`.github/misc/gates.py <gate>`: `metadata`, `config`, `layout`, `neutral`, `ci-policy`,
`docs-contract`, `api`, `stubs`, `lint`, `format`, `types`, `test`, `build`, `package`,
`scaffold`, `all`, `selfcheck` (append `--selftest` where supported; `selfcheck --selftest` runs
every data-gate fixture suite). `scaffold_gate.py` implements G1–G7, `--pin`, `--selftest`,
`--list`, `SCAFFOLD_SOURCE` and the offline baseline.

## Documentation & Gallery contract

- `docs/build.py` is the single documentation build entry (`python docs/build.py`), defines
  `_validate_doc_sources` (HeT-AI-Gallery tree-sync marker), runs Sphinx in strict mode, outputs
  `docs/sphinx/build/html/`, copies `docs/images/ALL_title_card.png` to `_images/`.
- Documentation is separated from implementation: no `sphinx.ext.autodoc`, `viewcode` or
  `linkcode`; `html_show_sourcelink = False`, `html_copy_source = False`; API pages render from
  static contract + `.pyi` stubs without importing the package; `informatics` is not a required
  dependency.
- Gallery registration (in `HeT-AI-Gallery`): `config/repos.yml` + `config/gallery.json`; the
  gallery workflow clones the repo and runs `docs/build.py` (Ubuntu-only in our own CI too).

## Bootstrap / instantiation

`template-bootstrap.yml` runs on the template-creation push (`event.created` or zero `before`):
reads `github.event.repository.name` (user-entered `aaa`) from native event payload via
`$GITHUB_EVENT_PATH`, runs `.github/misc/init.py` (structured rename, no blind sed), sets
`is_template=false`, materializes `.agents/skills` via `skillkit sync --view-mode copy` and commits
both in one non-release `chore(:wrench:)` commit. `workflow_dispatch` inputs `package_name` /
`import_name` override invalid or mismatched repo names; local `.github/misc/init.py --name ...`
is available. Template surface files are never modified by init (scaffold gate stays green).
