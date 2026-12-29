# Aadhaar Enrolment Societal Analytics

Explore enrolment totals, compare districts and review unusual records. The example contains **24,350 synthetic rows** covering six states and 30 districts. The data cannot establish migration, fraud or demand for a particular service.

Open `docs/index.html` for the precomputed dashboard. Choose a state to enable the district menu. Districts with matching names stay separate. Use the Streamlit app to work with local aggregates and download daily totals for the current selection.

## Run locally

```sh
python -m venv .venv
# On Windows PowerShell use .\.venv\Scripts\Activate.ps1
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Streamlit looks for `data/aadhaar.csv` next to the app. If the file is absent it loads `data/sample_aadhaar.csv` and displays a sample notice. Provide only aggregate counts. Leave out Aadhaar numbers, names and personal details.

## Input CSV

| Column | Expected value |
| --- | --- |
| `date` | Day first, such as `02-03-2025`, or ISO, such as `2025-03-02` |
| `state`, `district` | Nonempty names |
| `pincode` | Six digits, stored as text to preserve leading zeros. Five digits are accepted for the bundled sample. |
| `age_0_5`, `age_5_17`, `age_18_greater` | Nonnegative whole counts of up to ten digits |

Invalid rows are skipped and counted. Missing columns or an entirely invalid file stop processing with a message. A blank count is missing data. Enter an explicit zero when the observed count was zero.

## Build the static dashboard

```sh
python build_site_data.py
```

The default build reads **only the bundled sample** and refreshes `docs/data.js`. The website loads that file directly. To preview another aggregate dataset, copy `docs/index.html` to a separate local folder and write the data beside it.

```sh
python build_site_data.py --input data/aadhaar.csv --output private-preview/data.js
```

Keep private results out of version control. Anyone with access to the published site can read its data file, including the PIN codes, reported totals and unusual records. For a public GitHub Pages deployment, use the `main` branch and `/docs` folder with the synthetic sample.

## How to read the charts

- Daily totals sum the three age groups. The website smooths the line over seven calendar days and treats gaps as zero for that line. Streamlit shows observed daily totals.
- District comparisons use mean enrolments per record. PIN codes are grouped by average volume into up to three ordered tiers. One distinct average yields a single tier.
- Isolation Forest flags unusual totals for review with a contamination setting of 3%. It skips constant data or fewer than three records.
- Prophet estimates the next 60 days. The rest of the dashboard remains available when there are fewer than two dates or the model is unavailable. Estimates from a short history can be unreliable.

## Tests

Run `python -m unittest -v` from the project root. The suite uses temporary fixtures, including two states with a district of the same name, and leaves the published sample unchanged.
