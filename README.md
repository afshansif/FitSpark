# FitSpark

Gym performance and fitness analytics with Hadoop HDFS, PySpark, Spark ML and Structured Streaming, plus a Flutter web app.
Built for the Big Data Analytics project, BS Data Science, Institute of Management Sciences, Peshawar.

FitSpark takes 20,000 workout sessions through a full big data pipeline: storage in HDFS, cleaning and analysis in Spark,
two prediction tasks, a live stream, data quality checks, and a dashboard.

![Web app dashboard](docs/webapp.png)

## Results

**Calories burned (regression, 3,937 test sessions)**

| Model | RMSE (kcal) | MAE (kcal) | R² |
|---|---|---|---|
| Always the average | 452.2 | | |
| Linear regression, tuned with 5-fold cross-validation | 77.0 | 52.8 | 0.971 |

**Workout type (four classes, guessing gives about 25%, 4,044 test sessions)**

| Model | Test accuracy with calories | Test accuracy without calories |
|---|---|---|
| Logistic regression | 99.9% | 25.1% |
| Random forest, 100 trees, depth 5 | 57.4% | 24.3% |

### Read this before quoting the numbers
In the source dataset, calories are the duration multiplied by a fixed rate for each workout type and experience level,
to within about 1% (shown in [notebook 06](notebooks/06_classification.ipynb)). The models recover that formula. The scores
show that the pipeline works; they are **not** evidence that calories or workout types are this predictable for real people.

## The data

- **Source:** [Smart Fitness & Nutrition Analytics Dataset](https://huggingface.co/datasets/Idankhen/SmartFitnessNutritionAnalyticsDataset)
  by Idan Khen: 20,000 rows, 54 columns. Its page describes it as a created dataset and **states no licence**, so the file is
  downloaded by a script and not stored here.
- **Simulated columns:** the project brief also needs dates, locations, prices, costs and reviews. These were generated with
  seed 7, and every one starts with `sim_`. The models never use them. Results about revenue, cities, dates or sentiment
  only demonstrate the method.

Every column is described in the [data dictionary](docs/data_dictionary.md).

## How it fits together

```mermaid
flowchart LR
  CSV[Public CSV] --> E[Add simulated columns] --> H[(HDFS)]
  H --> C[Clean with Spark] --> A[Analysis and SQL]
  C --> M[Spark ML models]
  M --> S[Streaming predictions]
  M --> API[API] --> W[Flutter web app]
  M --> G[Gradio apps]
```

## Run it

Needs Ubuntu 22.04 (WSL is fine) or macOS, Python 3.10 and about 5 GB of disk space. Everything is installed in `~/bda`.

```bash
./setup/install.sh                 # Java 11, Hadoop 3.4.1, Python packages; formats HDFS once
source setup/env.sh                # in every new terminal
./setup/hdfs.sh start              # NameNode page: http://localhost:9870

./scripts/fetch_dataset.sh         # download and verify the dataset
python -m fitspark.enrich          # write data/sessions.csv, branches.csv and plans.csv
./scripts/load_hdfs.sh             # copy them to HDFS
jupyter notebook notebooks/        # run 01 to 07 in order; 05 and 06 save the models. 08 needs a YouTube snapshot
```

**Web app** (needs the models from notebooks 05 and 06, and [Flutter](https://docs.flutter.dev/get-started/install);
tested with 3.38.10, the newest version that runs on macOS 13):

```bash
(cd webapp && flutter --no-version-check build web --no-web-resources-cdn)
python apps/api.py                 # open http://127.0.0.1:8000
```

**Gradio apps:** `python apps/gradio_app.py logistic` (port 7860) or `forest` (port 7861).

**Streaming**, in two terminals:

```bash
python streaming/split_stream.py && ./streaming/feed.sh 3     # one file every 3 seconds
python streaming/stream.py window --output update             # also: console, store, predict
```

**Business dashboard:** `python scripts/build_dashboard.py`, then open `data/dashboard.html`. It has filters, a map and a
forecast, and needs no server. With `--public` it writes `site/index.html`, which holds totals only and is the page Vercel publishes at
https://fitspark-nine.vercel.app after every push to `main`.

![Business dashboard](docs/dashboard.png)

**Live YouTube data:** `python live_data/youtube_feed.py` saves a dated snapshot, no key needed; notebook 08 analyses it.

**Tests:** `python -m pytest` and `cd webapp && flutter test`.

Stop HDFS with `./setup/hdfs.sh stop` before shutting down.

## What is where

| Folder | Contents |
|---|---|
| `setup/` | installation, HDFS configuration, start and stop |
| `src/fitspark/` | shared code: simulated columns, cleaning, quality rules, features, prediction |
| `notebooks/` | the analysis, in order, with saved results |
| `streaming/` | splitting, feeding and reading the stream |
| `apps/` | API and Gradio apps |
| `webapp/` | Flutter web app |
| `bigquery/`, `live_data/`, `powerbi/` | cloud load, YouTube snapshots, Power BI measures and build guide |
| `site/`, `vercel.json` | the public dashboard and its Vercel settings |
| `docs/` | data dictionary, architecture, metrics, step map |
| `submission/` | report, slides and poster |
| `tests/` | Python tests |

## Status

Run and checked on macOS: setup of HDFS, all notebooks, all streaming modes, the API, the Gradio apps and the web app.

Run and checked on a clean Ubuntu 22.04 virtual machine: `setup/install.sh` from start to finish, HDFS, notebooks 01 to 07
(before the failing-UDF exercise was added to 03),
the Python tests, the `console`, `store` and `predict` streaming modes, and the API's summary. Not tried on WSL.

Run in BigQuery (free sandbox): both loads, all three ways of reading back, and every query in `bigquery/sql/`. Loading
twice adds no duplicates, and one changed record arrives correctly.

Built in Power BI online: a five-page report whose totals match the pandas results. A city filter, the page buttons and the
clear button were tried as well. It uses one Excel workbook; the MySQL and JSON imports have not been done.

Some steps of the brief are done with other means: local CSV files instead of Google Sheets, YouTube video titles instead of
comments, and our own taxi queries and failing-UDF exercise instead of the lab manual's. Not run: `youtube_snapshot.py`
against the real service, and `powerbi/measures.dax`, which is for Power BI Desktop. The
[step map](docs/STEP_MAP.md) lists every step and its status.

## Credits

Dataset by Idan Khen. The code and documentation in this repository were written with [Claude Code](https://claude.com/claude-code).
FitSpark is a study project and does not give medical advice.
