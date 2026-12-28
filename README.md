# ProcureLens

**Supplier Spend Intelligence & Procurement Analytics**

ProcureLens turns messy, multi-supplier purchase registers into a clean reporting layer and an interactive spend dashboard. It demonstrates the full analytics path: source normalization, data quality, currency conversion, database persistence, analytical SQL, and executive-facing visuals.

## What it does

- Normalizes common variations in supplier names, product descriptions, categories, dates, quantities, and prices.
- Reports invalid and duplicate rows removed during cleaning.
- Converts USD, EUR, GBP, and INR line spend to USD using a transparent demo FX map.
- Shows spend trends, category mix, top suppliers, supplier concentration, average order value, and a unit-price watch.
- Filters by period, supplier, and category; exports cleaned data as CSV.
- Saves the normalized snapshot to SQLite by default or PostgreSQL through `DATABASE_URL`.
- Includes reusable SQL for trends, supplier share, categories, and price spreads.

## Run locally

Requires Python 3.10+.

```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app/main.py
```

The bundled dataset is synthetic and deterministic: 900 purchase lines over 2024–2025, with intentional source inconsistencies. Choose **Demo dataset** to explore, or **Upload purchase register** to analyze a CSV.

Required source fields are invoice date, supplier, product description, category, quantity, unit price, and currency. Invoice number, PO number, and unit are optional. See `data/sample_purchases.csv` for a sample export.

## PostgreSQL

SQLite provides a zero-setup first run. To use PostgreSQL, create a database, copy `.env.example` to `.env`, and set:

```env
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE
```

Choose **Save cleaned data to database** to replace the reporting snapshot atomically. Load the saved snapshot to keep it active across filter interactions, or return to the selected input source. The target model is documented in `sql/schema.sql`.

## Project structure

```text
app/main.py                  Streamlit dashboard and filters
app/cleaning.py              Header mapping, normalization, quality rules, FX
app/storage.py               SQLite/PostgreSQL persistence
data/sample_purchases.csv    Synthetic, inconsistent source register
sql/schema.sql               PostgreSQL reporting model
sql/analysis_queries.sql     Reusable analysis queries
docs/power-bi-model.md       Suggested semantic model and DAX measures
generate_sample_data.py     Deterministic demo data generator
```

## Model and assumptions

The reporting grain is one purchase register line. `spend_usd` = `quantity × unit_price × fx_to_usd`; `unit_price` stays in the source currency and `fx_to_usd` records the applied conversion. Bundled FX rates are fixed illustrative values, not live financial rates. Use an approved dated FX table before production reporting.

Supplier aliases are explicit in `app/cleaning.py` so they can be reviewed and extended. Unknown supplier names are retained in normalized form. Unparseable dates, missing required dimensions, unsupported currencies, and invalid numeric measures are excluded and counted.

## Resume-ready version

**ProcureLens — Supplier Spend Intelligence & Procurement Analytics** | Python, Pandas, SQL, PostgreSQL, Streamlit, Power BI

- Built an end-to-end procurement analytics app that standardizes inconsistent supplier registers into a reusable reporting dataset with row-level quality outcomes and transparent currency normalization.
- Developed interactive analysis for supplier concentration, category mix, monthly purchasing trends, order value, and cross-supplier unit-price variation.
- Designed a PostgreSQL-ready reporting model and reusable SQL queries; enabled repeatable CSV ingestion, cleaned-data export, and database snapshots.
- Generated a deterministic, intentionally messy 900-line dataset so the complete workflow is reproducible without company data.

Power BI is included as an implementation guide; keep it on the resume as completed only after publishing a companion PBIX. See `docs/power-bi-model.md`.

## Local retrieval and generation

Run the dashboard locally. Search for INV-2406-85553 in the unfiltered sample. Word and bigram TF-IDF with cosine ranking retrieves up to five source rows from the filtered view. Exact terms work better than synonyms. Run `python -m unittest test_retrieval test_storage` to check filtering, mocked generation requests, and transactional snapshot replacement. Run `python -m unittest test_dashboard` for the dashboard’s evidence, pending, success, failure and timeout checks with mocked Ollama.

For optional RAG, install Ollama on the same machine, run `ollama pull qwen2.5:1.5b` and start Ollama. Set the host environment variable `PROCURELENS_ENABLE_OLLAMA=1` before starting Streamlit, then enable the summary checkbox. In PowerShell use `$env:PROCURELENS_ENABLE_OLLAMA = "1"`; in bash use `export PROCURELENS_ENABLE_OLLAMA=1`. A hosted dashboard cannot access the visitor’s Ollama automatically; leave this variable unset unless the Streamlit host runs Ollama. Model requests run in a bounded background pool. After 15 seconds, the UI stops waiting and preserves evidence; the dashboard remains interactive. No model is needed for search or reporting. Only the query and matched rows go to the loopback endpoint. No hosted API or key. Use synthetic data and verify citations. The model may misread rows and cannot infer totals from a sample.
