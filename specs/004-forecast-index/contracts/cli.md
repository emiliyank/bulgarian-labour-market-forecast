# CLI Contract: `lmf`

The maintainer-facing command-line interface for the pipeline. Help text and runtime messages are English.

## Invocation

```text
uv run lmf --help
uv run lmf download
uv run lmf process
uv run lmf backtest
uv run lmf forecast
uv run lmf index
uv run lmf export
```

## Help

`uv run lmf --help` exits `0` and lists all six pipeline commands. After this feature, `forecast`, `index`, and `export` describe the work they perform.

## Earlier commands

`download`, `process`, and `backtest` keep the behaviour defined by features 002 and 003. Official `employment.parquet` still stores missing `OC63` as null.

## `forecast`

Loads `config.yaml`, then:

- reads official employment, track histories, backtest cases, and the Cedefop total
- uses Track A `average` and assigns Track B `average`, recording that Track B had no scored horizons 3 to 5
- writes total paths, Track A and Track B outlooks, and coverage results
- leaves official missing `OC63` empty

Success: outlook tables written, exit `0`.

Failure, including missing Track A model, missing processed inputs, or a non-positive resampled share: readable error, exit `1`, no invented official values.

## `index`

Loads `config.yaml`, then:

- reads forecast outlooks, Cedefop extracts, CLSSI scores, Eurostat flags, and the private job-openings workbook
- writes Track A and Track B shortage tables and sanity notes
- records a missing survey list instead of inventing ranks

Success: shortage tables and sanity notes written, exit `0`. A missing survey list is still success if that comparison is recorded as unavailable.

Failure, including missing forecast tables or missing private Cedefop openings file: readable error, exit `1`.

## `export`

Loads `config.yaml`, then writes `data/output/forecast_v1.json` from the occupation reference, official history, Track B filled history, outlooks, and shortage results.

Success: JSON written, exit `0`.

Failure, including missing forecast or index outputs: readable error, exit `1`, no invented public values.

## Unknown command

Invoking a name that is not a planned command:

- reports that the command is unknown
- points to help
- exits `2`

## Out of scope

This contract does not define public-site behaviour.
