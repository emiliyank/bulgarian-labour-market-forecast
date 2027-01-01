# Прогноза за пазара на труда в България

## Цел

За всяка от 40-те групи професии в България да се публикува прогноза за заетостта за 2030 и 2035 г. и относителен риск от недостиг, на разбираем български език, за ученици, родители, работодатели и академии за обучение.

## Фаза 0: Решения за обхвата

- **Аудитория:** ученици и родители, работодатели и академии за обучение
- **Детайл:** 40 двуцифрени групи (НКПД-2011 / ISCO-08), въоръжените сили са изключени
- **Резултат:** относителен индекс на недостиг, а не брой липсващи работници
- **Хоризонт:** 2030 и 2035 г.
- **Данни:** използваме само отворени данни

**Не влиза в v1:** прогнози на 3-цифрено ниво по НКПД, регионални прогнози, автоматично събиране на обяви за работа, предлагане на завършили, машинно обучение, потребителски акаунти, база данни.

## Как да стартирате проекта

Тези стъпки са за човека, който поддържа проекта. Командите се изпълняват от основната папка на хранилището.

1. Ако `uv` още не е инсталиран, инсталирайте го и отворете нов прозорец на PowerShell.
2. Инсталирайте Python 3.12:

```powershell
uv python install
```

3. Инсталирайте проекта и заключените зависимости:

```powershell
uv sync --locked
```

4. Проверете командния интерфейс:

```powershell
uv run lmf --help
```

5. Пуснете проверката за стил:

```powershell
uv run ruff check
```

6. Пуснете автоматичните тестове:

```powershell
uv run pytest
```

## Download and process

These commands are for the maintainer. Run them from the repository root after the private Cedefop files are already in `data/raw/cedefop/`.

```powershell
uv run lmf download
uv run lmf process
```

`download` saves the public Eurostat JSON extract and the public CLSSI workbook, each with a download sidecar. It does not download the private Cedefop archive.

`process` reads the saved Eurostat and CLSSI files, the local Cedefop workbooks, and `data/reference/occupations.csv`. It writes separate Eurostat and Cedefop tables, shares for complete Eurostat years, and exploration notes. Missing published Eurostat cells stay null and are logged. Raw files stay unchanged.


## Cedefop file inspection

These notes record the local Skills Forecast 2026 archive. They describe structure only. Raw Cedefop values are not copied here.

The archive contains 20 Excel files and `CedefopSkillsForecast2026_documentation.pdf`. Appendix B lists 19 Excel files. The undocumented extra file is `Population_age.xlsx`.

Every Excel file has sheets `Info_sheet` and `Data`. Country labels include `Bulgaria`. Year columns on the inspected workbooks run from 2015 through 2035. Units are numbers of workers or persons, not thousands.

| File | Data columns | Years | Country label |
|---|---|---|---|
| `Employment_occupation.xlsx` | Country, Occupation, isco_1d_code, years | 2015–2035 | Bulgaria |
| `Employment_occupation_detail.xlsx` | Country, Occupation, isco_2d_code, years | 2015–2035 | Bulgaria |
| `Employment_occupation_detail_qualification.xlsx` | Country, Occupation, isco_2d_code, Qualification, years | 2015–2035 | Bulgaria |
| `Employment_qualification.xlsx` | Country, Qualification, years | 2015–2035 | Bulgaria |
| `Employment_sector.xlsx` | Country, Sector, nace_1d_code, years | 2015–2035 | Bulgaria |
| `Employment_sector_broad.xlsx` | Country, Sector_broad, years | 2015–2035 | Bulgaria |
| `Employment_sector_detail.xlsx` | Country, Sector_detailed, years | 2015–2035 | Bulgaria |
| `Employment_sector_occupation_detail.xlsx` | Country, Sector, nace_1d_code, Occupation, isco_2d_code, years | 2015–2035 | Bulgaria |
| `Employment_total.xlsx` | Country, years | 2015–2035 | Bulgaria |
| `Job_openings_occupation.xlsx` | Country, Occupation, isco_1d_code, Breakdown, years | 2015–2035 | Bulgaria |
| `Labour_force_age_gender.xlsx` | Country, Gender, Ageband, years | 2015–2035 | Bulgaria |
| `Labour_force_age_qualification.xlsx` | Country, Age, Qualification, years | 2015–2035 | Bulgaria |
| `Labour_force_gender_qualification.xlsx` | Country, Gender, Qualification, years | 2015–2035 | Bulgaria |
| `Labour_force_total.xlsx` | Country, years | 2015–2035 | Bulgaria |
| `Population_age.xlsx` | Country, Ageband, years | 2015–2035 | Bulgaria |
| `Replacement_demand_occupation.xlsx` | Country, Occupation, isco_1d_code, years | 2015–2035 | Bulgaria |
| `Replacement_demand_occupation_detail.xlsx` | Country, Occupation, isco_2d_code, years | 2015–2035 | Bulgaria |
| `Replacement_demand_occupation_detail_qualification.xlsx` | Country, Occupation, isco_2d_code, Qualification, years | 2015–2035 | Bulgaria |
| `Replacement_demand_qualification.xlsx` | Country, Qualification, years | 2015–2035 | Bulgaria |
| `Replacement_demand_total.xlsx` | Country, years | 2015–2035 | Bulgaria |

`Employment_occupation_detail.xlsx` contains the 40 Appendix A two-digit codes plus a `Total` row. The extra row is a country total, not a 41st occupation group. The documentation’s “41 occupations” count matches 40 groups plus that total.

The 40-group employment sum is below that Cedefop Bulgaria total in every year. The gap is about 20 to 25 thousand persons and matches the exclusion of armed forces from the 40-group set. `config.yaml` records `cedefop_sum_tolerance_thousands: 30.0` so that known gap does not stop process, while a missing occupation group still fails the check.

`Replacement_demand_occupation_detail.xlsx` stores yearly values, not one period total and not five-year blocks. The years run from 2015 through 2035, which is 21 yearly values. Processed replacement rows therefore use `period_start = period_end = year`. Later replacement-rate work must not divide those yearly values by the number of years again.

`Info_sheet` marks the last historical year as 2023, so 2024–2035 are stored as forecast years unless a later file changes that label.

Qualification labels in the occupation-qualification file are `1 Low`, `2 Medium_general`, `3 Medium_vocational`, `4 High`, and `Total`. The processed education table keeps the four education levels and does not store `Total` as a fifth level.

## CLSSI coverage

The public CLSSI workbook has one sheet per country, including `BG`. The Bulgaria sheet publishes `Labour Shortage Index`, `LSI (Comp.)`, `LSI1`, `LSI2`, and `LSI3`. Components are published separately. On the current Bulgaria sheet, the published index equals the mean of the three components. The published briefing order is growth, replacement, and imbalance, so `LSI3` is the imbalance candidate.

The current Bulgaria sheet has 38 occupation rows. `OC63` and `OC95` are absent. Those scores are not invented.


