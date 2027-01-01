# Bulgarian Labour Market Forecast Constitution

## Core Principles

### I. Open Data, No Invented Values
The project uses open data only. Official source tables never invent, estimate,
or hard-code data values. If a required official file or column is missing, stop
and report it. Raw downloads in `data/raw/` are read-only; every transformation
happens in code.

Exception for the two public forecast tracks: official Eurostat employment stays
unchanged, and missing `OC63` values stay empty in the official processed
employment table. Two derived tracks may then be built:

1. A 39-group track that excludes `OC63` and uses only published employment for
   the other 39 groups.
2. A 40-group track that fills each missing `OC63` year by copying the previous
   year's `OC63` employment, including a previously filled year. Every filled
   cell MUST be flagged as filled, MUST name the source year copied, and MUST
   NOT be written to `data/raw/` or to the official employment table.

Filled `OC63` values are sensitivity inputs, not official Eurostat observations.
No other missing value may be filled under this exception.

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
is a bug. Backtests must train only on years up to each origin. A Track B fill
used at an origin may copy only `OC63` history up to that origin.

### V. Tested, Reproducible Calculations
Keep every parameter in `config.yaml` and fix the random seed. Use type hints and
add tests for every calculation. Run `ruff check` and `pytest` before ticking a
task box. Two runs with the same seed must give identical output.

### VI. Honest Public Communication
Code and comments are in English; site text is in Bulgarian. Never show a forecast
number without its range. Label shortage as relative to other occupations, not as
an absolute headcount. Label 2035 as a scenario. Never use colour alone to show
risk.

The public site MUST present both forecast tracks. The 39-group track MUST say
that `OC63` is excluded because Eurostat often does not publish it. The 40-group
track MUST say that missing `OC63` years were filled by carrying the previous
year forward, and that those filled values are not official Eurostat figures.

### VII. v1 Stays Small
v1 covers two public tracks: 39 two-digit groups excluding `OC63`, and 40
two-digit groups with the labeled `OC63` fill in Principle I. Horizons remain
2030 and 2035, with a relative shortage index. Out of scope: 3-digit forecasts,
regional forecasts, job-ad scraping, graduate supply, machine learning, user
accounts, and a database.

## Data and Publication Constraints

- Audience: students and parents, employers, and training academies.
- Detail: two public tracks. Track A uses the 39 two-digit groups other than
  `OC63`. Track B uses all 40 two-digit groups (НКПД-2011 / ISCO-08), with the
  labeled `OC63` fill allowed by Principle I. Armed forces stay excluded.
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

**Version**: 2.0.0 | **Ratified**: 2026-12-31 | **Last Amended**: 2027-01-01
