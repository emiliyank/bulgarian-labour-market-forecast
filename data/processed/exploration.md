# Eurostat exploration notes

These notes describe the processed Eurostat extract.

## TOTAL versus the 40-group sum

- 2011: TOTAL 2962.2, 40-group sum 2935.3, gap 26.9 (complete year)
- 2012: TOTAL 2931.0, 40-group sum 2906.2, gap 24.8 (complete year)
- 2013: TOTAL 2932.1, 40-group sum 2908.2, gap 23.9 (complete year)
- 2014: TOTAL 2977.7, 40-group sum 2951.6, gap 26.1 (incomplete year)
- 2015: TOTAL 3028.5, 40-group sum 3001.8, gap 26.7 (incomplete year)
- 2016: TOTAL 3014.0, 40-group sum 2988.6, gap 25.4 (complete year)
- 2017: TOTAL 3146.2, 40-group sum 3119.0, gap 27.2 (incomplete year)
- 2018: TOTAL 3148.0, 40-group sum 3125.0, gap 23.0 (complete year)
- 2019: TOTAL 3039.9, 40-group sum 3015.2, gap 24.7 (incomplete year)
- 2020: TOTAL 2927.7, 40-group sum 2903.6, gap 24.1 (incomplete year)
- 2021: TOTAL 2873.5, 40-group sum 2849.0, gap 24.5 (incomplete year)
- 2022: TOTAL 2934.9, 40-group sum 2912.7, gap 22.2 (incomplete year)
- 2023: TOTAL 2924.0, 40-group sum 2901.4, gap 22.6 (incomplete year)
- 2024: TOTAL 2925.4, 40-group sum 2903.6, gap 21.8 (incomplete year)
- 2025: TOTAL 2921.1, 40-group sum 2901.7, gap 19.4 (incomplete year)

The gap is expected. Armed forces are excluded from the 40 groups, and Eurostat also publishes a no-response remainder. Incomplete years omit unpublished occupation cells from the 40-group sum.

## Missing kept cells

- OC63 2014: published value absent, stored null
- OC63 2015: published value absent, stored null
- OC63 2017: published value absent, stored null
- OC63 2019: published value absent, stored null
- OC63 2020: published value absent, stored null
- OC63 2021: published value absent, stored null
- OC63 2022: published value absent, stored null
- OC63 2023: published value absent, stored null
- OC63 2024: published value absent, stored null
- OC63 2025: published value absent, stored null

## Break flags

TOTAL break years: 2011, 2019, 2021, 2024
- OC11: 2011, 2019, 2021, 2024; same as TOTAL
- OC12: 2011, 2019, 2021, 2024; same as TOTAL
- OC13: 2011, 2019, 2021, 2024; same as TOTAL
- OC14: 2011, 2019, 2021, 2024; same as TOTAL
- OC21: 2011, 2019, 2021, 2024; same as TOTAL
- OC22: 2011, 2019, 2021, 2024; same as TOTAL
- OC23: 2011, 2019, 2021, 2024; same as TOTAL
- OC24: 2011, 2019, 2021, 2024; same as TOTAL
- OC25: 2011, 2019, 2021, 2024; same as TOTAL
- OC26: 2011, 2019, 2021, 2024; same as TOTAL
- OC31: 2011, 2019, 2021, 2024; same as TOTAL
- OC32: 2011, 2019, 2021, 2024; same as TOTAL
- OC33: 2011, 2019, 2021, 2024; same as TOTAL
- OC34: 2011, 2019, 2021, 2024; same as TOTAL
- OC35: 2011, 2019, 2021, 2024; same as TOTAL
- OC41: 2011, 2019, 2021, 2024; same as TOTAL
- OC42: 2011, 2019, 2021, 2024; same as TOTAL
- OC43: 2011, 2019, 2021, 2024; same as TOTAL
- OC44: 2011, 2019, 2021, 2024; same as TOTAL
- OC51: 2011, 2019, 2021, 2024; same as TOTAL
- OC52: 2011, 2019, 2021, 2024; same as TOTAL
- OC53: 2011, 2019, 2021, 2024; same as TOTAL
- OC54: 2011, 2019, 2021, 2024; same as TOTAL
- OC61: 2011, 2019, 2021, 2024; same as TOTAL
- OC62: 2011, 2019, 2021, 2024; same as TOTAL
- OC63: 2011, 2019, 2021; differs from TOTAL
- OC71: 2011, 2019, 2021, 2024; same as TOTAL
- OC72: 2011, 2019, 2021, 2024; same as TOTAL
- OC73: 2011, 2019, 2021, 2024; same as TOTAL
- OC74: 2011, 2019, 2021, 2024; same as TOTAL
- OC75: 2011, 2019, 2021, 2024; same as TOTAL
- OC81: 2011, 2019, 2021, 2024; same as TOTAL
- OC82: 2011, 2019, 2021, 2024; same as TOTAL
- OC83: 2011, 2019, 2021, 2024; same as TOTAL
- OC91: 2011, 2019, 2021, 2024; same as TOTAL
- OC92: 2011, 2019, 2021, 2024; same as TOTAL
- OC93: 2011, 2019, 2021, 2024; same as TOTAL
- OC94: 2011, 2019, 2021, 2024; same as TOTAL
- OC95: 2011, 2019, 2021, 2024; same as TOTAL
- OC96: 2011, 2019, 2021, 2024; same as TOTAL

## Small, unreliable, or jumpy series

Share years: 2011, 2012, 2013, 2016, 2018
- OC62: small, unreliable
- OC63: small, unreliable
- OC94: small, unreliable, jumpy
- OC95: small, unreliable, jumpy
