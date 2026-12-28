# Multi-Source E-Commerce Product Analytics (ETL + EDA Pipeline)

An automated end-to-end **Extract, Transform, Load (ETL)** and **Exploratory Data Analysis (EDA)** pipeline built to ingest, validate, store, and visualize multi-source e-commerce product data through an interactive Streamlit dashboard.

---

## Project Overview & Requirements

This project fulfills the **Project 1: ETL + EDA Pipeline** specifications:
- **Multi-Source API Extraction:** Fetches live product catalog data from multiple e-commerce API endpoints with rate-limiting and error handling.
- **Schema Validation & Transformation:** Enforces strict data types, price normalization, and anomaly filtering using **Pydantic** and **Pandas**, logging validation metrics in `validation_output.txt` and execution traces in `pipeline.log`.
- **Structured Storage:** Loads cleaned, analysis-ready datasets into the `data/` storage layer for downstream querying and analytics.
- **Exploratory Data Analysis (EDA):** Examines cross-vendor pricing distributions, product categories, availability, and vendor-level trends, documented inside `reports/`.
- **Interactive Web Application:** Deploys a live analytics dashboard (`app.py`) built with **Streamlit** for interactive filtering and visual exploration.

---

## Repository Structure

```text
Multi-Source-Product-Analytics/
├── data/                   # Extracted raw and transformed/validated datasets
├── reports/                # EDA notebooks, statistical summaries, and visual insights
├── src/                    # Modular ETL components (extractors, Pydantic schemas, transformers, loaders)
├── app.py                  # Streamlit interactive analytics dashboard
├── main.py                 # Core ETL pipeline orchestrator
├── pipeline.log            # Runtime execution logs and pipeline status tracking
├── validation_output.txt   # Pydantic data validation summary and rejected/cleaned record logs
├── requirements.txt        # Python dependencies
├── .gitignore              # Git exclusion rules
└── README.md               # Project documentation
