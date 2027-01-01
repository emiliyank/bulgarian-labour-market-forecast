# CLI Contract: `lmf`

The maintainer-facing command-line interface for the pipeline. Help text and runtime messages are English.

## Invocation

```text
uv run lmf --help
uv run lmf download
uv run lmf process
uv run lmf backtest
uv run lmf <later-command>
```

`<later-command>` is one of: `forecast`, `index`, `export`.

## Help

`uv run lmf --help` exits `0` and lists all six pipeline commands. `download`, `process`, and `backtest` help text describes the work those commands perform. The three later commands still say they are not yet available.

## `download` and `process`

These commands keep the behaviour defined by feature `002-data-pipeline`. `process` still writes official `employment.parquet` with missing `OC63` values left null.

## `backtest`

Loads `config.yaml`, then:

- reads official `data/processed/employment.parquet`
- writes Track A and Track B histories without changing the official table
- runs the four models on both tracks for origins 2016–2024 and horizons 1–5
- scores Track A when the 39 groups have published actuals
- scores Track B only when all 40 groups have official published actuals
- writes the comparison tables in [data-model.md](../data-model.md)
- chooses one model per track when horizons 3–5 have scored cases
- records a stop when a track has no horizons 3–5 scores
- updates README notes and any completed chosen-model setting

`backtest` does not need Cedefop files. It does not publish 2030 or 2035 outlooks.

Success: comparison tables written, exit `0`. A recorded Track B stop on the current extract is still success if the tables and the stop record exist.

Failure, including missing official employment, a missing models setting, or an invalid share: readable error, exit `1`, no invented official values or scores.

## Unimplemented later command

Invoking `forecast`, `index`, or `export`:

- writes a message that the command is not yet available
- does not report success
- exits `1`

## Unknown command

Invoking a name that is not a planned command:

- reports that the command is unknown
- points to help
- exits `2`

## Out of scope

This contract does not define forecast, index, or export behaviour.
