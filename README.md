# Credit Analyst Review Demo

Simple Streamlit app that lets you upload your top 10 investing books once, then upload
a credit analyst report to generate a review based on those books using OpenAI.

## Easiest Run (Windows)
1. Install Python 3.10+ from https://www.python.org/downloads/
2. Double-click `run_app.bat`
3. When the app opens, paste your OpenAI API key in the app

## Manual Run
1. Install Python 3.10+
2. Install dependencies:
   - `python -m pip install -r requirements.txt`
3. Run:
   - `python -m streamlit run app.py`

## Notes
- PDFs must contain selectable text (scanned PDFs without OCR will not work).
- The app stores summaries in `data/books.json`.
