# Day-in-Life Explorer

This project prepares a compact, anonymous sample for an interactive browser of U.S. American Time Use Survey (ATUS) diaries.

## Dataset choice

The data source is the [U.S. Bureau of Labor Statistics American Time Use Survey (ATUS), 2024](https://www.bls.gov/tus/data/datafiles-2024.htm). It is a strong fit because the public files include:

- one complete 24-hour activity diary per respondent;
- broad occupation category (`TRDTOCC1`);
- age and reported sex from the roster file; and
- household-child and diary-day variables from the respondent file.

The explorer joins the respondent, roster, and activity files using `TUCASEID`, then includes up to 48 stratified diary records for each of the 22 published occupation groups (1,056 diaries total). It intentionally omits public case identifiers from the browser data.

## Files

- `data/raw/` — source ATUS respondent, roster, and activity extracts.
- `data/atus-diary-sample.json` — compact browser data produced from those source files.
- `scripts/build_atus_sample.py` — reproducible data-preparation script.
- `templates/day-in-life-explorer.template.html` — explorer interface template.

## Rebuild

Run this from the project folder after replacing the source files:

```sh
python3 scripts/build_atus_sample.py \
  --respondents data/raw/atusresp_2024.dat \
  --roster data/raw/atusrost_2024.dat \
  --activities data/raw/atusact_2024.dat \
  --output data/atus-diary-sample.json \
  --template templates/day-in-life-explorer.template.html \
  --fragment /Users/patpataranutaporn/.codex/visualizations/2026/07/17/019f6e7f-be86-7490-95c1-e2f1132c8cf1/day-in-life-explorer.html
```

The app shows individual anonymized diary days, not a modeled or average day. `TRDTOCC1` is a broad occupation group, not a specific job title; ATUS records reported sex as male or female in these files.
