# CLI Contract: `lmf`

The maintainer-facing command-line interface for the pipeline. Help text and runtime messages are English.

## Invocation

```text
uv run lmf --help
uv run lmf <command>
```

`<command>` is one of: `download`, `process`, `backtest`, `forecast`, `index`, `export`.

## Help

`uv run lmf --help` exits `0` and lists all six pipeline commands. Each pipeline command’s help text states that the command is not yet available.

## Unimplemented pipeline command

Invoking any of the six pipeline commands in this feature:

- writes a message that the command is not yet available
- does not report success
- exits `1`
- does not download, process, or load labour-market data
- does not load `config.yaml`

Example message shape:

```text
The 'download' command is not yet available.
```

## Unknown command

Invoking a name that is not a planned command:

- reports that the command is unknown
- points to help
- exits `2`

## Out of scope

This contract does not define download, parse, forecast, index, or export behaviour. Later features replace the corresponding stub.
