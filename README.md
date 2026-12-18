# Same medicine, different price: how much do pharmacy prices vary?

INF304 final project (topic **B2**), SDU University. Team of three.

We collected the prices of **297 common medicines** (3,483 product pages) from three online pharmacies in Almaty,
**aptekaplus.kz, aurma.kz and europharma.kz**, twice a day for seven days (13 runs, 9–15 December 2026). We cleaned the data,
combined it with the official list of maximum prices of the Ministry of Health (second source), analysed the price differences
and built a model of the price.

> **Question:** how much can a buyer in Almaty save by choosing the right online pharmacy for the same medicine,
> and what drives the price?

## Main results

All numbers are computed by `analysis.ipynb` (and written in `report.pdf`).

| Question | Answer |
|---|---|
| How big is the price spread for the same medicine? | The most expensive pharmacy costs a median of **17% more** than the cheapest (95% bootstrap interval 16–18%); for 9% of medicines the gap is 50% or more |
| Which pharmacy is cheapest? | None is always the cheapest. On the same product, europharma is **+18%** vs aptekaplus, aurma **−2.7%** (95% CI −4.2 to −1.2) |
| What does one basket of 203 medicines cost? | aptekaplus 655 thousand KZT, aurma 625, europharma 772; the cheapest offer for each item gives 607 (3% below the best single pharmacy) |
| Brand or pharmacy: what matters more? | Brand. For the same substance, dose and form the dearest brand costs a median of ×1.6 per unit compared with the cheapest |
| Do prices change over time? | Almost not in seven days, except one repricing wave at aurma (+2.9% from first to last run); **not** a measure of inflation |
| Can the price be predicted? | Random forest on unseen medicines: median error 31% vs 47% for the baseline (R² 0.65 vs −0.05); on unseen brands the error is 38% |

## Repository structure

```
.
├── README.md                      this file
├── requirements.txt               Python packages
├── report.pdf                     final report
├── slides.pdf                     defence slides (added at submission)
├── analysis.ipynb                 analysis, 10 figures, model
├── cleaning.ipynb                 cleaning and wrangling of the pharmacy prices
├── cleaning_max_prices_v1.ipynb   cleaning of the second source (Ministry of Health price limits)
├── data_dictionary.csv / .md      every column: meaning, type, unit, source (written by cleaning.ipynb)
├── known_issues.md                limits of the cleaning (written by cleaning.ipynb)
├── report_cleaning_section.txt    text for the cleaning section of the report (written by cleaning.ipynb)
├── figures/                       10 PNG figures (written by analysis.ipynb)
├── collection/
│   ├── scraper.py                 parsers of the three pharmacies (one URL -> one row)
│   ├── collect.py                 one collection run: watchlist -> SQLite -> CSV
│   ├── run_collection.bat         Windows launcher for the scheduled runs
│   ├── 01_exploration.ipynb       how the sources were explored (sitemaps, robots.txt, parsers)
│   └── 02_collect_prices.ipynb    watchlist, test run, collection
└── data/
    ├── raw/                       data exactly as collected, never edited
    │   ├── prices_raw.csv         45,279 rows, 13 runs
    │   ├── prices.sqlite          SQLite database that the scraper writes to
    │   ├── watchlist.csv          the 3,483 product URLs that are collected in every run
    │   └── second_source/max_prices_raw.csv   Ministry of Health list, 2,075 rows
    └── clean/                     everything produced by the cleaning notebooks
        ├── prices_clean.csv / .parquet   main table: 37,175 priced rows, 40 columns
        ├── availability_clean.csv        all 45,255 rows, with stock status
        ├── prices_wide_brand.csv         product x pharmacy, brand-level key (main comparison)
        ├── prices_wide.csv               product x pharmacy, substance-level key
        ├── prices_wide_by_run.csv        product x pharmacy x run
        ├── changes_log.csv               what each cleaning step changed (rows before, after, affected)
        └── max_prices_clean.csv, max_prices_cleaning_log.csv   cleaned second source and its log
```

## How to reproduce the results

Python 3.11 or newer is required (the notebooks were run with Python 3.14 and pandas 3).

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
jupyter lab                          # start it in the repository root
```

Open the notebooks **from the repository root** and run them in this order, each with *Restart & Run All*:

| Step | Notebook | Reads | Writes | Time |
|---|---|---|---|---|
| 1 | `cleaning_max_prices_v1.ipynb` | `data/raw/second_source/max_prices_raw.csv` | `data/clean/max_prices_clean.csv`, `max_prices_cleaning_log.csv` | a few seconds |
| 2 | `cleaning.ipynb` | `data/raw/prices_raw.csv` | `data/clean/*`, `data_dictionary.*`, `known_issues.md`, `report_cleaning_section.txt` | about 15 seconds |
| 3 | `analysis.ipynb` | `data/clean/prices_clean.csv`, `max_prices_clean.csv` | `figures/*.png` | about 1–2 minutes |

Or from the command line:

```bash
jupyter nbconvert --to notebook --execute --inplace cleaning_max_prices_v1.ipynb
jupyter nbconvert --to notebook --execute --inplace cleaning.ipynb
jupyter nbconvert --to notebook --execute --inplace analysis.ipynb
```

We ran this chain in a clean copy of the repository: no errors, the clean table has 37,175 rows and 40 columns, and the numbers and figures are the same as in the report
(nine of the ten figures are identical files; in the brand-vs-generic figure only the random jitter of the points changes between runs).

Notes:

* The last cell of `cleaning.ipynb` translates the categorical values to English (`in_stock`, `out_of_stock`, `unknown`, `tablets`, `mg`, ...).
Product names, active substances and manufacturers stay in Russian, as on the pharmacy sites.
* `analysis.ipynb` uses only `data/clean/`. The step 1 notebook does not download anything when the raw second-source file already exists.
* All numbers in the text of the notebooks are computed from the data. After new data: run steps 1–3 again and re-read the findings.
* Saving `prices_clean.parquet` needs `pyarrow`; without it the notebook prints a message and skips only the parquet file.

## Data collection

* **Methods:** web scraping (`requests` + `BeautifulSoup`, JSON-LD product blocks and HTML), repeated collection over time (two runs a day),
a SQLite database. The second source is an official table read with `pd.read_html`.
* **One run** = one price snapshot of all 3,483 URLs of `data/raw/watchlist.csv`. Run id = date + `AM` (before 15:00) or `PM`, for example `2026-12-10_AM`.
Every row is written to SQLite as soon as it is downloaded; the CSV is exported from the database at the end of the run.
Pages already collected in a run are skipped, so an interrupted run can be continued.
* **Polite collection:** at least a 1-second pause after every request to one site (the three sites are queried in parallel, but one after another within a site),
a clear `User-Agent` (`INF304-student-project (SDU)`), two retries on network errors, no login, no captcha, no personal data.
Only public product pages were requested.
* **Run a collection yourself** (needs internet and the watchlist):
  ```bash
  python collection/collect.py                       # one full run with the current date and AM/PM
  python collection/collect.py --limit 3 --run-id TEST   # short test: 3 URLs per pharmacy
  ```

  A run adds rows to `data/raw/prices.sqlite` and **rewrites** `data/raw/prices_raw.csv`. For a demo, work in a copy of the repository
  and delete the `TEST` rows afterwards (see `collection/02_collect_prices.ipynb`), otherwise they reach the data.
  `collection/run_collection.bat` was used with the Windows Task Scheduler (09:00 and 19:00); the paths in it are specific to that computer.

## Things to know before using the data

* The same medicine is identified by `product_key_brand` (brand + dose + quantity + pack size + form). It is a name-based rule, not a database of products:
about 9% of the brand-level matches are flagged `weak_name_match = 1` (names may be different variants). For the main comparison use rows with `weak_name_match == 0`.
* Rows without a price (8,058) are not in `prices_clean.csv`; they are in `availability_clean.csv`. Europharma does not publish stock, so its stock status is always `unknown`.
* Outliers and suspicious prices are flagged, not removed (`is_outlier`, `suspect_matching_error`).
* The data are real, collected by the team: `is_generated` is 0 in every row.
* Limits: seven days, three pharmacies, Almaty only, no delivery costs or discounts, assortment limited to medicines found in all three pharmacies.
See `known_issues.md` and the *Ethics and limitations* section of `report.pdf`.

## Team

| Part   | Work                                                                                  |
| ------ | ------------------------------------------------------------------------------------- |
| Aknaz  | Collection scripts, daily runs, SQLite database, raw data, robots.txt and terms check |
| Aliya  | Cleaning and wrangling, second source, data dictionary, repository, README            |
| Rozana | Analysis, figures, model                                                              |

The exact contribution table with signatures is in `report.pdf`. Use of AI tools is described there too.

## Data and licence

The prices were collected from public web pages for a university course and are used only for this coursework.
They belong to the pharmacies; please do not republish or use them commercially.
