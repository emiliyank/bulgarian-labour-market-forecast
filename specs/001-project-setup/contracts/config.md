# Configuration Contract: `config.yaml`

The project reads one configuration file at the repository root. Later commands reuse the loaded settings. This feature provides the loader; skeleton CLI commands do not call it.

## Starter file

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

See [data-model.md](../data-model.md) for field rules.

## Successful load

A valid file returns typed settings that include:

- integer `seed`
- the four data-folder paths
- the three later-phase placeholder keys

Two loads of the same valid file return the same settings.

## Failed load

The loader stops and reports the problem. It does not invent values. Message shapes:

| Case | Message shape |
|------|----------------|
| Missing file | `Configuration file not found: config.yaml` |
| Unreadable file | `Configuration file is unreadable: config.yaml (<reason>)` |
| Invalid YAML | `Invalid YAML in config.yaml at line L, column C: <parser problem>` |
| Empty or non-mapping | `Invalid configuration in config.yaml: expected a mapping` |
| Missing key | `Missing required configuration key: <key>` |
| Wrong type | `Invalid type for configuration key <key>: expected <type>, got <type>` |
| Unknown key | `Unknown configuration key: <key>` |

A present placeholder key with value `null` is valid. A missing placeholder key is a missing-key failure.
