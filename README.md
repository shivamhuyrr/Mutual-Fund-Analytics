# Mutual Fund Analytics | Day 1 ingestion

## Setup (Windows PowerShell)
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Data ingestion
Place the **10 supplied CSVs** in `data/raw/`, including `fund_master.csv` and `nav_history.csv`, then run:
```powershell
python data_ingestion.py
```
The script inspects each top-level CSV's shape, dtypes and first 5 rows; prints fund master attributes; compares master AMFI scheme codes against NAV history; writes `reports/day1_data_quality.md`. It flags missing data and returns nonzero when anomalies are found. It does not alter original CSVs.

## Live API
```powershell
python live_nav_fetch.py
```
Downloads histories for six requested numeric codes into `data/raw/api/nav_<code>.csv`, retaining API scheme names instead of assuming requested labels match. The API returns NAV dates as `DD-MM-YYYY` and values as numeric strings, which are preserved in the raw files. Data retrieved are current as of command execution, not bundled in this starter project. For only HDFC: `python live_nav_fetch.py --code 125497`.

## GitHub
```powershell
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git branch -M main
git push -u origin main
```
You need to create a GitHub repository and authenticate before pushing. The local initial commit may exist, but **CSV ingestion and API execution are not verified until you run scripts with the data/network.**

## AMFI codes
Scheme code is an identifier for an individual scheme/plan/option, not a number from which to reliably derive its category or fund house. Always verify the scheme name returned by the API. Risk grades and sub-categories depend on the provided fund master schema.

API documentation: https://www.mfapi.in/docs/ ; AMFI: https://www.amfiindia.com/net-asset-value
