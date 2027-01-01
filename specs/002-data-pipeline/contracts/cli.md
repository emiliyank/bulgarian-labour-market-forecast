# CLI Contract: `lmf`

The maintainer-facing command-line interface for the pipeline. Help text and runtime messages are English.

## Invocation

```text
uv run lmf --help
uv run lmf download
uv run lmf process
uv run lmf <later-command>
```

`<later-command>` is one of: `backtest`, `forecast`, `index`, `export`.

## Help

`uv run lmf --help` exits `0` and lists all six pipeline commands. `download` and `process` help text describes the data work. The four later commands still say they are not yet available.

## `download`

Loads `config.yaml`, then:

- downloads the configured Eurostat JSON extract
- downloads the configured CLSSI workbook
- saves each raw file unchanged
- writes a download sidecar with the URL and UTC time
- does not download or reconstruct the private Cedefop Skills Forecast archive

Success: exit `0`.

Failure, including network errors, HTTP errors, or an incomplete write: readable error, exit `1`, no invented data, no leftover file presented as a complete download.

## `process`

Loads `config.yaml`, then reads:

- the saved Eurostat raw file
- the saved CLSSI raw file
- the local Cedefop workbooks
- `data/reference/occupations.csv`

It writes the processed tables and exploration outputs in [data-model.md](../data-model.md). It does not edit raw files. It does not write a combined Eurostat-Cedefop employment level.

Success: exit `0`.

Failure, including a missing file, column, occupation reference field, failed total check, or Cedefop sum outside tolerance: readable error, exit `1`, no invented values.

If the private Cedefop files are absent, `process` stops and reports that they are missing.

## Unimplemented later command

Invoking `backtest`, `forecast`, `index`, or `export`:

- writes a message that the command is not yet available
- does not report success
- exits `1`

Example message shape:

```text
The 'backtest' command is not yet available.
```

## Unknown command

Invoking a name that is not a planned command:

- reports that the command is unknown
- points to help
- exits `2`

## Out of scope

This contract does not define backtest, forecast, index, or export behaviour.
