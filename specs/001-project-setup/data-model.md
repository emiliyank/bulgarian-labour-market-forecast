# Data Model: Project Setup

This feature stores project settings, not labour-market observations. No employment values are created or transformed.

## Project configuration

The single set of project parameters, loaded from `config.yaml` at the repository root.

| Field | Type | Required | Rules |
|-------|------|----------|--------|
| `seed` | integer | yes | Must be a real integer. Booleans are invalid. Starter value is `42`. |
| `data.raw` | path string | yes | Non-empty. Starter value `data/raw`. |
| `data.reference` | path string | yes | Non-empty. Starter value `data/reference`. |
| `data.processed` | path string | yes | Non-empty. Starter value `data/processed`. |
| `data.output` | path string | yes | Non-empty. Starter value `data/output`. |
| `models` | null or mapping | yes, key must exist | Starter value `null`. This feature does not invent inner model values. |
| `forecast_scenarios` | null or mapping | yes, key must exist | Starter value `null`. This feature does not invent scenario values. |
| `shortage_index` | null or mapping | yes, key must exist | Starter value `null`. This feature does not invent index values. |

Unknown top-level keys and unknown keys under `data` are invalid.

Relative paths resolve against the directory that contains `config.yaml`. Load does not require the folders or later-phase data files to exist.

## Configuration load result

A load ends in exactly one of two states:

| State | Meaning |
|-------|---------|
| Loaded | A complete typed configuration is available. Repeated loads of the same file return the same values. |
| Failed | The project stops and reports the problem. No partial or defaulted settings are returned. |

Failure cases:

- configuration file missing
- configuration file unreadable
- empty file or invalid YAML
- root value is not a mapping
- required key missing
- required key has the wrong type
- unknown key present

## Command-line command

One planned pipeline action, plus help.

| Name | State in this feature | Success exit | Failure exit |
|------|------------------------|--------------|--------------|
| `download` | not yet available | none | `1` |
| `process` | not yet available | none | `1` |
| `backtest` | not yet available | none | `1` |
| `forecast` | not yet available | none | `1` |
| `index` | not yet available | none | `1` |
| `export` | not yet available | none | `1` |
| `--help` | available | `0` | none |
| unknown command | rejected | none | `2` |

State transition: a later feature may move one pipeline command from “not yet available” to “implemented.” This feature does not perform that transition.

## Quality check result

| Check | Pass | Fail |
|-------|------|------|
| Style check | `ruff check` reports no issues in delivered source and tests | any reported issue |
| Automated tests | every pytest test passes | any failing or erroring test |

## Relationships

- The configuration loader produces one configuration load result.
- Later pipeline commands will read the loaded configuration. Skeleton commands in this feature do not.
- Quality check results are independent of labour-market data, which this feature does not load.
