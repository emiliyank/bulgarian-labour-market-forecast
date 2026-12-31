# Bulgarian Labour Market Forecast Constitution

## Core Principles

### I. Open Data, No Invented Values
The project uses open data only. Never invent, estimate, or hard-code data values.
If a required file or column is missing, stop and report it. Raw downloads in
`data/raw/` are read-only; every transformation happens in code.

### II. Cedefop Data Stays Private
Never commit, upload, or paste the contents of `data/raw/cedefop/`. Redistribution
of the Cedefop Skills Forecast 2026 files is not allowed. Publish only derived
results for Bulgaria. Cite Cedefop with the wording in IMPLEMENTATION_PLAN.md
Appendix B, and state that the data was modified.

### III. Sources Stay Separate
Never combine Cedefop and Eurostat employment levels. Cedefop employment is based
on National Accounts; Eurostat `lfsa_egai2d` is a survey of residents. Only growth
rates and ratios calculated within one source may be combined.

### IV. No Forecast Leakage
A forecast for year T may use only data available up to its origin year. Any leak
is a bug. Backtests must train only on years up to each origin.

### V. Tested, Reproducible Calculations
Keep every parameter in `config.yaml` and fix the random seed. Use type hints and
add tests for every calculation. Run `ruff check` and `pytest` before ticking a
task box. Two runs with the same seed must give identical output.

### VI. Honest Public Communication
Code and comments are in English; site text is in Bulgarian. Never show a forecast
number without its range. Label shortage as relative to other occupations, not as
an absolute headcount. Label 2035 as a scenario. Never use colour alone to show
risk.

### VII. v1 Stays Small
v1 covers 40 two-digit occupation groups, horizons 2030 and 2035, and a relative
shortage index. Out of scope: 3-digit forecasts, regional forecasts, job-ad
scraping, graduate supply, machine learning, user accounts, and a database.

## Data and Publication Constraints

- Audience: students and parents, employers, and training academies.
- Detail: 40 two-digit groups (НКПД-2011 / ISCO-08); armed forces excluded.
- Pipeline: Python 3.12, `uv`, pandas, numpy, statsmodels, httpx, openpyxl,
  pyarrow, typer.
- Quality: pytest, ruff.
- Site: Next.js static export, TypeScript, reading versioned JSON from the
  pipeline at build time.
- Exchange format: `data/output/forecast_v1.json`.
- Official Bulgarian occupation names come from the НСИ НКПД-2011 publication;
  do not machine-translate them.

## Development Workflow

`IMPLEMENTATION_PLAN.md` is the v1 roadmap and scope. Spec Kit is the delivery
method for each remaining phase.

1. Work on one phase at a time. Do not start the next phase until the current
   gate in `IMPLEMENTATION_PLAN.md` passes.
2. Deliver each phase as one Spec Kit feature, in this order:
   `/speckit-specify` → `/speckit-clarify` → `/speckit-plan` →
   `/speckit-checklist` → `/speckit-tasks` → `/speckit-analyze` →
   `/speckit-implement` → `/speckit-converge`.
3. Feature specs must stay inside the current phase and must not contradict this
   constitution or `IMPLEMENTATION_PLAN.md`.
4. Tick a box in `IMPLEMENTATION_PLAN.md` only when the task is done and its
   check passes.
5. Invoke Spec Kit skills in Cursor chat (`/speckit-*`), not as terminal
   commands. Use the Specify CLI only for install, init, and upgrades.

## Governance

This constitution supersedes ad-hoc implementation choices. Specs, plans, and
code must comply with it. Complexity beyond the v1 stack must be justified
against Principle VII.

Amendments require an update to this file, a semantic version bump, and a matching
change in `IMPLEMENTATION_PLAN.md` when the amendment changes scope or agent
rules. MAJOR: remove or redefine a principle. MINOR: add or materially expand a
principle or section. PATCH: wording or clarification.

Runtime guidance lives in `IMPLEMENTATION_PLAN.md` and
`.specify/memory/constitution.md`.

**Version**: 1.0.0 | **Ratified**: 2026-12-31 | **Last Amended**: 2026-12-31
