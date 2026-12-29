# Where each step of the brief stands

**Code** means that the code exists and has been run on macOS. **You** means that the brief requires the student, a
personal account, Windows, or the instructor. Nothing in this repository replaces that work.

| Step | Where | Status |
|---|---|---|
| 1.1 Proposal | `proposal/` | You: instructor's signature and date |
| 1.2 Domain study | | You: hand drawing and sources |
| 1.3, 1.4 Machine and HDFS | `setup/` | Code run on macOS and on an Ubuntu 22.04 virtual machine. You: Ubuntu on Windows, as the brief asks |
| 1.5 HDFS commands | `scripts/load_hdfs.sh`, `docs/hdfs/hdfs_listing.txt` | Code, with the file listing |
| 1.6 Two sources | `bigquery/combine_sources.py make` | Files are made. You: upload them to Google Sheets |
| 1.7 to 1.9 EDA | `notebooks/01_pandas_eda.ipynb` | Code. You: handwritten observations and hand check |
| 1.10 to 1.13 PySpark | `notebooks/02_pyspark_basics.ipynb` | Code |
| 2.1 to 2.7 Analysis and SQL | `notebooks/03_analysis_sql.ipynb` | Code. You: hand calculations |
| 2.8, 2.9 Text case study | `notebooks/04_text_case_study.ipynb` | Code |
| 2.10 Save and debug | `notebooks/03_analysis_sql.ipynb` | Code. The failing UDF is our own exercise, **not** the lab manual's `orders_udf` |
| 3.1, 3.2 Cloud project | | Project and service account exist. You: screenshots, CSV upload, public dataset |
| 3.3, 3.4 Load and read back | `bigquery/etl.py` | Run in BigQuery, also with one changed record. **Different source:** local CSV files instead of a Google Sheet, so there is no version history |
| 3.5 to 3.7 Combine and explode | `bigquery/combine_sources.py` | Run in BigQuery. **Different source:** two local CSV files instead of Google Sheets |
| 3.8 to 3.10 Taxi queries | `bigquery/run_sql.py`, `bigquery/sql/` | Own queries, run in BigQuery for January 2018. The lab manual's queries 1 to 10: **not done** |
| 4.1 to 4.4 Regression | `notebooks/05_regression.ipynb` | Code |
| 4.5 to 4.7 Classification | `notebooks/06_classification.ipynb` | Code |
| 4.8 Gradio | `apps/gradio_app.py` | Code. You: test by a classmate |
| 5.1 to 5.5 Streaming | `streaming/` | Code |
| 6.1 to 6.4 Quality and privacy | `notebooks/07_quality_privacy.ipynb` | Code |
| 6.5 Access | `scripts/hdfs_access_test.sh` | Code |
| 7.1 to 7.5 Dashboard | `scripts/build_powerbi.py`, `powerbi/` | Power BI report made in Power BI online: 5 pages with every visual type in 7.3, slicers, page buttons, clear button and forecast. The page layout is written by the script and imported. **Different source:** one Excel workbook, not four. **Not done:** MySQL and JSON import, column profile, DAX column and table. You: screenshots, one measure checked by hand |
| Extra dashboard | `scripts/build_dashboard.py` | Code. A browser version of the same data |
| 7.6 Live sheet | | **Not done** |
| 7.7 YouTube | `live_data/youtube_feed.py` | Code, run on real data without a key. **No comments**, only videos and their figures. `youtube_snapshot.py` gets comments, but needs a key and has only been tested with fake replies |
| 7.8 Sentiment | `notebooks/08_live_youtube.ipynb` | Code, on video titles. You: 20 comments labelled by hand |
| 8.1 to 8.5 Report and defence | `submission/` | Report, slides and poster are drafted. You: check the report and put it in your own words, change requests chapter, hand drawing, printed poster, recordings, viva |

Extra, not in the brief: the Flutter web app in `webapp/`, served by `apps/api.py`.

## Part codes
Every notebook and script for a part has a `PART CODE` line near the top. Replace it with the code the instructor signs.

## Evidence
`evidence/` is empty on purpose. Screenshots must be original, taken by the student on their own machine.
