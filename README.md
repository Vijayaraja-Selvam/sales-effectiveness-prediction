# LeadIQ — FicZon Sales Effectiveness Prediction

[![Streamlit App](https://img.shields.io/badge/Live%20Demo-Streamlit-FF4B4B)](https://leadiq-sales-effectiveness.streamlit.app/)

## Live Application

[Launch LeadIQ](https://leadiq-sales-effectiveness.streamlit.app/)

Explore single lead prediction, batch prediction, 
sales analytics and model performance.

PRCL-0019 | Vijayaraja Selvam | DataMites

An interactive Streamlit application for sales lead prioritization. It uses the original fitted CatBoost preprocessing/model pipeline, saved threshold of 0.30, the uploaded model performance reports, and four historical aggregate tables recovered from the executed notebook. No retraining is performed; no raw customer data or MySQL credentials are included.

## Local setup (macOS)

Use Python 3.12 or 3.13. Open Terminal, type `cd ` (including the space), drag the extracted `LeadIQ-Sales-Effectiveness` folder into Terminal, then press Return.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the Local URL printed in Terminal (usually `http://localhost:8501`). Stop the app with Control+C. On a later day, return to the project folder, activate `.venv` and run the last command again.

If installation fails on your Mac, share the exact Terminal error (no secrets). Model serialization is version-sensitive: the requirements pin the original scikit-learn, numpy, pandas, joblib, SciPy and CatBoost versions; Python 3.12 was used to test this package. Do not try to unpickle arbitrary uploaded models.

## How to use

- Lead prediction: change the six inputs and click **Predict lead potential**. The trained pipeline handles missing categorical values and reproduces the original ten engineered features. Default inputs are synthetic historical examples.
- Batch prediction: use `examples/sample_leads.csv`, the synthetic example in the app, or an allowed custom CSV. Required columns: `product_id,source,location,created,has_mobile,has_email`. Date/time is local `YYYY-MM-DD HH:MM`. Product/source/location must be known training categories or blank. Contact flags are 0/1. Missing or invalid required fields are rejected with row numbers. Input order is preserved in the export; it contains row number, score, label, threshold, and warning only. Unseen categories must be corrected or left blank. Max 20,000 rows, 10 MB upload.
- Sales dashboard: historical totals, monthly trends, and aggregated performance by source/product/location.
- Model performance: baseline comparison, tuning, default/optimized test outcomes, threshold curves, feature importance.
- About: project methodology and limitations.

## Run the functional tests

```bash
python -m unittest discover -s tests -v
```

## Model and limitations

Test recall 83.55%, precision 59.84%, accuracy 67.06%, ROC-AUC 0.7860, Average Precision 0.7516; threshold 0.30. Scores are uncalibrated category scores rather than purchase probabilities. This is a historical academic pilot candidate. Validate recent leads, prediction-time field availability and follow-up costs before production use. The classification is a proxy for lead potential. A current-date input is flagged because it is outside the historical date range. An uploaded CSV remains in the app session; do not submit raw customer contact details.

## Folder layout

- `app.py`: local Streamlit pages
- `predict.py`: validation, feature engineering and inference
- `models/`: user-supplied trained artifact
- `reports/`: original five evaluation CSVs plus four historical aggregate tables, not raw records
- `examples/`: synthetic example CSV
- `.streamlit/config.toml`: theme and upload settings
- `tests/`: automated model and app checks

## Data Privacy

This project is published with permission for educational and portfolio purposes. The original confidential dataset and database credentials are not included.
