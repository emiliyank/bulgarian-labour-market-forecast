# Research: Project Setup

## Python 3.12 pin with uv

**Decision**: Pin Python 3.12 with a committed `.python-version` containing `3.12`, and set `requires-python = ">=3.12,<3.13"`. Use `uv python install` and `uv sync --locked` for a clean checkout. Commit `uv.lock`.

**Rationale**: The constitution requires Python 3.12 and `uv`. This machine’s default interpreter is Python 3.14.2, so an open `>=3.12` range would accept the wrong runtime. `.python-version` selects the development interpreter; `requires-python` is the supported range. Committing the lockfile makes two clean checkouts install the same packages.

**Alternatives considered**:
- System Python 3.14: rejected because the constitution requires 3.12.
- `requires-python = ">=3.12"` only: rejected because 3.13 and 3.14 satisfy that range.
- Pin a patch such as `3.12.16`: rejected as unnecessary for v1.
- `uv python pin --global`: rejected because it changes the user machine, not the repo.
- Do not commit `uv.lock`: rejected because clean-checkout installs would drift.

## Package layout and console script

**Decision**: Create a packaged `uv` application named `lmf` with `src/lmf/`, `[project.scripts] lmf = "lmf.cli:app"`, and the `uv_build` backend matching the installed uv (`uv_build>=0.13.7,<0.14`).

**Rationale**: `IMPLEMENTATION_PLAN.md` invokes `uv run lmf ...` and places the CLI in `src/lmf/cli.py`. A packaged src layout lets pytest and the console script import the installed package. The repository folder name is not `lmf`, so the project name must be set explicitly.

**Alternatives considered**:
- Flat `main.py` / `--no-package`: rejected because `lmf` would not be a real console script.
- `--lib`: rejected because this is a CLI application.
- Hatchling or setuptools: rejected; `uv_build` is the uv default for a pure-Python app.
- Poetry, pip+venv, or conda: rejected because the constitution requires `uv`.

## Dependency scope for this feature

**Decision**: Declare only the dependencies this feature needs: `typer` and `pyyaml` as runtime dependencies, and `pytest` plus `ruff` in the uv `dev` group. Do not add pandas, numpy, statsmodels, httpx, openpyxl, pyarrow, Jupyter, or matplotlib yet.

**Rationale**: Principle VII keeps v1 small. Later phases add their libraries when those features start. The constitution names the eventual pipeline stack; it does not require every library to be installed before any data work exists.

**Alternatives considered**:
- Declare the full later-phase stack now: rejected as unused weight in Phase 1.1.
- Put pytest and ruff in runtime dependencies: rejected; they are quality tools.

## YAML parser and typed settings

**Decision**: Add PyYAML and load with `yaml.safe_load`. Validate into frozen dataclasses with explicit checks. Do not add pydantic, dacite, ruamel.yaml, or StrictYAML.

**Rationale**: The constitution requires `config.yaml`, and Python 3.12 has no standard-library YAML parser. PyYAML is the smallest justified addition. Frozen dataclasses plus explicit checks give typed values and readable stop-and-report errors without expanding the v1 stack.

**Alternatives considered**:
- pydantic: stronger validation, but outside the constitution stack and unnecessary for this small schema.
- TypedDict or a raw dict: no runtime guarantee for later commands.
- ruamel.yaml: useful for comment-preserving rewrites; this feature only reads.
- Default values in code when config is wrong: rejected because that invents settings.

## Starter `config.yaml` schema

**Decision**:

```yaml
seed: 42

data:
  raw: data/raw
  reference: data/reference
  processed: data/processed
  output: data/output

models: null
forecast_scenarios: null
shortage_index: null
```

Resolve relative paths against the directory that contains `config.yaml`. Do not check that data folders or later-phase files exist during load. Reject unknown keys. Reject `bool` for `seed`. Accept `null` for the three later-phase placeholder keys. Do not add inner later-phase keys such as `damped_phi`.

**Rationale**: The spec requires a fixed seed, data-folder locations, and later-phase placeholder keys, and forbids inventing later-phase values. `42` is a documented project parameter, not a labour-market value. Path existence belongs to later phases and to the repository-layout check, not to config load.

**Alternatives considered**:
- Seed only, or seed plus paths without placeholders: rejected by the clarification session.
- Fill `damped_phi: 0.9` now: rejected because this feature must not invent later-phase values.
- Require data files to exist at load time: rejected because later-phase files need not exist yet.

## Ruff and pytest

**Decision**: Configure both tools in `pyproject.toml`. Ruff selects `E`, `F`, `I`, `UP`, and `B`, with line length 88. Pytest uses `testpaths = ["tests"]` and `--import-mode=importlib`. Tests import the installed `lmf` package. Document `uv run ruff check` and `uv run pytest`.

**Rationale**: One project file keeps install, lint, and test settings together. The selected ruff groups catch errors, unused names, import order, 3.12 upgrades, and common bugs without enabling `ALL`. An installed src package matches the `lmf` console script.

**Alternatives considered**:
- Separate `ruff.toml` and `pytest.ini`: extra files for a small project.
- Ruff defaults or `ALL`: larger and less explicit.
- `pythonpath = ["src"]`: fallback for an uninstalled package; this project is packaged.
- `ruff format` as a gate: constitution requires `ruff check`, not formatting.

## CLI skeleton

**Decision**: One Typer app in `src/lmf/cli.py` with commands `download`, `process`, `backtest`, `forecast`, `index`, and `export`. Help text is English. Each stub docstring and runtime message says the command is not yet available. Stubs write to stderr and exit `1`. Unknown commands keep Typer’s default usage error and exit `2`, including a pointer to `--help`. `lmf --help` exits `0`. Stub commands do not load `config.yaml`. Test with `typer.testing.CliRunner`, plus one optional `uv run lmf --help` smoke check.

**Rationale**: The constitution chose Typer. Distinct exit codes separate “command exists but is not ready” from “unknown command.” Loading config in stubs would hide the unimplemented-command message and couple CLI tests to a valid config file.

**Alternatives considered**:
- argparse: more boilerplate; constitution already chose Typer.
- Direct Click: loses Typer’s typed commands with no v1 gain.
- No-op stubs that exit `0`: rejected because a script could mistake them for completed work.
- Load config in every stub: rejected for this feature.

## Repository folders created now

**Decision**: Create `data/raw/`, `data/raw/cedefop/`, `data/reference/`, `data/processed/`, `data/output/`, `notebooks/`, `src/lmf/`, `src/lmf/sources/`, `tests/`, and `web/`. Keep empty tracked folders with `.gitkeep`. Do not add `notebooks/01_explore.ipynb`, later-phase modules such as `models.py`, or the Next.js site.

**Rationale**: The spec requires the planned folders. Later-phase source files and the exploration notebook belong to later features. `data/raw/cedefop/` may exist locally, but its contents stay ignored.

**Alternatives considered**:
- Create every later-phase module as an empty stub: rejected as unused scope.
- Add the exploration notebook now: rejected by the spec.
- Leave empty folders untracked: rejected because a clean checkout would miss the planned layout.

## README setup steps

**Decision**: Add a Bulgarian setup section to the existing README. Keep the commands themselves as `uv python install`, `uv sync --locked`, `uv run lmf --help`, `uv run ruff check`, and `uv run pytest`. Do not rewrite the README into a finished public report.

**Rationale**: Clarification requires setup steps in the README, in Bulgarian, matching the current README. Commands stay identical to the toolchain.

**Alternatives considered**:
- English setup steps: rejected by the clarification session.
- Setup steps only in `IMPLEMENTATION_PLAN.md`: rejected by the clarification session.
